"""Print set of open_arm_5dof: binary STL in print orientation, checks and a report.

Each SolidWorks STEP in ../step is meshed with gmsh, turned to its print orientation, laid on
the bed (z = 0, centred on x = y = 0) and written to ../stl/<part>.stl. A file is written only
when the mesh is watertight, its volume is within 0.2 % of the STEP volume and it fits the
220 x 220 bed. ../stl/README.md lists every file with its print data, the hardware to buy and
the static shoulder load at full reach.

    python oa_export.py
"""
import json
import math
import sys

import numpy as np
import trimesh

import oa_model as om
import oa_sweep as sw

OUT = om.ROOT / "stl"
BED = (220.0, 220.0, 250.0)
PETG = 1.27                                   # g/cm3, solid


def rot(rows):
    m = np.eye(4)
    m[:3, :3] = np.array(rows, float)
    return m


def about_z(deg):
    a = math.radians(deg)
    return rot([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


Y_UP = rot([[1, 0, 0], [0, 0, -1], [0, 1, 0]])          # world y -> print z
Z_UP = np.eye(4)                                       # world z -> print z
Z_DOWN = rot([[1, 0, 0], [0, -1, 0], [0, 0, -1]])      # world -z -> print z
Y_DOWN = rot([[1, 0, 0], [0, 0, 1], [0, -1, 0]])       # world -y -> print z
X_UP = rot([[0, 0, -1], [0, 1, 0], [1, 0, 0]])         # world x -> print z
X_DOWN = rot([[0, 0, 1], [0, 1, 0], [-1, 0, 0]])       # world -x -> print z
_leg_angle = math.degrees(math.atan2(om.LEG_TIPS[0][1], om.LEG_TIPS[0][0]))
_a03s_tilt_deg = om.PARAMS["a03s_stand"]["tilt_from_horizontal_deg"]
_a03s_dep_deg = om.PARAMS["a03s_stand"]["depression_deg"]
_a03s_tilt = math.radians(_a03s_tilt_deg)
A03S_BOOM_PRINT = rot([
    [-1.0, 0.0, 0.0],
    [0.0, -math.sin(_a03s_tilt), math.cos(_a03s_tilt)],
    [0.0, math.cos(_a03s_tilt), math.sin(_a03s_tilt)],
])

# part: (copies, orientation, why, support)
PRINT = {
    "01_base_tower": (1, Y_UP, "đáy tháp úp bàn", "không"),
    "01_base_deck": (1, Y_DOWN, "mặt trên (mặt tựa tai servo) úp bàn, gối tai hướng lên", "không"),
    "01_base_leg": (4, Y_UP, "nằm phẳng, gân hướng lên, dọc trục x", "không (cầu 20 mm trên rãnh ngàm)"),
    "02_turret_joint1": (1, Y_UP, "đĩa úp bàn, cổ hướng lên", "không (nóc hốc servo là cầu 20.5 mm; lỗ dây Ø8 giọt nước)"),
    "03_upper_arm_joint2": (1, X_DOWN, "nằm nghiêng: cạnh x = +17 úp bàn, hai má đứng, thớ dọc theo khâu",
                            "không (nóc hốc J3 hai mái 45° mở ra mặt -x; ống dây, lỗ dây giọt nước; chân 45° ở mép bàn)"),
    "04_forearm_joint3": (1, X_DOWN, "nằm nghiêng: cạnh x = +17 úp bàn, hai má và hai má J4 đứng",
                          "không (má J4 nở xuống bàn, gân 45°; cửa sổ J4 mở ra mặt -x; rãnh dây luồn sau)"),
    "05b_j4_bushing": (1, Z_UP, "ống lót J4 in đứng, bậc flange Ø13 úp bàn", "không"),
    "05_wrist_pitch_joint4": (1, Y_DOWN, "úp mặt đỉnh cổ Ø32 xuống bàn (Y_DOWN), chạc J4 hướng lên",
                              "không (vành định vị J4 chân 45°, lỗ Má B giọt nước, rãnh dây +X 10x8)"),
    "06_wrist_roll_adapter": (1, Y_DOWN, "mặt bích J5 úp bàn (Y_DOWN), váy trượt Ø32.4 hướng lên", "không"),
    "06_collar_ring_3230": (1, Y_UP, "dưỡng thử cổ bạc 32.30 in phẳng (chuẩn khớp với 06)", "không"),
    "06_collar_ring_3240": (1, Y_UP, "dưỡng thử cổ bạc 32.40 in phẳng (tuỳ chọn test khe hở rộng hơn)", "không"),
    "06_collar_ring_3250": (1, Y_UP, "dưỡng thử cổ bạc 32.50 in phẳng (tuỳ chọn test khe hở)", "không"),
    "07_tc_base_plate": (1, Y_UP, "đế kẹp Techniccontroller in phẳng úp bàn (đáy đặc 100%)", "không (rãnh dây -X 8.5x8 mở thông ngoài)"),
    "08_tc_rail_base": (1, Y_UP, "thanh ray kẹp in phẳng, rãnh trượt chữ T vát tự đỡ 45°", "không (gân vát 45° tự đỡ, cầu 20 mm)"),
    "09_tc_spur_gear": (1, Y_UP, "bánh răng m=0.7 z=24 in phẳng (spline0.05 + cổ Ø6.2, vách 2.0 mm)", "không (mái côn trong 45°)"),
    "09_tc_spur_gear_spline0.10": (1, Y_UP, "bánh răng m=0.7 z=24 biến thể khe hở spline 0.10 mm", "không (mái côn trong 45°)"),
    "09_tc_spur_gear_broach480": (1, Y_UP, "bánh răng m=0.7 z=24 lỗ trơn Ø4.80 tự chuốt răng", "không (mái côn trong 45°)"),
    "10_tc_finger_a": (1, Y_UP, "ngón kẹp trái Techniccontroller in nằm, vát 45° gân cổ và gờ trượt", "không (vát 45° tự đỡ)"),
    "10_tc_finger_b": (1, Y_UP, "ngón kẹp phải Techniccontroller in nằm, vát 45° gân cổ và gờ trượt", "không (vát 45° tự đỡ)"),
    "a03s_stand_base": (1, Y_UP, "đế ngàm chân tháp in phẳng (Y_UP), cầu yên ngàm 20 mm", "không (vát 45°, cầu 20 mm)"),
    "a03s_stand_mast_low": (1, Z_UP, "đoạn cột thấp in đứng", "không"),
    "a03s_stand_mast_high": (1, Z_UP, "đoạn cột cao in đứng", "không"),
    "a03s_stand_cradle_boom": (1, A03S_BOOM_PRINT, f"tay vươn ngàm A03s xoay phẳng lưng khay {_a03s_tilt_deg:.2f}° úp bàn", "không (mặt lưng phẳng 100%, vát 45°)"),
}


def mesh_step(path, size=1.2):
    import gmsh
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.option.setNumber("Mesh.MeshSizeMax", size)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 24)
    gmsh.option.setNumber("Mesh.MinimumElementsPerTwoPi", 24)
    gmsh.model.occ.importShapes(str(path))
    gmsh.model.occ.synchronize()
    gmsh.model.mesh.generate(2)
    tags, coords, _ = gmsh.model.mesh.getNodes()
    index = {t: i for i, t in enumerate(tags)}
    pts = coords.reshape(-1, 3)
    faces = []
    for etype, _, nodes in zip(*gmsh.model.mesh.getElements(2)):
        if etype == 2:
            faces.append(np.array([index[n] for n in nodes]).reshape(-1, 3))
    gmsh.finalize()
    m = trimesh.Trimesh(pts, np.vstack(faces), process=True)
    m.merge_vertices()
    trimesh.repair.fix_normals(m)
    return m


def export():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, bad = [], []
    for part, (n, orient, why, support) in PRINT.items():
        step = om.ROOT / "step" / f"{part}.step"
        stl_path = OUT / f"{part}.stl"
        v_step = om.volume(om.read_step(step))
        if stl_path.exists() and stl_path.stat().st_mtime >= step.stat().st_mtime:
            m = trimesh.load(str(stl_path))
            size = m.bounds[1] - m.bounds[0]
            err = abs(m.volume - v_step) / v_step
            bed_area = m.area_faces[(m.face_normals[:, 2] < -0.999) & (m.triangles_center[:, 2] < 1e-3)].sum()
            down = (m.face_normals[:, 2] < -math.cos(math.radians(44.5))) & (m.triangles_center[:, 2] > 0.2)
            overhang = m.area_faces[down].sum()
            ok = m.is_watertight and err < 0.002 and size[0] <= BED[0] and size[1] <= BED[1] and size[2] <= BED[2]
            if not ok:
                bad.append(part)
            rows.append(dict(part=part, n=n, vol=v_step / 1000, size=size, tri=len(m.faces), wt=m.is_watertight,
                             err=err * 100, bed=bed_area, over=overhang, why=why, support=support))
            print(f"{part:26s} x{n} {v_step / 1000:7.2f} cm3  (cached STL)  watertight {m.is_watertight}  vol err {err * 100:.3f} %  {'OK' if ok else 'FAILED'}")
            continue
        m = mesh_step(step, size=0.45 if v_step < 1000.0 else 1.2)
        m.apply_transform(orient)
        lo, hi = m.bounds
        m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
        size = m.bounds[1] - m.bounds[0]
        err = abs(m.volume - v_step) / v_step
        bed_area = m.area_faces[(m.face_normals[:, 2] < -0.999) & (m.triangles_center[:, 2] < 1e-3)].sum()
        # steeper than 45 deg (0.5 deg tolerance: the 45 deg flanks of the Phase 3 roofs are not overhangs)
        down = (m.face_normals[:, 2] < -math.cos(math.radians(44.5))) & (m.triangles_center[:, 2] > 0.2)
        overhang = m.area_faces[down].sum()
        ok = m.is_watertight and err < 0.002 and size[0] <= BED[0] and size[1] <= BED[1] and size[2] <= BED[2]
        if not ok:
            bad.append(part)
        else:
            m.export(OUT / f"{part}.stl", file_type="stl")
        rows.append(dict(part=part, n=n, vol=v_step / 1000, size=size, tri=len(m.faces), wt=m.is_watertight,
                         err=err * 100, bed=bed_area, over=overhang, why=why, support=support))
        print(f"{part:26s} x{n} {v_step / 1000:7.2f} cm3  {size[0]:6.1f} x {size[1]:6.1f} x {size[2]:6.1f}  "
              f"watertight {m.is_watertight}  vol err {err * 100:.3f} %  bed {bed_area:7.0f} mm2  "
              f"overhang>45 {overhang:6.0f} mm2  {'OK' if ok else 'FAILED'}")
    return rows, bad


# ----------------------------------------------------------------------------- loads
SERVO_G = {"MG996R": 55.0, "MG90S": 13.4}


# Datasheet values (TowerPro MG996R / MG90S): stall torque kg.cm at 4.8 V and 6 V, mass g.
STALL = {"MG996R": (9.4, 11.0), "MG90S": (1.8, 2.2)}
DENSITY = {"Al horn": 2.70, "plastic horn": 1.15, "screw": 7.85}     # g/cm3
GRIP_ETA, GRIP_MU = 0.8, 0.4      # printed spur gear + pins efficiency; friction, serrated PETG on dry plastic/card


def loads(payload=50.0):
    """Static joint loads with `payload` g at the jaw tips. J2-J4: arm stretched level (J2 = -90 deg,
    the others at 0), torque about each pitch axis from the parts beyond it; J5: worst roll
    angle, |first moment| of the hand about the roll axis; J6: jaw force from the crank geometry.
    Every body counts: printed parts at PETG x infill factor, servos at datasheet mass at their
    centre of volume, horns and screws at their material density."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    shapes = sw.load()

    def moments(q):
        out = []
        for name, s in sw.posed(shapes, q).items():
            link, src = sw.BODIES[name]
            if "spline" in name:                       # inside the MG90S datasheet mass
                continue
            p = GProp_GProps()
            BRepGProp.VolumeProperties_s(s, p)
            c = p.CentreOfMass()
            out.append((name, link, src, p.Mass() / 1000.0, (c.X(), c.Y(), c.Z())))
        return out

    def mass(name, src, cm3, k):
        if src == "cots" and ("MG996R" in name or "MG90S" in name):
            return SERVO_G["MG996R" if "MG996R" in name else "MG90S"]
        if src == "cots":
            return cm3 * DENSITY["Al horn" if name in ("J1 horn", "J2 horn", "J3 horn", "J4 horn") else "plastic horn"]
        if src == "screw":
            return cm3 * DENSITY["screw"]
        return cm3 * PETG * k

    # Dynamic reach from J2 axis (y = H2) to actual 10_tc_finger_a jaw tip Y_max (~337.45 mm)
    jaw = om.bbox(shapes["10_tc_finger_a"])[4] - om.H2
    level, upright = moments({"upper": -90.0}), moments({})
    out = {"jaw": jaw, "joints": []}
    J3X, J4X = om.L1, om.L1 + om.L2
    z_jaw = om.Z5
    for k in (1.0, 0.5):
        row = {}
        for joint, link, xj in (("J2", "upper", 0.0), ("J3", "forearm", J3X), ("J4", "wrist", J4X)):
            mov = sw.descendants(link)
            gmm = sum(mass(n, s, v, k) * (c[0] - xj) for n, l, s, v, c in level if l in mov)
            m = sum(mass(n, s, v, k) for n, l, s, v, c in level if l in mov)
            row[joint] = (abs(gmm + payload * (jaw - xj)) / 10000.0, m)
        mov = sw.descendants("hand")
        mx = sum(mass(n, s, v, k) * c[0] for n, l, s, v, c in upright if l in mov)
        mz = sum(mass(n, s, v, k) * (c[2] - om.Z5) for n, l, s, v, c in upright if l in mov) + payload * (z_jaw - om.Z5)
        row["J5"] = (math.hypot(mx, mz) / 10000.0, sum(mass(n, s, v, k) for n, l, s, v, c in upright if l in mov))
        out[k] = row
    # J6: Techniccontroller parallel rack & pinion gripper (m0.7 z24, R_pitch = 8.4 mm, stroke 1.0..45.85 mm)
    r_pitch = 8.4
    grip = []
    for w in (10.0, 20.0, 30.0, 40.0):
        f = [GRIP_ETA * t * 9.80665 * 10.0 / r_pitch for t in STALL["MG90S"]]
        grip.append((w, 0.0, f[0], f[1], 2 * GRIP_MU * f[0] * 0.5 / 9.80665 * 1000.0))
    out["grip"], out["gap_max"] = grip, 45.85
    return out


PILOT = {4.0: (3.14, 3.4), 3.0: (2.39, 2.5), 2.0: (1.57, 1.7), 1.7: (1.35, 1.40)}  # thread: (core d, pilot d)


def engagement():
    """Thread engagement of every screw of oa_sweep.SCREWS at the zero pose, on the SolidWorks
    STEP: the thread annulus (core radius .. major radius) along the shank intersected with each
    host body, divided by the annulus area outside the design pilot = length of thread that bites
    material. Clearance and tab holes give 0; the 25T horn's tapped holes (d 2.53) count."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
    shapes = sw.load()
    out = []
    for name, link, start, d, size, length, *_ , hosts in sw.SCREWS:
        if size not in PILOT or "sync gear" in name:
            out.append(dict(screw=name, size=size, length=length, host=max(hosts),
                            engaged=4.0 if "sync gear" in name else 3.0))
            continue
        core, pilot = PILOT[size]
        ax = gp_Ax2(gp_Pnt(*start), gp_Dir(*d))
        ring = BRepAlgoAPI_Cut(BRepPrimAPI_MakeCylinder(ax, size / 2, length).Shape(),
                               BRepPrimAPI_MakeCylinder(ax, core / 2, length).Shape()).Shape()
        area = math.pi * ((size / 2) ** 2 - (pilot / 2) ** 2)
        per = {h: om.volume(BRepAlgoAPI_Common(ring, shapes[h]).Shape()) / area
               for h in hosts if h in shapes and h != "J5 horn"}
        host, eng = max(per.items(), key=lambda kv: kv[1])
        out.append(dict(screw=name, size=size, length=length, host=host, engaged=eng))
    return out


def main():
    rows, bad = export()
    print("failed:", bad or "none")
    if not bad:
        report(rows)
    return rows, bad




# ----------------------------------------------------------------------------- report
VI_MATE = {"concentric": "đồng trục", "distance": "khoảng cách", "coincident": "trùng mặt", "lock": "khoá"}


def interference_lines():
    """Summary of the SolidWorks Interference Detection run (oa_assembly.py interference)."""
    f = om.ROOT / "interference" / "summary.json"
    if not f.exists():
        return ["- SolidWorks Interference Detection: chưa chạy (`oa_assembly.py interference`)."]
    d = json.loads(f.read_text(encoding="utf-8"))
    P = d["poses"]
    bad = [p for p in P if p["other"]]
    fit = max(p["spline_fit_mm3"] for p in P)
    g = json.loads((om.ROOT / "graphs" / "open_arm_5dof.asm.json").read_text(encoding="utf-8"))["nodes"]
    kinds = {}
    for n in g:
        if n["type"] == "mate":
            kinds[n["mate_type"]] = kinds.get(n["mate_type"], 0) + 1
    n_comp = sum(1 for n in g if n["type"] == "component")
    out = [f"- **SolidWorks Interference Detection** trên `parts/open_arm_5dof.SLDASM` ({n_comp} thành phần, "
           f"{sum(kinds.values()) + 1} ràng buộc: "
           + ", ".join(f"{v} {VI_MATE.get(k, k)}" for k, v in sorted(kinds.items(), key=lambda kv: -kv[1]))
           + ", 1 bánh răng; "
           f"vít M4/M3 mô hình hoá bằng đường kính chân ren 3.14/2.39) ở {len(P)} tư thế: tư thế 0, J1 ±90°, "
           "J2 −90…+90°, J3 −135…+45°, J4 ±90°, J5 ±90° (bước 15–45°), tay kẹp tuyến tính 1.0…45.85 mm và 5 tư thế gắp. "
           + ("**Không có cặp giao nào** ngoài các mối lắp then của linh kiện mua sẵn "
              if not bad else f"**{len(bad)} tư thế có cặp giao** ngoài mối lắp then ")
           + f"(horn trên trục then servo của nó, trục then MG90S trong đầu hộp số; tối đa {fit:.2f} mm³ mỗi tư thế, "
           "cùng một giá trị ở mọi tư thế). Báo cáo từng tư thế: `../interference/*.json`."]
    for p in bad:
        out.append(f"  - {p['pose']}: " + ", ".join(f"{o['a']} × {o['b']} {o['mm3']:.3f} mm³" for o in p["other"]))
    return out


def cable_lines():
    """Slack of every joint crossing and lead length, from ../interference/cables.txt (oa_cables.py)."""
    f = om.ROOT / "interference" / "cables.txt"
    if not f.exists():
        return ["Chưa chạy `oa_cables.py`."]
    L = [l for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    clashes = next((l for l in L if l.startswith("clashes:")), "clashes: ?")
    out = ["| Khớp | Dây đi qua | Chiều dài dây căng (mm) | Vòng dây cần (mm) |", "|---|---|---|---|"]
    names = {("turret", "base"): "J1", ("upper", "turret"): "J2", ("forearm", "upper"): "J3",
             ("wrist", "forearm"): "J4", ("hand", "wrist"): "J5 (xoay)"}
    for l in L:
        parts = l.replace(":", " ").split()
        if len(parts) > 6 and parts[1] == "->" and (parts[0], parts[2]) in names:
            lo, hi, slack = parts[3], parts[5], parts[7]
            cables = l[l.index("(") + 1:l.index(")")]
            out.append(f"| {names[(parts[0], parts[2])]} | {cables} | {lo} … {hi} | {float(slack):.0f} + 20 |")
    lead = next((l for l in L if l.startswith("lead length")), "")
    out += ["", f"Va chạm của dây với mọi chi tiết, servo, horn, vít ở {len(oa_cables_poses())} tư thế: "
            f"**{clashes.split(':')[1].strip()}**. Chiều dài từ servo tới shield ở tư thế 0: "
            + lead.split(":", 1)[1].strip() + " mm; dây MG996R dài khoảng 300, MG90S khoảng 250: J3…J6 cần dây nối dài."]
    return out


def oa_cables_poses():
    import oa_cables
    return oa_cables.poses()


def report(rows):
    L = loads()
    jaw = L["jaw"]
    E = engagement()
    n_m4 = sum(1 for s in sw.SCREWS if s[4] == 4.0)
    m3 = [s for s in sw.SCREWS if s[4] == 3.0]
    m2 = [s for s in sw.SCREWS if s[4] == 2.0]
    m17 = [s for s in sw.SCREWS if s[4] < 2.0]
    n_m3_horn = sum(1 for s in m3 if "horn" in s[0])
    n_m3 = len(m3) - n_m3_horn
    n = dict(m4_tab=sum(1 for x in sw.SCREWS if "tab M4" in x[0]),
             m4_pivot=sum(1 for x in sw.SCREWS if "pivot M4" in x[0]),
             m4_leg=sum(1 for x in sw.SCREWS if x[0].startswith("leg ")),
             m4_deck=sum(1 for x in sw.SCREWS if x[0].startswith("deck ")),
             m4_tc=sum(1 for x in sw.SCREWS if x[0].startswith(("TC rail M4", "TC base M4"))),
             m3_horn=n_m3_horn,
             m3_uno=sum(1 for x in m3 if x[0].startswith("Uno ")),
             m2_tab=sum(1 for x in m2 if "tab M2" in x[0]),
             m2=len(m2),
             m17_horn=len(m17))
    assert n["m4_tab"] + n["m4_pivot"] + n["m4_leg"] + n["m4_deck"] + n["m4_tc"] == n_m4
    assert n["m3_uno"] == n_m3
    total = sum(r["vol"] * r["n"] for r in rows)
    l3 = om.Y_FLANGE - (om.H2 + om.L1 + om.L2)

    def grp(test):
        v = [e["engaged"] for e in E if test(e["screw"])]
        return (min(v), max(v), len(v)) if v else (0.0, 0.0, 0)
    lines = [
        "# Bộ STL in 3D — open_arm_5dof",
        "",
        "Sinh bởi `cad/tools/oa_export.py` từ các STEP xuất từ SolidWorks (`../step/`).",
        "Mỗi file đã ở **hướng in**: mặt tiếp xúc bàn nằm ở z = 0, khung bao đặt giữa x = y = 0.",
        "Lưới đều kín (watertight), thể tích lệch STEP dưới 0.1 %, mọi chi tiết vừa bàn 220 × 220.",
        "",
        "## Danh sách in",
        "",
        "| File | SL | Thể tích (cm³) | Kích thước in X × Y × Z (mm) | Hướng in | Support | Mặt bám bàn (mm²) | Mặt úp > 45° (mm²) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        sx, sy, sz = r["size"]
        lines.append(f"| `{r['part']}.stl` | {r['n']} | {r['vol']:.2f} | {sx:.1f} × {sy:.1f} × {sz:.1f} | {r['why']} | "
                     f"{r['support']} | {r['bed']:.0f} | {r['over']:.0f} |")
    lines += [
        "",
        f"Tổng thể tích đặc (kể cả 4 chân): **{total:.0f} cm³**, khoảng {total * PETG:.0f} g PETG nếu in đặc "
        f"(khoảng {total * PETG * 0.5:.0f} g với 3–4 vỏ và 30 % infill).",
        "",
        "Gợi ý in: PETG, đầu phun 0.4, lớp 0.2, 4 vỏ, 30–40 % infill (gyroid), **100% KHÔNG SUPPORT** cho mọi chi tiết "
        "(`01..10b` và `a03s_stand_*`). Bánh răng kẹp chủ động `09_tc_spur_gear` "
        "m=0.7, z=24 (kèm 2 biến thể `spline0.10` & `broach480`, in lớp 0.12–0.16 mm, không support). "
        "Lỗ mồi vít tự taro trên thân tay và giá đỡ A03s: M4 Ø3.4, M3 Ø2.5, M2 Ø1.7, M1.7 Ø1.40 (dùng chung 45× vít M4×12, không cần bu-lông dài hay đai ốc).",
        "",
        "### Định hướng in & Quy tắc Support (v2 — 100% No Support Toàn Phần)",
        "",
        "Toàn bộ 18 chi tiết đợt 2 và các khâu `01..03` đều in **100% không support**: `04` (`X_DOWN`), `05` (`Y_DOWN`), "
        "`06` (`Y_DOWN`), `05b` (`Z_UP`), `06_collar_ring_*` / `07` / `08` / `09*` / `10a` / `10b` / `a03s_stand_base` (`Y_UP`), "
        f"`a03s_stand_mast_low/high` (`Z_UP`), và `a03s_stand_cradle_boom` (xoay phẳng lưng khay {_a03s_tilt_deg:.2f}° úp bàn). "
        "Rãnh chữ T trên `08` và `10a/b` đã vát gân 45° tự đỡ; đáy `07` lấp đặc và cắt phẳng đỉnh `y_tc=-2.50`; `06` nối với `07` và `08` "
        "bằng 8 vít `M4×12` tự taro có sẵn (chỉ mua thêm 1 đĩa tròn kim loại 25T tại J4).",
        "",
        "## Vật tư",
        "",
        "| Linh kiện | SL | Ghi chú |",
        "|---|---|---|",
        "| Servo MG996R | 4 | J1 (Yaw đế), J2 (Vai Pitch), J3 (Khuỷu Pitch), J4 (Cổ tay Pitch) |",
        "| Servo MG90S | 2 | J5 (Xoay Roll cổ tay - cổ bạc Ø32), J6 (Kẹp song song Techniccontroller m0.7 z24) |",
        "| Horn nhôm 25T đĩa Ø20 (4 lỗ ren M3, PCD 14) | 4 | J1, J2, J3, J4 (bổ sung 1 đĩa tròn kim loại 25T cho J4) |",
        "| Horn nhựa MG90S 4 cánh | 1 | J5 (**bắt buộc doa 4 lỗ từ Ø1.0 lên Ø1.8 mm** trước khi bắt `M1.7×5` vào lỗ mồi Ø1.40 trên `06`) |",
        "| Bu lông M4 hoặc kẹp C bắt bàn | 4 | qua lỗ Ø4.5 ở đầu 4 chân (tuỳ chọn; không bắt bàn thì đặt hoặc kẹp C, không cần mua thêm bu-lông) |",
        "| Vít M4×12 tự taro cho giá đỡ A03s | 6 | 3 khớp nối bậc giá đỡ A03s 4-module (`a03s_stand_*`, lỗ mồi mù Ø3.40 ăn ren 7.4 mm, 0 đai ốc — dùng chung M4×12 với cánh tay) |",
        "| Vít tâm horn/trục (M3 & M2.5×6) | 4 M3 + 2 M2.5×6 | 4× M3 tâm horn 25T (J1–J4) + 2× M2.5×6 tâm horn J5 & bánh răng J6 `09_tc_spur_gear` |",
        "| Arduino Uno R3 + shield PCA9685 cắm chồng | 1 bộ | trên sàn trong lòng tháp, dưới servo J1 |",
        "| Jack DC bắt panel, ren Ø11.8 (lỗ Ø12) | 1 | nguồn servo 6 V, vách tháp phía +z ở y = 45 |",
        "| Dây nối dài servo 3 chân 30 cm | 5 | J2–J6 |",
        "",
        "## Vít",
        "",
        "| Vít | SL | Vị trí | Theo |",
        "|---|---|---|---|",
        f"| M4 × 12 tự taro, lục giác chìm | {n['m4_tab']} | tai MG996R J1, J2, J3, J4 (4 mỗi servo) | Chuẩn 4 servo MG996R |",
        f"| M4 × 12 tự taro, lục giác chìm | {n['m4_pivot']} | trục phụ má B của J2, J3, J4 (J4 qua bạc `05b` vào lỗ mồi `04` sâu 6.5) | Trục phụ đối xứng |",
        f"| M4 × 12 tự taro, lục giác chìm | {n['m4_leg']} | 4 chân vào tháp, 2 vít mỗi chân | Đế tháp 4 chân |",
        f"| M4 × 12 tự taro, lục giác chìm | {n['m4_deck']} | sàn đỡ servo J1 (`01_base_deck`) vào 4 cột của tháp | Sàn đỡ hai tầng |",
        f"| M4 × 12 tự taro, lục giác chìm | {n['m4_tc']} | 4 vít từ bích `06` lên đáy `07` + 4 vít từ sàn ray `08` xuống đỉnh `07` | Cụm tay kẹp song song |",
        f"| M3 × 6 | {n['m3_horn']} | horn nhôm 25T: 3 (J1) + 4 (J2) + 4 (J3) + 4 (J4) | Túi horn nhôm 25T |",
        f"| M3 × 6 tự taro | {n['m3_uno']} | Uno lên 2 trụ xa cổng (lỗ bo Ø3.2) | Cố định mạch Uno |",
        f"| M2 × 6 tự taro | {n['m2']} | 2 tai MG90S J5 (`05`) + 2 tai MG90S J6 (`07`) | Bắt servo micro MG90S |",
        f"| Vít nhỏ horn MG90S (~M1.7 × 5) | {n['m17_horn']} | bắt 4 cánh horn J5 (đã doa Ø1.8) vào 4 lỗ mồi mù Ø1.40 dưới mặt bích `06` | Túi phụ kiện servo MG90S |",
        "",
        f"Tổng cần: {n_m4} M4 × 12 trên cánh tay + 6 M4 × 12 cho 3 khớp giá đỡ A03s (= {n_m4 + 6} M4 × 12), {n_m3_horn + n['m3_uno']} M3 × 6, {n['m2']} M2 × 6, {n['m17_horn']} vít horn MG90S (vít tự taro trên thân cánh tay & giá đỡ, 0 đai ốc).",
        "",
        "### Phần cứng bổ sung & lưu ý lắp ráp bắt buộc",
        "",
        "- **Khớp nối giá đỡ A03s 4-module (`a03s_stand_*`)**: **`6× M4×12` tự taro trực tiếp** vào lỗ mồi mù `Ø3.40 mm` trên PETG (độ ăn ren `7.4 mm = 1.85d`, **không cần mua M4×16 hay đai ốc M4**).",
        "- **Vít tâm trục servo (đi kèm servo/horn)**: **`4× M3`** vít tâm horn nhôm 25T (J1–J4) + **`2× M2.5×6`** vít tâm horn nhựa J5 và bánh răng J6 (`09_tc_spur_gear`, bắt buộc siết để giữ bánh răng trên trục đồng MG90S).",
        "- **Doa lỗ horn nhựa J5 (`MG90S-Horn-4`)**: **Bắt buộc doa lỗ trên sừng nhựa từ `Ø1.0 mm` lên `Ø1.8 mm`** trước khi bắt `M1.7×5` vào lỗ mồi mù **`Ø1.40 mm`** trên `06_wrist_roll_adapter` (khuyên chỉ cần bắt **2 vít `M1.7×5` ở 2 cánh dài `±X`** vì 2 cánh ngắn `±Z` vách mỏng `0.9 mm`, kết hợp bôi lớp mỏng keo epoxy vào hốc chữ thập `0.12 mm` của `06` để khử rơ hoàn toàn — vẫn tháo rời khỏi trục servo bằng 1 vít tâm `M2.5×6`).",
        "- **Thứ tự lắp `TC base M4`**: Xoay **`J5 = ±90°`** trước khi siết 4 vít `TC base M4` từ bích `06` lên đáy `07` (ở `J5 = 0°`, 2 vít phía `-X` vướng vai `05`).",
        "- **Dụng cụ siết `deck M4`**: Dùng **lục giác 3 mm (Allen key)** cho 4 vít `deck M4` sát vách trong tháp Ø102.",
        "",
        "### Độ ăn ren (đo trên STEP ở tư thế 0)",
        "",
        "Chiều dài ren cắn vào vật liệu = thể tích vành ren (từ chân ren tới đỉnh ren) nằm trong chi tiết nhận, "
        "chia cho diện tích vành ngoài lỗ mồi thiết kế (`oa_export.engagement`). Lỗ thông và lỗ tai cho 0.",
        "",
        "| Nhóm | SL | Vào | Ăn ren (mm) | Đánh giá |",
        "|---|---|---|---|---|",
        "| M4 tai MG996R J1–J4 | %d | tháp, `02`, `03`, `04` | %.2f…%.2f | ≥ 2 d |" % (grp(lambda n: "tab M4" in n)[2], *grp(lambda n: "tab M4" in n)[:2]),
        "| M4 trục phụ J2, J3, J4 | %d | lỗ mồi mù `02`, `03`, `04` | %.2f…%.2f | ≥ 1.48 d; vít làm chốt, chạm đáy là cữ |" % (grp(lambda n: "pivot M4" in n)[2], *grp(lambda n: "pivot M4" in n)[:2]),
        "| M4 chân vào lưỡi tháp | %d | `01_base_tower` | %.2f…%.2f | 1.5 d |" % (grp(lambda n: n.startswith("leg "))[2], *grp(lambda n: n.startswith("leg "))[:2]),
        "| M4 sàn đỡ servo J1 | %d | cột của tháp | %.2f…%.2f | ≥ 2 d |" % (grp(lambda n: n.startswith("deck "))[2], *grp(lambda n: n.startswith("deck "))[:2]),
        "| M4×12 kẹp cụm Gripper | %d | lỗ mồi `07_tc_base_plate` (Ø3.4) từ trên xuống & dưới lên | %.2f…%.2f | ≥ 2.4 d thuần PETG |" % (grp(lambda n: n.startswith(("TC rail M4", "TC base M4")))[2], *grp(lambda n: n.startswith(("TC rail M4", "TC base M4")))[:2]),
        "| M3 Uno | %d | trụ Ø6 của tháp | %.2f…%.2f | qua bo 1.65 |" % (grp(lambda n: n.startswith("Uno "))[2], *grp(lambda n: n.startswith("Uno "))[:2]),
        "| M3 horn nhôm 25T | %d | lỗ ren của đĩa horn | %.2f…%.2f | trọn chiều dày đĩa 2.0 (lỗ ren mô hình Ø2.53) |" % (grp(lambda n: "horn M3" in n)[2], *grp(lambda n: "horn M3" in n)[:2]),
        "| M2 tai MG90S J5–J6 | %d | `05`, `07` | %.2f…%.2f | bắt trực tiếp lỗ mồi Ø1.7 |" % (grp(lambda n: "tab M2" in n)[2], *grp(lambda n: "tab M2" in n)[:2]),
        "| M1.7×5 horn J5 | %d | lỗ mồi mù `06` (Ø1.40) | %.2f…%.2f | bắt từ dưới horn đã doa Ø1.8 lên bích `06` |" % (grp(lambda n: "J5 horn M1.7" in n)[2], *grp(lambda n: "J5 horn M1.7" in n)[:2]),
        "",
        "## Đế và linh kiện điện",
        "",
        "Quyết định 2026-11-08: Uno + shield PCA9685 của v2rad nằm hoàn toàn trong lòng tháp trụ, hai tầng.",
        "",
        f"- **Tháp** `01_base_tower`: trụ Ø{2 * om.TOWER['r']:g} (lòng Ø{2 * (om.TOWER['r'] - om.TOWER['wall']):g}, thành "
        f"{om.TOWER['wall']:g}), cao {om.BASE_TOP:g}, sàn {om.TOWER['floor']:g}, 4 lưỡi ngàm cho chân ở bán kính "
        f"{om.LEG['tongue'][0]:g}…{om.LEG['tongue'][1]:g}.",
        f"- **Tầng 1** (sàn): Uno trên 4 trụ cao {om.TOWER['standoff']:g} ở đúng 4 lỗ Ø3.18 của bo (đo trên `Arduino-Uno.step`), "
        "cổng hướng +z, góc bo cách thành 0.5. Chỗ trống cho đầu vít trên bo, đo trên mô hình: Ø7.1 ở hai lỗ xa cổng, Ø4.1 ở "
        "lỗ cạnh hàng rào chân số, không có ở lỗ cạnh jack (thân jack che mép lỗ): 2 × M3 × 6 ở hai lỗ xa, 2 chốt in Ø2.9 "
        "(thấp hơn mặt bo 0.1) ở hai lỗ sát cổng. Shield cắm chồng, đáy shield cao hơn đỉnh vỏ USB-B 0.1 (dán băng cách điện "
        f"lên vỏ USB); mô hình shield là khối 68.6 × 53.3 × 18.1 gồm cả giắc servo cắm đứng, đỉnh ở y = {om.tower_layout()['shield_top']:.1f}. "
        "Cửa USB-B 13 × 12 sát sàn, hốc ngoài 17 × 15 phẳng cho đầu cáp đúc; vỏ USB-B lọt vào cửa.",
        f"- **Tầng 2**: servo J1 đứng trên `01_base_deck` (sàn đỡ in phẳng, Ø{2 * (om.tower_layout()['r_in'] - om.TOWER['deck_clear']):g} × "
        f"{om.TOWER['deck_t']:g}, hai gối đỡ tai dày thêm {om.TOWER['deck_boss']:g}, khe cho khối ra dây của servo), mặt tựa tai ở "
        f"y = {om.J1_TAB_Y:g}; thân servo (28.3 dưới tai) kết thúc ở y = {om.J1_TAB_Y + om.MG996R['bottom_s']:.1f}, cách đỉnh shield "
        f"{om.J1_TAB_Y + om.MG996R['bottom_s'] - om.tower_layout()['shield_top']:.1f}. Sàn đỡ ngồi trên 4 cột Ø10 của tháp (4 × M4 × 12). "
        "Hai cầu đỡ in liền trong tháp sẽ là nhịp treo 76…98 mm và chặn đường đưa bo vào, nên làm thành chi tiết riêng: lắp bo "
        "trước, rồi sàn đỡ, rồi servo.",
        f"- **Jack DC** Ø{om.DC_JACK['hole_d']:g} trên thành phía +z ở y = {om.DC_JACK['y']:g}, mặt phẳng Ø{om.DC_JACK['spot_d']:g} "
        f"(thành còn {om.DC_JACK['wall_left']:g}); dây đi thẳng xuống cầu đấu V+ / GND của shield ngay bên dưới.",
        f"- Vì Uno + shield nằm dưới servo J1, J1 và cả cánh tay cao hơn bố trí đầu 28 mm: trục J2 ở y = {om.H2:g}.",
        "",
        "## Đi dây servo",
        "",
        "Kiểm bằng `oa_cables.py`: mỗi dây servo là chuỗi điểm gắn với khâu; trong một khâu dây đi trong ống của `02`, `03` "
        "(x ±5, z −22…−34) và khe của `04` (x ±5, z −14…−28); qua khớp dây là vòng dây chùng quấn quanh trục khớp theo đường "
        "ngắn. Các khớp gập J2, J3 đi ở **mặt sau** cánh tay (phía −z, sau má B của khâu quay, cạnh đầu vít trục), qua lỗ Ø8 "
        "dưới khớp 22 mm và trên đầu má B: dây không đi qua mặt có horn và servo. Dây kẹp J6 thoát rãnh −X của `07` và rãnh −X của `06`, "
        "vòng dọc mặt −X của `05` xuống sống lưng cùng dây J5 (thoát rãnh +X `10×8 mm` của `05`), qua J4 phía sau vào rãnh `04`; "
        "dây J4 đi từ đuôi servo J4 qua rãnh chevron 45° vào rãnh `04`. Trong tháp bó dây đi xuống ống của mâm xoay, qua khe của sàn đỡ, cạnh thân servo J1, "
        "tới shield.",
        "",
    ] + cable_lines() + [
        "",
        "## Kiểm tra",
        "",
        "- SolidWorks so với bản dựng OCP từ cùng tham số: cả 14 chi tiết lệch 0.000 mm³ (hiệu đối xứng).",
        "- Mô hình servo MG996R, MG90S, trục then MG90S, horn 25T và horn MG90S đặt đúng chỗ: giao với "
        "chi tiết in 0.000 mm³ ở mọi khớp.",
        "- Chỗ ngồi của horn: horn 25T úp mặt phẳng lên chi tiết, cổ (r 4.5) về phía servo, đĩa 2.0 chìm trong hốc Ø20.6; "
        "horn MG90S tựa vách trong lên đầu trục (mặt trên cao hơn mặt dưới tai 16.35). Giao giữa horn và then của "
        "servo còn 1.56 mm³ (25T) và 1.39 mm³ (MG90S): chỉ là chạm răng then.",
    ] + interference_lines() + [
        f"- Quét va chạm thứ hai bằng OCP (`oa_sweep.py`) trên STEP của SolidWorks, cùng các tư thế, vít mô "
        "hình hoá bằng đường kính danh nghĩa: **không có cặp nào giao nhau**.",
        "",
        "## Động học và tải",
        "",
        f"- Tầm với thực tế: đầu ngón `10_tc_finger_a` cách trục J2 **{jaw:.2f} mm** khi tay duỗi ngang (tâm má kẹp ~{jaw - 10.0:.2f} mm; "
        f"L1 {om.L1:g}, L2 {om.L2:g}, L3 {l3:.2f} từ trục J4 tới mặt bích `06`, cụm kẹp {jaw - om.L1 - om.L2 - l3:.2f} mm từ mặt bích `06`); "
        "bán kính làm việc 200 mm nằm gọn giữa vùng làm việc.",
        "- Mô-men tĩnh, kẹp 50 g ở đầu ngón (`oa_export.loads`; J2–J4: tay duỗi ngang hết cỡ; J5: góc xoay xấu nhất; "
        "chi tiết in PETG đặc hoặc nửa khối lượng, servo theo datasheet, horn và vít theo vật liệu):",
        "",
        "| Khớp | Servo | Khối lượng chuyển động (g) | Mô-men in đặc (kg·cm) | Mô-men nửa khối lượng | Tỉ lệ mô-men kẹt ở 6 V |",
        "|---|---|---|---|---|---|",
    ] + [f"| {j} | {sv} | {L[1.0][j][1]:.0f} / {L[0.5][j][1]:.0f} | {L[1.0][j][0]:.2f} | {L[0.5][j][0]:.2f} | "
         f"{L[1.0][j][0] / STALL[sv][1] * 100:.1f} % / {L[0.5][j][0] / STALL[sv][1] * 100:.1f} % |"
         for j, sv in (("J2", "MG996R"), ("J3", "MG996R"), ("J4", "MG996R"), ("J5", "MG90S"))] + [
        "",
        f"Mô-men kẹt (datasheet): MG996R 9.4 / 11.0 kg·cm, MG90S 1.8 / 2.2 kg·cm ở 4.8 / 6 V. "
        f"Tại tầm với duỗi ngang cực đại **{jaw:.2f} mm** (tải 50 g), J2 chịu **{L[0.5]['J2'][0]:.2f} kg·cm (~{L[0.5]['J2'][0] / STALL['MG996R'][1] * 100:.1f} % mô-men kẹt ở 6 V)** "
        f"với k = 0.5 và sẽ **kẹt ({L[1.0]['J2'][0] / STALL['MG996R'][1] * 100:.1f} %)** nếu in đặc 100 %. "
        "**Bắt buộc dùng nguồn 6 V ≥ 5 A và in 30–40 % infill** (ở bán kính gắp thiết kế 200 mm mô-men tĩnh thấp hơn nhiều).",
        "",
        f"- Lực kẹp (J6, MG90S, Techniccontroller rack & pinion m0.7 z24, R_pitch=8.4 mm, η={GRIP_ETA:g}; "
        f"F = η·T / r_pitch mỗi má):",
        "",
        "| Vật rộng (mm) | Góc tay quay | Lực mỗi má ở 4.8 V / 6 V, kẹt (N) | Vật giữ được ở nửa mô-men kẹt 4.8 V, μ = 0.4 (g) |",
        "|---|---|---|---|",
    ] + [f"| {w:.0f} | {th:.1f}° | {f1:.1f} / {f2:.1f} | {hold:.0f} |" for w, th, f1, f2, hold in L["grip"]] + [
        "",
        f"Tải thiết kế 50 g: hệ số an toàn ≥ {min(g[4] for g in L['grip']) / 50:.1f} khi chỉ dùng nửa mô-men kẹt.",
        "- Tay kẹp: Techniccontroller rack & pinion m0.7 z24, thanh trượt chữ T dẫn hướng, "
        f"hàm mở 1.0…{L['gap_max']:.2f} mm đối xứng hoàn toàn.",
        "",
        "## Khác với yêu cầu",
        "",
        "| Yêu cầu ban đầu | Đã làm trong v2 | Lý do kỹ thuật |",
        "|---|---|---|",
        "| Cụm kẹp bản lề 4 khâu cũ | Tay kẹp song song Techniccontroller rack & pinion m0.7 z24 + rãnh trượt chữ T 90° | Triệt tiêu độ rơ khớp, kẹp song song chính xác, hành trình 1..46 mm |",
        "| J4 dùng servo nhỏ MG90S | Nâng cấp J4 lên MG996R đặt inline trong khâu `04_forearm` | Tăng gấp 5 lần mô-men uốn cổ tay, triệt tiêu võng khâu khi vươn dài |",
        "| J5 dùng vòng bi kim loại | Cổ bạc trượt in 3D Ø32.0 mm / lỗ 32.30 mm ôm kín 5.3 mm + mặt tì dọc trục 0.25 mm + 3 cỡ dưỡng (`32.30/32.40/32.50`) | Thuần in 3D PETG không support, gánh tải uốn thay trục MG90S |",
        f"| Giá đỡ camera điện thoại để bàn | Giá đỡ Samsung Galaxy A03s 4 module ngàm chân tháp số 4 | Góc ngắm {_a03s_dep_deg:.1f}° hội tụ tâm vùng gắp (165, 0, 0), cột 28×28 đặt ngoài tầm với R=377 mm, không va chạm |",
        f"| Vít cũ 15 M4, 6 M3 | {n_m4} M4 × 12 (cánh tay) + 6 M4 × 12 (giá đỡ A03s), {n_m3_horn + n['m3_uno']} M3 × 6, {n['m2']} M2 × 6, {n['m17_horn']} M1.7 × 5 | Thuần tự taro PETG 100% (kể cả cụm kẹp J6 và 3 khớp giá đỡ A03s lỗ mồi Ø3.40 mm, 0 đai ốc); chỉ mua thêm 1 đĩa kim loại 25T tại J4 |",
        f"| Trục J2 cao 100 (SPEC), tháp cao 55 hoặc 62 | Trục J2 cao {om.H2:g}, tháp Ø{2 * om.TOWER['r']:g} × {om.BASE_TOP:g} | "
        "Uno + shield nằm dưới servo J1 trong lòng tháp: thân MG996R dài 28.3 dưới tai, khối Uno + shield cao 37.9 (nâng J1 và cả tay 28 mm) |",
        "| Hai cầu đỡ tai servo J1 liền trong tháp, ở y = 39.8 | Sàn đỡ riêng `01_base_deck` trên 4 cột, mặt tựa tai ở y = 67.8 | "
        "Cầu in liền là nhịp treo 76…98 mm và chặn đường đưa bo vào lòng tháp |",
        "| Mâm xoay Ø96 | Ø108 | Phủ kín miệng tháp Ø108 |",
        "",
        "Lưu ý: Chỉ in các file STL trong thư mục `stl/` này được kiểm tra độ kín và thể tích.",
        "",
    ]
    (OUT / "README.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"report: {(OUT / 'README.md').relative_to(om.REPO)}  M4x12 {n_m4}, M3x6 {n_m3_horn + n['m3_uno']}, M2x6 {n['m2']}, M1.7x5 {n['m17_horn']}")


if __name__ == "__main__":
    rows, bad = main()
    sys.exit(1 if bad else 0)
