r"""Relay camera A03s: xem live ĐỒNG THỜI trên máy tính và điện thoại qua
trình duyệt web — một phiên scrcpy duy nhất, chia sẻ chung khung hình.

scrcpy lấy camera ở tầng hệ thống nên màn hình điện thoại không tự hiển thị;
chương trình này nhận khung hình từ pipeline rồi phát lại dạng MJPEG:
  - trên laptop:            http://localhost:8123/
  - trên điện thoại (Wi-Fi): http://<IP máy tính>:8123/

Trang điều khiển open-arm-control.vercel.app đọc thẳng luồng này (camera gắp
tự động): relay trả header CORS + Private/Local Network Access nên trang HTTPS
công khai được phép lấy điểm ảnh từ http://localhost:8123 để nhận diện vật.

Relay không chết khi camera lỗi: điện thoại chưa cắm, camera đang bị app khác
(DroidCam, Iriun, Camera) giữ, rút cáp giữa chừng… — nó tự mở lại pipeline và
báo lý do ở /status để trang web hiển thị. Trước mỗi lần mở, các app webcam
(DroidCam, Iriun) trên điện thoại bị tắt qua adb (bỏ bằng --keep-apps).

Endpoint: /  trang xem · /stream[?fps=N]  MJPEG · /snap.jpg · /status  JSON.

Không dùng cửa sổ OpenCV (cv2.imshow) vì HighGUI của OpenCV 5 trên Windows
chết cứng không traceback khi chạy nền — trình duyệt vừa ổn vừa xem được từ
mọi thiết bị trong mạng.

Chạy:  python a03s_relay.py [--port 8123] [--enhance] [--size 1280x720]
       (hoặc đúp chuột start_a03s.bat)
Dừng:  Ctrl+C.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import cv2

from a03s_camera import SCRCPY_EXE, A03sCamera
from a03s_preprocess import enhance

_latest = {"frame": None, "t": 0.0}
_lock = threading.Lock()
_opts = {"enhance": False, "width": 960, "quality": 70, "fps": 15.0, "flip": False}
# trạng thái pipeline, trả ở /status
_cam: dict = {"cam": None}   # pipeline đang mở, để Ctrl+C đóng được scrcpy/ffmpeg
_state = {"error": None, "restarts": 0, "w": 0, "h": 0, "fps": 0.0, "since": time.time()}

# app webcam trên điện thoại hay giữ camera sau → scrcpy báo CAMERA_IN_USE
WEBCAM_APPS = ("com.dev47apps.obsdroidcam", "com.dev47apps.droidcam",
               "com.jacksoftw.webcam", "com.jacksoftw.webcampro",
               "com.sec.android.app.camera")   # app Camera Samsung mở sẵn cũng giữ camera

PAGE = """<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>A03s camera — live</title>
<style>body{margin:0;background:#111;color:#eee;font-family:sans-serif;text-align:center}
img{width:100%;max-width:960px}p{font-size:13px;opacity:.7}</style></head>
<body><h3>A03s — camera sau (live qua máy tính)</h3>
<img src="/stream" alt="loading...">
<p>Cập nhật ~__FPS__ fps · chất lượng __QUALITY__ · làm sáng: __ENHANCE__</p>
</body></html>"""


# ---------------------------------------------------------------- nhật ký của trang điều khiển
# Trang tự gửi nhật ký chạy, góc lệnh và số hiệu chỉnh về đây để tìm lỗi; mỗi ngày một file, mỗi lần gửi một dòng JSON.
NHAT_KY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nhat_ky")
NHAT_KY_NGUON = re.compile(r"https://open-arm-control\.vercel\.app|http://(localhost|127\.0\.0\.1)(:\d+)?")
NHAT_KY_GOI, NHAT_KY_NGAY = 2_000_000, 100_000_000   # giới hạn mỗi lần gửi / mỗi file ngày (byte)
_nk_lock = threading.Lock()


def luu_nhat_ky(raw: bytes) -> bool:
    d = json.loads(raw.decode("utf-8"))
    if not isinstance(d, dict) or d.get("kieu") != "oa-nhat-ky":
        raise ValueError("không phải nhật ký của trang điều khiển")
    path = os.path.join(NHAT_KY_DIR, time.strftime("%Y%m%d") + ".jsonl")
    with _nk_lock:
        os.makedirs(NHAT_KY_DIR, exist_ok=True)
        if os.path.exists(path) and os.path.getsize(path) + len(raw) > NHAT_KY_NGAY:
            return False
        with open(path, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(d, ensure_ascii=False, separators=(",", ":")) + "\n")
    return True


# ---------------------------------------------------------------- adb
ADB_EXE = os.path.join(os.path.dirname(SCRCPY_EXE), "adb.exe")
if not os.path.isfile(ADB_EXE):
    ADB_EXE = "adb"


def adb(*args: str, timeout: float = 8.0) -> str:
    try:
        r = subprocess.run([ADB_EXE, *args], capture_output=True, timeout=timeout,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.stdout.decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired):
        return ""


_wifi = {"on": False, "addr": None}   # --wifi: adb qua Wi-Fi, scrcpy/adb chọn máy qua ANDROID_SERIAL


def wifi_connect() -> str | None:
    """Bật adb qua Wi-Fi (cần cáp USB lần đầu), nối tới ip:5555. Trả về địa chỉ hoặc None."""
    addr = _wifi["addr"]
    if addr and "connected" in adb("connect", addr, timeout=6.0) and f"{addr}\tdevice" in adb("devices"):
        return addr
    usb = [ln.split()[0] for ln in adb("devices").splitlines()[1:]
           if ln.strip().endswith("device") and ":" not in ln.split()[0]]
    if not usb:
        return None
    out = adb("-s", usb[0], "shell", "ip", "-f", "inet", "addr", "show", "wlan0")
    m = re.search(r"inet (\d+\.\d+\.\d+\.\d+)", out)
    if not m:
        print("[relay] điện thoại chưa nối Wi-Fi: vẫn dùng cáp USB.", flush=True)
        return None
    adb("-s", usb[0], "tcpip", "5555", timeout=8.0)
    time.sleep(2.0)
    addr = f"{m.group(1)}:5555"
    for _ in range(3):
        if "connected" in adb("connect", addr, timeout=6.0):
            _wifi["addr"] = addr
            print(f"[relay] đã nối điện thoại qua Wi-Fi ({addr}): cáp USB giờ chỉ để sạc, rớt cũng không sao.", flush=True)
            return addr
        time.sleep(1.5)
    # không nối được (máy tính và điện thoại khác mạng, mạng trường chặn…): thôi hẳn, không gọi tcpip lại
    # (mỗi lần tcpip điện thoại khởi động lại adb, cổng USB rớt một lần)
    _wifi["on"] = False
    adb("-s", usb[0], "usb", timeout=8.0)
    print(f"[relay] không nối được {addr} qua Wi-Fi (máy tính và điện thoại phải cùng mạng): dùng cáp USB.", flush=True)
    return None


def phone_ready() -> str | None:
    """None nếu có điện thoại đã cho phép gỡ lỗi (USB hoặc Wi-Fi), ngược lại là lý do."""
    if _wifi["on"]:
        addr = wifi_connect()
        if addr:
            os.environ["ANDROID_SERIAL"] = addr
            return None
        os.environ.pop("ANDROID_SERIAL", None)   # Wi-Fi chưa được: dùng cáp như thường
    lines = [ln.split() for ln in adb("devices").splitlines()[1:] if ln.strip()]
    if _wifi["on"]:
        lines = [ln for ln in lines if ":" not in ln[0]]
    if not lines:
        return "Không thấy điện thoại: cắm cáp USB (cáp có dữ liệu) và bật Gỡ lỗi USB"
    if any(len(ln) > 1 and ln[1] == "unauthorized" for ln in lines):
        return "Điện thoại chưa cho phép gỡ lỗi USB: mở khoá máy, bấm Cho phép"
    if not any(len(ln) > 1 and ln[1] == "device" for ln in lines):
        return f"Điện thoại ở trạng thái {lines[0][-1]}: rút cáp ra cắm lại"
    return None


def stop_webcam_apps() -> None:
    for pkg in WEBCAM_APPS:
        adb("shell", "am", "force-stop", pkg, timeout=4.0)


def explain(log: list[str], fallback: str) -> str:
    """Rút gọn lỗi scrcpy thành một câu cho người dùng."""
    text = "\n".join(log)
    if "CAMERA_IN_USE" in text or "Higher-priority client" in text:
        return "Camera điện thoại đang bị app khác dùng (DroidCam, Iriun, Camera…): đóng app đó"
    if "CAMERA_DISABLED" in text:
        return "Camera điện thoại bị tắt bởi chính sách/hệ thống"
    if "Could not find any ADB device" in text or "no devices" in text.lower():
        return "Không thấy điện thoại qua adb: cắm lại cáp, bật Gỡ lỗi USB"
    if "unauthorized" in text:
        return "Điện thoại chưa cho phép gỡ lỗi USB: mở khoá máy, bấm Cho phép"
    for ln in reversed(log):
        if "ERROR" in ln:
            return ln.split("ERROR:", 1)[-1].strip() or fallback
    return fallback


# ---------------------------------------------------------------- pipeline
def pipeline_loop(size: str, kill_apps: bool) -> None:
    """Luồng nền: mở pipeline, lấy frame mới nhất; lỗi thì đóng và mở lại."""
    first = True
    while True:
        why = phone_ready()
        if why:
            _state["error"] = why
            time.sleep(3.0)
            continue
        if kill_apps:
            stop_webcam_apps()
        if not first:
            _state["restarts"] += 1
            print(f"[relay] mở lại camera (lần {_state['restarts']})…", flush=True)
        first = False
        cam = A03sCamera(size=size)
        _cam["cam"] = cam
        n0, t0 = 0, time.time()
        try:
            cam.open()
            while True:
                ok, frame, ts = cam.read(timeout=8.0)
                if not ok:
                    raise RuntimeError("không nhận được khung hình nào sau 8 s")
                with _lock:
                    new = _latest["t"] != ts
                    _latest["frame"], _latest["t"] = frame, ts
                if new:
                    n0 += 1
                    if _state["error"]:
                        print("[relay] camera đã lên hình.", flush=True)
                    _state["error"] = None
                    _state["h"], _state["w"] = frame.shape[:2]
                dt = time.time() - t0
                if dt >= 2.0:
                    _state["fps"], n0, t0 = n0 / dt, 0, time.time()
                time.sleep(0.005)
        except Exception as exc:  # noqa: BLE001 — mọi lỗi đều dẫn tới mở lại
            _state["error"] = explain(list(cam.scrcpy_log), str(exc))
            _state["fps"] = 0.0
            print(f"[relay] lỗi camera: {_state['error']}", flush=True)
        finally:
            # đóng trong luồng riêng, chờ tối đa 8 s: nếu close() treo, vòng lặp vẫn mở lại camera
            closer = threading.Thread(target=_safe_close, args=(cam,), daemon=True)
            closer.start()
            closer.join(timeout=8.0)
            if closer.is_alive():
                print("[relay] đóng camera bị treo: bỏ qua, mở phiên mới.", flush=True)
            with _lock:
                _latest["frame"] = None
        time.sleep(2.0)


def _safe_close(cam: A03sCamera) -> None:
    try:
        cam.close()
    except Exception:  # noqa: BLE001
        pass


def current_jpeg() -> bytes | None:
    with _lock:
        frame = _latest["frame"]
    if frame is None:
        return None
    out = frame
    if _opts["flip"]:
        out = cv2.flip(out, 1)
    width = _opts["width"]
    if out.shape[1] > width:
        height = int(out.shape[0] * width / out.shape[1])
        out = cv2.resize(out, (width, height), interpolation=cv2.INTER_AREA)
    if _opts["enhance"]:                       # chỉ làm sáng khi hình tối; làm sau khi thu nhỏ cho nhẹ máy
        out = enhance(out)
    ok, jpg = cv2.imencode(".jpg", out,
                           [int(cv2.IMWRITE_JPEG_QUALITY), int(_opts["quality"])])
    return jpg.tobytes() if ok else None


def status() -> dict:
    with _lock:
        t = _latest["t"]
        have = _latest["frame"] is not None
    age = (time.time() - t) * 1000 if t else None
    w = min(_state["w"], _opts["width"]) if _state["w"] else 0
    h = round(_state["h"] * w / _state["w"]) if _state["w"] else 0
    return {"ok": have and _state["error"] is None, "error": _state["error"],
            "w": w, "h": h, "fps": round(_state["fps"], 1),
            "age_ms": round(age) if age is not None else None,
            "restarts": _state["restarts"], "enhance": _opts["enhance"],
            "stream_fps": _opts["fps"], "nhat_ky": True}


class Handler(BaseHTTPRequestHandler):
    def end_headers(self) -> None:
        # cho trang web khác nguồn (Vercel, HTTPS) đọc được khung hình vào canvas
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_OPTIONS(self) -> None:  # noqa: N802 — preflight CORS / Private Network Access
        self.send_response(204)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()

    def _send(self, code: int, ctype: str, body: bytes) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 — chuẩn thư viện
        url = urlsplit(self.path)
        path, query = url.path, parse_qs(url.query)
        if path == "/":
            # dùng replace thay vì format vì CSS trong PAGE có sẵn dấu {}
            body = (PAGE.replace("__FPS__", f"{_opts['fps']:g}")
                        .replace("__QUALITY__", str(_opts["quality"]))
                        .replace("__ENHANCE__", "bật" if _opts["enhance"] else "tắt"))
            self._send(200, "text/html; charset=utf-8", body.encode("utf-8"))
        elif path == "/status":
            self._send(200, "application/json; charset=utf-8",
                       json.dumps(status(), ensure_ascii=False).encode("utf-8"))
        elif path == "/stream":
            try:
                fps = min(30.0, max(5.0, float(query.get("fps", [_opts["fps"]])[0])))
            except ValueError:
                fps = _opts["fps"]
            self.send_response(200)
            self.send_header("Content-Type",
                             "multipart/x-mixed-replace; boundary=a03sframe")
            self.end_headers()
            last = 0.0
            try:
                while True:
                    with _lock:
                        t = _latest["t"]
                    jpg = current_jpeg() if t != last else None
                    if jpg:
                        last = t
                        self.wfile.write(b"--a03sframe\r\nContent-Type: image/jpeg\r\n"
                                         b"Content-Length: " + str(len(jpg)).encode()
                                         + b"\r\n\r\n" + jpg + b"\r\n")
                    time.sleep(1.0 / fps)
            except (ConnectionError, BrokenPipeError, OSError):
                pass  # trình duyệt ngắt kết nối — bình thường
        elif path == "/snap.jpg":
            jpg = current_jpeg()
            if jpg:
                self._send(200, "image/jpeg", jpg)
            else:
                self._send(503, "text/plain; charset=utf-8",
                           (_state["error"] or "camera chưa có khung hình").encode("utf-8"))
        else:
            self.send_error(404)

    def do_POST(self) -> None:  # noqa: N802 — chỉ nhận nhật ký, chỉ từ trang điều khiển mở trên chính máy này
        if urlsplit(self.path).path != "/nhatky":
            return self.send_error(404)
        if (self.client_address[0] != self.connection.getsockname()[0]
                or not NHAT_KY_NGUON.fullmatch(self.headers.get("Origin", ""))):
            return self.send_error(403)
        try:
            n = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return self.send_error(411)
        if not 0 < n <= NHAT_KY_GOI:
            return self.send_error(413)
        try:
            ok = luu_nhat_ky(self.rfile.read(n))
        except (ValueError, RecursionError):
            return self.send_error(400)
        except OSError:
            return self.send_error(500)
        self._send(200 if ok else 507, "application/json", b'{"ok": true}' if ok else b'{"ok": false}')

    def log_message(self, *args) -> None:  # im log để không rối console
        pass


def lan_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def main() -> int:
    for stream in (sys.stdout, sys.stderr):   # cmd/.bat mặc định cp1252: in tiếng Việt không lỗi
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Relay camera A03s lên trình duyệt")
    ap.add_argument("--port", type=int, default=8123)
    ap.add_argument("--size", default="1920x1080", help="cỡ quay: Full HD thu về 960 nét hơn 1280x720")
    ap.add_argument("--enhance", action="store_true",
                    help="phòng tối thì tự làm sáng hình; đủ sáng thì giữ nguyên")
    ap.add_argument("--width", type=int, default=960, help="bề rộng phát đi (px)")
    ap.add_argument("--quality", type=int, default=85)
    ap.add_argument("--fps", type=float, default=15.0)
    ap.add_argument("--flip", action="store_true", help="lật ngang ảnh (selfie-style)")
    ap.add_argument("--wifi", action="store_true",
                    help="nối điện thoại qua Wi-Fi (adb tcpip) để cáp USB chập chờn không làm đứt hình")
    ap.add_argument("--keep-apps", action="store_true",
                    help="không tắt DroidCam/Iriun trên điện thoại trước khi mở camera")
    args = ap.parse_args()

    _wifi["on"] = args.wifi
    _opts.update(enhance=args.enhance, width=args.width,
                 quality=args.quality, fps=args.fps, flip=args.flip)

    try:
        server = ThreadingHTTPServer(("0.0.0.0", args.port), Handler)
    except OSError:
        print(f"Cổng {args.port} đang bận: có lẽ relay đã chạy ở cửa sổ khác "
              f"(mở http://localhost:{args.port}/ để xem).", flush=True)
        return 1
    server.daemon_threads = True
    threading.Thread(target=pipeline_loop, args=(args.size, not args.keep_apps),
                     daemon=True).start()

    ip = lan_ip()
    print(f"Đang phát camera A03s ({args.size}, làm sáng: "
          f"{'bật' if args.enhance else 'tắt'})...", flush=True)
    print(f"  Trên LAPTOP (trình duyệt):     http://localhost:{args.port}/", flush=True)
    print(f"  Trên ĐIỆN THOẠI (cùng Wi-Fi):  http://{ip}:{args.port}/", flush=True)
    print("  Trên WEB điều khiển: https://open-arm-control.vercel.app → Camera gắp tự động"
          " → Bật camera", flush=True)
    print("  (Windows hỏi Firewall lần đầu thì chọn Allow trên mạng riêng)", flush=True)
    print("  Tự nối lại khi camera lỗi. Ctrl+C để dừng.", flush=True)
    why = phone_ready()
    if why:
        print(f"  ! {why}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if _cam["cam"] is not None:
            _cam["cam"].close()
        print("Đã dừng.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
