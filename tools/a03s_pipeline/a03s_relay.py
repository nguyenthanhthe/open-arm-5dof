r"""Relay camera A03s: xem live ĐỒNG THỜI trên máy tính và điện thoại qua
trình duyệt web — một phiên scrcpy duy nhất, chia sẻ chung khung hình.

scrcpy lấy camera ở tầng hệ thống nên màn hình điện thoại không tự hiển thị;
chương trình này nhận khung hình từ pipeline rồi phát lại dạng MJPEG:
  - trên laptop:            http://localhost:8123/
  - trên điện thoại (Wi-Fi): http://<IP máy tính>:8123/

Không dùng cửa sổ OpenCV (cv2.imshow) vì HighGUI của OpenCV 5 trên Windows
chết cứng không traceback khi chạy nền — trình duyệt vừa ổn vừa xem được từ
mọi thiết bị trong mạng.

Chạy:  python a03s_relay.py [--port 8123] [--enhance] [--size 1280x720]
Dừng:  Ctrl+C (hoặc tắt tiến trình nền).
"""

from __future__ import annotations

import argparse
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2
import numpy as np

from a03s_camera import A03sCamera
from a03s_preprocess import enhance

_latest = {"frame": None, "t": 0.0}
_lock = threading.Lock()
_opts = {"enhance": False, "width": 960, "quality": 70, "fps": 12, "flip": False}

PAGE = """<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>A03s camera — live</title>
<style>body{margin:0;background:#111;color:#eee;font-family:sans-serif;text-align:center}
img{width:100%;max-width:960px}p{font-size:13px;opacity:.7}</style></head>
<body><h3>A03s — camera sau (live qua máy tính)</h3>
<img src="/stream" alt="loading...">
<p>Cập nhật ~__FPS__ fps · chất lượng __QUALITY__ · làm sáng: __ENHANCE__</p>
</body></html>"""


def grab_loop(cam: A03sCamera) -> None:
    """Luồng nền: liên tục lấy frame mới nhất từ pipeline."""
    while True:
        try:
            ok, frame, ts = cam.read(timeout=5.0)
        except RuntimeError:
            time.sleep(1.0)
            continue
        if not ok:
            time.sleep(0.05)
            continue
        with _lock:
            _latest["frame"] = frame
            _latest["t"] = ts
        time.sleep(0.005)


def current_jpeg() -> bytes | None:
    with _lock:
        frame = _latest["frame"]
    if frame is None:
        return None
    out = enhance(frame) if _opts["enhance"] else frame
    if _opts["flip"]:
        out = cv2.flip(out, 1)
    width = _opts["width"]
    if out.shape[1] > width:
        height = int(out.shape[0] * width / out.shape[1])
        out = cv2.resize(out, (width, height), interpolation=cv2.INTER_AREA)
    ok, jpg = cv2.imencode(".jpg", out,
                           [int(cv2.IMWRITE_JPEG_QUALITY), int(_opts["quality"])])
    return jpg.tobytes() if ok else None


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 — chuẩn thư viện
        if self.path == "/":
            # dùng replace thay vì format vì CSS trong PAGE có sẵn dấu {}
            body = (PAGE.replace("__FPS__", str(_opts["fps"]))
                        .replace("__QUALITY__", str(_opts["quality"]))
                        .replace("__ENHANCE__", "bật" if _opts["enhance"] else "tắt")
                    ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/stream":
            self.send_response(200)
            self.send_header("Content-Type",
                             "multipart/x-mixed-replace; boundary=a03sframe")
            self.end_headers()
            try:
                while True:
                    jpg = current_jpeg()
                    if jpg:
                        self.wfile.write(b"--a03sframe\r\nContent-Type: image/jpeg\r\n"
                                         b"Content-Length: " + str(len(jpg)).encode()
                                         + b"\r\n\r\n" + jpg + b"\r\n")
                    time.sleep(1.0 / _opts["fps"])
            except (ConnectionError, BrokenPipeError):
                pass  # trình duyệt ngắt kết nối — bình thường
        elif self.path == "/snap.jpg":
            jpg = current_jpeg()
            if jpg:
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Content-Length", str(len(jpg)))
                self.end_headers()
                self.wfile.write(jpg)
            else:
                self.send_error(503, "camera chưa có khung hình")
        else:
            self.send_error(404)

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
    ap = argparse.ArgumentParser(description="Relay camera A03s lên trình duyệt")
    ap.add_argument("--port", type=int, default=8123)
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--enhance", action="store_true",
                    help="làm sáng/gamma+CLAHE trước khi phát (phòng tối)")
    ap.add_argument("--width", type=int, default=960, help="bề rộng phát đi (px)")
    ap.add_argument("--quality", type=int, default=70)
    ap.add_argument("--fps", type=float, default=12.0)
    ap.add_argument("--flip", action="store_true", help="lật ngang ảnh (selfie-style)")
    args = ap.parse_args()

    _opts.update(enhance=args.enhance, width=args.width,
                 quality=args.quality, fps=args.fps, flip=args.flip)

    cam = A03sCamera(size=args.size)
    cam.open()
    threading.Thread(target=grab_loop, args=(cam,), daemon=True).start()

    ip = lan_ip()
    server = ThreadingHTTPServer(("0.0.0.0", args.port), Handler)
    print(f"Đang phát camera A03s ({args.size}, làm sáng: "
          f"{'bật' if args.enhance else 'tắt'})...", flush=True)
    print(f"  Trên LAPTOP (trình duyệt):     http://localhost:{args.port}/", flush=True)
    print(f"  Trên ĐIỆN THOẠI (cùng Wi-Fi):  http://{ip}:{args.port}/", flush=True)
    print("  (Windows hỏi Firewall lần đầu thì chọn Allow trên mạng riêng)", flush=True)
    print("  Ctrl+C để dừng.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        cam.close()
        print("Đã dừng.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
