"""Hai khuôn cho bài thi, theo 5 vật và khuôn gốc của generate_shape_sorter.py.

khuon_1_dau.stl   khuôn đầu, đựng vật: khe 0,55 mm mỗi bên như khuôn gốc. Hốc quả cầu chỉ sâu 5 mm để chỗ rộng
                  nhất của cầu (cao 13,3 mm) nhô khỏi mặt khuôn 8,3 mm, kẹp ôm được.
khuon_2_dich.stl  khuôn đích, thả vật: khe 1,0 mm mỗi bên, miệng vát 45° sâu 2 mm để vật lệch vẫn trượt vào.
"""

import manifold3d as md
from generate_mini_model import STL_DIR, box, disk, mesh
from generate_shape_sorter import FLOOR, XS, profile

L, B, H = 220, 52, 22
EGG_R = 16.0            # block_egg_flat_bottom.stl
START = dict(name="khuon_1_dau", so=1, clear=0.55, vat=0.8, egg_r=15.0, egg_floor=17)
GOAL = dict(name="khuon_2_dich", so=2, clear=1.0, vat=2.0, egg_r=18.5, egg_floor=FLOOR)


def pocket(cut, z0, vat):
    """Hốc cut(z0, z1, extra) với miệng vát 45°."""
    e = 0.01
    mouth = md.Manifold.batch_hull([cut(H - vat, H - vat + e, 0), cut(H, H + e, vat)])
    return cut(z0, H + 1, 0) + mouth


def digit(so):
    """Số 1 / 2 khắc sâu 0,8 mm ở mặt trước (y = -26), cao 11 mm: camera nhìn từ trên không thấy."""
    w, y0, y1 = 1.8, -B / 2 - 1, -B / 2 + 0.8
    bars = [(-0.9, 0.9, 5.5, 16.5)] if so == 1 else [
        (-3.5, 3.5, 16.5 - w, 16.5), (3.5 - w, 3.5, 11, 16.5), (-3.5, 3.5, 11 - w / 2, 11 + w / 2),
        (-3.5, -3.5 + w, 5.5, 11), (-3.5, 3.5, 5.5, 5.5 + w)]
    out = md.Manifold()
    for x0, x1, z0, z1 in bars:
        out += box(x0, x1, y0, y1, z0, z1)
    return out


def build(c):
    tray = box(-L / 2, L / 2, -B / 2, B / 2, 0, H)
    for i, x in enumerate(XS[:-1]):
        tray -= pocket(lambda a, b, e: profile(i, a, b, c["clear"] + e), FLOOR, c["vat"]).translate((x, 0, 0))
    tray -= pocket(lambda a, b, e: disk(c["egg_r"] + e, a, b, n=128), c["egg_floor"], c["vat"]).translate((XS[-1], 0, 0))
    return mesh(tray - digit(c["so"]))


if __name__ == "__main__":
    for c in (START, GOAL):
        m = build(c)
        m.export(STL_DIR / f"{c['name']}.stl")
        print(c["name"], m.extents, m.is_watertight, round(m.volume / 1000, 1), "cm3")
