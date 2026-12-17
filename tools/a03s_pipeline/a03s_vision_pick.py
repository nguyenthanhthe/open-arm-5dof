r"""open_arm_5dof — Bộ thử nghiệm đầu tiên: Thị giác Galaxy A03s + Động học nghịch 4-DOF (Ch0..3 = J1..J4).

Chức năng chính:
  1. Nhận luồng camera sau Samsung Galaxy A03s qua USB (tái dùng A03sCamera + enhance).
  2. Giao diện Web cục bộ (http://localhost:8125/) hiển thị live MJPEG + nhận diện vật
     (Tròn / Vuông / Ngôi sao) và toạ độ (X, Y) mm trên mặt bàn.
  3. Hiệu chuẩn 4 điểm Homography trực tiếp bằng cách click 4 góc vùng gắp trên ảnh.
  4. Kiểm tra & đảo chiều (±1) + chỉnh Zero từng khớp J1..J4 trực tiếp (mỗi bước ±15° êm).
  5. Chạy chu trình vươn chạm vật an toàn:
       Hover (Z_hover) -> Hạ chạm (Z_touch) -> Giữ -> Nâng (Z_hover) -> Về Home (90°).
     (Tốc độ khớp giới hạn <= 25°/s ≈ 0.44 rad/s bởi firmware S-curve 50 Hz trên Uno;
      tự động về Home trước khi đóng cổng khi bấm Ctrl+C.)

Chạy:
  python tools/a03s_pipeline/a03s_vision_pick.py --port COM5 [--web-port 8125] [--enhance]
"""

from __future__ import annotations

import argparse
import json
import math
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import cv2
import numpy as np
import serial

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
PARAMS_PATH = REPO / "cad" / "open_arm_5dof" / "params.json"
CALIB_PATH = HERE / "vision_pick_calib.json"

sys.path.insert(0, str(HERE))
from a03s_camera import A03sCamera  # noqa: E402
from a03s_preprocess import enhance  # noqa: E402


# ==============================================================================
# 1. Kinematics for open_arm_5dof (4-DOF: J1 yaw, J2 shoulder, J3 elbow, J4 wrist)
# ==============================================================================

def load_geometry() -> dict[str, float]:
    d = json.loads(PARAMS_PATH.read_text(encoding="utf-8"))
    k = d["kinematics"]
    return {
        "H": float(k["H2"]),                                    # 128.0 mm
        "L1": float(k["L1"]),                                   # 120.0 mm
        "L2": float(k["L2"]),                                   # 87.0 mm
        "L3_eff": float(k["L3_flange"]) + float(k["L4_gripper"]),  # 130.45 mm
        "Z5": float(k["Z5"]),                                   # -16.9 mm
    }


def fk_4dof(alpha_deg: list[float], geom: dict[str, float],
            l3_eff: float | None = None, z5_off: float | None = None) -> tuple[float, float, float]:
    """Forward kinematics from upright-zero angles [a1, a2, a3, a4] (deg).
    a1 > 0 turns left (+Y_table); a2, a3, a4 > 0 pitch forward (+X_table) from straight UP.
    Returns (x_mm, y_mm, z_mm) in right-handed table frame (+X forward, +Y left, +Z up).
    """
    H = geom["H"]
    L1 = geom["L1"]
    L2 = geom["L2"]
    L3 = geom["L3_eff"] if l3_eff is None else l3_eff
    z_off = geom["Z5"] if z5_off is None else z5_off  # CAD Z offset (-16.9 => +16.9 in +Y_table)

    a1, a2, a3, a4 = (math.radians(v) for v in alpha_deg)
    a23 = a2 + a3
    a234 = a23 + a4
    rp = L1 * math.sin(a2) + L2 * math.sin(a23) + L3 * math.sin(a234)
    z = H + L1 * math.cos(a2) + L2 * math.cos(a23) + L3 * math.cos(a234)

    # In CAD: X = rp*cos(a1) + z_off*sin(a1), Z_cad = -rp*sin(a1) + z_off*cos(a1); Y_table = -Z_cad
    x = rp * math.cos(a1) + z_off * math.sin(a1)
    y = rp * math.sin(a1) - z_off * math.cos(a1)
    return (x, y, z)


def solve_ik_4dof(
    x_mm: float,
    y_mm: float,
    z_mm: float,
    geom: dict[str, float],
    servo_zero: list[float],
    servo_sign: list[int],
    l3_eff: float | None = None,
    z5_off: float | None = None,
) -> dict[str, Any]:
    """Analytical 4-DOF IK with automatic pitch fallback (-90 deg straight down -> -45 deg)."""
    H = geom["H"]
    L1 = geom["L1"]
    L2 = geom["L2"]
    L3 = geom["L3_eff"] if l3_eff is None else float(l3_eff)
    z_off = geom["Z5"] if z5_off is None else float(z5_off)

    R = math.hypot(x_mm, y_mm)
    if R <= abs(z_off) + 45.0:
        return {"ok": False, "error": f"Điểm quá gần tháp đế (R={R:.1f} mm)"}

    rp = math.sqrt(max(0.0, R * R - z_off * z_off))
    a1_rad = math.atan2(y_mm, x_mm) + math.atan2(z_off, rp)
    a1 = math.degrees(a1_rad)
    if not (-85.0 <= a1 <= 85.0):
        return {"ok": False, "error": f"Góc xoay đế J1={a1:.1f}° vượt giới hạn ±85°"}

    # Try straight-down first (psi=180 deg from UP), then mild forward or inward tilt
    for psi in (180.0, 175.0, 185.0, 170.0, 190.0, 165.0, 195.0, 160.0, 155.0, 150.0, 145.0, 140.0, 135.0):
        psi_r = math.radians(psi)
        r4 = rp - L3 * math.sin(psi_r)
        z4 = z_mm - L3 * math.cos(psi_r)
        dr = r4
        dz = z4 - H
        d = math.hypot(dr, dz)
        if d > (L1 + L2 - 2.0) or d < (abs(L1 - L2) + 8.0):
            continue

        cos_a3 = (d * d - L1 * L1 - L2 * L2) / (2.0 * L1 * L2)
        if not (-1.0 <= cos_a3 <= 1.0):
            continue

        # Elbow-up (a3 >= 0 bends elbow forward/down)
        a3_r = math.acos(max(-1.0, min(1.0, cos_a3)))
        a2_r = math.atan2(dr, dz) - math.atan2(L2 * math.sin(a3_r), L1 + L2 * math.cos(a3_r))
        a2 = math.degrees(a2_r)
        a3 = math.degrees(a3_r)
        a4 = psi - a2 - a3

        # CAD joint range & self-collision guard
        if not (-85.0 <= a2 <= 85.0 and -45.0 <= a3 <= 130.0 and -85.0 <= a4 <= 85.0):
            continue
        if a2 <= -75.0 and a3 >= 120.0 and a4 >= 60.0:
            continue

        alpha = [a1, a2, a3, a4]
        servos = [servo_zero[i] + servo_sign[i] * alpha[i] for i in range(4)]
        if not all(12.0 <= s <= 168.0 for s in servos):
            continue

        fx, fy, fz = fk_4dof(alpha, geom, l3_eff=L3, z5_off=z_off)
        err = math.sqrt((fx - x_mm) ** 2 + (fy - y_mm) ** 2 + (fz - z_mm) ** 2)
        return {
            "ok": True,
            "alpha_deg": [round(v, 2) for v in alpha],
            "servo_deg": [round(v, 1) for v in servos],
            "psi_deg": psi,
            "fk_err_mm": round(err, 2),
        }

    return {"ok": False, "error": f"Ngoài tầm với 4-DOF tại ({x_mm:.0f}, {y_mm:.0f}, Z={z_mm:.0f}) mm"}


# ==============================================================================
# 2. Persistent Calibration Store
# ==============================================================================

DEFAULT_CALIB = {
    "servo_zero": [90.0, 90.0, 90.0, 90.0],
    "servo_sign": [1, 1, 1, 1],
    "z_touch_mm": 25.0,
    "z_hover_mm": 95.0,
    "l3_eff_mm": 130.45,
    "z5_offset_mm": -16.9,
    # 4 corners on table (mm): TL, TR, BR, BL centered at R=200 mm (+X forward, +Y left)
    "table_pts_mm": [
        [240.0, 60.0],
        [240.0, -60.0],
        [160.0, -60.0],
        [160.0, 60.0],
    ],
    "image_pts_px": [],  # 4 clicked [u, v] in full camera frame (1280x720)
    "min_area_px": 1200,
    "sat_thresh": 55,
    "val_diff": 60,
}


def load_calib() -> dict[str, Any]:
    cfg = json.loads(json.dumps(DEFAULT_CALIB))
    if CALIB_PATH.exists():
        try:
            saved = json.loads(CALIB_PATH.read_text(encoding="utf-8"))
            cfg.update(saved)
        except Exception:
            pass
    return cfg


def save_calib(cfg: dict[str, Any]) -> None:
    CALIB_PATH.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")


def compute_homography(cfg: dict[str, Any]) -> np.ndarray | None:
    pts_px = cfg.get("image_pts_px", [])
    pts_mm = cfg.get("table_pts_mm", [])
    if len(pts_px) != 4 or len(pts_mm) != 4:
        return None
    src = np.array(pts_px, dtype=np.float32)
    dst = np.array(pts_mm, dtype=np.float32)
    H, _ = cv2.findHomography(src, dst)
    return H


def px_to_mm(H: np.ndarray, u: float, v: float) -> tuple[float, float]:
    p = np.array([[[u, v]]], dtype=np.float32)
    out = cv2.perspectiveTransform(p, H)[0][0]
    return (float(out[0]), float(out[1]))


# ==============================================================================
# 3. Vision Detector (Shapes: Tròn / Vuông / Ngôi sao + Centroid)
# ==============================================================================

def classify_contour(cnt: np.ndarray) -> str:
    area = cv2.contourArea(cnt)
    peri = cv2.arcLength(cnt, True)
    if peri <= 1e-3:
        return "Vật"
    circ = 4.0 * math.pi * area / (peri * peri)
    hull = cv2.convexHull(cnt)
    hull_area = cv2.contourArea(hull)
    solidity = area / hull_area if hull_area > 1e-3 else 1.0
    approx = cv2.approxPolyDP(cnt, 0.032 * peri, True)
    nv = len(approx)

    if solidity < 0.78 and nv >= 7:
        return "Ngôi sao"
    if circ >= 0.79 and nv >= 6:
        return "Tròn"
    if 4 <= nv <= 5 and solidity >= 0.85:
        return "Vuông"
    if nv == 3:
        return "Tam giác"
    return "Vật"


def detect_objects(frame: np.ndarray, cfg: dict[str, Any], H: np.ndarray | None) -> list[dict[str, Any]]:
    """Detect geometric blocks inside the calibrated workspace quad (or central ROI)."""
    h, w = frame.shape[:2]
    mask_roi = np.zeros((h, w), dtype=np.uint8)
    pts_px = cfg.get("image_pts_px", [])
    if len(pts_px) == 4:
        poly = np.array(pts_px, dtype=np.int32)
        cv2.fillPoly(mask_roi, [poly], 255)
    else:
        cv2.rectangle(mask_roi, (int(w * 0.15), int(h * 0.15)),
                      (int(w * 0.85), int(h * 0.85)), 255, -1)

    blur = cv2.GaussianBlur(frame, (7, 7), 0)
    lab = cv2.cvtColor(blur, cv2.COLOR_BGR2LAB).astype(np.float32)

    # Background-relative LAB distance from ROI median (works cleanly on wood floor AND white paper)
    roi_pixels = lab[mask_roi > 0]
    if roi_pixels.size > 0:
        med_lab = np.median(roi_pixels, axis=0)
    else:
        med_lab = np.array([128.0, 128.0, 128.0], dtype=np.float32)
    # Weight L (brightness) + a/b (chroma) so both white/black and colored blocks pop out cleanly
    dL = lab[:, :, 0] - med_lab[0]
    da = (lab[:, :, 1] - med_lab[1]) * 1.4
    db = (lab[:, :, 2] - med_lab[2]) * 1.4
    dist = np.sqrt(dL * dL + da * da + db * db)

    thresh = float(cfg.get("val_diff", 38))
    fg = cv2.bitwise_and((dist >= thresh).astype(np.uint8) * 255, mask_roi)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, k)
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, k)

    cnts, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    min_area = float(cfg.get("min_area_px", 700))
    max_area = float(h * w) * 0.18
    objs: list[dict[str, Any]] = []
    for cnt in cnts:
        area = cv2.contourArea(cnt)
        if area < min_area or area > max_area:
            continue
        M = cv2.moments(cnt)
        if M["m00"] <= 1e-3:
            continue
        cx = M["m10"] / M["m00"]
        cy = M["m01"] / M["m00"]
        x, y, bw, bh = cv2.boundingRect(cnt)
        shape = classify_contour(cnt)
        item: dict[str, Any] = {
            "id": len(objs) + 1,
            "shape": shape,
            "u": round(cx, 1),
            "v": round(cy, 1),
            "area": int(area),
            "bbox": [int(x), int(y), int(bw), int(bh)],
            "contour": cnt,
            "x_mm": None,
            "y_mm": None,
        }
        if H is not None:
            xm, ym = px_to_mm(H, cx, cy)
            item["x_mm"] = round(xm, 1)
            item["y_mm"] = round(ym, 1)
        objs.append(item)

    objs.sort(key=lambda o: o["area"], reverse=True)
    for i, o in enumerate(objs):
        o["id"] = i + 1
    return objs


# ==============================================================================
# 4. Safe Serial Arm Controller (Persistent Link + Drop-Proof Park on Exit)
# ==============================================================================

class ArmController:
    def __init__(self, port: str, baud: int = 115200):
        self.port = port
        self.baud = baud
        self._ser: serial.Serial | None = None
        self._lock = threading.Lock()
        self._rx_thread: threading.Thread | None = None
        self._running = False
        self._done_evt = threading.Event()
        self.connected = False
        self.version = ""
        self.limp = False
        self.moving = False
        self.servo_deg = [90.0, 90.0, 90.0, 90.0]
        self.last_log: list[str] = []

    def _log(self, msg: str) -> None:
        ts = time.strftime("%H:%M:%S")
        self.last_log.append(f"[{ts}] {msg}")
        if len(self.last_log) > 40:
            self.last_log = self.last_log[-40:]

    def open(self) -> bool:
        try:
            self._ser = serial.Serial(self.port, self.baud, timeout=0.2)
            self._running = True
            self._rx_thread = threading.Thread(target=self._reader, daemon=True)
            self._rx_thread.start()
            # Wait for Uno boot READY (~2.2s for bootloader + staggered 90 lock)
            deadline = time.time() + 4.5
            while time.time() < deadline and not self.connected:
                time.sleep(0.05)
            self.send("V")
            self.send("?")
            self.connected = True
            self._log(f"Đã kết nối Uno trên {self.port}")
            return True
        except Exception as exc:
            self._log(f"Lỗi mở {self.port}: {exc}")
            self.connected = False
            return False

    def _reader(self) -> None:
        assert self._ser is not None
        while self._running:
            try:
                raw = self._ser.readline()
                if not raw:
                    continue
                line = raw.decode("ascii", errors="ignore").strip()
                if not line:
                    continue
                if line.startswith("READY"):
                    self.connected = True
                    self._log(line)
                elif line.startswith("V "):
                    self.version = line
                    self._log(line)
                elif line.startswith("S "):
                    parts = line.split()
                    if len(parts) >= 7:
                        self.limp = (parts[1] == "L")
                        self.moving = (parts[2] == "1")
                        self.servo_deg = [int(parts[3 + i]) / 10.0 for i in range(4)]
                elif line == "DONE":
                    self.moving = False
                    self._done_evt.set()
                else:
                    self._log(line)
            except Exception:
                time.sleep(0.1)

    def send(self, cmd: str) -> bool:
        with self._lock:
            if not self._ser or not self._ser.is_open:
                return False
            self._ser.write((cmd.strip() + "\n").encode("ascii"))
            self._ser.flush()
            return True

    def move_servos(self, degs: list[float], wait: bool = True, timeout: float = 12.0) -> bool:
        self._done_evt.clear()
        cmd = f"J {degs[0]:.1f} {degs[1]:.1f} {degs[2]:.1f} {degs[3]:.1f}"
        self._log(f"TX: {cmd}")
        if not self.send(cmd):
            return False
        if not wait:
            return True
        return self._done_evt.wait(timeout=timeout)

    def home(self, wait: bool = True) -> bool:
        self._done_evt.clear()
        self._log("TX: H (Về Home 90°)")
        if not self.send("H"):
            return False
        return self._done_evt.wait(timeout=12.0) if wait else True

    def stop_hold(self) -> None:
        self._log("TX: E (STOP & HOLD)")
        self.send("E")
        self._done_evt.set()

    def set_limp(self) -> None:
        self._log("TX: ! (LIMP)")
        self.send("!")
        self._done_evt.set()

    def safe_close(self) -> None:
        """Drop-proof teardown: smoothly park upright before closing Serial."""
        if self._ser and self._ser.is_open:
            try:
                if not self.limp:
                    self.home(wait=True)
            except Exception:
                pass
            self._running = False
            try:
                self._ser.close()
            except Exception:
                pass


# ==============================================================================
# 5. App State + Live Overlay Renderer + HTTP Server
# ==============================================================================

class VisionPickApp:
    def __init__(self, port: str, size: str = "1280x720", use_enhance: bool = False):
        self.geom = load_geometry()
        self.cfg = load_calib()
        self.H = compute_homography(self.cfg)
        self.arm = ArmController(port)
        self.cam = A03sCamera(size=size)
        self.use_enhance = use_enhance
        self.live_armed = False
        self.calib_mode = False
        self.busy = False
        self.busy_msg = ""
        self.last_target_mm: tuple[float, float] | None = None
        self.last_ik: dict[str, Any] | None = None

        self._lock = threading.Lock()
        self._frame: np.ndarray | None = None
        self._objects: list[dict[str, Any]] = []
        self._fps = 0.0
        self._running = False

    def start(self) -> None:
        self.arm.open()
        self.cam.open()
        self._running = True
        threading.Thread(target=self._vision_loop, daemon=True).start()

    def stop(self) -> None:
        self._running = False
        self.arm.safe_close()
        self.cam.close()

    def _vision_loop(self) -> None:
        t0 = time.time()
        n = 0
        while self._running:
            try:
                ok, frame, _ = self.cam.read(timeout=3.0)
            except RuntimeError:
                time.sleep(0.5)
                continue
            if not ok or frame is None:
                time.sleep(0.03)
                continue
            proc = enhance(frame) if self.use_enhance else frame
            with self._lock:
                H = self.H
                cfg_snap = dict(self.cfg)
            objs = detect_objects(proc, cfg_snap, H)
            with self._lock:
                self._frame = proc
                self._objects = objs
            n += 1
            dt = time.time() - t0
            if dt >= 1.0:
                self._fps = n / dt
                t0 = time.time()
                n = 0

    def render_jpeg(self) -> bytes | None:
        with self._lock:
            frame = None if self._frame is None else self._frame.copy()
            objs = list(self._objects)
            pts_px = list(self.cfg.get("image_pts_px", []))
            pts_mm = list(self.cfg.get("table_pts_mm", []))
            H = self.H
            target_mm = self.last_target_mm
        if frame is None:
            return None

        # Draw calibration polygon & corners
        for i, (u, v) in enumerate(pts_px):
            cv2.circle(frame, (int(u), int(v)), 7, (0, 255, 120), -1)
            lbl = f"P{i+1}"
            if i < len(pts_mm):
                lbl += f"({int(pts_mm[i][0])},{int(pts_mm[i][1])})"
            cv2.putText(frame, lbl, (int(u) + 10, int(v) - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 120), 2)
        if len(pts_px) == 4:
            poly = np.array(pts_px, dtype=np.int32)
            cv2.polylines(frame, [poly], True, (0, 220, 100), 2)

        # Draw detected objects
        for o in objs:
            cv2.drawContours(frame, [o["contour"]], -1, (0, 200, 255), 2)
            cx, cy = int(o["u"]), int(o["v"])
            cv2.drawMarker(frame, (cx, cy), (0, 80, 255), cv2.MARKER_CROSS, 18, 2)
            tag = f"#{o['id']} {o['shape']}"
            if o["x_mm"] is not None:
                tag += f" ({o['x_mm']:.0f},{o['y_mm']:.0f}mm)"
            cv2.putText(frame, tag, (cx + 10, cy - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 3)
            cv2.putText(frame, tag, (cx + 10, cy - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 140, 255), 1)

        # Draw selected touch target crosshair
        if target_mm is not None and H is not None:
            try:
                H_inv = np.linalg.inv(H)
                p = cv2.perspectiveTransform(
                    np.array([[[target_mm[0], target_mm[1]]]], dtype=np.float32), H_inv
                )[0][0]
                cv2.circle(frame, (int(p[0]), int(p[1])), 14, (60, 60, 255), 3)
            except Exception:
                pass

        # HUD top bar
        hud = f"A03s {frame.shape[1]}x{frame.shape[0]} | {self._fps:.1f} FPS | "
        hud += "CALIB 4-DIEM" if self.calib_mode else ("LIVE ARMED" if self.live_armed else "PREVIEW (CHUA BAT LIVE)")
        cv2.rectangle(frame, (0, 0), (frame.shape[1], 34), (18, 20, 24), -1)
        color = (70, 230, 120) if self.live_armed else (100, 200, 255)
        cv2.putText(frame, hud, (12, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)

        ok, jpg = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
        return jpg.tobytes() if ok else None

    def run_touch_async(self, x_mm: float, y_mm: float) -> dict[str, Any]:
        if self.busy:
            return {"ok": False, "error": "Cánh tay đang thực hiện chu trình khác."}
        if not self.live_armed:
            return {"ok": False, "error": "Chưa bật công tắc 'LIVE (Cho phép di chuyển)'."}
        if self.arm.limp:
            return {"ok": False, "error": "Servo đang ở chế độ THẢ LỎNG (!) — bấm 'Giữ (E)' trước."}

        z_hover = float(self.cfg["z_hover_mm"])
        z_touch = float(self.cfg["z_touch_mm"])
        ik_hover = solve_ik_4dof(x_mm, y_mm, z_hover, self.geom,
                                 self.cfg["servo_zero"], self.cfg["servo_sign"],
                                 self.cfg["l3_eff_mm"], self.cfg["z5_offset_mm"])
        ik_touch = solve_ik_4dof(x_mm, y_mm, z_touch, self.geom,
                                 self.cfg["servo_zero"], self.cfg["servo_sign"],
                                 self.cfg["l3_eff_mm"], self.cfg["z5_offset_mm"])
        if not ik_hover["ok"]:
            return {"ok": False, "error": f"Điểm tiếp cận (Z={z_hover}): {ik_hover['error']}"}
        if not ik_touch["ok"]:
            return {"ok": False, "error": f"Điểm chạm (Z={z_touch}): {ik_touch['error']}"}

        self.last_target_mm = (x_mm, y_mm)
        self.last_ik = ik_touch

        def _worker() -> None:
            self.busy = True
            try:
                self.busy_msg = f"1/4 Tiếp cận ({x_mm:.0f}, {y_mm:.0f}, Z={z_hover:.0f})..."
                if not self.arm.move_servos(ik_hover["servo_deg"], wait=True):
                    return
                time.sleep(0.25)
                self.busy_msg = f"2/4 Hạ chạm vật (Z={z_touch:.0f})..."
                if not self.arm.move_servos(ik_touch["servo_deg"], wait=True):
                    return
                time.sleep(0.8)
                self.busy_msg = f"3/4 Rút lên an toàn (Z={z_hover:.0f})..."
                if not self.arm.move_servos(ik_hover["servo_deg"], wait=True):
                    return
                time.sleep(0.25)
                self.busy_msg = "4/4 Về Home (90°)..."
                self.arm.home(wait=True)
            finally:
                self.busy = False
                self.busy_msg = ""

        threading.Thread(target=_worker, daemon=True).start()
        return {"ok": True, "ik_hover": ik_hover, "ik_touch": ik_touch}


HTML_PAGE = r"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>open_arm_5dof · Thử nghiệm Thị giác A03s & Chạm vật</title>
<style>
  *{box-sizing:border-box} body{margin:0;background:#101317;color:#e6eaef;font:14px/1.45 system-ui,sans-serif}
  header{display:flex;align-items:center;justify-content:space-between;padding:10px 16px;background:#171b21;border-bottom:1px solid #2b313a}
  header h1{margin:0;font-size:16px}
  .chips{display:flex;gap:8px;flex-wrap:wrap}
  .chip{padding:3px 9px;border-radius:4px;font-size:12px;background:#232931;border:1px solid #353d47}
  .ok{color:#3dd68c;border-color:#266d4b} .warn{color:#f2b84b;border-color:#785a20} .bad{color:#ff6b6b;border-color:#7a2828}
  main{display:grid;grid-template-columns:1fr 390px;gap:12px;padding:12px}
  @media(max-width:1100px){main{grid-template-columns:1fr}}
  .panel{background:#171b21;border:1px solid #2b313a;border-radius:6px;padding:12px;margin-bottom:10px}
  .panel h2{margin:0 0 8px;font-size:13px;text-transform:uppercase;letter-spacing:.4px;color:#93a1b0}
  .cam-wrap{position:relative;background:#000;border-radius:4px;overflow:hidden;cursor:crosshair}
  .cam-wrap img{display:block;width:100%;height:auto;user-select:none}
  .row{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin:6px 0}
  button{background:#262d37;color:#e6eaef;border:1px solid #3c4654;border-radius:4px;padding:6px 10px;cursor:pointer;font-size:13px}
  button:hover{background:#323b49}
  button.primary{background:#2362d1;border-color:#3a79eb} button.primary:hover{background:#2e70e5}
  button.danger{background:#b83232;border-color:#e04f4f} button.danger:hover{background:#cf3b3b}
  button.okbtn{background:#1e7a4c;border-color:#2ea368}
  input[type=number]{width:66px;background:#0f1216;color:#e6eaef;border:1px solid #353d47;border-radius:4px;padding:4px 6px}
  table{width:100%;border-collapse:collapse;font-size:12.5px}
  td,th{padding:4px 5px;border-bottom:1px solid #252b34;text-align:left}
  .log{background:#0c0e11;border:1px solid #252b34;border-radius:4px;padding:8px;height:125px;overflow:auto;font:12px/1.35 Consolas,monospace;color:#a9b6c4}
  .hint{font-size:12px;color:#93a1b0;margin:4px 0}
  .armed{background:#2e1616;border:1px solid #b83232;padding:7px 10px;border-radius:4px}
</style></head><body>
<header>
  <h1>open_arm_5dof · Thị giác A03s + 4-DOF (Ch0=J1, Ch1=J2, Ch2=J3, Ch3=J4)</h1>
  <div class="chips">
    <span id="c-uno" class="chip">Uno: ...</span>
    <span id="c-cam" class="chip">A03s: ...</span>
    <span id="c-cal" class="chip">Homography: ...</span>
    <span id="c-busy" class="chip">Sẵn sàng</span>
  </div>
</header>
<main>
  <div>
    <div class="panel">
      <div class="row" style="justify-content:space-between">
        <div>
          <button id="btn-calib" onclick="toggleCalib()">1. Chấm 4 góc hiệu chuẩn bàn</button>
          <button onclick="clearCalib()">Xóa 4 điểm</button>
          <button onclick="toggleEnhance()">Làm sáng CLAHE</button>
        </div>
        <div class="hint" id="click-info">Click lên ảnh để chấm góc hoặc chọn điểm chạm</div>
      </div>
      <div class="cam-wrap"><img id="cam" src="/stream" onclick="onCamClick(event)"></div>
      <div class="hint">Mẹo hiệu chuẩn nhanh: đặt khung/tờ giấy <b>80×120 mm</b> ngay trước đế (từ <b>X=160 → 240 mm</b>, rộng <b>Y=-60 → +60 mm</b>, tâm R=200 mm), bấm <b>Chấm 4 góc</b> theo thứ tự <b>P1 (Xa-Trái) → P2 (Xa-Phải) → P3 (Gần-Phải) → P4 (Gần-Trái)</b>.</div>
    </div>
    <div class="panel">
      <h2>Vật thể nhận diện được trong vùng gắp</h2>
      <div class="row">
        <button class="okbtn" onclick="touchNearest()">▶ Tự động vươn chạm vật gần nhất</button>
        <label class="hint">Z chạm (mm): <input id="z-touch" type="number" value="25" onchange="saveParams()"></label>
        <label class="hint">Z tiếp cận (mm): <input id="z-hover" type="number" value="95" onchange="saveParams()"></label>
        <label class="hint">L3 mũi (mm): <input id="l3-eff" type="number" step="0.5" value="130.45" onchange="saveParams()"></label>
        <label class="hint">Ngưỡng nền ΔE: <input id="val-diff" type="number" value="60" onchange="saveParams()"></label>
      </div>
      <table><thead><tr><th>#</th><th>Hình dạng</th><th>Tọa độ (X, Y) mm</th><th>Diện tích</th><th>Thao tác</th></tr></thead>
      <tbody id="obj-rows"><tr><td colspan="5" class="hint">Đang chờ khung hình...</td></tr></tbody></table>
    </div>
  </div>
  <div>
    <div class="panel">
      <h2>Điều khiển khẩn & Trạng thái</h2>
      <div class="row armed">
        <label style="cursor:pointer"><input id="chk-live" type="checkbox" onchange="setLive(this.checked)"> <b>LIVE — Cho phép cánh tay di chuyển thật</b></label>
      </div>
      <div class="row">
        <button class="primary" onclick="post('/api/home')">Về Home (90°)</button>
        <button class="danger" onclick="post('/api/stop')">■ DỪNG & GIỮ (E)</button>
        <button class="danger" onclick="post('/api/limp')">⚡ THẢ LỎNG (!)</button>
      </div>
      <div id="pose-readout" class="hint">Góc servo: ...</div>
    </div>

    <div class="panel">
      <h2>Bước 1 — Test từng khớp ±15° & Chỉnh chiều (Ch0→Ch3)</h2>
      <div class="hint">Quy ước chiều dương (+15°): <b>J1 quay TRÁI</b>, <b>J2 ngả TRƯỚC</b>, <b>J3 gập TRƯỚC</b>, <b>J4 gập XUỐNG</b>. Nếu quay ngược, bấm <b>Đảo</b>.</div>
      <table><thead><tr><th>Khớp</th><th>Kênh</th><th>Zero</th><th>Chiều</th><th>Test ±15°</th></tr></thead>
      <tbody id="joint-rows"></tbody></table>
    </div>

    <div class="panel">
      <h2>Tọa độ 4 góc hiệu chuẩn bàn (mm)</h2>
      <div class="hint">+X hướng ra trước mặt đế, +Y sang TRÁI.</div>
      <div id="pts-inputs"></div>
      <div class="row"><button onclick="saveTablePts()">Lưu 4 tọa độ góc</button></div>
    </div>

    <div class="panel">
      <h2>Nhật ký Serial & Hệ thống</h2>
      <div id="log" class="log"></div>
    </div>
  </div>
</main>
<script>
const JMETA = [
  {name:'J1 Đế', ch:'Ch0'}, {name:'J2 Vai', ch:'Ch1'},
  {name:'J3 Khuỷu', ch:'Ch2'}, {name:'J4 Cổ tay', ch:'Ch3'}
];
let state = null;

async function post(url, body={}) {
  const r = await fetch(url, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)});
  const d = await r.json();
  if (d.error) alert(d.error);
  poll();
  return d;
}

function toggleCalib(){ post('/api/calib_mode', {enabled: !(state && state.calib_mode)}); }
function clearCalib(){ post('/api/calib_clear'); }
function toggleEnhance(){ post('/api/enhance', {enabled: !(state && state.enhance)}); }
function setLive(v){ post('/api/live', {armed: v}); }
function touchNearest(){ post('/api/touch_nearest'); }
function touchXY(x,y){ post('/api/touch_xy', {x, y}); }
function nudge(i, delta){ post('/api/nudge', {joint:i, delta}); }
function flipSign(i){ post('/api/flip_sign', {joint:i}); }

function saveZero(i, val){
  const v = parseFloat(val);
  if (!isNaN(v)) post('/api/set_zero', {joint:i, zero:v});
}
function saveParams(){
  post('/api/params', {
    z_touch_mm: parseFloat(document.getElementById('z-touch').value),
    z_hover_mm: parseFloat(document.getElementById('z-hover').value),
    l3_eff_mm: parseFloat(document.getElementById('l3-eff').value),
    val_diff: parseFloat(document.getElementById('val-diff').value),
  });
}
function saveTablePts(){
  const pts = [];
  for(let i=0;i<4;i++){
    pts.push([parseFloat(document.getElementById('px'+i).value), parseFloat(document.getElementById('py'+i).value)]);
  }
  post('/api/table_pts', {table_pts_mm: pts});
}

function onCamClick(ev){
  const img = document.getElementById('cam');
  const rect = img.getBoundingClientRect();
  const nx = (ev.clientX - rect.left) / rect.width;
  const ny = (ev.clientY - rect.top) / rect.height;
  post('/api/click', {nx, ny}).then(d => {
    if (d && d.msg) document.getElementById('click-info').textContent = d.msg;
  });
}

let builtControls = false;
function buildStaticInputs(cfg){
  if (builtControls) return;
  builtControls = true;
  document.getElementById('z-touch').value = cfg.z_touch_mm;
  document.getElementById('z-hover').value = cfg.z_hover_mm;
  document.getElementById('l3-eff').value = cfg.l3_eff_mm;
  document.getElementById('val-diff').value = cfg.val_diff;
  const pi = document.getElementById('pts-inputs');
  const names = ['P1 (Xa-Trái)','P2 (Xa-Phải)','P3 (Gần-Phải)','P4 (Gần-Trái)'];
  pi.innerHTML = cfg.table_pts_mm.map((p,i)=>`
    <div class="row"><span style="width:92px">${names[i]}</span>
      X:<input id="px${i}" type="number" value="${p[0]}">
      Y:<input id="py${i}" type="number" value="${p[1]}"></div>`).join('');
}

async function poll(){
  try{
    const r = await fetch('/api/state');
    state = await r.json();
    buildStaticInputs(state.cfg);
    document.getElementById('chk-live').checked = state.live_armed;
    const cu = document.getElementById('c-uno');
    cu.textContent = state.uno.connected ? (state.uno.limp ? 'Uno: THẢ LỎNG' : 'Uno: HOLD') : 'Uno: MẤT KẾT NỐI';
    cu.className = 'chip ' + (state.uno.connected ? (state.uno.limp ? 'warn' : 'ok') : 'bad');

    const cc = document.getElementById('c-cam');
    cc.textContent = `A03s: ${state.fps.toFixed(1)} fps`;
    cc.className = 'chip ' + (state.fps > 1 ? 'ok' : 'warn');

    const ch = document.getElementById('c-cal');
    ch.textContent = state.calibrated ? 'Homography: OK (4/4)' : `Homography: ${state.cfg.image_pts_px.length}/4`;
    ch.className = 'chip ' + (state.calibrated ? 'ok' : 'warn');

    document.getElementById('c-busy').textContent = state.busy ? state.busy_msg : 'Sẵn sàng';
    document.getElementById('btn-calib').textContent = state.calib_mode ? '✓ Đang chấm 4 góc (bấm tắt)' : '1. Chấm 4 góc hiệu chuẩn bàn';
    document.getElementById('pose-readout').textContent =
      `Servo [J1..J4]: ${state.uno.servo_deg.map(v=>v.toFixed(1)+'°').join(' | ')}`;

    document.getElementById('joint-rows').innerHTML = JMETA.map((m,i)=>`
      <tr><td>${m.name}</td><td>${m.ch}</td>
      <td><input type="number" value="${state.cfg.servo_zero[i]}" style="width:52px" onchange="saveZero(${i},this.value)"></td>
      <td><button onclick="flipSign(${i})">${state.cfg.servo_sign[i]>0?'+1':'-1'}</button></td>
      <td><button onclick="nudge(${i},-15)">-15°</button> <button onclick="nudge(${i},15)">+15°</button></td></tr>`).join('');

    const ob = document.getElementById('obj-rows');
    if (!state.objects.length) {
      ob.innerHTML = '<tr><td colspan="5" class="hint">Chưa thấy vật nổi bật trong vùng gắp — đặt vật có màu hoặc tờ giấy nền tương phản.</td></tr>';
    } else {
      ob.innerHTML = state.objects.map(o=>`<tr>
        <td>#${o.id}</td><td><b>${o.shape}</b></td>
        <td>${o.x_mm!==null ? `${o.x_mm}, ${o.y_mm}` : `px(${o.u},${o.v})`}</td>
        <td>${o.area}</td>
        <td>${o.x_mm!==null ? `<button class="primary" onclick="touchXY(${o.x_mm},${o.y_mm})">Chạm vật</button>` : '<span class="hint">Cần calib 4 góc</span>'}</td>
      </tr>`).join('');
    }
    const lg = document.getElementById('log');
    lg.textContent = state.logs.join('\n');
    lg.scrollTop = lg.scrollHeight;
  }catch(e){}
}
setInterval(poll, 700);
poll();
</script></body></html>
"""


def make_handler(app: VisionPickApp):
    class Handler(BaseHTTPRequestHandler):
        def _json(self, code: int, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            p = urlparse(self.path).path
            if p == "/":
                raw = HTML_PAGE.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            elif p == "/stream":
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                self.end_headers()
                try:
                    while app._running:
                        jpg = app.render_jpeg()
                        if jpg:
                            self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                             + str(len(jpg)).encode() + b"\r\n\r\n" + jpg + b"\r\n")
                        time.sleep(0.08)
                except (ConnectionError, BrokenPipeError):
                    pass
            elif p == "/api/state":
                with app._lock:
                    objs_pub = [{k: v for k, v in o.items() if k != "contour"} for o in app._objects]
                    cfg_copy = dict(app.cfg)
                    calibrated = app.H is not None
                self._json(200, {
                    "uno": {
                        "connected": app.arm.connected,
                        "limp": app.arm.limp,
                        "moving": app.arm.moving,
                        "servo_deg": app.arm.servo_deg,
                        "version": app.arm.version,
                    },
                    "fps": app._fps,
                    "calibrated": calibrated,
                    "calib_mode": app.calib_mode,
                    "live_armed": app.live_armed,
                    "enhance": app.use_enhance,
                    "busy": app.busy,
                    "busy_msg": app.busy_msg,
                    "cfg": cfg_copy,
                    "objects": objs_pub,
                    "logs": app.arm.last_log[-25:],
                })
            else:
                self.send_error(404)

        def do_POST(self) -> None:  # noqa: N802
            n = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(n).decode("utf-8")) if n > 0 else {}
            p = urlparse(self.path).path

            if p == "/api/home":
                threading.Thread(target=app.arm.home, args=(True,), daemon=True).start()
                self._json(200, {"ok": True})
            elif p == "/api/stop":
                app.arm.stop_hold()
                self._json(200, {"ok": True})
            elif p == "/api/limp":
                app.live_armed = False
                app.arm.set_limp()
                self._json(200, {"ok": True})
            elif p == "/api/live":
                app.live_armed = bool(body.get("armed", False))
                self._json(200, {"ok": True, "armed": app.live_armed})
            elif p == "/api/enhance":
                app.use_enhance = bool(body.get("enabled", False))
                self._json(200, {"ok": True})
            elif p == "/api/calib_mode":
                app.calib_mode = bool(body.get("enabled", False))
                self._json(200, {"ok": True})
            elif p == "/api/calib_clear":
                with app._lock:
                    app.cfg["image_pts_px"] = []
                    app.H = None
                    save_calib(app.cfg)
                self._json(200, {"ok": True})
            elif p == "/api/table_pts":
                pts = body.get("table_pts_mm", [])
                if len(pts) == 4:
                    with app._lock:
                        app.cfg["table_pts_mm"] = pts
                        app.H = compute_homography(app.cfg)
                        save_calib(app.cfg)
                self._json(200, {"ok": True})
            elif p == "/api/params":
                with app._lock:
                    for k in ("z_touch_mm", "z_hover_mm", "l3_eff_mm", "val_diff"):
                        if k in body and body[k] is not None:
                            app.cfg[k] = float(body[k])
                    save_calib(app.cfg)
                self._json(200, {"ok": True})
            elif p == "/api/flip_sign":
                i = int(body.get("joint", -1))
                if 0 <= i < 4:
                    with app._lock:
                        app.cfg["servo_sign"][i] = -int(app.cfg["servo_sign"][i])
                        save_calib(app.cfg)
                self._json(200, {"ok": True})
            elif p == "/api/set_zero":
                i = int(body.get("joint", -1))
                z = float(body.get("zero", 90.0))
                if 0 <= i < 4 and 45.0 <= z <= 135.0:
                    with app._lock:
                        app.cfg["servo_zero"][i] = z
                        save_calib(app.cfg)
                self._json(200, {"ok": True})
            elif p == "/api/nudge":
                if not app.live_armed:
                    self._json(400, {"ok": False, "error": "Bật công tắc LIVE trước khi test khớp."})
                    return
                i = int(body.get("joint", -1))
                delta = float(body.get("delta", 0.0))
                if 0 <= i < 4:
                    target = list(app.cfg["servo_zero"])
                    target[i] = app.cfg["servo_zero"][i] + app.cfg["servo_sign"][i] * delta
                    threading.Thread(target=app.arm.move_servos, args=(target, True), daemon=True).start()
                self._json(200, {"ok": True})
            elif p == "/api/click":
                nx, ny = float(body.get("nx", 0.5)), float(body.get("ny", 0.5))
                with app._lock:
                    f = app._frame
                if f is None:
                    self._json(400, {"ok": False, "error": "Chưa có khung hình A03s"})
                    return
                u, v = nx * f.shape[1], ny * f.shape[0]
                if app.calib_mode:
                    with app._lock:
                        pts = list(app.cfg.get("image_pts_px", []))
                        if len(pts) >= 4:
                            pts = []
                        pts.append([round(u, 1), round(v, 1)])
                        app.cfg["image_pts_px"] = pts
                        app.H = compute_homography(app.cfg)
                        save_calib(app.cfg)
                        done = len(pts) == 4
                        if done:
                            app.calib_mode = False
                    self._json(200, {"ok": True, "msg": f"Đã chấm góc P{len(pts)} ({u:.0f},{v:.0f})"
                                      + (" — Homography SẴN SÀNG!" if done else "")})
                else:
                    if app.H is None:
                        self._json(400, {"ok": False, "error": "Chưa hiệu chuẩn 4 góc bàn!"})
                        return
                    xm, ym = px_to_mm(app.H, u, v)
                    ik = solve_ik_4dof(xm, ym, float(app.cfg["z_touch_mm"]), app.geom,
                                       app.cfg["servo_zero"], app.cfg["servo_sign"],
                                       app.cfg["l3_eff_mm"], app.cfg["z5_offset_mm"])
                    app.last_target_mm = (xm, ym)
                    if not ik["ok"]:
                        self._json(400, {"ok": False, "error": ik["error"]})
                        return
                    if app.live_armed:
                        res = app.run_touch_async(xm, ym)
                        res["msg"] = f"Đang vươn chạm ({xm:.0f}, {ym:.0f}) mm → J={ik['servo_deg']}"
                        self._json(200 if res["ok"] else 400, res)
                    else:
                        self._json(200, {"ok": True,
                                         "msg": f"[PREVIEW] ({xm:.0f}, {ym:.0f}) mm → IK OK: J={ik['servo_deg']}"})
            elif p == "/api/touch_xy":
                res = app.run_touch_async(float(body["x"]), float(body["y"]))
                self._json(200 if res["ok"] else 400, res)
            elif p == "/api/touch_nearest":
                with app._lock:
                    cand = [o for o in app._objects if o["x_mm"] is not None]
                if not cand:
                    self._json(400, {"ok": False, "error": "Chưa thấy vật nào trong vùng đã hiệu chuẩn."})
                    return
                best = min(cand, key=lambda o: math.hypot(o["x_mm"] - 175.0, o["y_mm"]))
                res = app.run_touch_async(best["x_mm"], best["y_mm"])
                self._json(200 if res["ok"] else 400, res)
            else:
                self.send_error(404)

        def log_message(self, *args) -> None:
            pass

    return Handler


def main() -> int:
    ap = argparse.ArgumentParser(description="Thử nghiệm thị giác A03s + 4-DOF chạm vật")
    ap.add_argument("--port", default="COM5", help="Cổng COM của Arduino Uno")
    ap.add_argument("--web-port", type=int, default=8125)
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--enhance", action="store_true")
    args = ap.parse_args()

    app = VisionPickApp(port=args.port, size=args.size, use_enhance=args.enhance)
    server = ThreadingHTTPServer(("127.0.0.1", args.web_port), make_handler(app))

    def _shutdown(*_a) -> None:
        print("\nĐang đưa cánh tay về Home và đóng kết nối an toàn...", flush=True)
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    app.start()
    print(f"=== open_arm_5dof Vision-Touch Studio ===", flush=True)
    print(f"  Mở trình duyệt tại: http://127.0.0.1:{args.web_port}/", flush=True)
    print(f"  Uno: {args.port} ({app.arm.version}) | A03s: {args.size}", flush=True)
    print("  Ctrl+C để đưa tay về Home và thoát an toàn.", flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()
        app.stop()
        print("Đã dừng an toàn.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
