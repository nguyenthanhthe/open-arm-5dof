"""Mô phỏng gắp 5 vật đặt tự do trên bàn, thả vào khuôn đích cad/stl/khuon_2_dich.stl với lỗ đúng kích thước.

Khác run_mujoco_demo.py: thành lỗ và miệng vát dựng đúng theo generate_two_trays.py (khe 1,0 mm, vát 45° sâu 2 mm),
vật va chạm bằng chính hình của nó, vật nằm xoay bất kỳ và được xoay cho khớp ô, ma sát nhựa 0,2, hai ngón nối
nhau như bánh răng - thanh răng. Mỗi lượt cộng sai số ngẫu nhiên vào vị trí và góc lúc gắp và lúc thả.

  python sim/mujoco/build_mujoco_scene.py          (một lần, tạo build/)
  python sim/mujoco/sim_khuon_dich.py --thu 30     thử 30 lượt cho mỗi mức sai số, ghi ket_qua_khuon_dich.json
  python sim/mujoco/sim_khuon_dich.py --hinh       một lượt có hình: khuon_dich_5vat.png và .mp4
"""
from __future__ import annotations
import argparse, json, math, re, subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import mujoco

DAY = Path(__file__).resolve().parent
BUILD, STL = DAY / "build", DAY.parents[1] / "cad/stl"
H2, L1, L2, Y_OFF, L_TIP = .128, .120, .087, .0169, .1179
PAD = .0125                      # nửa chiều cao má kẹp
MU = .2                          # ma sát nhựa - nhựa (giả định, như mục lực kẹp của báo cáo)
EP = 4.2                         # N, lực ép tối đa mỗi ngón
KHUON_X, SAN, CAO = .175, 6., 22.
KHAY = {"moi": ("khuon_2_dich.stl", 1.0, 2.0, 18.5), "goc": ("shape_sorter_tray.stl", .55, 0., 18.0)}  # tệp, khe, vát, bán kính ô trứng
J5 = (math.radians(-28), math.radians(115))


def da_giac(n, apothem, goc=0.):
    r = apothem / math.cos(math.pi / n)
    return np.array([(r * math.cos(goc + 2 * math.pi * i / n), r * math.sin(goc + 2 * math.pi * i / n)) for i in range(n)])


C6, C3 = math.cos(math.pi / 6), .5
# tên, chỗ trên khuôn (mm), (số cạnh, bán kính nội tiếp, góc đầu), chu kỳ đối xứng, hướng kẹp so với vật, cao tâm kẹp, độ mở lúc ép, màu
VAT_THU = [
    ("tru", -82, (48, 10.75, 0), 0, 0, 36, 18, "0.14 0.56 0.88 1"),
    ("vuong", -41, (4, 10.75, math.pi / 4), 90, 0, 36, 18, "0.52 0.25 0.78 1"),
    ("luc_giac", 0, (6, 11.65 * C6, 0), 60, 90, 36, 17, "0.16 0.68 0.44 1"),
    ("tam_giac", 41, (3, 12.7 * C3, math.pi / 2), 120, 90, 36, 15, "0.92 0.50 0.14 1"),
    ("trung", 82, None, 0, 0, 25.5, 28, "0.96 0.89 0.76 1"),
]
TEN = [v[0] for v in VAT_THU]
CHO_DAT = {"tru": (.165, -95), "vuong": (.172, -68), "luc_giac": (.172, 62), "tam_giac": (.165, 88), "trung": (.165, 114)}  # R (m), góc quanh đế


def thanh_lo(P, x0, vat, day=5.0):
    """Mỗi cạnh lỗ là một khối lồi có mặt trong thẳng đứng và miệng vát 45°; ghép lại đúng bằng lỗ trong STL."""
    n, ra = len(P), []
    e = np.roll(P, -1, 0) - P; e /= np.linalg.norm(e, axis=1)[:, None]
    nn = np.stack([e[:, 1], -e[:, 0]], 1)                       # pháp tuyến ngoài của cạnh i
    m = nn + np.roll(nn, 1, 0); m /= (m * nn).sum(1)[:, None]   # hướng dời của đỉnh i khi lỗ nở ra
    mc = [(0, SAN - 1), (0, CAO - vat), (vat, CAO), (day, CAO), (day, SAN - 1)]
    for i in range(n):
        j = (i + 1) % n
        ra.append(np.array([[*(P[k] + d * m[k] + [x0, 0]), z] for k in (i, j) for d, z in mc]) / 1e3)
    return ra


def so(v): return " ".join(f"{x:.6f}" for x in np.ravel(v))


# Ống kính A03s trên bàn thử, ước lượng từ khung hình ngày 25/12/2026 (khuôn và nóc đế làm mốc): phía trước đế, nhìn ngược về đế.
# Chỉ để hiển thị, không ảnh hưởng va chạm. Giá đỡ theo thiết kế cũ ở chân số 4 không còn dùng nên bỏ khỏi cảnh.
ONG_KINH, NHIN = np.array([.155, .050, .408]), np.array([.066, .031, 0.])


def dien_thoai():
    z = ONG_KINH - NHIN; z /= np.linalg.norm(z); x = np.cross([-1., 0, 0], z); x /= np.linalg.norm(x); y = np.cross(z, x)
    c = ONG_KINH + .066 * x + .026 * y + .006 * z; truc = so([*x, *y])
    return (f'<camera name="a03s_that" pos="{so(ONG_KINH)}" xyaxes="{truc}" fovy="42.8"/>'
            f'<body name="a03s" pos="{so(c)}" xyaxes="{truc}"><geom type="box" size="0.0821 0.03795 0.00455" rgba="0.09 0.10 0.13 1" contype="0" conaffinity="0"/>'
            '<geom type="box" pos="0 0 0.0047" size="0.075 0.034 0.0003" rgba="0.10 0.30 0.50 1" contype="0" conaffinity="0"/></body>')


def dung_canh(khay="moi") -> str:
    tep, khe, vat, r_trung = KHAY[khay]
    x = (BUILD / "open_arm_5dof_scene.xml").read_text(encoding="utf-8")
    x = x[:x.index("    <!-- BLACK 3D-PRINTED")] + "@@\n" + x[x.index("  </worldbody>"):]
    x = re.sub(r'\s*<mesh name="(block_|shape_)[^\n]*', "", x)
    x = re.sub(r'(<geom name="pad_[ab]"[^\n]*friction=")[^"]*', rf"\g<1>{MU} 0.005 0.0001", x)
    x = re.sub(r'<body name="(turret|upper|forearm|wrist|hand|finger_a|finger_b)"', r'\g<0> gravcomp="1"', x)  # tay thật đã bù võng khi hiệu chỉnh
    x = re.sub(r'\s*<geom [^>]*mesh="pa03s_stand[^>]*/>', "", x); x = re.sub(r'\s*<camera name="a03s_cam"[^>]*/>', "", x)
    x = re.sub(r'<body name="galaxy_a03s".*?</body>', "", x, flags=re.S); x = re.sub(r'\s*<geom name="vision_zone"[^>]*/>', "", x)
    # MG90S 1,8 kgf.cm, bánh răng R 8,4 mm kéo hai thanh răng, hiệu suất 0,5 x 0,8: mỗi ngón ép tối đa khoảng 4,2 N
    x, n = re.subn(r'(name="act_J6[ab]" joint="J6_[ab]") kp="120" kv="8.0" forcerange="-12 12"', rf'\1 kp="2500" kv="25" forcerange="-{EP} {EP}"', x); assert n == 2
    luoi, than, thanh = ['<mesh name="khuon" file="%s" scale="0.001 0.001 0.001"/>' % (STL / tep).as_posix(),
                         '<mesh name="v_trung" file="%s" scale="0.001 0.001 0.001"/>' % (STL / "block_egg_flat_bottom.stl").as_posix()], [], []
    for ten, x0, hinh, *_, mau in VAT_THU:
        P = da_giac(*hinh) if hinh else None
        L = da_giac(hinh[0], hinh[1] + khe, hinh[2]) if hinh else da_giac(64, r_trung)
        for i, V in enumerate(thanh_lo(L, x0, vat)):
            luoi.append(f'<mesh name="t_{ten}_{i}" vertex="{so(V)}"/>')
            thanh.append(f'<geom type="mesh" mesh="t_{ten}_{i}" pos="0 0 0" rgba="0 0 0 0" friction="{MU} 0.005 0.0001" group="4"/>')
        if P is not None:
            luoi.append(f'<mesh name="v_{ten}" vertex="{so([[*p, z] for z in (-25, 25) for p in P] / np.float64(1e3))}"/>')
        than.append(f'<body name="{ten}" pos="0 0 1"><freejoint name="f_{ten}"/><geom name="g_{ten}" type="mesh" mesh="v_{ten}" rgba="{mau}" '
                    f'density="700" friction="{MU} 0.005 0.0001" condim="4" solref="0.004 1"/></body>')
    khuon = (f'<body name="khuon" pos="{KHUON_X} 0 0" euler="0 0 1.5707963"><geom type="mesh" mesh="khuon" pos="0 0 0" contype="0" conaffinity="0" rgba="0.20 0.27 0.75 1"/>'
             f'<geom type="box" pos="0 0 0.003" size="0.110 0.026 0.003" rgba="0 0 0 0" friction="{MU} 0.005 0.0001" group="4"/>' + "\n".join(thanh) + "</body>")
    x = x.replace("@@", dien_thoai() + khuon + "\n" + "\n".join(than)).replace("  </asset>", "\n".join(luoi) + "\n  </asset>")
    x = x.replace("</mujoco>", '<equality><joint joint1="J6_a" joint2="J6_b" polycoef="0 1 0 0 0" solref="0.004 1"/></equality>\n</mujoco>')
    p = BUILD / f"khuon_{khay}_scene.xml"; p.write_text(x, encoding="utf-8")
    return str(p)


def ik(x, y, z, yaw):
    """Bàn tay chúc thẳng; yaw = hướng đóng của hai ngón trên mặt bàn. Ngoài tầm với thì báo lỗi, không cắt bớt."""
    R = math.hypot(x, y); q1 = math.atan2(y, x) - math.asin(Y_OFF / R); r = math.sqrt(R * R - Y_OFF ** 2)
    dz = z + L_TIP - H2; d = math.hypot(r, dz)
    if d > L1 + L2 - 1e-4: raise ValueError(f"ngoài tầm với: R {R*1e3:.0f} mm, cao {z*1e3:.0f} mm")
    q3 = math.acos((d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2))
    q2 = math.atan2(r, dz) - math.atan2(L2 * math.sin(q3), L1 + L2 * math.cos(q3))
    # bàn tay chúc xuống (quay 180° quanh y): hướng ngón trên bàn = q1 + pi - ... ; J5 dương quay ngược chiều nhìn từ trên
    return np.array([q1, q2, q3, math.pi - q2 - q3, q1 - yaw])


def boc(a, chu_ky): return (a + chu_ky / 2) % chu_ky - chu_ky / 2


def chon_goc(v, psi, q1g, q1t):
    """Chọn mặt kẹp và cách xoay để J5 lúc gắp và lúc thả đều trong giới hạn firmware, xoay ít nhất."""
    _, _, _, ck, kep, *_ = v
    if not ck: psi, dich, buoc = 0., [0.], [math.radians(a) for a in range(0, 180, 15)]
    else: dich = [math.pi / 2 + math.radians(ck * k) - psi for k in range(-6, 7)]; buoc = [math.radians(kep + ck * k) for k in range(-3, 4)]
    tot = None
    for b in buoc:
        for lat in (0, math.pi):
            for d in dich:
                y0 = psi + b + lat; y1 = y0 + d; a, c = boc(q1g - y0, 2 * math.pi), boc(q1t - y1, 2 * math.pi)
                if J5[0] <= a <= J5[1] and J5[0] <= c <= J5[1]:
                    gia = abs(a - c) + .2 * max(abs(a), abs(c))
                    if tot is None or gia < tot[0]: tot = (gia, q1g - a, q1t - c)
    if tot is None: raise ValueError("không có góc J5 phù hợp")
    return tot[1], tot[2]


def bac5(u): return u ** 3 * (10 + u * (-15 + 6 * u))


_mo = {}


def mot_luot(xml, hat, s_mm=0., s_do=0., khung=None):
    rng = np.random.default_rng(hat); m = _mo.get(xml) or _mo.setdefault(xml, mujoco.MjModel.from_xml_path(xml)); d = mujoco.MjData(m)
    bid = {t: m.body(t).id for t in TEN}; nha = np.array([0., .1, 1.2, 1.0, 0.]); MO = .001
    d.qpos[:5] = d.ctrl[:5] = nha; d.qpos[5:7] = d.ctrl[5:7] = MO
    psi = {}
    for t in TEN:
        R, g = CHO_DAT[t]; g = math.radians(g + rng.uniform(-3, 3)); psi[t] = rng.uniform(-math.pi, math.pi)
        a = m.joint("f_" + t).qposadr[0]; z = .0255 if t != "trung" else .0005
        if t == "trung": z += -float(m.mesh_vert[m.mesh("v_trung").vertadr[0]:][:m.mesh("v_trung").vertnum[0], 2].min())
        d.qpos[a:a + 7] = [R * math.cos(g), R * math.sin(g), z, math.cos(psi[t] / 2), 0, 0, math.sin(psi[t] / 2)]
    mujoco.mj_forward(m, d); q, g = nha.copy(), MO

    def di(tg, Q, G, chu=""):
        nonlocal q, g; n = int(round(tg / m.opt.timestep))
        for k in range(n):
            u = bac5((k + 1) / n); d.ctrl[:5] = q + u * (Q - q); d.ctrl[5:7] = g + u * (G - g); mujoco.mj_step(m, d)
            if khung and k % 17 == 0: khung(m, d, chu)
        q, g = Q.copy(), G

    di(.4, nha, MO, "Chup hinh"); kq = {}
    for v in VAT_THU:
        t, x0, *_, cao, mo, _ = v; p = d.xpos[bid[t]][:2].copy(); R_ = d.xmat[bid[t]]; ps = math.atan2(R_[3], R_[0])
        lo = np.array([KHUON_X, x0 / 1e3]); sai = lambda s, n=2: rng.normal(0, s, n) if s else np.zeros(n)
        pg, pt = p + sai(s_mm / 1e3), lo + sai(s_mm / 1e3); e0, e1 = sai(math.radians(s_do))
        yg, yt = chon_goc(v, ps + e0, *(math.atan2(a[1], a[0]) - math.asin(Y_OFF / np.hypot(*a)) for a in (pg, pt)))
        # tam giác: má kẹp ép một mặt và cạnh đối diện, tâm hai má cách trọng tâm vật 3,2 mm về phía cạnh
        if t == "tam_giac":
            w = min((ps + math.pi / 2 + k * 2 * math.pi / 3 for k in range(3)), key=lambda a: abs(math.sin(a - yg))); r3 = .003175
            pg = pg + r3 * np.array([math.cos(w), math.sin(w)]); w1 = w + (yt - yg); pt = pt + r3 * np.array([math.cos(w1), math.sin(w1)])
        yt += e1; ep = (45.85 - mo) / 2e3; hz = cao / 1e3
        tr = lambda a, R: a * R / np.hypot(*a)                    # điểm cùng hướng, gần đế hơn: đường chuyển cao, tránh vật đã đặt
        tha = hz + .0075 if t != "trung" else .0365
        for tg, Q, G, chu in [(.9, ik(*pg, .100, yg), MO, "Toi vat"), (.7, ik(*pg, hz, yg), MO, "Ha xuong"), (.5, ik(*pg, hz, yg), ep, "Kep"),
                              (.7, ik(*tr(pg, .150), hz + .066, yg), ep, "Nhac"), (1.1, ik(*tr(pt, .145), hz + .066, yt), ep, "Chuyen"),
                              (.7, ik(*pt, hz + .024, yt), ep, "Tren o"), (1.0, ik(*pt, tha, yt), ep, "Dua vao o"), (.4, ik(*pt, tha, yt), MO, "Mo kep"),
                              (.6, ik(*tr(pt, .165), .095, yt), MO, "Rut len")]: di(tg, Q, G, f"{t}: {chu}")
        mujoco.mj_step(m, d)
    di(.8, nha, MO, "Xong")
    for v in VAT_THU:
        t, x0 = v[0], v[1]; X, R = d.xpos[bid[t]], d.xmat[bid[t]].reshape(3, 3)
        gid = m.geom("g_" + t).id; k = m.geom_dataid[gid]; V = m.mesh_vert[m.mesh_vertadr[k]:m.mesh_vertadr[k] + m.mesh_vertnum[k]]
        day = float((V @ d.geom_xmat[gid].reshape(3, 3).T + d.geom_xpos[gid])[:, 2].min()) * 1e3
        lech = math.hypot(X[0] - KHUON_X, X[1] - x0 / 1e3) * 1e3
        # lọt: đáy vật chạm đáy ô (cao 6 mm), đứng thẳng, nằm đúng ô của mình
        kq[t] = dict(lot=bool(day < SAN + 1.0 and R[2, 2] > .985 and lech < 4), day=round(day, 1), lech=round(lech, 1), nghieng=round(math.degrees(math.acos(min(1, R[2, 2]))), 1))
    return kq, d.time


MUC = [(0., 0.), (.5, 1.), (1., 2.), (1.5, 3.)]      # độ lệch chuẩn: mm mỗi trục, độ


def _chay(a):
    try: return mot_luot(*a)[0]
    except ValueError as e: return str(e)


def hinh(xml, hat):
    """Video 1280 x 720 và lưới 6 khung hình của một lượt không sai số."""
    from PIL import Image, ImageDraw, ImageFont
    m = _mo.setdefault(xml, mujoco.MjModel.from_xml_path(xml)); r = mujoco.Renderer(m, 720, 1280); chu_f = ImageFont.truetype("arial.ttf", 34)
    cam = mujoco.MjvCamera(); cam.lookat[:] = [.07, .02, .19]; cam.distance = .82; cam.azimuth = 200; cam.elevation = -22
    m.light_diffuse[:] *= .55; m.vis.headlight.ambient[:] = .38
    opt = mujoco.MjvOption(); opt.geomgroup[4] = 0; anh = []
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720", "-r", "30", "-i", "-", "-c:v", "libx264",
                           "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(DAY / "khuon_dich_5vat.mp4")], stdin=subprocess.PIPE)
    def khung(m, d, chu):
        r.update_scene(d, cam, opt); a = r.render().copy(); ff.stdin.write(a.tobytes()); anh.append((chu, a))
    d0 = []
    def khung0(m, d, chu):
        if not d0: r.update_scene(d, "a03s_that", opt); d0.append(1); Image.fromarray(r.render()).save(BUILD / "goc_a03s.png")
        khung(m, d, chu)
    kq, _ = mot_luot(xml, hat, khung=khung0); ff.stdin.close(); ff.wait()
    lay = [("Chup hinh", "Trước khi gắp")] + [(f"{t}: Dua vao o", n) for t, n in zip(TEN, ("Khối trụ", "Khối vuông", "Lục giác", "Tam giác", "Trứng"))]
    lay = lay[:5] + [("Xong", "Cả 5 vật đã vào ô")]
    luoi = Image.new("RGB", (640 * 3, 576 * 2))
    for i, (khoa, nhan) in enumerate(lay):
        im = Image.fromarray([a for c, a in anh if c == khoa][-1]).crop((200, 0, 1000, 720)); ve = ImageDraw.Draw(im)
        ve.rectangle((0, 0, 48 + ve.textlength(nhan, chu_f), 62), fill="white"); ve.text((24, 12), nhan, font=chu_f, fill=(20, 30, 50)); luoi.paste(im.resize((640, 576), 1), (i % 3 * 640, i // 3 * 576))
    luoi.save(DAY / "khuon_dich_5vat.png"); return kq


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--thu", type=int, default=0); ap.add_argument("--hinh", action="store_true"); ap.add_argument("--hat", type=int, default=1)
    a = ap.parse_args()
    if a.thu:
        xml = {k: dung_canh(k) for k in KHAY}; viec = [(k, mm, do, h) for k in KHAY for mm, do in MUC for h in range(1, a.thu + 1)]; bang = {}
        with ProcessPoolExecutor(8) as ex: kq = list(ex.map(_chay, [(xml[k], h, mm, do) for k, mm, do, h in viec], chunksize=2))
        for (k, mm, do, h), q in zip(viec, kq):
            b = bang.setdefault(f"{k} {mm} mm {do} do", dict(luot=0, du_5=0, loi=[], **{t: 0 for t in TEN})); b["luot"] += 1
            if isinstance(q, str): b["loi"].append(q); continue
            for t in TEN: b[t] += q[t]["lot"]
            b["du_5"] += all(q[t]["lot"] for t in TEN)
        (DAY / "ket_qua_khuon_dich.json").write_text(json.dumps(bang, ensure_ascii=False, indent=1), encoding="utf-8")
        for k, b in bang.items(): print(k, b)
    else:
        kq = hinh(dung_canh(), a.hat) if a.hinh else mot_luot(dung_canh(), a.hat)[0]
        for k, v in kq.items(): print(k, v)
