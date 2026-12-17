r"""Pipeline camera Samsung Galaxy A03s (SM-A037F) → máy tính qua cáp USB.

Cánh tay open_arm_5dof gắn A03s trên giá đỡ riêng, camera sau chúc 82° xuống
tâm bàn thao tác (165, 0, 0). Module này đưa khung hình camera sau của điện
thoại về Python/OpenCV trên máy tính theo thời gian thực, không cần cài app
nào trên điện thoại (chỉ cần bật USB debugging — đã bật).

Kiến trúc (scrcpy 5.x trên Windows đã bỏ hỗ trợ --record=- ra stdout, nên dùng
named pipe làm đích ghi của scrcpy):
    scrcpy 5.x  --video-source=camera --record=\\.\pipe\a03s_camera_<pid>
        → mirror camera2 của Android qua shell, đóng gói MKV H.264
    Python named-pipe server (pywin32) đọc luồng MKV
        → đẩy vào ffmpeg (-i pipe:0 → rawvideo bgr24 → pipe:1)
        → luồng nền tách khung hình, luôn giữ frame mới nhất

Cấu hình mặc định: camera sau (id=0), 1920×1080 @ 30 fps, H.264 8 Mbps.
Đã kiểm chứng trên A03s (Android 13): ~520 KB/s ≈ 30 fps ổn định qua USB.

Phụ thuộc máy tính: scrcpy ≥ 2 (winget: Genymobile.scrcpy), ffmpeg (winget:
Gyan.FFmpeg), python: opencv-python, numpy, pywin32.

Dùng nhanh (từ thư mục này):
    python a03s_camera.py --snapshot snap.png          # chụp 1 ảnh thử
    python a03s_camera.py --fps-test 5                 # đo fps thực tế
    python a03s_camera.py --viewer                     # cửa sổ xem trực tiếp

Dùng làm thư viện:
    from a03s_camera import A03sCamera
    cam = A03sCamera()
    with cam:
        ok, frame, ts = cam.read()
        # frame: numpy (1080, 1920, 3) BGR
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import threading
import time
from collections import deque
from dataclasses import dataclass

import cv2
import numpy as np

try:
    import win32file
    import win32pipe
    import pywintypes
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Thiếu pywin32 — cài bằng: pip install pywin32") from exc

def _find_exe(name: str, package: str) -> str:
    """Tìm chương trình trên PATH, rồi trong thư mục cài của winget (cửa sổ
    terminal mở trước khi cài chưa nhận PATH mới)."""
    found = shutil.which(name)
    if found:
        return found
    import glob
    root = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet")
    hits = sorted(glob.glob(os.path.join(root, "Links", name + ".exe"))
                  + glob.glob(os.path.join(root, "Packages", package + "*", "**", name + ".exe"),
                              recursive=True))
    return hits[-1] if hits else name


SCRCPY_EXE = _find_exe("scrcpy", "Genymobile.scrcpy")
FFMPEG_EXE = _find_exe("ffmpeg", "Gyan.FFmpeg")

# Camera sau của A03s: 4208x3120 tối đa, fps {10,15,20,30}, zoom 1..10
DEFAULT_CAMERA_ID = os.environ.get("A03S_CAMERA_ID", "0")
DEFAULT_SIZE = os.environ.get("A03S_CAMERA_SIZE", "1920x1080")
DEFAULT_FPS = int(os.environ.get("A03S_MAX_FPS", "30"))
DEFAULT_BITRATE = os.environ.get("A03S_BITRATE", "8M")

_BS = chr(92)  # backslash, tránh rối vòng escape khi dựng đường dẫn pipe


def scrcpy_camera_cmd(pipe_name: str,
                      camera_id: str = DEFAULT_CAMERA_ID,
                      size: str = DEFAULT_SIZE,
                      fps: int = DEFAULT_FPS,
                      bitrate: str = DEFAULT_BITRATE) -> list[str]:
    """Dòng lệnh scrcpy ghi luồng camera ra named pipe (MKV H.264)."""
    return [
        SCRCPY_EXE,
        "--video-source=camera",
        "--no-audio",
        "--no-window",
        f"--camera-id={camera_id}",
        f"--camera-size={size}",
        f"--max-fps={fps}",
        f"--video-bit-rate={bitrate}",
        "--video-codec=h264",
        "--record=" + pipe_name,
        "--record-format=mkv",
    ]


def make_pipe_name(pid: int) -> str:
    r"""Tên pipe duy nhất theo tiến trình: \\.\pipe\a03s_camera_<pid>."""
    return _BS * 2 + "." + _BS + "pipe" + _BS + f"a03s_camera_{pid}"


@dataclass
class Frame:
    image: np.ndarray  # BGR
    index: int
    t: float           # thời điểm nhận (time.time())


class A03sCamera:
    """Ống dẫn camera A03s: scrcpy → named pipe → ffmpeg → frame mới nhất."""

    def __init__(self, camera_id: str = DEFAULT_CAMERA_ID,
                 size: str = DEFAULT_SIZE, fps: int = DEFAULT_FPS):
        self.camera_id = camera_id
        self.size = size.lower()
        self.fps = fps
        self.width, self.height = (int(v) for v in self.size.split("x"))
        self.frame_bytes = self.width * self.height * 3
        self.pipe_name = make_pipe_name(os.getpid())
        self._pipe_handle = None
        self._proc_scrcpy: subprocess.Popen | None = None
        self._proc_ffmpeg: subprocess.Popen | None = None
        self._lock = threading.Lock()
        self._thread_pipe: threading.Thread | None = None
        self._thread_frame: threading.Thread | None = None
        self._frame: Frame | None = None
        self._running = False
        self._error: str | None = None
        # các dòng scrcpy in ra gần nhất (vẫn in lên console như trước)
        self.scrcpy_log: deque[str] = deque(maxlen=60)

    # ---- quản lý vòng đời -------------------------------------------------
    def open(self) -> "A03sCamera":
        if self._running:
            return self
        self._error = None
        self._frame = None
        self._pipe_connected = False

        # 1) ffmpeg: đọc MKV từ stdin, xuất rawvideo BGR ra stdout
        self._proc_ffmpeg = subprocess.Popen(
            [FFMPEG_EXE, "-loglevel", "error", "-i", "pipe:0",
             "-f", "rawvideo", "-pix_fmt", "bgr24", "-an", "pipe:1"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=None)

        # 2) pipe server cho scrcpy nối vào ghi dữ liệu
        self._pipe_handle = win32pipe.CreateNamedPipe(
            self.pipe_name,
            win32pipe.PIPE_ACCESS_INBOUND,
            win32pipe.PIPE_TYPE_BYTE | win32pipe.PIPE_READMODE_BYTE
            | win32pipe.PIPE_WAIT,
            1, 1 << 16, 1 << 16, 0, None)

        # 3) scrcpy mirror camera và ghi vào pipe
        self._proc_scrcpy = subprocess.Popen(
            scrcpy_camera_cmd(self.pipe_name, self.camera_id,
                              self.size, self.fps),
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        threading.Thread(target=self._scrcpy_log_reader,
                         args=(self._proc_scrcpy,), daemon=True).start()

        self._running = True
        self._thread_pipe = threading.Thread(target=self._pipe_reader, daemon=True)
        self._thread_pipe.start()
        self._thread_frame = threading.Thread(target=self._frame_reader, daemon=True)
        self._thread_frame.start()
        return self

    def close(self) -> None:
        self._running = False
        if self._proc_scrcpy and self._proc_scrcpy.poll() is None:
            self._proc_scrcpy.terminate()
        if self._pipe_handle is not None and not getattr(self, "_pipe_connected", False):
            # scrcpy chưa bao giờ nối vào pipe (vd. không thấy điện thoại): luồng đọc đang kẹt trong
            # ConnectNamedPipe, và DisconnectNamedPipe/Close trên cùng handle sẽ treo theo. Tự nối
            # một client giả để gỡ nó ra.
            try:
                h = win32file.CreateFile(self.pipe_name, win32file.GENERIC_WRITE, 0, None,
                                         win32file.OPEN_EXISTING, 0, None)
                h.Close()
            except Exception:
                pass
            if self._thread_pipe:
                self._thread_pipe.join(timeout=2)
        if self._pipe_handle is not None:
            if getattr(self, "_pipe_connected", False):
                try:
                    win32file.FlushFileBuffers(self._pipe_handle)
                except Exception:
                    pass
            try:
                win32pipe.DisconnectNamedPipe(self._pipe_handle)
            except Exception:
                pass
            self._pipe_handle.Close()
            self._pipe_handle = None
        for t in (self._thread_pipe, self._thread_frame):
            if t:
                t.join(timeout=3)
        self._thread_pipe = self._thread_frame = None
        # đóng pipe stdin của ffmpeg trước khi terminate để tránh
        # "OSError Invalid argument" lúc garbage-collect BufferedWriter
        # dừng tiến trình TRƯỚC khi đóng stdin/stdout của ffmpeg: luồng đọc pipe có thể đang kẹt trong
        # ffmpeg_in.write() (ffmpeg đầy bộ đệm vì không còn ai đọc stdout) và giữ khoá của stdin, nên
        # stdin.close() sẽ chờ mãi. Giết ffmpeg làm write() báo lỗi và nhả khoá.
        for proc in (self._proc_ffmpeg, self._proc_scrcpy):
            if proc and proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=3)
                except Exception:
                    proc.kill()
        for t in (self._thread_pipe, self._thread_frame):
            if t:
                t.join(timeout=3)
        if self._proc_ffmpeg is not None:
            for stream in (self._proc_ffmpeg.stdin, self._proc_ffmpeg.stdout):
                if stream is not None:
                    try:
                        stream.close()
                    except (OSError, ValueError):
                        pass
        self._proc_ffmpeg = self._proc_scrcpy = None

    def __enter__(self) -> "A03sCamera":
        return self.open()

    def __exit__(self, *exc) -> None:
        self.close()

    # ---- luồng dữ liệu -----------------------------------------------------
    def _scrcpy_log_reader(self, proc: subprocess.Popen) -> None:
        """Chép stderr của scrcpy ra console và giữ lại để caller biết lý do lỗi."""
        assert proc.stderr is not None
        for raw in iter(proc.stderr.readline, b""):
            line = raw.decode("utf-8", "replace").rstrip()
            self.scrcpy_log.append(line)
            print(line, file=sys.stderr, flush=True)
        if self._running and self._proc_scrcpy is proc:
            self._error = self._error or "scrcpy đã thoát"

    def _pipe_reader(self) -> None:
        """Đọc luồng MKV từ pipe (scrcpy ghi) rồi đẩy sang stdin của ffmpeg."""
        assert self._pipe_handle is not None and self._proc_ffmpeg is not None
        ffmpeg_in = self._proc_ffmpeg.stdin
        try:
            win32pipe.ConnectNamedPipe(self._pipe_handle, None)
        except pywintypes.error as exc:
            if exc.winerror != 535:            # ERROR_PIPE_CONNECTED: client đã nối trước, vẫn đọc được
                if self._running:
                    self._error = f"scrcpy không nối vào pipe: {exc}"
                return
        self._pipe_connected = True
        if not self._running:                  # client giả của close(): thôi
            return
        while self._running:
            try:
                _, data = win32file.ReadFile(self._pipe_handle, 1 << 16)
            except pywintypes.error:
                break  # scrcpy đã thoát / pipe bị ngắt
            if not data:
                break
            try:
                ffmpeg_in.write(data)
            except Exception:
                if self._running:
                    self._error = "ffmpeg đã thoát sớm"
                break

    def _frame_reader(self) -> None:
        assert self._proc_ffmpeg and self._proc_ffmpeg.stdout
        stream = self._proc_ffmpeg.stdout
        index = 0
        while self._running:
            try:
                buf = stream.read(self.frame_bytes)
            except (MemoryError, OSError) as exc:
                # ffmpeg bị OOM (máy thiếu RAM) hoặc pipe lỗi — phải báo ra ngoài,
                # nếu không read() sẽ mãi mãi trả về frame đóng băng
                if self._running:
                    self._error = self._error or f"ffmpeg đọc lỗi/hết bộ nhớ: {exc}"
                break
            if not buf or len(buf) < self.frame_bytes:
                if self._running:
                    self._error = self._error or "Luồng khung hình đứt (scrcpy/ffmpeg thoát)"
                break
            image = np.frombuffer(buf, np.uint8).reshape(self.height, self.width, 3)
            with self._lock:
                self._frame = Frame(image=image.copy(), index=index, t=time.time())
            index += 1

    def read(self, timeout: float = 5.0,
             max_stale: float = 3.0) -> tuple[bool, np.ndarray | None, float]:
        """Trả về (ok, frame BGR mới nhất, timestamp). Chờ frame đầu nếu cần.

        max_stale: frame mới nhất cũ hơn số giây này (khi pipeline vẫn đang chạy)
        nghĩa là luồng đã chết ngầm (ffmpeg/scrcpy treo) — raise RuntimeError để
        caller nối lại thay vì xử lý tiếp trên frame đóng băng.
        """
        deadline = time.time() + timeout
        while time.time() < deadline:
            with self._lock:
                if self._error:
                    raise RuntimeError(self._error)
                if self._frame is not None:
                    stale = time.time() - self._frame.t
                    if self._running and stale > max_stale:
                        raise RuntimeError(
                            f"frame đứng im {stale:.1f}s (>{max_stale}s) — luồng camera đã chết")
                    return True, self._frame.image, self._frame.t
            time.sleep(0.02)
        return False, None, 0.0

    def fps_measured(self, duration: float = 3.0) -> float:
        """Đo fps thực tế trong `duration` giây (dựa trên frame mới nhất)."""
        ok, _, t0 = self.read()
        if not ok:
            return 0.0
        start = self._frame.index
        time.sleep(duration)
        with self._lock:
            f = self._frame
        if f is None:
            return 0.0
        return (f.index - start) / max(f.t - t0, 1e-6)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Camera A03s → PC qua USB (scrcpy)")
    ap.add_argument("--camera-id", default=DEFAULT_CAMERA_ID)
    ap.add_argument("--size", default=DEFAULT_SIZE)
    ap.add_argument("--fps", type=int, default=DEFAULT_FPS)
    ap.add_argument("--snapshot", metavar="PNG", help="chụp một ảnh ra file PNG")
    ap.add_argument("--settle", type=float, default=2.0,
                    help="giây chờ phơi sáng tự động ổn định trước khi chụp")
    ap.add_argument("--fps-test", type=float, metavar="GIAY",
                    help="đo fps thực tế trong N giây")
    ap.add_argument("--viewer", action="store_true", help="cửa sổ xem trực tiếp (ESC để thoát)")
    args = ap.parse_args(argv)

    with A03sCamera(args.camera_id, args.size, args.fps) as cam:
        if args.fps_test:
            cam.read()
            rate = cam.fps_measured(args.fps_test)
            print(f"FPS thực tế: {rate:.1f}")
            return 0

        ok, frame, ts = cam.read(timeout=15.0)
        if not ok:
            print("KHÔNG nhận được khung hình nào từ A03s.", file=sys.stderr)
            return 1
        time.sleep(args.settle)
        ok, frame, ts = cam.read()
        if not ok:
            print("Mất khung hình sau settle.", file=sys.stderr)
            return 1

        mean_bgr = frame.reshape(-1, 3).mean(axis=0)
        print(f"Khung hình: {frame.shape[1]}x{frame.shape[0]}, "
              f"BGR trung bình = ({mean_bgr[0]:.0f}, {mean_bgr[1]:.0f}, {mean_bgr[2]:.0f})")

        if args.viewer:
            cv2.imshow("A03s camera (USB) - ESC de thoat", frame)
            while cv2.waitKey(30) & 0xFF != 27:
                ok, frame, _ = cam.read()
                if ok:
                    cv2.imshow("A03s camera (USB) - ESC de thoat", frame)
            cv2.destroyAllWindows()
        elif args.snapshot:
            cv2.imwrite(args.snapshot, frame)
            print(f"Đã lưu ảnh: {args.snapshot}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
