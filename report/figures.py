#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sinh các hình vector SVG kỹ thuật (nền trắng, sắc nét, chuẩn học thuật)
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
  7. cac-khop.svg
  8. khe-ho.svg
  9. xung-servo.svg
  10. luong-adb-a03s.svg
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
    """Sơ đồ khối: tín hiệu đi từ camera, máy tính tới servo; nguồn servo tách riêng."""
    fig, ax = plt.subplots(figsize=(9.4, 3.7))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 40)
    ax.axis("off")

    def box(x, y, w, h, title, sub, fc, ec):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=1.0",
                                    facecolor=fc, edgecolor=ec, linewidth=1.5, zorder=3))
        ax.text(x + w / 2, y + h * 0.70, title, ha="center", va="center", fontsize=9.3,
                fontweight="bold", color="#0f172a", zorder=4)
        ax.text(x + w / 2, y + h * 0.32, sub, ha="center", va="center", fontsize=8.8,
                color=SLATE, linespacing=1.3, zorder=4)

    def arrow(a, b, txt, color=NAVY, dy=1.6, dx=0, ha="center", fs=8.4):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=14, linewidth=1.7,
                                     color=color, zorder=2, shrinkA=0, shrinkB=0))
        ax.text((a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2 + dy, txt, ha=ha, va="center",
                fontsize=fs, color=color, linespacing=1.25)

    y, h, w = 21, 13, 17.6
    box(0.5, y, w, h, "Camera", "Điện thoại A03s\nnhìn từ trên xuống", LIGHT, SLATE)
    box(27.5, y, w, h, "Máy tính", "Nhận dạng vật,\ntính góc các khớp", LIGHT_BLUE, BLUE)
    box(54.5, y, w, h, "Mạch Arduino", "cùng mạch PCA9685,\nđổi góc thành xung", LIGHT_TEAL, TEAL)
    box(81.5, y, w, h, "6 servo", "5 khớp quay\nvà tay kẹp", LIGHT_AMBER, AMBER)
    arrow((18.4, 27.5), (27.2, 27.5), "hình\nADB / scrcpy", SLATE, dy=2.7, fs=7.0)
    arrow((45.4, 27.5), (54.2, 27.5), "góc\nWeb Serial", BLUE, dy=2.7, fs=7.0)
    arrow((72.4, 27.5), (81.2, 27.5), "xung", AMBER)

    box(27.5, 2, w, 9.5, "Nguồn 5 V", "từ cổng USB", LIGHT, TEAL)
    box(81.5, 2, w, 9.5, "Nguồn 6 V riêng", "tối thiểu 5 A", LIGHT_RED, RED)
    ax.plot([45.4, 63.3], [6.7, 6.7], color=TEAL, lw=1.7, zorder=2)
    arrow((63.3, 6.7), (63.3, 20.6), "cấp cho mạch\nđiều khiển", TEAL, dy=1.5, dx=-1, ha="right")
    arrow((90.3, 11.9), (90.3, 20.6), "cấp cho servo", RED, dy=0, dx=-1, ha="right")
    ax.text(50, 38.2, "Mũi tên ngang: tín hiệu.   Mũi tên dọc: nguồn điện.",
            ha="center", va="center", fontsize=8.8, color=SLATE, style="italic")
    save_svg(fig, "kien-truc-he-thong.svg")


def fig_joints():
    """Ghi tên từng khớp lên hình dựng từ STL."""
    img = plt.imread(OUT / "mo-hinh-lap-rap-stl.png")
    fig, ax = plt.subplots(figsize=(8.0, 5.9))
    ax.imshow(img)
    ax.set_xlim(-330, 1000)
    ax.set_ylim(850, 30)
    ax.axis("off")
    for (x, y), ty, name, sub in [
        ((262, 112), 95, "J6  Kẹp", "đóng, mở hai ngón"),
        ((288, 205), 200, "J5  Xoay bàn tay", "xoay vật theo hướng của ô"),
        ((282, 284), 305, "J4  Gập cổ tay", "giữ bàn tay hướng xuống"),
        ((282, 413), 420, "J3  Khuỷu", "thay đổi độ vươn"),
        ((282, 592), 545, "J2  Vai", "nâng, hạ cánh tay"),
        ((225, 660), 665, "J1  Đế", "quay toàn bộ cánh tay"),
    ]:
        ax.annotate("", (x, y), xytext=(28, ty), arrowprops=dict(arrowstyle="-", color=RED, lw=1.3))
        ax.scatter([x], [y], s=26, color=RED, zorder=5)
        ax.text(20, ty - 13, name, ha="right", va="center", fontsize=11, fontweight="bold", color=NAVY)
        ax.text(20, ty + 19, sub, ha="right", va="center", fontsize=9, color=SLATE)
    ax.text(615, 235, "Khay giữ\nđiện thoại", ha="center", va="center", fontsize=10, color=NAVY, fontweight="bold")
    ax.text(845, 450, "Giá đỡ\ncamera", ha="left", va="center", fontsize=10, color=NAVY, fontweight="bold")
    save_svg(fig, "cac-khop.svg")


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
    ax1.annotate("J4 (cổ tay)", (pts[3, 0], pts[3, 1]), xytext=(pts[3, 0] + 16, pts[3, 1] + 16),
                 fontsize=7.6, color="#0f172a", fontweight="bold", ha="left")
    ax1.annotate("J5 (xoay)", (pts[4, 0], pts[4, 1]), xytext=(pts[4, 0] + 14, pts[4, 1] + 2),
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
    ax1.set_title("(a) Hình chiếu bên (mm)", fontsize=9.1, fontweight="bold", pad=8)
    ax1.set_xlabel("Khoảng cách phía trước r (mm)", fontsize=8.4)
    ax1.set_ylabel("Độ cao so với mặt bàn (mm)", fontsize=8.4)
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
    ax2.set_title("(b) Hình chiếu từ trên", fontsize=9.1, fontweight="bold", pad=8)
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

    rs_fw = feasible_band(25.0, -80.0, 90.0, -85.0)
    sc_mask = (a.ravel() >= np.deg2rad(75)) & (b.ravel() <= np.deg2rad(-120)) & (c.ravel() <= np.deg2rad(-60)) & keep

    fig, ax = plt.subplots(figsize=(5.6, 4.9))
    rng = np.random.default_rng(7)
    idx = rng.choice(len(r_k), size=min(4800, len(r_k)), replace=False)
    ax.scatter(r_k[idx], h_k[idx], s=3.2, color="#93c5fd", alpha=0.42, edgecolors="none",
               label="Vị trí đầu kẹp đạt tới")
    if sc_mask.any():
        sc_idx = np.where(sc_mask)[0]
        sc_idx = rng.choice(sc_idx, size=min(500, len(sc_idx)), replace=False)
        ax.scatter(r[sc_idx], h[sc_idx], s=4.8, color="#ef4444", alpha=0.58, edgecolors="none",
                   label="Tay kẹp chạm đế (đã loại)")

    ax.axhline(0, color=SLATE, linewidth=1.5)
    ax.add_patch(Rectangle((-54, 0), 108, 83, facecolor="#e2e8f0", edgecolor=SLATE, linewidth=0.9, zorder=3))
    ax.text(0, 41, "Tháp\nđế", ha="center", va="center", fontsize=7.1, color=SLATE, zorder=4)

    if len(rs_fw):
        ax.plot([rs_fw.min(), rs_fw.max()], [25, 25], color="#0ea5e9", linewidth=6.2, alpha=0.55,
                solid_capstyle="round", label=f"Gắp thẳng đứng: {rs_fw.min():.0f}–{rs_fw.max():.0f} mm", zorder=4)
    ax.scatter([200], [25], marker="*", s=130, color="#f59e0b", edgecolor="#78350f", linewidth=0.7,
               label="Mốc yêu cầu 200 mm", zorder=6)

    ax.scatter([L1 + L2 + L34], [H], s=42, color=BLUE, zorder=6)
    ax.annotate("Vươn ngang 335 mm",
                (L1 + L2 + L34, H), xytext=(228, 182), fontsize=7.3, color=NAVY, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=BLUE, lw=0.85))
    ax.scatter([0], [H + L1 + L2 + L34], s=42, color=NAVY, zorder=6)
    ax.annotate("Cao nhất 463 mm",
                (0, H + L1 + L2 + L34), xytext=(-165, 444), fontsize=7.3, color=NAVY, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=NAVY, lw=0.85))

    ax.set_xlim(-205, 365)
    ax.set_ylim(-15, 495)
    ax.set_aspect("equal")
    ax.set_xlabel("Khoảng cách tới trục đế (mm)", fontsize=8.8)
    ax.set_ylabel("Độ cao so với mặt bàn (mm)", fontsize=8.8)
    ax.set_title("(a) Vùng làm việc (hình chiếu bên)", fontsize=9.2, fontweight="bold", pad=8)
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
        ([0, 0, 0, 0, 0], NAVY, "Đứng thẳng", "-o"),
        ([0, 90, 0, 0, 0], BLUE, "Duỗi ngang", "-s"),
        ([0, 71.8, 26.8, 81.4, 0], TEAL, "Gắp vật cách đế 200 mm", "-^"),
    ]
    for q_deg, col, lbl, mk in configs:
        rh = fk_rh(q_deg)
        ax.plot(rh[:, 0], rh[:, 1], mk, color=col, linewidth=2.6, markersize=6.2,
                markerfacecolor="white", markeredgewidth=1.8, label=lbl, zorder=4)

    ax.scatter([200], [25], marker="*", s=130, color="#f59e0b", edgecolor="#78350f", linewidth=0.7, zorder=6)
    ax.annotate("Tầm với 335 mm", (334.55, 128), xytext=(205, 168),
                fontsize=7.3, color=BLUE, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=BLUE, lw=0.85))
    ax.annotate("Cao 463 mm", (0, 462.55), xytext=(26, 444),
                fontsize=7.3, color=NAVY, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=NAVY, lw=0.85))

    ax.set_xlim(-55, 365)
    ax.set_ylim(-15, 495)
    ax.set_aspect("equal")
    ax.set_xlabel("Khoảng cách tới trục đế (mm)", fontsize=8.8)
    ax.set_ylabel("Độ cao so với mặt bàn (mm)", fontsize=8.8)
    ax.set_title("(b) Ba tư thế tiêu biểu", fontsize=9.2, fontweight="bold", pad=8)
    ax.grid(True, linestyle=":", alpha=0.55, color=GRID)
    ax.legend(loc="upper right", fontsize=7.0, framealpha=0.95, edgecolor=GRID)
    save_svg(fig, "tu-the-dac-trung.svg")


# ---------------------------------------------------------------------------
# 5. Biểu đồ mô-men tĩnh khớp J2–J5 (đúng cad/stl/README.md: oa_export.loads)
# ---------------------------------------------------------------------------
def fig_torque():
    names = ["J2 vai", "J3 khuỷu", "J4 cổ tay"]
    light = [8.46, 3.57, 1.35]
    solid = [11.58, 4.76, 1.76]
    x = np.arange(3)
    fig, ax = plt.subplots(figsize=(7.6, 3.7))
    for off, val, col, lab in [(-0.2, light, TEAL, "In 30–40 % (bản đang dùng)"),
                               (0.2, solid, "#94a3b8", "In đặc 100 %")]:
        bars = ax.bar(x + off, val, 0.38, color=col, label=lab, zorder=3)
        for b, v in zip(bars, val):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.2, f"{v:.1f}\n({v / 11 * 100:.0f} %)",
                    ha="center", va="bottom", fontsize=9, zorder=5,
                    bbox=dict(boxstyle="round,pad=0.08", fc="white", ec="none", alpha=0.85))
    ax.axhline(11.0, color=RED, lw=1.8, ls="--", zorder=4)
    ax.text(2.55, 11.2, "Mô-men kẹt của servo MG996R: 11 kgf·cm", color=RED, fontsize=9.5,
            ha="right", va="bottom", fontweight="bold")
    ax.set_xticks(x, names, fontsize=10.5)
    ax.set_xlim(-0.6, 2.6)
    ax.set_ylim(0, 14.6)
    ax.set_ylabel("Mô-men tải (kgf·cm)", fontsize=9.5)
    ax.grid(axis="y", linestyle=":", alpha=0.55, color=GRID, zorder=0)
    ax.legend(loc="center right", fontsize=9.5)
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

    names = ["J1 (đế)", "J2 (vai)", "J3 (khuỷu)", "J4 (cổ tay)", "J5 (xoay)"]
    colors = [AMBER, TEAL, BLUE, "#7c3aed", RED]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.8, 5.1), sharex=True)
    for j in range(5):
        ax1.plot(tt, QQ[:, j], label=names[j], color=colors[j], linewidth=1.8)
        ax2.plot(tt, VV[:, j], label=names[j], color=colors[j], linewidth=1.4)

    ax2.axhline(wmax_deg, color=SLATE, linestyle="--", linewidth=1.0)
    ax2.axhline(-wmax_deg, color=SLATE, linestyle="--", linewidth=1.0)
    ax2.text(tt[-1] / 2, wmax_deg + 4, "Đường đứt: tốc độ tối đa cho phép", fontsize=8.2, color=SLATE, ha="center")

    # Tên từng giai đoạn trên đầu đồ thị
    phases = ["tới vật", "hạ", "kẹp", "nâng", "chuyển tới ô", "hạ", "thả", "nâng", "về vị trí đầu"]
    T_seg = [max(1.875 * np.max(np.abs(poses_deg[k + 1] - poses_deg[k])) / wmax_deg, 0.3)
             for k in range(len(poses_deg) - 1)]
    spans = []
    for k, T in enumerate(T_seg):
        spans.append(T)
        if k in (1, 4):
            spans.append(dwell)
    assert len(spans) == len(phases)
    t0 = 0.0
    for k, (T, ten) in enumerate(zip(spans, phases)):
        for ax in (ax1, ax2):
            ax.axvspan(t0, t0 + T, color="#e2e8f0" if k % 2 else "white", alpha=0.55, zorder=0, lw=0)
        ax1.text(t0 + T / 2, 101, ten, ha="center", va="bottom", fontsize=8.4, color=NAVY, fontweight="bold")
        t0 += T

    ax1.set_ylabel("Góc khớp (°)", fontsize=9.5)
    ax1.set_ylim(-6, 98)
    ax2.set_ylabel("Tốc độ (°/s)", fontsize=9.5)
    ax2.set_xlabel("Thời gian (giây)", fontsize=9.5)
    ax2.set_xlim(0, tt[-1])
    ax2.set_ylim(-84, 90)
    for ax in (ax1, ax2):
        ax.grid(True, linestyle=":", alpha=0.55, color=GRID)
    h, l = ax1.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=5, fontsize=9, frameon=False)
    fig.tight_layout(rect=[0, 0.05, 1, 1], h_pad=0.9)
    save_svg(fig, "quy-dao-bac5.svg")


# ---------------------------------------------------------------------------
# 7. Vật được lệch bao nhiêu thì còn lọt vào ô (kích thước đo trên STL)
# ---------------------------------------------------------------------------
def fig_clearance():
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(9.6, 3.5), gridspec_kw={"width_ratios": [1.05, 1, 1]})

    def tri(r, deg):                         # tam giác đều có bán kính nội tiếp r
        t = np.radians(np.array([90, 210, 330, 90]) + deg)
        return 2 * r * np.cos(t), 2 * r * np.sin(t)

    r, gap = 6.35, 0.55
    th = 60 - math.degrees(math.acos((r + gap) / (2 * r)))
    a.fill(*tri(r + gap, 0), color="white", ec=SLATE, lw=1.8)
    a.fill(*tri(r, th), color=TEAL, alpha=0.30)
    a.plot(*tri(r, th), color=TEAL, lw=1.5)
    a.plot([0, 0], [0, 2 * r], ls=":", lw=1, color=SLATE)
    x, y = tri(r, th)
    a.plot([0, x[0]], [0, y[0]], ls="--", lw=1, color=RED)
    a.annotate(f"lệch {th:.1f}°", (x[0] * 0.93, y[0] * 0.93), (-12.5, 11.0), color=RED, fontsize=9.5,
               arrowprops=dict(arrowstyle="-", color=RED, lw=0.8))
    a.text(0, -1.2, "vật", ha="center", color=TEAL, fontsize=10)
    a.text(7.0, 6.2, "thành ô", color=SLATE, fontsize=9.5)
    a.set_xlim(-13.5, 14.5); a.set_ylim(-9.5, 16)
    a.set_title("(a) Hình chiếu từ trên: lệch góc", fontsize=10.5)

    for ax, half, ch, shift, name in ((b, 11.3, 0.0, 0.55, "(b) Khuôn cũ: miệng thẳng"),
                                      (c, 11.75, 2.0, 3.0, "(c) Khuôn mới: miệng vát")):
        for s in (-1, 1):
            ax.fill([s * (half + ch), s * half, s * half, s * 18, s * 18], [0, -ch, -9, -9, 0],
                    color="#cbd5e1", ec=SLATE, lw=1.2)
        ax.add_patch(Rectangle((-10.75 + shift, 0.15), 21.5, 9, fc=TEAL, alpha=0.30))
        ax.add_patch(Rectangle((-10.75 + shift, 0.15), 21.5, 9, fc="none", ec=TEAL, lw=1.5))
        ax.plot([0, 0], [-9, 11], ls=":", lw=1, color=SLATE)
        ax.plot([shift, shift], [0, 11], ls="--", lw=1, color=RED)
        ax.text(shift + 0.6, 10.0, f"cho phép {'3' if ch else '0.55'} mm", color=RED, fontsize=9.5)
        ax.text(shift, 4.3, "vật", ha="center", color=TEAL, fontsize=10)
        ax.text(-14.9, -5.6, "khuôn", ha="center", color=SLATE, fontsize=8.5)
        ax.set_xlim(-18.5, 18.5); ax.set_ylim(-10, 13)
        ax.set_title(name, fontsize=10.5)
    for ax in (a, b, c):
        ax.set_aspect("equal"); ax.axis("off")
    fig.tight_layout(w_pad=1.2)
    save_svg(fig, "khe-ho.svg")


# ---------------------------------------------------------------------------
# 8. Độ rộng xung và góc servo (công thức pwm ở Chương 2)
# ---------------------------------------------------------------------------
def fig_pwm():
    fig, ax = plt.subplots(figsize=(8.6, 3.3))
    for i, (us, deg, c) in enumerate(((500, 0, TEAL), (1500, 90, BLUE), (2500, 180, AMBER))):
        y = (2 - i) * 1.5; w = us / 1000
        ax.plot([-1, 0, 0, w, w, 20, 20, 20 + w, 20 + w, 24], [y, y, y + 0.9, y + 0.9, y, y, y + 0.9, y + 0.9, y, y], color=c, lw=2)
        ax.fill_between([0, w], y, y + 0.9, color=c, alpha=0.18); ax.fill_between([20, 20 + w], y, y + 0.9, color=c, alpha=0.18)
        ax.text(w + 0.4, y + 0.45, f"xung {us} µs", color=c, fontsize=10.5, va="center", weight="bold")
        x0, y0 = 28.5, y + 0.4                                   # mặt servo và cần quay
        ax.add_patch(Rectangle((x0 - 1.9, y0 - 0.52), 3.8, 1.04, fc="#e2e8f0", ec=SLATE, lw=1.2))
        a = math.radians(180 - deg); ax.plot([x0, x0 + 2.6 * math.cos(a)], [y0, y0 + 0.9 * math.sin(a)], color=c, lw=5, solid_capstyle="round")
        ax.add_patch(plt.matplotlib.patches.Ellipse((x0, y0), 1.3, 0.47, fc="white", ec=SLATE, lw=1.2, zorder=5))
        ax.text(33.0, y0, f"{deg}°", color=c, fontsize=13, weight="bold", va="center")
    ax.annotate("", (0, 4.35), (20, 4.35), arrowprops=dict(arrowstyle="<->", color=SLATE, lw=1)); ax.text(10, 4.48, "chu kỳ 20 ms", ha="center", fontsize=10, color=SLATE)
    ax.set_xlim(-1.5, 35.5); ax.set_ylim(-0.3, 5.2); ax.axis("off"); fig.tight_layout()
    save_svg(fig, "xung-servo.svg")


def fig_adb_pipeline():
    """Sơ đồ luồng truyền ảnh từ Galaxy A03s qua ADB và scrcpy tới web/control."""
    fig, ax = plt.subplots(figsize=(11.0, 4.0))
    ax.set_xlim(0, 118)
    ax.set_ylim(0, 43)
    ax.axis("off")

    def box(x, y, w, h, title, sub, fc, ec, ls="-", title_y=0.74, sub_y=0.33, sub_fs=7.2, title_fs=8.5):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=1.0",
                                    facecolor=fc, edgecolor=ec, linewidth=1.4, linestyle=ls, zorder=3))
        ax.text(x + w / 2, y + h * title_y, title, ha="center", va="center", fontsize=title_fs,
                fontweight="bold", color="#0f172a", zorder=4)
        ax.text(x + w / 2, y + h * sub_y, sub, ha="center", va="center", fontsize=sub_fs,
                color=SLATE, linespacing=1.35, zorder=4)

    def arrow(a, b, txt, color=NAVY, dy=2.2):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=13, linewidth=1.6,
                                     color=color, zorder=2, shrinkA=0, shrinkB=0))
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + dy, txt, ha="center", va="center",
                fontsize=7.2, color=color, fontweight="bold")

    y, h, w = 19.0, 16.5, 18.0
    xs = [1.0, 25.5, 50.0, 74.5, 99.0]
    box(xs[0], y, w, h, "1. Galaxy A03s", "Camera2 · scrcpy-server\nKhông cài app trên máy\nTự tắt app giữ camera", LIGHT, SLATE)
    box(xs[1], y, w, h, "2. Kênh ADB", "Mặc định: cáp USB\n--wifi: tcpip 5555\n→ connect <ip>:5555", LIGHT_TEAL, TEAL)
    box(xs[2], y, w, h, "3. Giải mã & xử lý", "Named Pipe (H.264 MKV)\nffmpeg → BGR24 (wd 3 s)\nAuto-gamma + CLAHE", LIGHT_BLUE, BLUE)
    box(xs[3], y, w, h, "4. HTTP Relay :8123", "/stream · /snap.jpg\n/status (JSON)\nCORS + Private-Network", LIGHT_AMBER, AMBER)
    box(xs[4], y, w, h, "5. Web Control", "Canvas → MediaStream\nCV & IK trên trình duyệt\nWeb Serial → Arduino", LIGHT_BLUE, NAVY)

    ay = y + h / 2
    arrow((xs[0] + w + 0.3, ay), (xs[1] - 0.3, ay), "ADB", SLATE)
    arrow((xs[1] + w + 0.3, ay), (xs[2] - 0.3, ay), "H.264", TEAL)
    arrow((xs[2] + w + 0.3, ay), (xs[3] - 0.3, ay), "BGR24", BLUE)
    arrow((xs[3] + w + 0.3, ay), (xs[4] - 0.3, ay), "MJPEG", AMBER)

    # Nhánh chịu lỗi & kết quả soak test
    box(1.0, 1.8, 67.0, 11.8, "Cơ chế chịu lỗi và kết nối lại tự động",
        "am force-stop (DroidCam, Iriun, Samsung Camera)\nNếu Wi-Fi khác mạng / bị chặn → tự quay về cáp USB\nTự mở lại pipeline khi rút cáp hoặc frame đứng quá 3 s (watchdog)",
        "#f8fafc", SLATE, ls="--", title_y=0.77, sub_y=0.35, sub_fs=7.1, title_fs=8.4)
    box(74.5, 1.8, 42.5, 11.8, "Độ bền luồng (5 phút, 1280×720)",
        "30.0 fps TB (29.5–30.3) · 0 đứt · 0 stall\nBăng thông ~520 KB/s · trễ < 0.5 s",
        LIGHT_TEAL, TEAL, title_y=0.77, sub_y=0.38, sub_fs=7.2, title_fs=8.4)

    for cx in (xs[1] + w / 2, xs[2] + w / 2, xs[3] + w / 2):
        ax.plot([cx, cx], [13.9, y - 0.3], color=SLATE if cx < 72 else TEAL, lw=1.0, ls=":", zorder=1)

    ax.text(59, 39.5, "Đường dẫn khung hình không cài app từ điện thoại Galaxy A03s tới trình duyệt",
            ha="center", va="center", fontsize=8.8, color=SLATE, style="italic")
    save_svg(fig, "luong-adb-a03s.svg")


if __name__ == "__main__":
    fig_pwm()
    fig_clearance()
    fig_architecture()
    fig_adb_pipeline()
    fig_joints()
    fig_kinematics()
    fig_workspace()
    fig_poses()
    fig_torque()
    fig_trajectory()
