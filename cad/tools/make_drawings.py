"""Bản vẽ kỹ thuật 2D (A3, phép chiếu góc thứ nhất) cho các chi tiết chính của open_arm_5dof.

Đọc STEP xuất từ SolidWorks (../step/), chiếu bằng thuật toán khử nét khuất của OpenCascade
(build123d project_to_viewport): nét thấy liền đậm, nét khuất đứt mảnh. Ghi kích thước bao,
kích thước chức năng (khoảng cách trục khớp), đường tâm, bảng lỗ đọc thẳng từ mặt trụ của mô hình,
khung tên tiếng Việt. Kết quả: ../drawings/<mã>.png, .pdf và Ho_So_Ban_Ve_open_arm_5dof.pdf.

Chạy (cần build123d, matplotlib; Python 3.10–3.13):
    uv run --python 3.12 --with build123d --with matplotlib python make_drawings.py
"""
import collections
import glob
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon, Rectangle
from build123d import Compound, GeomType, GeomType as GT, Location, Vector, import_step

HERE = os.path.dirname(os.path.abspath(__file__))
STEP = os.path.join(HERE, "..", "step")
OUT = os.path.join(HERE, "..", "drawings")
os.makedirs(OUT, exist_ok=True)

# ---- phông chữ: Be Vietnam Pro nếu có (đủ dấu tiếng Việt), không thì DejaVu Sans
for f in glob.glob(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts", "BVP-gh-*.ttf")):
    font_manager.fontManager.addfont(f)
FONT = "Be Vietnam Pro" if any("Be Vietnam Pro" in f.name for f in font_manager.fontManager.ttflist) else "DejaVu Sans"
plt.rcParams.update({"font.family": FONT, "mathtext.fontset": "dejavusans"})

SHEET_W, SHEET_H = 420.0, 297.0          # A3 nằm ngang, mm
FRAME = (20.0, 10.0, 410.0, 287.0)       # khung bản vẽ: trái, dưới, phải, trên
TB_W, TB_H = 180.0, 56.0                 # khung tên
MM2PT = 72.0 / 25.4
LW_VIS, LW_HID, LW_THIN = 0.5 * MM2PT, 0.25 * MM2PT, 0.18 * MM2PT
INK = "#111111"
SCALES = [(5, 1), (2, 1), (1, 1), (1, 2), (1, 2.5), (1, 3), (1, 4), (1, 5)]
DATE = "11/11/2026"


def vn(x, nd=1):
    """Số kiểu Việt Nam: dấu phẩy thập phân, bỏ số 0 thừa."""
    s = f"{x:.{nd}f}".rstrip("0").rstrip(".")
    return s.replace(".", ",")


# ----------------------------------------------------------------------------- chiếu hình
VIEWS = {                                  # hướng nhìn (từ vật tới người nhìn), hướng lên của tờ giấy
    "front": (np.array([0, 0, 1.0]), np.array([0, 1.0, 0])),
    "top":   (np.array([0, 1.0, 0]), np.array([0, 0, -1.0])),   # góc thứ nhất: đặt dưới hình đứng
    "left":  (np.array([-1.0, 0, 0]), np.array([0, 1.0, 0])),   # nhìn từ trái, đặt bên phải
    "iso":   (np.array([1.0, 0.85, 1.0]) / np.linalg.norm([1, 0.85, 1]), np.array([0, 1.0, 0])),
}


def basis(view):
    v, u = VIEWS[view]
    u = u - v * np.dot(u, v)
    u = u / np.linalg.norm(u)
    r = np.cross(u, v)
    return r, u, v


def to2d(view, p, c):
    r, u, _ = basis(view)
    d = np.asarray(p, float) - c
    return np.array([np.dot(d, r), np.dot(d, u)])


def edge_pts(e):
    if e.geom_type == GT.LINE:
        ts = (0.0, 1.0)
    else:
        n = int(min(80, max(8, e.length / 1.5)))
        ts = np.linspace(0, 1, n)
    return np.array([tuple(e @ t)[:2] for t in ts])


def project(shape, view, c, hidden=True):
    """Trả về (danh sách nét thấy, nét khuất), mỗi nét là mảng điểm 2D trong hệ to2d."""
    r, u, v = basis(view)
    C = Vector(*c)
    vis, hid = shape.project_to_viewport(C + Vector(*(v * 3000)), tuple(u), C)
    V = [edge_pts(e) for e in vis]
    H = [edge_pts(e) for e in hid] if hidden else []
    # kiểm tra chiều trục: so đỉnh mô hình (chiếu tay) với nét của thuật toán khử nét khuất
    ref = np.array([to2d(view, tuple(p), c) for p in shape.vertices()])[:400]
    allp = np.vstack(V) if V else np.zeros((1, 2))
    def score(sx, sy):
        q = allp * [sx, sy]
        return sum(np.min(np.hypot(q[:, 0] - a, q[:, 1] - b)) < 0.05 for a, b in ref[:120])
    best = max([(1, 1), (-1, 1), (1, -1), (-1, -1)], key=lambda s: score(*s))
    f = np.array(best, float)
    return [p * f for p in V], [p * f for p in H]


# ----------------------------------------------------------------------------- vẽ
class Sheet:
    def __init__(self):
        self.fig = plt.figure(figsize=(SHEET_W / 25.4, SHEET_H / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, SHEET_W)
        self.ax.set_ylim(0, SHEET_H)
        self.ax.set_aspect("equal")
        self.ax.axis("off")

    def line(self, pts, lw=LW_THIN, ls="-", color=INK, z=2):
        pts = np.asarray(pts)
        self.ax.plot(pts[:, 0], pts[:, 1], lw=lw, ls=ls, color=color, solid_capstyle="round", zorder=z)

    def text(self, x, y, s, size=3.5, ha="center", va="center", rot=0, bold=False, color=INK):
        # size: chiều cao chữ mm -> pt
        self.ax.text(x, y, s, fontsize=size * MM2PT / 0.72, ha=ha, va=va, rotation=rot,
                     fontweight="bold" if bold else "normal", color=color, zorder=5)

    def arrow(self, tip, direction, size=3.0):
        d = np.asarray(direction, float)
        d = d / np.linalg.norm(d)
        n = np.array([-d[1], d[0]])
        p = np.asarray(tip, float)
        tri = [p, p - d * size + n * size * 0.18, p - d * size - n * size * 0.18]
        self.ax.add_patch(Polygon(tri, closed=True, color=INK, lw=0, zorder=4))

    def dim(self, a, b, normal, off, label, size=3.2):
        """Kích thước thẳng giữa hai điểm a, b; đường kích thước dời theo normal một khoảng off."""
        a, b, n = np.asarray(a, float), np.asarray(b, float), np.asarray(normal, float)
        n = n / np.linalg.norm(n)
        A, B = a + n * off, b + n * off
        self.line([a + n * 1.0, A + n * 2.0])
        self.line([b + n * 1.0, B + n * 2.0])
        self.line([A, B])
        d = B - A
        if np.linalg.norm(d) < 1e-6:
            return
        self.arrow(A, -d)
        self.arrow(B, d)
        m = (A + B) / 2 + n * 2.2
        ang = math.degrees(math.atan2(d[1], d[0]))
        if ang > 90.1 or ang < -89.9:
            ang += 180
        self.text(m[0], m[1], label, size=size, rot=ang)

    def leader(self, p, label, ang=45, length=14, size=3.2):
        p = np.asarray(p, float)
        d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
        q = p + d * length
        sgn = 1 if d[0] >= 0 else -1
        w = len(label) * size * 0.62
        self.line([p, q, q + [sgn * w, 0]])
        self.arrow(p, -d, 2.6)
        self.text(q[0] + sgn * w / 2, q[1] + 2.0, label, size=size)

    def center_mark(self, p, r, ext=3.0):
        p = np.asarray(p, float)
        L = r + ext
        self.line([p - [L, 0], p + [L, 0]], ls=(0, (8, 2, 1.5, 2)))
        self.line([p - [0, L], p + [0, L]], ls=(0, (8, 2, 1.5, 2)))

    def frame_and_title(self, title, code, scale_txt, mass_g, qty, note_lines, material="PETG, in 3D FDM"):
        x0, y0, x1, y1 = FRAME
        self.ax.add_patch(Rectangle((5, 5), SHEET_W - 10, SHEET_H - 10, fill=False, lw=LW_THIN, color=INK))
        self.ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, lw=0.7 * MM2PT, color=INK))
        tx, ty = x1 - TB_W, y0
        self.ax.add_patch(Rectangle((tx, ty), TB_W, TB_H, fill=False, lw=0.7 * MM2PT, color=INK))
        rows = [ty + 14, ty + 28, ty + 42]
        for yy in rows:
            self.line([(tx, yy), (x1, yy)], lw=LW_THIN)
        self.line([(tx + 110, ty), (tx + 110, ty + 42)])
        self.line([(tx + 145, ty), (tx + 145, ty + 28)])
        self.text(tx + 55, ty + 49, title, size=5.0, bold=True)
        self.text(tx + 55, ty + 38, "Cánh tay robot 5 bậc tự do open_arm_5dof", size=2.8)
        self.text(tx + 55, ty + 31.5, f"Vật liệu: {material}", size=2.8)
        self.text(tx + 145, ty + 38, f"Mã: {code}", size=3.4, bold=True)
        self.text(tx + 145, ty + 31.5, f"Số lượng: {qty}", size=2.8)
        self.text(tx + 55, ty + 22.5, "Người vẽ: Nguyễn Thanh Thế · Phạm Quốc Hưng", size=2.6)
        self.text(tx + 55, ty + 17, "GVHD: thầy Nguyễn Quang Định", size=2.6)
        self.text(tx + 127.5, ty + 24, "Tỉ lệ", size=2.4)
        self.text(tx + 127.5, ty + 18, scale_txt, size=3.4, bold=True)
        self.text(tx + 162.5, ty + 24, "KL (in đặc)", size=2.4)
        self.text(tx + 162.5, ty + 18, mass_g, size=3.0, bold=True)
        self.text(tx + 55, ty + 9, "Trường ĐH Công nghệ – ĐHQGHN · 2627I_ELT3240_1", size=2.6)
        self.text(tx + 55, ty + 3.8, f"Ngày {DATE}", size=2.4)
        self.text(tx + 145, ty + 10.5, "Phép chiếu góc thứ nhất", size=2.4)
        # ký hiệu phép chiếu góc thứ nhất: hình nón cụt + hai vòng tròn
        sx, sy = tx + 139, ty + 4.0
        self.ax.add_patch(Polygon([(sx, sy - 1.6), (sx, sy + 1.6), (sx + 5, sy + 2.6), (sx + 5, sy - 2.6)], closed=True, fill=False, lw=LW_THIN, color=INK))
        for rr in (1.6, 2.6):
            self.ax.add_patch(plt.Circle((sx + 10, sy), rr, fill=False, lw=LW_THIN, color=INK))
        # ghi chú kỹ thuật phía trên khung tên
        yy = ty + TB_H + 4
        for ln in reversed(note_lines):
            self.text(tx, yy, ln, size=2.6, ha="left", va="bottom")
            yy += 4.4
        return yy

    def save(self, name):
        png = os.path.join(OUT, name + ".png")
        pdf = os.path.join(OUT, name + ".pdf")
        self.fig.savefig(png, dpi=220, facecolor="white")
        self.fig.savefig(pdf, facecolor="white")
        return png, pdf


# ----------------------------------------------------------------------------- bảng lỗ
def hole_table(shape, dmax=22.0):
    """Đếm lỗ theo đường kính: mỗi trục (vị trí + hướng) khác nhau tính là một lỗ."""
    groups = collections.defaultdict(set)
    for f in shape.faces():
        if f.geom_type != GeomType.CYLINDER:
            continue
        d = round(2 * f.radius, 1)
        if d > dmax:
            continue
        ax = f.axis_of_rotation
        dirv = tuple(round(abs(c), 2) for c in tuple(ax.direction))
        o = np.array(tuple(ax.position))
        # chiếu gốc trục lên mặt phẳng vuông góc với trục để gộp các mặt trụ cùng một lỗ
        dv = np.array(tuple(ax.direction))
        o = o - dv * np.dot(o, dv)
        groups[d].add((dirv, tuple(np.round(o, 1))))
    return sorted(((d, len(v)) for d, v in groups.items()), key=lambda t: -t[0])


HOLE_NOTE = {3.4: "lỗ mồi vít tự taro M4", 2.5: "lỗ mồi vít tự taro M3", 2.9: "chốt định vị in liền",
             4.4: "lỗ trục phụ M4", 6.5: "lỗ vặn vít tâm servo", 20.6: "hốc đĩa servo 25T",
             21.6: "lỗ vành che đĩa servo", 12.0: "lỗ jack DC / lỗ dây", 8.0: "lỗ luồn dây (giọt nước)",
             16.0: "cửa sổ trục servo MG90S", 18.0: "mặt tựa đai ốc jack DC", 10.0: "cột đỡ sàn servo",
             7.2: "hốc moay-ơ đĩa MG90S", 4.0: "hốc nhánh đĩa MG90S", 5.0: "lỗ vít tâm MG90S",
             6.0: "trụ đỡ bo Arduino", 5.4: "hốc đầu vít", 2.2: "lỗ vít đĩa MG90S", 9.0: "hốc đầu vít M3",
             17.7: "hốc tai servo", 3.3: "lỗ chốt quay M3", 30.0: "vành che đĩa servo"}


# ----------------------------------------------------------------------------- một bản vẽ
def draw_part(spec):
    shape = spec["shape"]
    bb = shape.bounding_box()
    c = np.array(tuple(bb.center()))
    proj = {v: project(shape, v, c, hidden=(v != "iso")) for v in ("front", "top", "left", "iso")}

    def ext(view):
        allp = np.vstack(proj[view][0] + proj[view][1])
        return allp.min(0), allp.max(0)

    mins = {v: ext(v)[0] for v in proj}
    maxs = {v: ext(v)[1] for v in proj}
    size = {v: maxs[v] - mins[v] for v in proj}

    # chọn tỉ lệ chuẩn lớn nhất mà các hình chiếu vừa khung
    x0, y0, x1, y1 = FRAME
    for num, den in SCALES:
        k = num / den
        wf, hf = size["front"] * k
        wl = size["left"][0] * k
        ht = size["top"][1] * k
        if 35 + wf + spec.get("gap", 45) + wl + 30 <= (x1 - x0) and 30 + hf + 40 + ht + 28 <= (y1 - y0):
            break
    scale_txt = f"{num}:1" if den == 1 else f"1:{vn(den)}"
    # vị trí: hình đứng trên trái, hình bằng bên dưới, hình cạnh bên phải
    fx = x0 + 35 - mins["front"][0] * k
    fy = y1 - 30 - maxs["front"][1] * k
    tyo = (fy + mins["front"][1] * k) - 40 - maxs["top"][1] * k
    lxo = (fx + maxs["front"][0] * k) + spec.get("gap", 45) - mins["left"][0] * k
    place = {"front": (fx, fy), "top": (fx, tyo), "left": (lxo, fy)}

    S = Sheet()

    def P(view, p3):
        q = to2d(view, p3, c) * k
        return np.array(place[view]) + q

    for view, (ox, oy) in place.items():
        vis, hid = proj[view]
        for h in hid:
            S.line(h * k + [ox, oy], lw=LW_HID, ls=(0, (3.0, 1.5)), color="#555555", z=1)
        for e in vis:
            S.line(e * k + [ox, oy], lw=LW_VIS, z=3)
    for view, label in (("front", "HÌNH CHIẾU ĐỨNG"), ("top", "HÌNH CHIẾU BẰNG"), ("left", "HÌNH CHIẾU CẠNH")):
        ox, oy = place[view]
        S.text(ox + (mins[view][0] + maxs[view][0]) / 2 * k, oy + mins[view][1] * k - 9, label, size=2.8, bold=True)

    # kích thước bao
    f0 = np.array(place["front"]) + mins["front"] * k
    f1 = np.array(place["front"]) + maxs["front"] * k
    S.dim((f0[0], f1[1]), (f1[0], f1[1]), (0, 1), 8, vn(size["front"][0]))
    S.dim((f0[0], f0[1]), (f0[0], f1[1]), (-1, 0), 10, vn(size["front"][1]))
    t0 = np.array(place["top"]) + mins["top"] * k
    t1 = np.array(place["top"]) + maxs["top"] * k
    S.dim((t0[0], t0[1]), (t0[0], t1[1]), (-1, 0), 10, vn(size["top"][1]))

    # kích thước, tâm, chú thích riêng
    for a in spec.get("ann", []):
        kind, view = a[0], a[1]
        if kind == "center":
            S.center_mark(P(view, a[2]), a[3] * k)
        elif kind == "dim":
            S.dim(P(view, a[2]), P(view, a[3]), a[4], a[5], a[6])
        elif kind == "lead":
            S.leader(P(view, a[2]), a[3], ang=a[4] if len(a) > 4 else 45, length=a[5] if len(a) > 5 else 14)

    # bảng lỗ (đọc từ mô hình)
    holes = [] if spec.get("parts") else hole_table(shape)
    notes = [f"Đơn vị mm. Dung sai chung ISO 2768-m. Thể tích {vn(shape.volume / 1000)} cm³."]
    notes += spec.get("notes", [])
    ytop = S.frame_and_title(spec["title"], spec["code"], scale_txt,
                             f"{vn(shape.volume / 1000 * 1.27, 0)} g", spec.get("qty", 1), notes)
    if holes:
        tx = x1 - TB_W
        rows = holes[:8]
        h = 5.2
        top = ytop + 3 + h * (len(rows) + 1)
        S.ax.add_patch(Rectangle((tx, ytop + 3), TB_W, h * (len(rows) + 1), fill=False, lw=LW_THIN, color=INK))
        S.text(tx + 2, top - h / 2, "BẢNG LỖ", size=2.6, ha="left", bold=True)
        S.text(tx + 40, top - h / 2, "SL", size=2.6, bold=True)
        S.text(tx + 52, top - h / 2, "Công dụng", size=2.6, ha="left", bold=True)
        for i, (d, n) in enumerate(rows):
            yy = top - h * (i + 1.5)
            S.line([(tx, yy + h / 2), (tx + TB_W, yy + h / 2)], lw=LW_THIN * 0.7)
            S.text(tx + 2, yy, f"Ø{vn(d)}", size=2.6, ha="left")
            S.text(tx + 40, yy, str(n), size=2.6)
            S.text(tx + 52, yy, HOLE_NOTE.get(d, "lỗ, hốc"), size=2.6, ha="left")
        ytop = top
    if spec.get("parts"):
        tx = x1 - TB_W
        rows = spec["parts"]
        h = 4.6
        top = ytop + 3 + h * (len(rows) + 1)
        S.ax.add_patch(Rectangle((tx, ytop + 3), TB_W, h * (len(rows) + 1), fill=False, lw=LW_THIN, color=INK))
        for xx, lab, ha in ((tx + 2, "BẢNG KÊ · Mã", "left"), (tx + 34, "Tên chi tiết", "left"), (tx + 160, "SL", "center")):
            S.text(xx, top - h / 2, lab, size=2.5, ha=ha, bold=True)
        S.line([(tx + 32, ytop + 3), (tx + 32, top)], lw=LW_THIN * 0.7)
        S.line([(tx + 150, ytop + 3), (tx + 150, top)], lw=LW_THIN * 0.7)
        for i, (code, name, n) in enumerate(rows):
            yy = top - h * (i + 1.5)
            S.line([(tx, yy + h / 2), (tx + TB_W, yy + h / 2)], lw=LW_THIN * 0.7)
            S.text(tx + 2, yy, code, size=2.4, ha="left")
            S.text(tx + 34, yy, name, size=2.4, ha="left")
            S.text(tx + 160, yy, str(n), size=2.4)
        ytop = top
    # hình trục đo: khoảng trống phía trên bảng lỗ, bên phải hình chiếu bằng
    iso = proj["iso"][0]
    if iso:
        pts = np.vstack(iso)
        lo, hi = pts.min(0), pts.max(0)
        bx0 = place["left"][0] + maxs["left"][0] * k + 30
        bx1 = x1 - 12
        by0 = ytop + 16
        by1 = y1 - 14
        if bx1 - bx0 > 40 and by1 - by0 > 40:
            ki = min((bx1 - bx0) / (hi - lo)[0], (by1 - by0) / (hi - lo)[1], k * 1.6)
            ox = (bx0 + bx1) / 2 - (lo + hi)[0] / 2 * ki
            oy = (by0 + by1) / 2 - (lo + hi)[1] / 2 * ki
            for e in iso:
                S.line(e * ki + [ox, oy], lw=LW_THIN * 1.6, color="#333333")
            S.text((bx0 + bx1) / 2, by0 - 5, "HÌNH TRỤC ĐO (không theo tỉ lệ)", size=2.6, bold=True)
    png, pdf = S.save(spec["code"])
    plt.close(S.fig)
    return png, pdf, scale_txt, holes


# ----------------------------------------------------------------------------- danh sách bản vẽ
def load(name):
    return import_step(os.path.join(STEP, name + ".step"))


def specs():
    Z = 0.0
    return [
        dict(code="OA-01", title="THÁP ĐẾ", shape=load("01_base_tower"),
             notes=["Tháp trụ Ø108, thành 3; trong lòng đặt Arduino Uno + shield PCA9685.",
                    "4 lưỡi ngàm nhận 4 chân đế (OA-01L), mỗi chân 2 vít M4×12."],
             ann=[("lead", "front", (0, 45, 58.0), "Ø12 lỗ jack DC", 40, 18),
                  ("dim", "front", (-54, 0, 0), (-54, 45, 0), (-1, 0), 22, "45"),
                  ("lead", "top", (54 * math.cos(math.radians(-60)), 83, -54 * math.sin(math.radians(-60))), "Ø108", -30, 16),
                  ("center", "top", (0, 83, 0), 54),
                  ("dim", "top", (-33.6, 83, 33.6), (33.6, 83, 33.6), (0, -1), 30, "67,2")]),
        dict(code="OA-02", title="TRỤ XOAY VAI (KHÂU J1)", shape=load("02_turret_joint1"),
             notes=["Đĩa Ø108 × 6 lắp lên đĩa servo J1; cổ cong ôm servo vai J2.",
                    "Trục J2 cao 128 so với mặt bàn (44,5 so với mặt dưới đĩa)."],
             ann=[("center", "front", (0, 128, Z), 17),
                  ("dim", "front", (54, 83.5, 0), (54, 128, 0), (1, 0), 14, "44,5"),
                  ("lead", "front", (0, 128, Z), "trục J2", 30, 40),
                  ("center", "top", (0, 168.5, 0), 54),
                  ("lead", "top", (7, 168.5, 0), "3×Ø3,4 trên vòng Ø14", -40, 26),
                  ("lead", "top", (-38.18, 168.5, 38.18), "Ø108", -135, 14)]),
        dict(code="OA-03", title="CÁNH TAY CHÍNH (KHÂU J2)", shape=load("03_upper_arm_joint2"),
             notes=["L1 = 120: khoảng cách trục vai J2 – trục khuỷu J3.",
                    "Má A bắt đĩa servo 25T: 4 vít M3 trên vòng Ø14; má B quay trên vít M4."],
             ann=[("center", "front", (0, 128, Z), 17), ("center", "front", (0, 248, Z), 17),
                  ("dim", "front", (0, 128, 0), (0, 248, 0), (1, 0), 30, "L1 = 120"),
                  ("lead", "front", (10.8 * 0.707, 128 + 10.8 * 0.707, 15.8), "Ø21,6", 30, 24),
                  ("lead", "front", (0, 248, 15.8), "trục J3 (buồng servo J3)", 25, 30)]),
        dict(code="OA-04", title="CẲNG TAY (KHÂU J3)", shape=load("04_forearm_joint3"),
             notes=["L2 = 87: khoảng cách trục khuỷu J3 – trục gập cổ tay J4.",
                    "Đầu ngọn là chạc hai má: má A mang servo MG90S J4, má B mang trục M4."],
             ann=[("center", "front", (0, 248, Z), 17), ("center", "front", (0, 335, Z), 8),
                  ("dim", "front", (0, 248, 0), (0, 335, 0), (1, 0), 30, "L2 = 87"),
                  ("lead", "front", (10.8 * 0.707, 248 - 10.8 * 0.707, 15.8), "Ø21,6", -35, 22),
                  ("lead", "front", (8 * 0.707, 335 + 8 * 0.707, -33), "Ø16 cửa sổ trục J4", 35, 18)]),
        dict(code="OA-05", title="KHÂU GẬP CỔ TAY (KHÂU J4)", shape=load("05_wrist_pitch_joint4"),
             notes=["L3 = 35,5: từ trục J4 tới mặt đĩa servo xoay tay J5.",
                    "Hốc mặt A ôm đĩa MG90S 2 nhánh (2×Ø4 cách nhau 27,4); khoang giữa đặt servo J5."],
             ann=[("center", "front", (0, 335, Z), 17),
                  ("dim", "front", (0, 335, 0), (0, 354.2, 0), (1, 0), 26, "19,2"),
                  ("dim", "front", (-13.7, 335, -8.2), (13.7, 335, -8.2), (0, -1), 26, "27,4"),
                  ("lead", "front", (0, 335 + 3.6, -8.2), "Ø7,2", 120, 20)]),
        dict(code="OA-06", title="BÀN KẸP XOAY (KHÂU J5)", shape=load("06_gripper_roll_joint5"),
             notes=["Mặt bích Ø36 lắp lên đĩa servo J5; khung giữ servo kẹp MG90S J6.",
                    "Trụ quay Ø8 của tay quay và thanh giằng cách nhau 18 (ngang) và 16 (dọc)."],
             ann=[("dim", "front", (-9, 400.6, -20.9), (9, 400.6, -20.9), (0, 1), 30, "18"),
                  ("dim", "front", (9, 384.6, -20.9), (9, 400.6, -20.9), (1, 0), 28, "16"),
                  ("center", "top", (0, 405.6, -17.9), 18),
                  ("lead", "top", (18 * 0.707, 405.6, -17.9 - 18 * 0.707), "Ø36", -40, 16)]),
    ]


def assembly_spec():
    parts = ["01_base_tower", "01_base_deck", "02_turret_joint1", "03_upper_arm_joint2", "04_forearm_joint3",
             "05_wrist_pitch_joint4", "06_gripper_roll_joint5", "07_gripper_crank_left", "08_gripper_crank_right",
             "09_gripper_link_left", "10_gripper_link_right", "11_gripper_finger_left", "12_gripper_finger_right"]
    shapes = [load(p) for p in parts]
    leg = load("01_base_leg")
    for tx, tz in [(154, 146), (-154, 146), (154, -146), (-154, -146)]:
        a = math.degrees(math.atan2(-tz, tx))
        shapes.append(leg.moved(Location((0, 0, 0), (0, 1, 0), a)))
    comp = Compound(children=shapes)
    Z = 0.0
    parts_list = [("OA-01", "Tháp đế (chứa Uno + shield)", 1), ("OA-01D", "Sàn đỡ servo J1", 1), ("OA-01L", "Chân đế chữ X", 4),
                  ("OA-02", "Trụ xoay vai (khâu J1)", 1), ("OA-03", "Cánh tay chính (khâu J2)", 1), ("OA-04", "Cẳng tay (khâu J3)", 1),
                  ("OA-05", "Khâu gập cổ tay (khâu J4)", 1), ("OA-06", "Bàn kẹp xoay (khâu J5)", 1), ("OA-07/08", "Tay quay có bánh răng m1,5", 2),
                  ("OA-09/10", "Thanh giằng 22 mm", 2), ("OA-11/12", "Ngón kẹp răng cưa", 2), ("—", "Servo MG996R (J1, J2, J3)", 3),
                  ("—", "Servo MG90S (J4, J5, J6)", 3)]
    return dict(code="OA-00", title="LẮP RÁP CHUNG", shape=comp, qty="1 bộ", parts=parts_list, gap=72,
                notes=["Tư thế 0: mọi khớp ở giữa hành trình, tay thẳng đứng.",
                       "17 chi tiết in + 3 MG996R (J1–J3) + 3 MG90S (J4–J6), không vẽ servo."],
                ann=[("center", "front", (0, 128, Z), 6), ("center", "front", (0, 248, Z), 6), ("center", "front", (0, 335, Z), 6),
                     ("dim", "front", (0, 0, 0), (0, 128, 0), (1, 0), 70, "H = 128"),
                     ("dim", "front", (0, 128, 0), (0, 248, 0), (1, 0), 70, "L1 = 120"),
                     ("dim", "front", (0, 248, 0), (0, 335, 0), (1, 0), 70, "L2 = 87"),
                     ("dim", "front", (0, 335, 0), (0, 370.5, 0), (1, 0), 92, "L3 = 35,5"),
                     ("dim", "front", (0, 370.5, 0), (0, 462.55, 0), (1, 0), 70, "92"),
                     ("lead", "front", (0, 128, Z), "J2", 160, 22), ("lead", "front", (0, 248, Z), "J3", 160, 22),
                     ("lead", "front", (0, 335, Z), "J4", 160, 22)])


def main():
    out = []
    todo = [assembly_spec()] + specs()
    only = set(sys.argv[1:])
    for sp in todo:
        if only and sp["code"] not in only:
            continue
        png, pdf, sc, holes = draw_part(sp)
        out.append((sp["code"], sp["title"], sc, png, pdf))
        print(sp["code"], sp["title"], sc, os.path.basename(png), "lỗ:", holes[:6], flush=True)
    if not only:
        book = os.path.join(OUT, "Ho_So_Ban_Ve_open_arm_5dof.pdf")
        with PdfPages(book) as pdf:
            for code, title, sc, png, _ in out:
                img = plt.imread(png)
                fig = plt.figure(figsize=(SHEET_W / 25.4, SHEET_H / 25.4))
                fig.add_axes([0, 0, 1, 1]).imshow(img)
                fig.axes[0].axis("off")
                pdf.savefig(fig)
                plt.close(fig)
        print("->", book)


if __name__ == "__main__":
    main()
