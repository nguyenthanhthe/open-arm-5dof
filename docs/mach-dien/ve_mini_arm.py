"""Vẽ sơ đồ nối 6 biến trở WH148 của tay mini → CD74HC4067 → Arduino Uno.
Chạy: python docs/mach-dien/ve_mini_arm.py → so_do_mini_arm.png cạnh file này.
Chân theo docs/HUONG_DAN_LAP_MINI_MODEL.md."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams["font.family"] = ["Be Vietnam Pro", "DejaVu Sans"]
RED, BLK, ORG, BLU, GRY = "#C62828", "#222222", "#E07B00", "#1565C0", "#666666"
fig, ax = plt.subplots(figsize=(14, 8))
ax.set_xlim(0, 28); ax.set_ylim(-0.6, 15.6); ax.axis("off")

def box(x, y, w, h, fc): ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.2", fc=fc, ec=BLK, lw=1.6, zorder=2))
def wire(p, c): ax.plot(*zip(*p), color=c, lw=1.8, zorder=1, solid_joinstyle="round")
def dot(x, y, c): ax.plot(x, y, "o", color=c, ms=6, zorder=3)
def txt(x, y, s, size=11, c=BLK, ha="left", w="normal"): ax.text(x, y, s, fontsize=size, color=c, ha=ha, va="center", fontweight=w, zorder=5)

box(13.6, 1.2, 4.6, 12.6, "#F7F7FB"); txt(15.9, 7.1, "CD74HC4067", 14, ha="center", w="bold")
box(23, 1.2, 4.6, 12.6, "#F2F8FF"); txt(25.5, 12.9, "Arduino Uno R3", 13, ha="center", w="bold")
G, V = 7.6, 8.7                                     # thanh GND chung, 5V chung
wire([(G, 0.5), (G, 13.1)], BLK); wire([(V, 14.6), (V, 1.6)], RED)
for i, n in enumerate(("J1 đế", "J2 vai", "J3 khuỷu", "J4 cổ tay", "J5 xoay", "J6 kẹp")):
    y = 12.6 - i * 2.1
    box(0.4, y - 0.8, 5.2, 1.6, "white"); txt(0.7, y + 0.2, n, 12, w="bold"); txt(0.7, y - 0.38, "WH148 B10K", 9, GRY)
    for dy, lab, c in ((0.5, "chân ngoài 1", BLK), (0, "chân GIỮA", ORG), (-0.5, "chân ngoài 3", RED)):
        txt(5.45, y + dy, lab, 8.5, c, ha="right")
    wire([(5.6, y + 0.5), (G, y + 0.5)], BLK); dot(G, y + 0.5, BLK)
    wire([(5.6, y), (13.6, y)], ORG); txt(13.8, y, f"C{i}", 11, ORG, w="bold")
    wire([(5.6, y - 0.5), (V, y - 0.5)], RED); dot(V, y - 0.5, RED)
txt(G - 0.1, 0.1, "GND chung", 10, BLK, ha="right"); txt(V + 0.2, 14.9, "5V chung", 10, RED)
wire([(V, 14.6), (20.6, 14.6), (20.6, 11.6)], RED); dot(20.6, 11.6, RED)
wire([(18.2, 11.6), (23, 11.6)], RED); txt(18.05, 11.6, "VCC", 11, RED, ha="right"); txt(23.2, 11.6, "5V", 11, RED)
wire([(18.2, 10.4), (23, 10.4)], BLK); txt(18.05, 10.4, "GND", 11, ha="right"); txt(23.2, 10.4, "GND", 11)
wire([(18.2, 9.4), (19.4, 9.4), (19.4, 10.4)], BLK); dot(19.4, 10.4, BLK); txt(18.05, 9.4, "EN", 11, ha="right")
wire([(G, 0.5), (21.6, 0.5), (21.6, 10.4)], BLK); dot(21.6, 10.4, BLK)
wire([(18.2, 8.2), (23, 8.2)], ORG); txt(18.05, 8.2, "SIG", 11, ORG, ha="right"); txt(23.2, 8.2, "A0", 11, ORG)
for k in range(4):
    y = 6.4 - k * 1.2
    wire([(18.2, y), (23, y)], BLU); txt(18.05, y, f"S{k}", 11, BLU, ha="right"); txt(23.2, y, f"D{k + 2}", 11, BLU)
txt(14, 15.4, "Tay mini: 6 biến trở → CD74HC4067 → Uno. Chỉ dùng 5V của Uno, không chạm vào nguồn 6 V của servo", 12, RED, ha="center")
txt(14, -0.35, "Dây chéo nhau không có chấm tròn là KHÔNG nối. Đối chiếu tên chân in trên module thật.", 10, GRY, ha="center")
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "so_do_mini_arm.png"), dpi=130, bbox_inches="tight", facecolor="white")
