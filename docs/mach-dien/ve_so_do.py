"""Vẽ sơ đồ nguyên lý mạch điện cánh tay open_arm_5dof (matplotlib, tọa độ cố định).
Chạy:  python docs/mach-dien/ve_so_do.py  → so_do_nguyen_ly.png / .svg cạnh file này.
Kênh servo theo firmware/open_arm_5dof/open_arm_5dof.ino; giá trị linh kiện theo docs/mach-dien/README.md."""
import glob, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle, Circle, Polygon, FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
for f in glob.glob(os.path.join(HERE, "..", "..", "..", "uet-robotic-arm-main", "uet-robotic-arm-main", "docs", "typst", "fonts", "BeVietnamPro-*.ttf")):
    font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = ["Be Vietnam Pro", "DejaVu Sans"]

RED, BLK, ORG, BLU, GRN, GRY = "#C62828", "#222222", "#E07B00", "#1565C0", "#2E7D32", "#666666"
SERVOS = [("J1 đế", 12, "MG996R"), ("J2 vai", 11, "MG996R"), ("J3 khuỷu", 10, "MG996R"),
          ("J4 cổ tay", 9, "MG90S"), ("J5 xoay tay", 13, "MG90S"), ("J6 kẹp", 8, "MG90S")]
LW = 1.6

fig, ax = plt.subplots(figsize=(15, 7.2))
ax.set_xlim(-1.2, 27.0); ax.set_ylim(-0.9, 12.6); ax.set_aspect("equal"); ax.axis("off")

def wire(pts, c=BLK, lw=LW):
    xs, ys = zip(*pts); ax.plot(xs, ys, color=c, lw=lw, solid_capstyle="round", zorder=2)
def dot(x, y, c=BLK): ax.add_patch(Circle((x, y), 0.09, color=c, zorder=4))
def txt(x, y, s, size=10, c=BLK, ha="center", va="center", w="normal"):
    ax.text(x, y, s, fontsize=size, color=c, ha=ha, va=va, fontweight=w, zorder=5, linespacing=1.25)
def box(x0, y0, x1, y1, fc="#F7F7FB"):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=0.15", fc=fc, ec=BLK, lw=LW, zorder=1))

# ---------------------------------------------------------------- PCA9685
PX0, PX1 = 14.0, 19.2
box(PX0, -0.3, PX1, 12.2)
txt(16.55, 6.4, "PCA9685", 15, w="bold")
txt(16.55, 5.5, "shield 16 kênh\nI2C 0x40 · 50 Hz", 9.5, GRY)
txt((PX0 + PX1) / 2, -0.65, "Cắm chồng lên Uno", 9, GRY)
# chân trái
LP = {"V+": (11.0, RED), "GND ": (7.6, BLK), "VCC 5V": (4.0, RED), "GND": (3.2, BLK), "SDA": (2.4, BLU), "SCL": (1.6, GRN)}
for n, (y, c) in LP.items():
    txt(PX0 + 0.15, y, n.strip(), 9.5, c, ha="left")
# chân phải: 6 nhóm × (xung, V+, GND)
yy, PR = 11.75, []
for j, (nm, ch, sv) in enumerate(SERVOS):
    grp = []
    for lab, c in ((f"PWM {ch}", ORG), ("V+", RED), ("GND", BLK)):
        txt(PX1 - 0.15, yy, lab, 9, c, ha="right"); grp.append((yy, c)); yy -= 0.52
    PR.append(grp); yy -= 0.4
# đường nội bộ (nét đứt): V+ cầu đấu → chân giữa mọi đầu cắm
ax.plot([PX0 + 1.5, PX0 + 1.5], [11.0, 7.0], ls=(0, (3, 3)), color=RED, lw=0.9, zorder=1)
ax.plot([PX0 + 0.75, PX0 + 1.5], [11.0, 11.0], ls=(0, (3, 3)), color=RED, lw=0.9)
txt(PX0 + 1.62, 9.4, "V+ nối chung\nmọi đầu cắm\nservo", 8, RED, ha="left")

# ---------------------------------------------------------------- servo
SX = 21.6
for j, (nm, ch, sv) in enumerate(SERVOS):
    g = PR[j]
    for (y, c) in g:
        wire([(PX1, y), (SX, y)], c)
    y0, y1 = g[-1][0] - 0.25, g[0][0] + 0.25
    box(SX, y0, SX + 1.15, y1, fc="#FFFFFF")
    for (y, c), s in zip(g, ("S", "+", "−")):
        txt(SX + 0.22, y, s, 9.5, c, ha="left", w="bold")
    txt(SX + 1.35, (y0 + y1) / 2, f"{nm}\n{sv}", 10, ha="left")
txt((PX1 + SX) / 2, 12.45, "dây servo: cam · đỏ · nâu", 8.5, GRY)

# ---------------------------------------------------------------- nguồn 6 V
TOP, BOT = 11.0, 7.6
SXC = 1.0
ax.add_patch(Circle((SXC, 9.3), 0.6, fc="white", ec=BLK, lw=LW, zorder=3))
txt(SXC, 9.62, "+", 12); txt(SXC, 8.98, "−", 12)
wire([(SXC, 9.9), (SXC, TOP), (3.2, TOP)], RED); wire([(SXC, 8.7), (SXC, BOT)], BLK)
txt(SXC - 0.85, 9.3, "Nguồn\n6 V\n≥ 5 A", 10, ha="right", w="bold")
txt(SXC + 0.1, 7.05, "giắc DC 5,5×2,1\n(dương ở giữa)", 8.5, GRY, ha="left")
# công tắc
ax.add_patch(Circle((3.35, TOP), 0.12, fc="white", ec=RED, lw=LW, zorder=3))
ax.add_patch(Circle((4.65, TOP), 0.12, fc="white", ec=RED, lw=LW, zorder=3))
wire([(3.45, TOP + 0.05), (4.55, TOP + 0.55)], RED)
txt(4.0, TOP + 0.95, "SW1  ≥ 10 A", 9.5, RED)
wire([(4.77, TOP), (5.8, TOP)], RED)
# cầu chì
ax.add_patch(Rectangle((5.8, TOP - 0.22), 1.3, 0.44, fc="white", ec=RED, lw=LW, zorder=3)); wire([(5.8, TOP), (7.1, TOP)], RED, 1.0)
txt(6.45, TOP + 0.65, "F1  7,5 A (chậm)", 9.5, RED)
wire([(7.1, TOP), (PX0, TOP)], RED)
# đường GND
wire([(SXC, BOT), (PX0, BOT)], BLK)
gx = 6.0; wire([(gx, BOT), (gx, BOT - 0.4)]); [wire([(gx - w, BOT - 0.4 - k * 0.15), (gx + w, BOT - 0.4 - k * 0.15)]) for k, w in enumerate((0.35, 0.22, 0.09))]
dot(gx, BOT)
# tụ C1
cx = 8.6; dot(cx, TOP, RED); dot(cx, BOT)
wire([(cx, TOP), (cx, 9.45)], RED); wire([(cx, 9.15), (cx, BOT)])
wire([(cx - 0.45, 9.45), (cx + 0.45, 9.45)], RED, 2.2)
ax.add_patch(Polygon([(cx - 0.45, 9.15), (cx + 0.45, 9.15), (cx + 0.45, 9.07), (cx - 0.45, 9.07)], color=BLK, zorder=3))
txt(cx - 0.35, 9.75, "+", 10, RED)
txt(cx + 0.6, 9.3, "C1\n1000 µF\n≥ 16 V", 9.5, ha="left")
# R1 + LED
rx = 11.4; dot(rx, TOP, RED); dot(rx, BOT)
zz = [(rx, TOP), (rx, 10.6)] + [(rx + (0.18 if k % 2 == 0 else -0.18), 10.6 - 0.1 - k * 0.2) for k in range(5)] + [(rx, 9.5), (rx, 9.2)]
wire(zz, RED)
ax.add_patch(Polygon([(rx - 0.3, 9.2), (rx + 0.3, 9.2), (rx, 8.7)], fc="white", ec=BLK, lw=LW, zorder=3))
wire([(rx - 0.3, 8.7), (rx + 0.3, 8.7)]); wire([(rx, 8.7), (rx, BOT)])
for k in (0, 1):
    ax.annotate("", xy=(rx + 0.85, 9.15 - k * 0.3), xytext=(rx + 0.4, 9.0 - k * 0.3), arrowprops=dict(arrowstyle="-|>", color=BLK, lw=1.0))
txt(rx + 0.4, 10.15, "R1 470 Ω", 9.5, ha="left")
txt(rx + 1.0, 8.5, "D1 báo\nnguồn", 9.5, ha="left")

# ---------------------------------------------------------------- Arduino Uno
UX0, UX1 = 5.6, 10.4
box(UX0, 0.5, UX1, 4.8, fc="#F2F8FF")
txt(7.7, 2.7, "Arduino\nUno R3", 13, w="bold")
for n, y, c in (("5V", 4.0, RED), ("GND", 3.2, BLK), ("A4 SDA", 2.4, BLU), ("A5 SCL", 1.6, GRN)):
    txt(UX1 - 0.15, y, n, 9.5, c, ha="right"); wire([(UX1, y), (PX0, y)], c)
txt(12.2, 5.05, "qua hàng chân shield", 8.5, GRY)
wire([(UX0, 2.7), (3.9, 2.7)])
txt(UX0 + 0.15, 2.7, "USB", 9.5, ha="left")
txt(3.75, 2.7, "Máy tính\n5 V + Serial\n115200 bps", 9.5, ha="right")

txt(6.5, 6.2, "Không cấp 6 V vào giắc DC của Uno · Nguồn servo và nguồn USB chung GND qua shield", 9.5, RED)

for ext in ("png", "svg"):
    fig.savefig(os.path.join(HERE, f"so_do_nguyen_ly.{ext}"), dpi=200, bbox_inches="tight", facecolor="white")
print("ok")
