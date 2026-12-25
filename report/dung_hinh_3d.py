"""Dựng các hình 3D của báo cáo từ mô hình lắp ráp hiện tại (cad/manual/open_arm_5dof_manual.glb, cad/stl/).

Chạy trong thư mục report/, cần trimesh và mujoco:  python dung_hinh_3d.py
Sinh: assets/hinh-bung.png, tay-kep-rang.png, khop-vai.png, de-ben-trong.png, hai-khuon.png, mo-hinh-thu-nho.png
"""
import os, tempfile
from pathlib import Path
import numpy as np
import trimesh, mujoco
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE / "assets"
STL = HERE.parent / "cad/stl"
canh = trimesh.load(HERE.parent / "cad/manual/open_arm_5dof_manual.glb")
R = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])       # Y lên → Z lên
TIM, TRANG, DEN, BAC, VANG, XANH = (.40, .25, .72, 1), (.90, .91, .93, 1), (.13, .14, .16, 1), (.72, .74, .78, 1), (.82, .66, .30, 1), (.10, .22, .78, 1)
MAU = {"uno": (.02, .45, .52, 1), "uno__1": BAC, "uno__2": DEN, "shield": (.08, .25, .62, 1), "servo_J5": (.25, .22, .2, 1), "servo_J6": (.25, .22, .2, 1),
       "servo_J5__1": BAC, "servo_J6__1": BAC, "horn_J5": (.2, .2, .22, 1)}
for n in ("p01_base_tower", "p01_base_deck", "p03_upper_arm_joint2"): MAU[n] = TIM
MAU["p02_turret_joint1"] = (.78, .60, .42, 1); MAU["p09_tc_spur_gear"] = VANG
MAU["p10_tc_finger_a"] = MAU["p10_tc_finger_b"] = XANH


def lay(n):
    T, g = canh.graph[n]; m = canh.geometry[g].copy(); m.apply_transform(T); m.apply_transform(R); m.apply_scale(1000)
    c = MAU.get(n) or (TRANG if n.startswith("p") else BAC if n.startswith("horn") else DEN)
    return m, c


def ve(vat, w, h, nhin, az, el, rong, ten=None):
    """vat: [(lưới mm, màu)]; camera góc hẹp (gần như trực giao), `rong` = số mm theo chiều cao ảnh."""
    with tempfile.TemporaryDirectory() as t:
        a = g = ""
        for i, (m, c) in enumerate(vat):
            m.export(f"{t}/{i}.stl"); a += f'<mesh name="m{i}" file="{i}.stl" inertia="shell"/>'
            g += f'<geom type="mesh" mesh="m{i}" rgba="{" ".join(map(str, c))}"/>'
        # MuJoCo dời gốc lưới về trọng tâm nhưng tự bù lại vị trí nên đặt pos = 0 là đúng chỗ
        xml = f'''<mujoco><compiler meshdir="{t}"/><statistic extent="300" center="0 0 0"/><visual><global fovy="6" offwidth="{w}" offheight="{h}"/>
<quality shadowsize="0" offsamples="8"/><map znear="0.01" zfar="60"/><headlight ambient=".42 .42 .42" diffuse=".5 .5 .5" specular=".12 .12 .12"/></visual>
<asset><texture type="skybox" builtin="flat" rgb1="1 1 1" rgb2="1 1 1" width="8" height="8"/>{a}</asset>
<worldbody><light directional="true" dir=".5 .6 -1" diffuse=".35 .35 .35" specular="0 0 0" castshadow="false"/>{g}</worldbody></mujoco>'''
        m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m); mujoco.mj_forward(m, d)
        r = mujoco.Renderer(m, h, w); c = mujoco.MjvCamera(); c.lookat[:] = nhin; c.distance = rong / 2 / np.tan(np.radians(3)); c.azimuth = az; c.elevation = el
        r.update_scene(d, c); im = Image.fromarray(r.render().copy()); r.close()
    if ten: im.save(OUT / ten, optimize=True); print("saved", ten, im.size)
    return im


def nhom(ns, dz=0., **k):
    o = []
    for n in ns:
        m, c = lay(n); m.apply_translation([k.get("dx", 0), k.get("dy", 0), dz]); o.append((m, c))
    return o


def cat_trang(im, le=16):
    a = np.array(im.convert("L")) < 250; y, x = np.where(a)
    return im.crop((max(x.min() - le, 0), max(y.min() - le, 0), min(x.max() + le, im.width), min(y.max() + le, im.height)))


# --- 1. Hình bung: các chi tiết xếp dọc trục theo đúng thứ tự lắp -----------------------------------
HANG = [
    [["p01_base_tower"], ["uno", "uno__1", "uno__2", "shield"], ["p01_base_deck"], ["servo_J1"], ["horn_J1"], ["p02_turret_joint1"], ["servo_J2"], ["horn_J2"], ["p03_upper_arm_joint2"]],
    [["servo_J3"], ["horn_J3"], ["p04_forearm_joint3"], ["servo_J4"], ["horn_J4"], ["p05_wrist_pitch_joint4"], ["servo_J5", "servo_J5__1"], ["horn_J5"], ["p06_wrist_roll_adapter"],
     ["p07_tc_base_plate"], ["servo_J6", "servo_J6__1"], ["p09_tc_spur_gear"], ["p08_tc_rail_base"], ["p10_tc_finger_a", "p10_tc_finger_b"]],
]


def hinh_bung():
    from PIL import ImageDraw, ImageFont
    f = ImageFont.truetype("arialbd.ttf", 34); o = []; so_ = 0
    xoay = trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0])        # trục đứng → nằm ngang
    for hang in HANG:
        vat, x, tam = [], 0., []
        for ns in hang:
            g = nhom(ns); b = np.array([m.bounds for m, _ in g]); lo, hi = b[:, 0].min(0), b[:, 1].max(0); c = (lo + hi) / 2
            nghieng = trimesh.transformations.rotation_matrix(np.radians(-32), [0, 0, 1])
            for m, _ in g:
                m.apply_translation(-c); m.apply_transform(xoay); m.apply_transform(nghieng)
            b = np.array([m.bounds for m, _ in g]); lo, hi = b[:, 0].min(0), b[:, 1].max(0)
            for m, col in g: m.apply_translation([x - lo[0], 0, 0]); vat.append((m, col))
            tam.append((x + (hi[0] - lo[0]) / 2, lo[2], hi[2])); x += hi[0] - lo[0] + 13
        L = x - 13; w, h = 2600, 640; mm = L * h / w * 1.02
        im = ve(vat, w, h, (L / 2, 0, 0), 90, -22, mm); d = ImageDraw.Draw(im); a = np.array(im.convert("L")) < 250
        for cx, _, _ in tam:
            so_ += 1; px = w / 2 + (cx - L / 2) * h / mm; cot = a[:, max(int(px) - 14, 0):int(px) + 14]; y = np.where(cot.any(1))[0]
            y0 = max((y.min() if len(y) else 200) - 40, 26)
            d.ellipse((px - 25, y0 - 25, px + 25, y0 + 25), fill="#0f2a4a"); d.text((px, y0), str(so_), font=f, fill="white", anchor="mm")
        k = np.where((np.array(im.convert("L")) < 250).any(1))[0]; o.append(im.crop((0, max(k.min() - 8, 0), w, min(k.max() + 14, h))))
    r = Image.new("RGB", (2600, sum(i.height for i in o) + 20), "white"); y = 0
    for i in o: r.paste(i, (0, y)); y += i.height + 20
    r.save(OUT / "hinh-bung.png", optimize=True); print("saved hinh-bung.png", r.size)


def ghep(ims, ten, khoang=50):
    h = max(i.height for i in ims); r = Image.new("RGB", (sum(i.width for i in ims) + khoang * (len(ims) - 1), h), "white"); x = 0
    for i in ims: r.paste(i, (x, (h - i.height) // 2)); x += i.width + khoang
    r.save(OUT / ten, optimize=True); print("saved", ten, r.size)


def tay_kep():
    g = nhom(["p09_tc_spur_gear", "servo_J6", "servo_J6__1"]); a, ca = lay("p10_tc_finger_a"); b, cb = lay("p10_tc_finger_b")
    print("ngón a", a.bounds.round(1).tolist(), "ngón b", b.bounds.round(1).tolist(), "răng", g[0][0].bounds.round(1).tolist())
    c = (g[0][0].bounds[0] + g[0][0].bounds[1]) / 2; o = []
    for mo in (0, -17):                     # mô hình gốc: mở hết 45 mm; dời 17 mm mỗi ngón: khép còn 12 mm
        s = np.sign(a.bounds.mean(0)[0] - b.bounds.mean(0)[0]); A, B = a.copy(), b.copy(); A.apply_translation([s * mo, 0, 0]); B.apply_translation([-s * mo, 0, 0])
        o.append(cat_trang(ve([(A, ca), (B, cb)] + [(m.copy(), k) for m, k in g], 1400, 1000, (c[0], c[1], c[2] + 5), 55, -28, 95)))
    ghep(o, "tay-kep-rang.png", 120)


def khop_vai():
    t = nhom(["p02_turret_joint1"]); s = nhom(["servo_J2"]); h = nhom(["horn_J2"]); u = nhom(["p03_upper_arm_joint2"])
    v = nhom([n for n in canh.graph.nodes_geometry if n.startswith("s_J2_horn")]); mo = [(u[0][0], (*TIM[:3], .32))]
    c = h[0][0].bounds.mean(0)
    ghep([cat_trang(ve(t + s + h + v, 1200, 1100, (c[0], 0, c[2] - 8), 60, -18, 150)), cat_trang(ve(t + s + h + v + mo, 1200, 1100, (c[0], 0, c[2] + 40), 60, -18, 260))], "khop-vai.png", 160)


def de():
    t, _ = lay("p01_base_tower"); e = nhom(["uno", "uno__1", "uno__2", "shield"])
    ghep([cat_trang(ve([(t, TIM)], 1200, 900, (0, 0, 42), 60, -25, 175)), cat_trang(ve(e + [(t, (*TIM[:3], .30))], 1200, 900, (0, 0, 42), 60, -25, 175))], "de-ben-trong.png", 140)


def mini():
    c = trimesh.load(STL / "mini_model/assembly_mini_model_home.glb"); v = []
    for n in c.graph.nodes_geometry:
        T, g = c.graph[n]; m = c.geometry[g].copy(); m.apply_transform(T); k = getattr(getattr(m.visual, "material", None), "baseColorFactor", None)
        v.append((m, tuple(np.array(k if k is not None else [150, 150, 160, 255]) / 255.)))
    b = np.array([m.bounds for m, _ in v]); lo, hi = b[:, 0].min(0), b[:, 1].max(0); print("mini", len(v), (hi - lo).round(3))
    k = 1000 if (hi - lo).max() < 5 else 1
    for m, _ in v:
        m.apply_translation(-(lo + hi) / 2); m.apply_scale(k)
        if (hi - lo)[1] > (hi - lo)[2]: m.apply_transform(R)
    cat_trang(ve(v, 1100, 1300, (0, 0, 0), 60, -20, (hi - lo).max() * k * 1.35)).save(OUT / "mo-hinh-thu-nho.png")


def khuon():
    o = []
    for f in ("shape_sorter_tray.stl", "khuon_2_dich.stl"):
        m = trimesh.load(STL / f); m.apply_translation(-m.bounds.mean(0)); print(f, m.extents.round(1))
        o.append(cat_trang(ve([(m, (.30, .42, .88, 1))], 1500, 700, (0, 0, 0), 75, -50, 125)))
    ghep(o, "hai-khuon.png", 70)


if __name__ == "__main__":
    hinh_bung(); tay_kep(); khop_vai(); de(); khuon(); mini()
