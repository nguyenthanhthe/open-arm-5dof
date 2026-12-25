"""Vẽ sơ đồ nối dây bằng ảnh linh kiện → assets/so-do-noi-day.jpg.

Chạy trong thư mục report/:  python so_do_noi_day.py
Cổng servo theo CONG[] của firmware/open_arm_5dof/open_arm_5dof.ino.
Nguồn ảnh linh kiện: assets/linh-kien/NGUON.md.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import Circle, FancyBboxPatch, Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
LK = os.path.join(HERE, "assets", "linh-kien")
plt.rcParams["font.family"] = ["DejaVu Sans"]
CAM, DO, DEN, XAM, NAVY = "#f59e0b", "#dc2626", "#3f2a20", "#475569", "#0f2a4a"

W, H = 2600, 1700
fig = plt.figure(figsize=(W / 200, H / 200))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")


def anh(ten, x, y, w, z=3):
    im = plt.imread(os.path.join(LK, ten)); h = w * im.shape[0] / im.shape[1]
    ax.imshow(im, extent=(x, x + w, y + h, y), zorder=z, interpolation="lanczos"); ax.set_xlim(0, W); ax.set_ylim(H, 0)


def day(pts, c, lw=3.0, z=5):
    x, y = zip(*pts)
    ax.plot(x, y, color=c, lw=lw, zorder=z, solid_joinstyle="round", solid_capstyle="round",
            path_effects=[pe.Stroke(linewidth=lw + 1.4, foreground="white"), pe.Normal()])


def chu(x, y, s, size=10, c=NAVY, w="normal", ha="center", va="center", nen=None):
    ax.text(x, y, s, fontsize=size, color=c, fontweight=w, ha=ha, va=va, zorder=9, linespacing=1.35,
            bbox=dict(boxstyle="round,pad=0.3", fc=nen, ec="none") if nen else None)


def khung(x, y, w, h, fc, ec, r=18, z=1, lw=1.3):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, zorder=z))


# --- Máy tính và điện thoại (vẽ) -------------------------------------------
khung(60, 330, 330, 215, "#1f2937", "#111827"); khung(76, 346, 298, 183, "#dbeafe", "#93c5fd", 6, 2)
ax.add_patch(Polygon([(30, 575), (420, 575), (392, 547), (58, 547)], fc="#9ca3af", ec="#6b7280", zorder=2))
chu(225, 437, "Trang web\nđiều khiển", 10.5)
chu(225, 610, "Máy tính", 12, w="bold")
khung(150, 40, 150, 200, "#111827", "#111827", 20); khung(160, 52, 130, 176, "#e0f2fe", "#93c5fd", 10, 2)
ax.add_patch(Circle((192, 86), 15, fc="#111827", zorder=3)); ax.add_patch(Circle((192, 86), 7, fc="#60a5fa", zorder=4))
chu(318, 120, "Điện thoại A03s", 12, w="bold", ha="left"); chu(318, 160, "làm camera", 10.5, XAM, ha="left")
day([(225, 240), (225, 330)], XAM, 3.4); chu(240, 286, "cáp USB", 9.5, XAM, ha="left")

# --- Hai mạch ----------------------------------------------------------------
ux, uy = 370, 612
anh("arduino-uno.png", ux, uy, 660); ku = 660 / 807     # 807 px: bề rộng vùng cắt trên ảnh gốc
sx, sy = 1290, 300
anh("pca9685-shield.png", sx, sy, 1010); ks = 1010 / 1282  # 1282 px: như trên
S = lambda x, y: (sx + (x - 120) * ks, sy + (y - 80) * ks)      # toạ độ trên ảnh gốc → trên hình
chu(ux + 350, uy - 30, "Arduino Uno R3", 13, w="bold")
chu(sx + 505, 262, "Mạch điều khiển servo PCA9685", 13, w="bold")
usb = (ux + 4 * ku, uy + (268 - 110) * ku)
day([(130, 575), (130, usb[1]), (usb[0] - 40, usb[1])], XAM, 4)
khung(usb[0] - 48, usb[1] - 26, 52, 52, "#374151", "#111827", 6, 6)
chu(148, 690, "cáp USB:\nlệnh góc và\nđiện 5 V", 9.5, XAM, ha="left")
ax.annotate("", (1284, 900), (1050, 900), arrowprops=dict(arrowstyle="-|>,head_width=0.6,head_length=0.9", lw=5, color="#0d9488"), zorder=6)
chu(1166, 968, "cắm chồng\nlên Arduino", 10.5, "#0d9488", w="bold")

# --- Nguồn 6 V -----------------------------------------------------------------
anh("nguon-6v.png", 640, 40, 440)
P = lambda x, y: (640 + x / 885 * 440, 40 + (y - 50) / 885 * 440)
chu(850, 24, "Nguồn 6 V, từ 5 A", 13, w="bold")
g = P(822, 790); jx = g[0] + 52
khung(jx - 30, g[1] - 24, 62, 48, "#111827", "#000000", 8, 6)
chu(jx - 5, g[1] + 48, "giắc nguồn", 9.5, XAM)
vp, gd = S(185, 635), S(185, 570)
day([(jx + 32, g[1] + 8), (jx + 78, g[1] + 8), (jx + 78, vp[1]), vp], DO, 4.4, 7)
day([(jx + 32, g[1] - 10), (jx + 112, g[1] - 10), (jx + 112, gd[1]), gd], "#111111", 4.4, 7)
chu(jx + 66, vp[1] + 2, "V+", 11, DO, w="bold", ha="right"); chu(jx + 122, gd[1] - 44, "GND", 11, "#111111", w="bold", ha="left")

# --- Sáu servo -------------------------------------------------------------------
KHOP = [("J1 – Đế", 0), ("J2 – Vai", 1), ("J3 – Khuỷu", 2), ("J4 – Cổ tay", 3), ("J5 – Xoay", 4), ("J6 – Kẹp", 5)]
COT = [333, 383, 431, 480, 578, 626]                     # cột chân số 0…5 trên ảnh
TAM = [215, 645, 1075, 1505, 1945, 2375]                  # tâm từng servo
LAN = [1165, 1205, 1245, 1285, 1205, 1165]
y0 = 1385
for (ten, cong), cx, tx, ly in zip(KHOP, COT, TAM, LAN):
    lon = cong < 4
    khung(tx - 190, 1330, 380, 350, "#f8fafc", "#cbd5e1", 18, 1)
    if lon:
        anh("servo-mg996r.png", tx - 130, y0 - 8, 165); dich = (tx - 130 + (365 - 258) / 432 * 165, y0 + 2)
    else:
        anh("servo-mg90s.png", tx - 130, y0 + 38, 205); dich = (tx - 130 + 196, y0 + 150)
    for i, (py, c) in enumerate(((785, CAM), (830, DO), (880, DEN))):
        p = S(cx, py); d = (i - 1) * 9
        ax.add_patch(Circle((p[0] + d, p[1]), 6.5, fc=c, ec="white", lw=0.8, zorder=8))
        trai = dich[0] < p[0]
        lane = ly + (d if trai else -d)
        if lon:
            pts = [(p[0] + d, p[1]), (p[0] + d, lane), (dich[0] + d, lane), (dich[0] + d, dich[1])]
        else:
            r = dich[0] + 60 + d
            pts = [(p[0] + d, p[1]), (p[0] + d, lane), (r, lane), (r, dich[1] + d), (dich[0] - 8, dich[1] + d)]
        day(pts, c, 2.9)
    lx, ly1 = (tx + 118, 1500) if lon else (tx - 88, 1368)
    chu(lx, ly1, f"cổng {cong}", 11.5, "#0d9488", w="bold")
    chu(lx, ly1 + 38, "MG996R" if lon else "MG90S", 10, XAM)
    chu(tx, 1655, ten, 12.5, w="bold")

# --- Chú thích màu dây --------------------------------------------------------------
for i, (c, s) in enumerate(((CAM, "Cam: tín hiệu góc"), (DO, "Đỏ: +6 V"), (DEN, "Nâu, đen: GND"))):
    x = 1330 + (0, 430, 730)[i]
    day([(x, 90), (x + 70, 90)], c, 5); chu(x + 88, 90, s, 11, ha="left")
chu(1330, 155, "Bốn chân dùng chung khi cắm chồng: 5 V, GND, SDA, SCL", 11, XAM, ha="left")

fig.savefig(os.path.join(HERE, "assets", "so-do-noi-day.jpg"), dpi=200, pil_kwargs={"quality": 90})
print("saved assets/so-do-noi-day.jpg")
