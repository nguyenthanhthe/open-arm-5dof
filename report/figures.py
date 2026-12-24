#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sinh 6 hình vector SVG kỹ thuật (nền trắng, sắc nét, chuẩn học thuật)
cho báo cáo môn học open_arm_5dof.

Nguồn dữ liệu:
  - cad/params.json
  - cad/stl/README.md (mô-men tĩnh oa_export.loads)
  - matlab/ket_qua_open_arm/ket_qua.json

Đầu ra (report/assets/*.svg):
  1. kien-truc-he-thong.svg
  2. so-do-dong-hoc.svg
  3. vung-lam-viec.svg
  4. tu-the-dac-trung.svg
  5. bieu-do-momen.svg
  6. quy-dao-bac5.svg
"""

from pathlib import Path
import json
import math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle, Rectangle, Wedge

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "assets"
OUT.mkdir(parents=True, exist_ok=True)

PARAMS = json.loads((ROOT / "cad" / "params.json").read_text(encoding="utf-8"))
MATLAB = json.loads((ROOT / "matlab" / "ket_qua_open_arm" / "ket_qua.json").read_text(encoding="utf-8"))

H = float(PARAMS["kinematics"]["H2"])       # 128.0 mm
L1 = float(PARAMS["kinematics"]["L1"])      # 120.0 mm
L2 = float(PARAMS["kinematics"]["L2"])      # 87.0 mm
L3 = 35.5                                   # J4 -> mặt horn J5 (MATLAB)
LG = 92.05                                  # mặt horn J5 -> tâm đầu ngón (MATLAB)
L34 = L3 + LG                               # 127.55 mm
E_OFF = -17.9                               # độ lệch trục J5 theo Z (MATLAB)

NAVY = "#1e3a5f"
BLUE = "#2563eb"
TEAL = "#0f766e"
AMBER = "#b45309"
RED = "#b91c1c"
SLATE = "#334155"
LIGHT = "#f1f5f9"
LIGHT_BLUE = "#eff6ff"
LIGHT_TEAL = "#f0fdfa"
LIGHT_AMBER = "#fffbeb"
LIGHT_RED = "#fef2f2"
GRID = "#cbd5e1"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.3,
    "axes.edgecolor": SLATE,
    "axes.linewidth": 0.85,
    "svg.fonttype": "path",
})


def save_svg(fig, name: str):
    path = OUT / name
    fig.savefig(path, format="svg", bbox_inches="tight", pad_inches=0.14, facecolor="white")
    plt.close(fig)
    print(f"saved {path.relative_to(ROOT)} ({path.stat().st_size} bytes)")


# ---------------------------------------------------------------------------
# 1. Sơ đồ kiến trúc tổng thể hệ thống (đường nối sạch, không cắt qua hộp)
# ---------------------------------------------------------------------------
def fig_architecture():
    fig, ax = plt.subplots(figsize=(9.4, 4.7))
    ax.set_xlim(0, 102)
    ax.set_ylim(0, 50)
    ax.axis("off")

    def box(x, y, w, h, title, sub="", fc=LIGHT, ec=NAVY, lw=1.2, tc="#0f172a"):
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.3,rounding_size=0.9",
            facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3,
        ))
        if sub:
            ax.text(x + w / 2, y + h * 0.66, title, ha="center", va="center",
                    fontsize=8.3, fontweight="bold", color=tc, zorder=4)
            ax.text(x + w / 2, y + h * 0.30, sub, ha="center", va="center",
                    fontsize=7.0, color=SLATE, linespacing=1.25, zorder=4)
        else:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                    fontsize=8.3, fontweight="bold", color=tc, zorder=4)

    def orth_arrow(pts, color=NAVY, ls="-", lw=1.15, arrow=True):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        if arrow:
            ax.plot(xs[:-1], ys[:-1], color=color, ls=ls, lw=lw, zorder=2)
            ax.add_patch(FancyArrowPatch(
                pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=10.5,
                linewidth=lw, color=color, linestyle=ls, zorder=2,
            ))
        else:
            ax.plot(xs, ys, color=color, ls=ls, lw=lw, zorder=2)

    groups = [
        (1.5, 13.0, 24.5, 34.5, "LỚP ĐIỀU KHIỂN & NHẬN THỨC", LIGHT_BLUE, "#93c5fd"),
        (33.5, 13.0, 31.0, 34.5, "LỚP XỬ LÝ & ĐIỀU CHẾ XUNG", LIGHT_TEAL, "#5eead4"),
        (71.5, 13.0, 29.0, 34.5, "LỚP CƠ CẤU CHẤP HÀNH", LIGHT_AMBER, "#fcd34d"),
    ]
    for gx, gy, gw, gh, gl, gfc, gec in groups:
        ax.add_patch(FancyBboxPatch(
            (gx, gy), gw, gh,
            boxstyle="round,pad=0.25,rounding_size=1.2",
            facecolor=gfc, edgecolor=gec, linewidth=1.0, linestyle="--", zorder=0,
        ))
        ax.text(gx + gw / 2, gy + gh - 2.2, gl, ha="center", va="center",
                fontsize=7.2, fontweight="bold", color=SLATE, zorder=1)

    # Cột 1
    box(3.2, 33.8, 21.1, 8.2, "Web Control", "WebSerial · IK · Quỹ đạo\nDemo 4 vật · MediaPipe", fc="white", ec=BLUE)
    box(3.2, 24.0, 21.1, 7.6, "Tay cầm Xbox / Script", "Python · Đường cong bậc 2\nVùng chết 0.12", fc="white", ec=BLUE)
    box(3.2, 14.8, 21.1, 7.0, "Mini-model (tuỳ chọn)", "6× biến trở WH148\nMux CD74HC4067 → A0", fc="white", ec=SLATE)

    # Cột 2
    box(35.5, 29.2, 27.0, 12.6, "Arduino Uno R3",
        "Giao thức v3 (115 200 bps)\nVòng lặp 50 Hz không trôi\nQuỹ đạo bậc 5 · S H/M/L\nEEPROM hoãn 3.5 s",
        fc="white", ec=TEAL, lw=1.35)
    box(35.5, 14.8, 27.0, 10.0, "Shield PCA9685 (0x40)",
        "16 kênh PWM 12-bit · 50 Hz\nOscillator 27 MHz · Kênh 0–5\nXung 500–2500 µs (J6: 600–2144)",
        fc="white", ec=TEAL, lw=1.35)

    # Cột 3
    box(73.5, 32.5, 25.0, 9.2, "4× Servo MG996R", "J1 Đế · J2 Vai\nJ3 Khuỷu · J4 Cổ tay pitch\n(Kênh 0, 1, 2, 3)", fc="white", ec=AMBER)
    box(73.5, 21.3, 25.0, 8.9, "2× Servo MG90S", "J5 Xoay bàn tay (Kênh 4)\nJ6 Kẹp bánh răng (Kênh 5)", fc="white", ec=AMBER)
    box(73.5, 14.6, 25.0, 4.9, "Áo má kẹp + Đệm EVA", "Miệng phễu 76.62 mm (4 vật)", fc="#fef3c7", ec=AMBER)

    # Hàng dưới: Nguồn & Camera
    box(3.2, 2.0, 25.5, 7.6, "Camera Galaxy A03s", "Giá đỡ chân đế #4 (FOV 54.6°)\nGóc chúc 71.18° · USB ADB", fc="#f8fafc", ec=SLATE)
    box(35.5, 2.0, 27.0, 7.6, "Nguồn logic USB 5 V", "Cấp riêng Arduino Uno R3\n(tách biệt nguồn công suất)", fc="#f8fafc", ec=TEAL)
    box(69.5, 2.0, 29.0, 7.6, "Nguồn 6.0 V / ≥ 5 A", "Cấp trực tiếp cầu đấu V+/GND\nshield PCA9685 (khuyên 8–10 A)", fc=LIGHT_RED, ec=RED, tc=RED)

    # Đường nối trực giao qua khoảng trống x=26..33.5 và x=64.5..71.5
    orth_arrow([(24.6, 37.9), (35.2, 37.9)], color=BLUE)
    ax.text(29.8, 39.7, "USB Serial", fontsize=6.5, color=BLUE, ha="center",
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none"))

    orth_arrow([(24.6, 27.8), (29.8, 27.8), (29.8, 35.4), (35.2, 35.4)], color=BLUE)
    ax.text(29.8, 30.8, "USB", fontsize=6.2, color=BLUE, ha="center",
            bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none"))

    orth_arrow([(24.6, 18.3), (31.6, 18.3), (31.6, 32.0), (35.2, 32.0)], color=SLATE, ls="--")
    ax.text(29.8, 19.7, "A0 / D2–5", fontsize=6.1, color=SLATE, ha="center",
            bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none"))

    # Camera -> Web Control dọc biên trái ngoài các hộp (x=0.8)
    orth_arrow([(3.0, 5.8), (0.7, 5.8), (0.7, 37.9), (2.9, 37.9)], color=SLATE, ls=":")
    ax.text(2.1, 11.1, "USB ADB video", fontsize=6.2, color=SLATE, ha="left",
            bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none"))

    # Uno -> PCA9685
    orth_arrow([(49.0, 28.9), (49.0, 25.1)], color=TEAL)
    ax.text(56.0, 27.0, "I2C 400 kHz (A4/A5)", fontsize=6.4, color=TEAL, ha="center", va="center")

    # PCA9685 -> Servos (qua khe x=64.5..71.5)
    orth_arrow([(62.8, 21.5), (67.8, 21.5), (67.8, 37.1), (73.2, 37.1)], color=AMBER)
    ax.text(67.8, 39.2, "CH0–3", fontsize=6.4, color=AMBER, ha="center", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none"))
    orth_arrow([(62.8, 18.5), (69.6, 18.5), (69.6, 25.8), (73.2, 25.8)], color=AMBER)
    ax.text(67.8, 23.0, "CH4–5", fontsize=6.4, color=AMBER, ha="center", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none"))

    # Servo J6 -> Áo kẹp
    orth_arrow([(86.0, 21.0), (86.0, 19.7)], color=AMBER)

    # Nguồn 5V -> Uno/Shield (dưới khe x=49)
    orth_arrow([(49.0, 9.9), (49.0, 14.5)], color=TEAL)
    ax.text(52.0, 11.4, "5 V logic", fontsize=6.3, color=TEAL, ha="left")

    # Nguồn 6V -> PCA9685 V+/GND
    orth_arrow([(84.0, 9.9), (84.0, 11.6), (59.5, 11.6), (59.5, 14.5)], color=RED)
    ax.text(72.0, 10.6, "6 V / GND chung", fontsize=6.4, color=RED, ha="center",
            bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none"))

    save_svg(fig, "kien-truc-he-thong.svg")


# ---------------------------------------------------------------------------
# 2. Sơ đồ động học 5 bậc tự do (chú thích gọn, không chồng chéo)
# ---------------------------------------------------------------------------
def fig_kinematics():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.6), gridspec_kw={"width_ratios": [1.32, 1.0]})

    # Tư thế gắp mẫu rõ ràng để tất cả khâu và góc dễ đọc
    q2, q3, q4 = np.deg2rad([48.0, 42.0, 90.0])
    a2, a3, a4 = q2, q2 + q3, q2 + q3 + q4
    pts = np.array([
        [0, 0],
        [0, H],
        [L1 * math.sin(a2), H + L1 * math.cos(a2)],
        [L1 * math.sin(a2) + L2 * math.sin(a3), H + L1 * math.cos(a2) + L2 * math.cos(a3)],
        [L1 * math.sin(a2) + L2 * math.sin(a3) + L3 * math.sin(a4),
         H + L1 * math.cos(a2) + L2 * math.cos(a3) + L3 * math.cos(a4)],
        [L1 * math.sin(a2) + L2 * math.sin(a3) + L34 * math.sin(a4),
         H + L1 * math.cos(a2) + L2 * math.cos(a3) + L34 * math.cos(a4)],
    ])

    ax1.axhline(0, color=SLATE, linewidth=1.5)
    ax1.add_patch(Rectangle((-42, 0), 84, 34, facecolor="#e2e8f0", edgecolor=SLATE, linewidth=1.0))
    ax1.plot([0, 0], [-10, 320], color="#94a3b8", linestyle="--", linewidth=0.9)

    ax1.plot(pts[:5, 0], pts[:5, 1], "-", color=NAVY, linewidth=3.8, solid_capstyle="round", zorder=3)
    ax1.plot(pts[4:, 0], pts[4:, 1], "-", color=TEAL, linewidth=3.4, solid_capstyle="round", zorder=3)

    # Marker khớp
    for i in range(6):
        c = TEAL if i >= 4 else (AMBER if i in (1, 2, 3) else SLATE)
        ax1.scatter([pts[i, 0]], [pts[i, 1]], s=58 if i in (1, 2, 3) else 44,
                    color="white", edgecolor=c, linewidth=2.0, zorder=5)

    # Nhãn khớp tách biệt hoàn toàn khỏi nét khâu
    ax1.annotate("J1 (0, 0)", (0, 0), xytext=(-14, -29), fontsize=7.5, color="#0f172a", fontweight="bold", ha="center")
    ax1.annotate("J2 (vai)", (pts[1, 0], pts[1, 1]), xytext=(-12, 130), fontsize=7.6, color="#0f172a", fontweight="bold", ha="right")
    ax1.annotate("J3 (khuỷu)", (pts[2, 0], pts[2, 1]), xytext=(pts[2, 0] - 8, pts[2, 1] + 24),
                 fontsize=7.6, color="#0f172a", fontweight="bold", ha="center")
    ax1.annotate("J4 (pitch)", (pts[3, 0], pts[3, 1]), xytext=(pts[3, 0] + 16, pts[3, 1] + 16),
                 fontsize=7.6, color="#0f172a", fontweight="bold", ha="left")
    ax1.annotate("J5 (roll)", (pts[4, 0], pts[4, 1]), xytext=(pts[4, 0] + 14, pts[4, 1] + 2),
                 fontsize=7.5, color=TEAL, fontweight="bold", ha="left")
    ax1.annotate("Đầu kẹp\n(r, Y)", (pts[5, 0], pts[5, 1]), xytext=(pts[5, 0] + 14, pts[5, 1] + 6),
                 fontsize=7.4, color=TEAL, fontweight="bold", ha="left", va="center")

    # Kích thước khâu đặt ra ngoài bằng leader sạch
    ax1.annotate("", xy=(-58, 0), xytext=(-58, H), arrowprops=dict(arrowstyle="<->", color=BLUE, lw=1.0))
    ax1.text(-64, H / 2, f"H₂={H:.0f}", rotation=90, va="center", ha="right", fontsize=7.6, color=BLUE)
    ax1.text((pts[1, 0] + pts[2, 0]) / 2 + 12, (pts[1, 1] + pts[2, 1]) / 2 - 14,
             f"L₁={L1:.0f}", fontsize=7.8, color=BLUE, fontweight="bold")
    ax1.text((pts[2, 0] + pts[3, 0]) / 2 + 12, (pts[2, 1] + pts[3, 1]) / 2 + 18,
             f"L₂={L2:.0f}", fontsize=7.8, color=BLUE, fontweight="bold", ha="center")
    ax1.text(pts[4, 0] - 10, (pts[3, 1] + pts[4, 1]) / 2,
             f"L₃={L3:.1f}", fontsize=7.2, color=NAVY, ha="right", va="center")
    ax1.text(pts[4, 0] - 10, (pts[4, 1] + pts[5, 1]) / 2,
             f"L_G={LG:.2f}", fontsize=7.2, color=TEAL, ha="right", va="center")

    # Cung góc q2, q3, q4
    ax1.add_patch(Wedge((0, H), 36, 90 - np.rad2deg(q2), 90, width=1.1, color=AMBER, alpha=0.9))
    ax1.text(14, H + 40, "$q_2$", fontsize=8.8, color=AMBER)
    ax1.plot([pts[2, 0], pts[2, 0] + 40 * math.sin(a2)],
             [pts[2, 1], pts[2, 1] + 40 * math.cos(a2)], color="#94a3b8", linestyle=":", lw=1.0)
    ax1.text(pts[2, 0] + 24, pts[2, 1] + 15, "$q_3$", fontsize=8.6, color=AMBER)
    ax1.plot([pts[3, 0], pts[3, 0] + 30], [pts[3, 1], pts[3, 1]], color="#94a3b8", linestyle=":", lw=0.9)
    ax1.text(pts[3, 0] + 14, pts[3, 1] - 17, "$q_4$", fontsize=8.5, color=AMBER)
    ax1.text(pts[3, 0] + 40, pts[3, 1] - 18, "($\\phi=180°$)", fontsize=7.2, color=SLATE)

    # Mũi tên trục thế giới
    ax1.annotate("", xy=(258, 0), xytext=(212, 0), arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.2))
    ax1.text(235, -18, "r (−X khi q₁=0)", ha="center", va="top", fontsize=7.3, color=RED)
    ax1.annotate("", xy=(0, 315), xytext=(0, 272), arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.2))
    ax1.text(8, 308, "+Y (lên)", va="center", fontsize=7.3, color=RED)

    ax1.set_xlim(-86, 290)
    ax1.set_ylim(-44, 332)
    ax1.set_aspect("equal")
    ax1.set_title("(a) Mặt phẳng đứng của tay máy (đơn vị: mm)", fontsize=9.1, fontweight="bold", pad=8)
    ax1.set_xlabel("Khoảng cách phía trước r (mm)", fontsize=8.4)
    ax1.set_ylabel("Độ cao Y (mm)", fontsize=8.4)
    ax1.grid(True, linestyle=":", alpha=0.5, color=GRID)

    # Panel phải: mặt bằng (X, Z) bù lệch e = -17.9 mm
    rho = 200.0
    q1 = np.deg2rad(25.0)
    r_arm = math.sqrt(rho**2 - E_OFF**2)

    def rY(ang, x, z):
        return (x * math.cos(ang) + z * math.sin(ang), -x * math.sin(ang) + z * math.cos(ang))

    p_arm = rY(q1, -r_arm, 0.0)
    p_tip = rY(q1, -r_arm, E_OFF)

    ax2.axhline(0, color="#94a3b8", lw=0.8, ls="--")
    ax2.axvline(0, color="#94a3b8", lw=0.8, ls="--")
    ax2.add_patch(Circle((0, 0), rho, fill=False, edgecolor="#cbd5e1", linestyle="--", lw=1.0))
    ax2.add_patch(Circle((0, 0), abs(E_OFF), fill=True, facecolor=LIGHT_RED, edgecolor=RED, lw=0.9))

    ax2.plot([0, p_arm[0]], [0, p_arm[1]], "-", color=NAVY, lw=3.0, label="Mặt phẳng tay (zₜ = 0)")
    ax2.plot([p_arm[0], p_tip[0]], [p_arm[1], p_tip[1]], "-", color=RED, lw=2.4, label=f"Độ lệch e = {E_OFF} mm")
    ax2.plot([0, p_tip[0]], [0, p_tip[1]], "--", color=TEAL, lw=1.3, label="Bán kính đích ρ")
    ax2.scatter([0], [0], s=58, color="white", edgecolor=NAVY, lw=2.0, zorder=5)
    ax2.scatter([p_tip[0]], [p_tip[1]], s=54, color=TEAL, zorder=5)

    ax2.annotate("Tâm đế J1", (0, 0), xytext=(12, -24), fontsize=7.5, color=NAVY)
    ax2.annotate("P(X, Z)", p_tip, xytext=(p_tip[0] - 28, p_tip[1] - 32), fontsize=7.7, color=TEAL, fontweight="bold")
    ax2.text(p_arm[0] * 0.56 + 10, p_arm[1] * 0.56 + 24, "$r$", fontsize=8.8, color=NAVY, fontweight="bold")
    ax2.text(-205, 16, "−X", fontsize=7.9, color=RED, fontweight="bold")
    ax2.text(14, -198, "+Z", fontsize=7.9, color=RED, fontweight="bold")
    ax2.text(-216, -152, "q₁ = ψ − arcsin(e/ρ)\nρ = √(X² + Z²)", fontsize=7.1, va="top",
             bbox=dict(boxstyle="round,pad=0.3", fc=LIGHT, ec=GRID))

    ax2.set_xlim(-228, 92)
    ax2.set_ylim(-218, 188)
    ax2.invert_yaxis()
    ax2.set_aspect("equal")
    ax2.set_title("(b) Mặt bằng (X, Z): bù độ lệch trục J5", fontsize=9.1, fontweight="bold", pad=8)
    ax2.set_xlabel("Trục X (mm)", fontsize=8.4)
    ax2.set_ylabel("Trục Z (mm)", fontsize=8.4)
    ax2.legend(loc="lower left", fontsize=6.9, framealpha=0.95)
    ax2.grid(True, linestyle=":", alpha=0.5, color=GRID)

    fig.tight_layout(w_pad=1.6)
    save_svg(fig, "so-do-dong-hoc.svg")


# ---------------------------------------------------------------------------
# 3. Mặt cắt không gian làm việc (r, Y)
# ---------------------------------------------------------------------------
def fig_workspace():
    q2 = np.linspace(np.deg2rad(-30), np.deg2rad(90), 46)
    q3 = np.linspace(np.deg2rad(-135), np.deg2rad(45), 52)
    q4 = np.linspace(np.deg2rad(-90), np.deg2rad(90), 26)
    a, b, c = np.meshgrid(q2, q3, q4, indexing="ij")
    a2 = a.ravel()
    a3 = a2 + b.ravel()
    a4 = a3 + c.ravel()
    r = L1 * np.sin(a2) + L2 * np.sin(a3) + L34 * np.sin(a4)
    h = H + L1 * np.cos(a2) + L2 * np.cos(a3) + L34 * np.cos(a4)
    keep = h >= 0
    r_k, h_k = r[keep], h[keep]

    def feasible_band(h_tip, q3_min_deg, q3_max_deg, q4_min_deg):
        rs = np.arange(40, 340, 1.0)
        ok = []
        for rv in rs:
            u = rv
            v = h_tip - L34 * (-1.0) - H
            c3 = (u * u + v * v - L1 * L1 - L2 * L2) / (2 * L1 * L2)
            if abs(c3) > 1:
                ok.append(False)
                continue
            found = False
            for s in (1, -1):
                q3v = s * math.acos(c3)
                q2v = math.atan2(u, v) - math.atan2(L2 * math.sin(q3v), L1 + L2 * math.cos(q3v))
                q4v = (math.pi - q2v - q3v + math.pi) % (2 * math.pi) - math.pi
                if (-30 <= math.degrees(q2v) <= 90 and
                        q3_min_deg <= math.degrees(q3v) <= q3_max_deg and
                        q4_min_deg <= math.degrees(q4v) <= 90):
                    found = True
                    break
            ok.append(found)
        return rs[np.array(ok)]

    rs_cad = feasible_band(25.0, -135.0, 45.0, -90.0)
    rs_fw = feasible_band(25.0, -80.0, 90.0, -85.0)
    sc_mask = (a.ravel() >= np.deg2rad(75)) & (b.ravel() <= np.deg2rad(-120)) & (c.ravel() <= np.deg2rad(-60)) & keep

    fig, ax = plt.subplots(figsize=(5.6, 4.9))
    rng = np.random.default_rng(7)
    idx = rng.choice(len(r_k), size=min(4800, len(r_k)), replace=False)
    ax.scatter(r_k[idx], h_k[idx], s=3.2, color="#93c5fd", alpha=0.42, edgecolors="none",
               label="Vùng với tới (giới hạn CAD)")
    if sc_mask.any():
        sc_idx = np.where(sc_mask)[0]
        sc_idx = rng.choice(sc_idx, size=min(500, len(sc_idx)), replace=False)
        ax.scatter(r[sc_idx], h[sc_idx], s=4.8, color="#ef4444", alpha=0.58, edgecolors="none",
                   label="Tự va chạm (J2≥75°, J3≤−120°, J4≤−60°)")

    ax.axhline(0, color=SLATE, linewidth=1.5)
    ax.add_patch(Rectangle((-54, 0), 108, 83, facecolor="#e2e8f0", edgecolor=SLATE, linewidth=0.9, zorder=3))
    ax.text(0, 41, "Tháp\nđế", ha="center", va="center", fontsize=7.1, color=SLATE, zorder=4)

    if len(rs_fw):
        ax.plot([rs_fw.min(), rs_fw.max()], [25, 25], color="#0ea5e9", linewidth=6.2, alpha=0.55,
                solid_capstyle="round", label=f"ϕ=180° FW: {rs_fw.min():.0f}–{rs_fw.max():.0f} mm", zorder=4)
    if len(rs_cad):
        ax.plot([rs_cad.min(), rs_cad.max()], [25, 25], color=TEAL, linewidth=4.8,
                solid_capstyle="round", label=f"ϕ=180° CAD: {rs_cad.min():.0f}–{rs_cad.max():.0f} mm", zorder=5)
    ax.scatter([200], [25], marker="*", s=130, color="#f59e0b", edgecolor="#78350f", linewidth=0.7,
               label="Điểm chuẩn r = 200 mm", zorder=6)

    ax.scatter([L1 + L2 + L34], [H], s=42, color=BLUE, zorder=6)
    ax.annotate(f"({L1+L2+L34:.2f}, {H:.0f})",
                (L1 + L2 + L34, H), xytext=(228, 182), fontsize=7.3, color=NAVY, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=BLUE, lw=0.85))
    ax.scatter([0], [H + L1 + L2 + L34], s=42, color=NAVY, zorder=6)
    ax.annotate(f"(0, {H+L1+L2+L34:.2f})",
                (0, H + L1 + L2 + L34), xytext=(-165, 444), fontsize=7.3, color=NAVY, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=NAVY, lw=0.85))

    ax.set_xlim(-205, 365)
    ax.set_ylim(-15, 495)
    ax.set_aspect("equal")
    ax.set_xlabel("Khoảng cách hướng tâm r (mm)", fontsize=8.8)
    ax.set_ylabel("Độ cao Y (mm)", fontsize=8.8)
    ax.set_title("(a) Không gian làm việc & dải gắp ϕ = 180°", fontsize=9.2, fontweight="bold", pad=8)
    ax.grid(True, linestyle=":", alpha=0.55, color=GRID)
    ax.legend(loc="upper right", fontsize=6.6, framealpha=0.95, edgecolor=GRID)
    save_svg(fig, "vung-lam-viec.svg")


# ---------------------------------------------------------------------------
# 4. Ba tư thế đặc trưng (nền trắng đồng bộ thay ảnh tối MATLAB)
# ---------------------------------------------------------------------------
def fig_poses():
    def fk_rh(q_deg):
        q2, q3, q4 = np.deg2rad(q_deg[1:4])
        a2, a3, a4 = q2, q2 + q3, q2 + q3 + q4
        j2 = np.array([0.0, H])
        j3 = j2 + L1 * np.array([math.sin(a2), math.cos(a2)])
        j4 = j3 + L2 * np.array([math.sin(a3), math.cos(a3)])
        tp = j4 + L34 * np.array([math.sin(a4), math.cos(a4)])
        return np.vstack([[0.0, 0.0], j2, j3, j4, tp])

    fig, ax = plt.subplots(figsize=(5.0, 4.9))
    ax.axhline(0, color=SLATE, linewidth=1.5)
    ax.add_patch(Rectangle((-42, 0), 84, 34, facecolor="#e2e8f0", edgecolor=SLATE, linewidth=0.9))

    configs = [
        ([0, 0, 0, 0, 0], NAVY, "Đứng thẳng (q = 0)", "-o"),
        ([0, 90, 0, 0, 0], BLUE, "Duỗi ngang (q₂ = 90°)", "-s"),
        ([0, 71.8, 26.8, 81.4, 0], TEAL, "Gắp r = 200 mm (h = 25 mm)", "-^"),
    ]
    for q_deg, col, lbl, mk in configs:
        rh = fk_rh(q_deg)
        ax.plot(rh[:, 0], rh[:, 1], mk, color=col, linewidth=2.6, markersize=6.2,
                markerfacecolor="white", markeredgewidth=1.8, label=lbl, zorder=4)

    ax.scatter([200], [25], marker="*", s=130, color="#f59e0b", edgecolor="#78350f", linewidth=0.7, zorder=6)
    ax.annotate("Tầm với 334.55 mm", (334.55, 128), xytext=(205, 168),
                fontsize=7.3, color=BLUE, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=BLUE, lw=0.85))
    ax.annotate("Y = 462.55 mm", (0, 462.55), xytext=(26, 444),
                fontsize=7.3, color=NAVY, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=NAVY, lw=0.85))

    ax.set_xlim(-55, 365)
    ax.set_ylim(-15, 495)
    ax.set_aspect("equal")
    ax.set_xlabel("Khoảng cách hướng tâm r (mm)", fontsize=8.8)
    ax.set_ylabel("Độ cao Y (mm)", fontsize=8.8)
    ax.set_title("(b) Ba tư thế đặc trưng kiểm chứng MATLAB", fontsize=9.2, fontweight="bold", pad=8)
    ax.grid(True, linestyle=":", alpha=0.55, color=GRID)
    ax.legend(loc="upper right", fontsize=7.0, framealpha=0.95, edgecolor=GRID)
    save_svg(fig, "tu-the-dac-trung.svg")


# ---------------------------------------------------------------------------
# 5. Biểu đồ mô-men tĩnh khớp J2–J5 (đúng cad/stl/README.md: oa_export.loads)
# ---------------------------------------------------------------------------
def fig_torque():
    labels = [
        "J2 — Vai\n(k=0.5)",
        "J2 — Vai\n(k=1.0, đặc)",
        "J3 — Khuỷu\n(k=0.5)",
        "J4 — Cổ tay\n(k=0.5)",
        "J5 — Xoay\n(k=0.5)",
    ]
    values = [8.46, 11.58, 3.57, 1.35, 0.01]
    colors = [TEAL, RED, BLUE, "#64748b", "#94a3b8"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.4, 3.9), gridspec_kw={"width_ratios": [1.22, 1.0]})

    x = np.arange(len(labels))
    bars = ax1.bar(x, values, width=0.58, color=colors, edgecolor=SLATE, linewidth=0.8)
    ax1.axhline(11.0, color=RED, linestyle="--", linewidth=1.3, label="Mô-men kẹt MG996R (6 V): 11.0 kgf·cm")
    ax1.axhline(9.4, color=AMBER, linestyle=":", linewidth=1.3, label="Mô-men kẹt MG996R (4.8 V): 9.4 kgf·cm")

    for i, (b, v) in enumerate(zip(bars, values)):
        stall = 2.2 if i == 4 else 11.0
        pct = 100.0 * v / stall
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.25, f"{v:.2f}\n({pct:.1f}%)",
                 ha="center", va="bottom", fontsize=7.1, fontweight="bold", color="#0f172a")

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=7.2)
    ax1.set_ylabel("Mô-men tĩnh τ (kgf·cm)", fontsize=8.9)
    ax1.set_ylim(0, 14.5)
    ax1.set_title("(a) Mô-men duỗi ngang (vật 50 g, oa_export.loads)", fontsize=9.0, fontweight="bold", pad=7)
    ax1.grid(axis="y", linestyle=":", alpha=0.55, color=GRID)
    ax1.legend(loc="upper right", fontsize=6.7, framealpha=0.95)

    ang = np.linspace(0, 90, 181)
    tau_infill = 8.46 * np.sin(np.deg2rad(ang))
    tau_solid = 11.58 * np.sin(np.deg2rad(ang))
    ax2.plot(ang, tau_infill, color=TEAL, linewidth=2.2, label="Infill 30–40% (k = 0.5)")
    ax2.plot(ang, tau_solid, color=RED, linewidth=2.0, linestyle="--", label="In đặc 100% (k = 1.0)")
    ax2.axhline(11.0, color=RED, linestyle=":", linewidth=1.1, label="Ngưỡng kẹt 6 V (11.0 kgf·cm)")
    ax2.fill_between(ang, 0, 11.0, color="#dcfce7", alpha=0.35)
    ax2.fill_between(ang, 11.0, 13.8, color="#fee2e2", alpha=0.45)
    ax2.text(8, 11.9, "Vùng quá tải servo", fontsize=7.2, color=RED, fontweight="bold")
    ax2.scatter([60], [8.46 * math.sin(math.radians(60))], color=AMBER, s=42, zorder=5)
    ax2.annotate("Tư thế gắp mẫu\nq₂=60°: 7.33 kgf·cm", (60, 7.33), xytext=(12, 7.9),
                 fontsize=7.2, color=AMBER, arrowprops=dict(arrowstyle="->", color=AMBER, lw=0.9))

    ax2.set_xlim(0, 90)
    ax2.set_ylim(0, 13.8)
    ax2.set_xlabel("Góc nghiêng khớp vai q₂ (độ)", fontsize=8.9)
    ax2.set_ylabel("Mô-men tĩnh J2 (kgf·cm)", fontsize=8.9)
    ax2.set_title("(b) Mô-men khớp vai theo góc nghiêng q₂", fontsize=9.0, fontweight="bold", pad=7)
    ax2.grid(True, linestyle=":", alpha=0.55, color=GRID)
    ax2.legend(loc="lower right", fontsize=6.9, framealpha=0.95)

    fig.tight_layout(w_pad=1.6)
    save_svg(fig, "bieu-do-momen.svg")


# ---------------------------------------------------------------------------
# 6. Quỹ đạo đa thức bậc năm (legend tách hẳn lên trên, khớp T = 8.76 s)
# ---------------------------------------------------------------------------
def fig_trajectory():
    poses_deg = np.array(MATLAB["poses_deg"], dtype=float)
    wmax_deg = 67.5
    dwell = 0.5
    tt, QQ, VV = [], [], []
    t0 = 0.0
    for k in range(len(poses_deg) - 1):
        dq = poses_deg[k + 1] - poses_deg[k]
        T = max(1.875 * np.max(np.abs(dq)) / wmax_deg, 0.3)
        t = np.linspace(0, T, 60)
        u = t / T
        s = 10 * u**3 - 15 * u**4 + 6 * u**5
        sd = (30 * u**2 - 60 * u**3 + 30 * u**4) / T
        Q = poses_deg[k] + np.outer(s, dq)
        V = np.outer(sd, dq)
        tt.append(t0 + t)
        QQ.append(Q)
        VV.append(V)
        t0 += T
        if k in (1, 4):
            tt.append(np.array([t0, t0 + dwell]))
            QQ.append(np.vstack([poses_deg[k + 1], poses_deg[k + 1]]))
            VV.append(np.zeros((2, 5)))
            t0 += dwell

    tt = np.concatenate(tt)
    QQ = np.vstack(QQ)
    VV = np.vstack(VV)

    names = ["J1 (đế)", "J2 (vai)", "J3 (khuỷu)", "J4 (cổ tay pitch)", "J5 (xoay tay)"]
    colors = [AMBER, TEAL, BLUE, "#7c3aed", RED]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.8, 5.1), sharex=True)
    for j in range(5):
        ax1.plot(tt, QQ[:, j], label=names[j], color=colors[j], linewidth=1.8)
        ax2.plot(tt, VV[:, j], label=names[j], color=colors[j], linewidth=1.4)

    ax2.axhline(wmax_deg, color=SLATE, linestyle="--", linewidth=1.0, label="Giới hạn ±67.5 °/s")
    ax2.axhline(-wmax_deg, color=SLATE, linestyle="--", linewidth=1.0)

    t_exact = float(MATLAB["Tcyc"])  # 8.764 s -> 8.76 s
    v_exact = float(MATLAB["vmax"])  # 67.46 °/s
    fig.suptitle(f"Quỹ đạo đa thức bậc năm một chu kỳ gắp – thả (T = {t_exact:.2f} s, v_max = {v_exact:.2f} °/s)",
                 fontsize=10.0, fontweight="bold", y=0.99)

    ax1.set_ylabel("Góc khớp (°)", fontsize=8.9)
    ax1.set_ylim(-6, 98)
    ax1.grid(True, linestyle=":", alpha=0.55, color=GRID)
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, 1.03), ncol=5, fontsize=7.4, frameon=False)

    ax2.set_ylabel("Vận tốc (°/s)", fontsize=8.9)
    ax2.set_xlabel("Thời gian t (s)", fontsize=8.9)
    ax2.set_xlim(0, tt[-1])
    ax2.set_ylim(-82, 82)
    ax2.grid(True, linestyle=":", alpha=0.55, color=GRID)
    ax2.legend(loc="lower right", ncol=3, fontsize=6.9, framealpha=0.95)

    fig.tight_layout(rect=[0, 0, 1, 0.94], h_pad=0.9)
    save_svg(fig, "quy-dao-bac5.svg")


if __name__ == "__main__":
    fig_architecture()
    fig_kinematics()
    fig_workspace()
    fig_poses()
    fig_torque()
    fig_trajectory()
