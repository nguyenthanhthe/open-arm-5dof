#!/usr/bin/env python3
"""
make_manual_5dof.py — step-by-step 3D assembly manual of open_arm_5dof for the public web viewer
web/manual/ (no login).

Same approach as cad/tools/make_assembly_manual.py (the v2rad manual, laid out like the Arctos
manual): one GLB node per component; a timeline written in assembly order in which every part,
or group of identical screws, appears displaced along its insertion direction and slides in;
sub-assemblies built beside the arm and carried in; the camera reframed every step. Differences:
- steps are stored in assembly order (the v2rad file is a disassembly for Assembly Maker);
- one step per action: `enter` holds the path each moving node follows, the viewer animates it;
- the joints are kinematic: `links` gives every link's parent and joint axis, a step gives the
  joint values `q`, the viewer turns the links (so the finished arm can move at the end);
- each step lists its screws (`fasteners`), `ghost` makes enclosing parts transparent.

Sources (the arm as parts/open_arm_5dof.SLDASM holds it, zero pose):
- oa_assembly.components(): the SolidWorks STEP of the 14 printed parts (the leg four times),
  the servo, spline, horn and board models at their measured poses, the 53 screws of
  oa_sweep.SCREWS (27 M4 x 12, 26 M3 x 6), drawn with the nominal diameter and a hex socket;
- oa_sweep.LINKS: joint axes; oa_cables.routes() / crossing_path(): the six servo leads;
- drawn here (no CAD model): the panel DC jack (thread d 11.8 in the d 12 hole of the tower,
  DC_JACK), its nut and the two power wires to the shield: illustration only.

Servo channels on the shield (planned here, 2026-11-09): the v2rad firmware drives base 12,
shoulder 11, elbow 10, wrist 9, gripper 8 (firmware/v2rad_code CHANNEL); open_arm_5dof keeps
them (J1 12, J2 11, J3 10, J4 9, J6 8) and adds the wrist roll J5 on 13.

Outputs (cad/manual/), copied to the site by web/manual/build.mjs:
    open_arm_5dof_manual.glb   metres, Y up, table y = 0, J1 = Y axis (the CAD frame / 1000)
    viewer.json                format "open-arm-manual/1" (web/manual/index.html)

    python cad/tools/make_manual_5dof.py                # GLB + viewer.json
    python cad/tools/make_manual_5dof.py --check-poses  # also sweep the demo poses
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import OrderedDict
from datetime import date
from pathlib import Path

import numpy as np
import trimesh
from shapely.geometry import Point, Polygon

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oa_assembly as oa  # noqa: E402
import oa_cables as oc  # noqa: E402
import oa_model as om  # noqa: E402
import oa_sweep as sw  # noqa: E402
from OCP.BRep import BRep_Tool  # noqa: E402
from OCP.BRepBndLib import BRepBndLib  # noqa: E402
from OCP.BRepMesh import BRepMesh_IncrementalMesh  # noqa: E402
from OCP.Bnd import Bnd_Box  # noqa: E402
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED, TopAbs_SOLID  # noqa: E402
from OCP.TopExp import TopExp_Explorer  # noqa: E402
from OCP.TopLoc import TopLoc_Location  # noqa: E402
from OCP.TopoDS import TopoDS  # noqa: E402

ROOT = om.ROOT
OUT = ROOT / "manual"
GLB_NAME = "open_arm_5dof_manual.glb"
MM = 1e-3
ZERO = np.zeros(3)
X, Y, Z = np.eye(3)
DEFAULT_VIEW = np.array([0.6, 0.45, 1.0])          # camera side: +x, above, +z (the jack side)
CHANNEL = {"J1": 12, "J2": 11, "J3": 10, "J4": 9, "J5": 13, "J6": 8}
Q0 = {"J1": 0.0, "J2": 0.0, "J3": 0.0, "J4": 0.0, "J5": 0.0, "grip": 0.0}
# Demo poses of the finished arm (degrees, oa_sweep convention; grip = crank angle theta, the jaws
# meet at -10). Checked with --check-poses (oa_sweep.collisions, every pair on different links).
DEMO = {
    "pick": {"J1": 0.0, "J2": 60.0, "J3": 40.0, "J4": 80.0, "J5": 0.0, "grip": 0.0},
    "grip": {"J1": 0.0, "J2": 60.0, "J3": 40.0, "J4": 80.0, "J5": 90.0, "grip": 18.0},
    "lift": {"J1": 90.0, "J2": 30.0, "J3": 30.0, "J4": 90.0, "J5": 90.0, "grip": 18.0},
}
JOINT_OF_LINK = {"turret": "J1", "upper": "J2", "forearm": "J3", "wrist": "J4", "hand": "J5",
                 "gear": "grip", "slide_a": "grip", "slide_b": "grip"}

# ----------------------------------------------------------------------------- appearance
BLUE, ORANGE = "#2f6db5", "#e8702a"
MATERIALS = {   # key: (colour, metallic, roughness)
    "blue": (BLUE, 0.0, 0.55), "orange": (ORANGE, 0.0, 0.55),
    "mg996r": ("#25282d", 0.05, 0.45), "mg90s": ("#2c3c5a", 0.05, 0.45),
    "spline": ("#c9a55a", 0.85, 0.35), "alu": ("#c9ced6", 0.85, 0.3), "horn9": ("#f1f0ea", 0.0, 0.6),
    "screw": ("#454a52", 0.8, 0.35), "pcb": ("#0f7f86", 0.0, 0.5), "chip": ("#2a2d33", 0.1, 0.5),
    "metal": ("#c3c7cd", 0.85, 0.3), "shield": ("#1f4f8a", 0.0, 0.5), "jack": ("#26272a", 0.1, 0.5),
    "nickel": ("#b9bdc3", 0.85, 0.3), "red": ("#d62828", 0.0, 0.6), "black": ("#1b1b1d", 0.0, 0.6),
    "cJ1": ("#d62828", 0.0, 0.6), "cJ2": ("#f77f00", 0.0, 0.6), "cJ3": ("#e9c46a", 0.0, 0.6),
    "cJ4": ("#2a9d8f", 0.0, 0.6), "cJ5": ("#4361ee", 0.0, 0.6), "cJ6": ("#9d4edd", 0.0, 0.6),
}
PART_INFO = {   # printed part: (colour, label)
    "01_base_tower": ("blue", "01 · Tháp đế"),
    "01_base_deck": ("orange", "01 · Sàn đỡ servo J1"),
    "01_base_leg": ("blue", "01 · Chân đế"),
    "02_turret_joint1": ("orange", "02 · Mâm xoay vai (J1)"),
    "03_upper_arm_joint2": ("blue", "03 · Cánh tay chính (J2)"),
    "04_forearm_joint3": ("orange", "04 · Cẳng tay (J3)"),
    "05b_j4_bushing": ("blue", "05b · Bạc lót trục phụ J4"),
    "05_wrist_pitch_joint4": ("blue", "05 · Khâu gập cổ tay (J4)"),
    "06_wrist_roll_adapter": ("orange", "06 · Bàn kẹp xoay / Khâu roll J5"),
    "07_tc_base_plate": ("blue", "07 · Tấm đế kẹp Techniccontroller"),
    "08_tc_rail_base": ("orange", "08 · Khung ray trượt kẹp"),
    "09_tc_spur_gear": ("blue", "09 · Bánh răng dẫn động kẹp"),
    "10_tc_finger_a": ("orange", "10 · Ngón kẹp A (chủ động)"),
    "10_tc_finger_b": ("orange", "10 · Ngón kẹp B (bị động)"),
    "a03s_stand_base": ("blue", "Giá đỡ A03s · Chân đế ngàm chân #4"),
    "a03s_stand_mast_low": ("orange", "Giá đỡ A03s · Cột dưới"),
    "a03s_stand_mast_high": ("blue", "Giá đỡ A03s · Cột trên"),
    "a03s_stand_cradle_boom": ("orange", "Giá đỡ A03s · Tay đòn kẹp điện thoại"),
}
SERVO_ROLE = {"J1": "đế", "J2": "vai", "J3": "khuỷu", "J4": "gập cổ tay", "J5": "xoay cổ tay", "J6": "kẹp"}
FASTENER_TYPES = {
    "M4×12": "Vít M4×12 tự taro, đầu trụ lục giác chìm (lục giác 3 mm); lỗ mồi Ø3.4, lỗ thông Ø4.4 (dùng chung cả cánh tay 39 vít + giá đỡ A03s 6 vít, 0 đai ốc)",
    "M3×6": "Vít M3×6 đầu trụ lục giác chìm (lục giác 2.5 mm); lỗ mồi Ø2.5, lỗ thông Ø3.4",
    "M2×6": "Vít M2×6 đầu trụ lục giác chìm (lục giác 1.5 mm); bắt tai servo MG90S J5 và J6",
    "M1.7×5": "Vít nhỏ tự taro đi kèm horn MG90S (doa 4 lỗ horn từ Ø1.0 lên Ø1.8 mm trước khi bắt vào lỗ mồi Ø1.40 mm trên 06)",
    "Vít tâm horn": "Vít tâm giữ horn vào trục servo (4× M3 cho horn 25T J1–J4, 1× M2.5×6 cho horn J5)",
    "Vít tâm M2.5×6": "Vít tâm M2.5×6 (kèm servo MG90S) giữ chặt bánh răng 09_tc_spur_gear lên trục đồng J6",
    "Vít nhỏ horn MG90S": "Vít tự ren nhỏ đi kèm horn MG90S",
    "Đai ốc jack": "Đai ốc lục giác đi kèm jack DC bắt panel",
}
SCREW_DRAW = {
    "M4×12": (4.0, 12.0, 7.0, 4.0, 3.0),
    "M3×6": (3.0, 6.0, 5.5, 3.0, 2.5),
    "M2×6": (2.0, 6.0, 3.8, 2.0, 1.5),
    "M1.7×5": (1.7, 5.0, 3.2, 1.2, 1.0),
}


class Node:
    def __init__(self, nid, label, link, kind, meshes, u=None, cad=None):
        self.id, self.label, self.link, self.kind = nid, label, link, kind
        self.meshes = meshes            # [(trimesh in metres, material key)], first = node mesh
        self.u = u                      # insertion direction (screws)
        self.cad = cad                  # component name in oa_assembly
        lo = np.min([m.bounds[0] for m, _ in meshes], axis=0)
        hi = np.max([m.bounds[1] for m, _ in meshes], axis=0)
        self.bounds = np.array([lo, hi])


# ----------------------------------------------------------------------------- meshes
def tessellate(shape, lin, ang):
    """Vertices (mm) and triangles of a shape; vertices are kept per B-rep face, so the normals
    are smooth inside a face and sharp across its edges."""
    BRepMesh_IncrementalMesh(shape, lin, False, ang, True)
    verts, tris, n = [], [], 0
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        face = TopoDS.Face_s(ex.Current())
        ex.Next()
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is None:
            continue
        t = loc.Transformation()
        for i in range(1, tri.NbNodes() + 1):
            p = tri.Node(i).Transformed(t)
            verts.append((p.X(), p.Y(), p.Z()))
        flip = face.Orientation() == TopAbs_REVERSED
        for i in range(1, tri.NbTriangles() + 1):
            a, b, c = tri.Triangle(i).Get()
            tris.append((n + a - 1, n + c - 1, n + b - 1) if flip else (n + a - 1, n + b - 1, n + c - 1))
        n = len(verts)
    return np.array(verts, float).reshape(-1, 3), np.array(tris, int).reshape(-1, 3)


def to_mesh(verts_mm, tris, R=np.eye(3), t=ZERO):
    v = (np.asarray(verts_mm) @ np.asarray(R, float).T + np.asarray(t, float)) * MM
    return trimesh.Trimesh(v, tris, process=False)


def smooth(mesh, angle=30.0):
    """Primitive meshes share vertices across sharp edges: split them there for clean shading."""
    return trimesh.graph.smooth_shade(mesh, angle=np.radians(angle))


_tess = {}


def step_mesh(path, lin=0.06, ang=0.35):
    key = (str(path), lin, ang)
    if key not in _tess:
        _tess[key] = tessellate(om.read_step(path), lin, ang)
    return _tess[key]


def uno_meshes(R, t):
    """The Uno model (158 solids) split into board, metal (USB-B shell) and the other components;
    solids under 1 mm are left out."""
    u = om.UNO
    groups = {"pcb": [], "metal": [], "chip": []}
    ex = TopExp_Explorer(om.read_step(om.COTS / "Arduino-Uno.step"), TopAbs_SOLID)
    while ex.More():
        solid = ex.Current()
        ex.Next()
        b = Bnd_Box()
        BRepBndLib.Add_s(solid, b)
        x0, y0, z0, x1, y1, z1 = b.Get()
        if max(x1 - x0, y1 - y0, z1 - z0) < 1.0:
            continue
        if (x1 - x0) > 50 and (z1 - z0) > 50 and (y1 - y0) < 2.5:
            key = "pcb"
        elif u["usb"][0] - 0.5 <= (x0 + x1) / 2 <= u["usb"][1] + 0.5 and y1 > 10.0:
            key = "metal"
        else:
            key = "chip"
        groups[key].append(tessellate(solid, 0.5, 0.9))
    out = []
    for key, parts in groups.items():
        if not parts:
            continue
        verts, tris, n = [], [], 0
        for v, f in parts:
            verts.append(v)
            tris.append(f + n)
            n += len(v)
        out.append((to_mesh(np.vstack(verts), np.vstack(tris), R, t), key))
    return out


def screw_mesh(kind, R, t):
    """Socket head cap screw in the frame of oa_assembly (head above z = 0, shank along -z)."""
    d, L, hd, hh, key = SCREW_DRAW[kind]
    shank = trimesh.creation.cylinder(d / 2, L, sections=20)
    shank.apply_translation((0, 0, -L / 2))
    depth = min(0.6 * hh, key)
    r_hex = key / math.sqrt(3.0)
    hexagon = Polygon([(r_hex * math.cos(math.pi / 3 * k), r_hex * math.sin(math.pi / 3 * k)) for k in range(6)])
    ring = trimesh.creation.extrude_polygon(Point(0, 0).buffer(hd / 2, 8).difference(hexagon), depth)
    ring.apply_translation((0, 0, hh - depth))
    base = trimesh.creation.cylinder(hd / 2, hh - depth, sections=32)
    base.apply_translation((0, 0, (hh - depth) / 2))
    m = smooth(trimesh.util.concatenate([shank, base, ring]))
    return to_mesh(m.vertices, m.faces, R, t)


def tube(points_mm, r, sections=10):
    """Polyline tube (cylinders and spheres), in metres."""
    parts = []
    pts = [np.asarray(p, float) for p in points_mm]
    for a, b in zip(pts, pts[1:]):
        if np.linalg.norm(b - a) > 1e-6:
            parts.append(trimesh.creation.cylinder(r, segment=[a, b], sections=sections))
    for p in pts:
        s = trimesh.creation.icosphere(subdivisions=1, radius=r)
        s.apply_translation(p)
        parts.append(s)
    m = smooth(trimesh.util.concatenate(parts), 40.0)
    m.apply_scale(MM)
    return m


def jack_meshes():
    """Panel DC jack 5.5 x 2.1 (thread d 11.8) in the d 12 hole of the tower wall (axis +z at
    x = 0, y = DC_JACK y): flange on the outside spot face, nut inside. Illustration."""
    r_in = om.TOWER["r"] - om.TOWER["wall"]
    y = om.DC_JACK["y"]
    z_spot = r_in + om.DC_JACK["wall_left"]                       # 53.5: flat of the spot face

    def cyl(r, z0, z1, sections=32):
        c = trimesh.creation.cylinder(r, z1 - z0, sections=sections)
        c.apply_translation((0, y, (z0 + z1) / 2))
        return c
    flange = cyl(7.5, z_spot, z_spot + 1.8)
    barrel = cyl(5.9, z_spot - 11.0, z_spot)
    nut = trimesh.creation.cylinder(14.0 / math.sqrt(3.0), 2.0, sections=6)
    nut.apply_translation((0, y, r_in - 0.8 - 1.0))
    lugs = []
    for x, yy in ((0.0, y - 4.0), (0.0, y + 4.0), (4.0, y)):
        lug = trimesh.creation.box((2.4 if x == 0 else 0.4, 0.4 if x == 0 else 2.4, 4.0))
        lug.apply_translation((x, yy, z_spot - 11.0 - 2.0))
        lugs.append(lug)
    body = smooth(trimesh.util.concatenate([barrel] + lugs))
    for m in (flange, body, nut):
        m.apply_scale(MM)
    return [(smooth(flange), "jack"), (body, "nickel")], [(smooth(nut), "nickel")]


def power_leads():
    """Two short wires from the jack lugs down to the shield's V+ / GND terminal (illustration)."""
    y = om.DC_JACK["y"]
    top = om.tower_layout()["shield_top"]
    z0 = om.TOWER["r"] - om.TOWER["wall"] + om.DC_JACK["wall_left"] - 13.0
    red = [(0.0, y - 4.0, z0 + 0.5), (-1.5, y - 5.5, z0 - 0.5), (-2.5, top + 0.9, z0 - 2.0)]
    black = [(0.0, y + 4.0, z0 + 0.5), (2.5, y + 2.5, z0 - 0.8), (2.8, y - 4.0, z0 - 1.2), (2.5, top + 0.9, z0 - 2.0)]
    return [(tube(red, 0.7, 8), "red"), (tube(black, 0.7, 8), "black")]


def cable_points(route):
    pts = []
    for a, b in zip(route, route[1:]):
        seg = oc.crossing_path(a, b, {})
        pts += seg if not pts else seg[1:]
    return pts


# ----------------------------------------------------------------------------- model
def slug(s):
    return re.sub(r"_+", "_", re.sub(r"[^A-Za-z0-9]+", "_", s.replace("+", "p").replace("-", "m"))).strip("_")


def build_nodes():
    """OrderedDict id -> Node, every component of the assembly plus jack, wires and leads."""
    nodes = OrderedDict()
    comps = oa.components()
    splines = {}
    for c in comps:
        name, link = c["name"], c["link"]
        if name.endswith(" spline"):
            v, f = step_mesh(c["step"], 0.08, 0.5)
            splines[name.split()[0]] = to_mesh(v, f, c["R"], c["t"])
    for c in comps:
        name, link, R, t = c["name"], c["link"], c["R"], c["t"]
        if name.endswith(" spline"):
            continue
        if "screw" in c:
            kind_map = {
                "M4x12": "M4×12",
                "M3x6": "M3×6",
                "M2x6": "M2×6",
                "M1.7x5": "M1.7×5",
            }
            kind = kind_map.get(c["screw"], "M3×6")
            sc = next(s for s in sw.SCREWS if s[0] == name)
            nid = "s_" + slug(name)
            nodes[nid] = Node(nid, f"Vít {kind}", link, "screw:" + kind,
                              [(screw_mesh(kind, R, t), "screw")], u=np.asarray(sc[3], float), cad=name)
        elif name.startswith("01_base_leg"):
            k = name.split("#")[1]
            v, f = step_mesh(c["step"])
            nid = f"p01_base_leg_{k}"
            colour, label = PART_INFO["01_base_leg"]
            nodes[nid] = Node(nid, f"{label} {k}", link, "printed", [(to_mesh(v, f, R, t), colour)], cad=name)
        elif name in PART_INFO:
            v, f = step_mesh(c["step"])
            colour, label = PART_INFO[name]
            nodes["p" + name] = Node("p" + name, label, link, "printed", [(to_mesh(v, f, R, t), colour)],
                                     cad=name)
        elif name.endswith(("MG996R", "MG90S")):
            j, model = name.split()
            v, f = step_mesh(c["step"], 0.08, 0.5)
            meshes = [(to_mesh(v, f, R, t), "mg996r" if model == "MG996R" else "mg90s")]
            if j in splines:
                meshes.append((splines[j], "spline"))
            nodes[f"servo_{j}"] = Node(f"servo_{j}", f"Servo {model} · {j} {SERVO_ROLE[j]} (kênh {CHANNEL[j]})",
                                       link, "servo", meshes, cad=name)
        elif name.endswith(" horn"):
            j = name.split()[0]
            v, f = step_mesh(c["step"], 0.05, 0.4)
            stem = om.SERVO_POSES[name][0]
            label = ("Horn nhôm 25T" if stem == "Servo-Horn-25T" else
                     "Horn MG90S 4 nhánh" if stem.endswith("4") else
                     "Horn MG90S 2 nhánh" if stem.endswith("2") else "Horn MG90S 1 nhánh")
            nodes[f"horn_{j}"] = Node(f"horn_{j}", f"{label} · {j}", link, "horn",
                                      [(to_mesh(v, f, R, t), "alu" if stem == "Servo-Horn-25T" else "horn9")],
                                      cad=name)
        elif name == "Uno":
            nodes["uno"] = Node("uno", "Arduino Uno R3", link, "board", uno_meshes(R, t), cad=name)
        elif name == "PCA9685 shield":
            v, f = step_mesh(c["step"])
            nodes["shield"] = Node("shield", "Shield PCA9685 16 kênh", link, "board",
                                   [(to_mesh(v, f, R, t), "shield")], cad=name)
        else:
            raise SystemExit(f"no node for component {name}")
    jack, nut = jack_meshes()
    nodes["jack"] = Node("jack", "Jack DC 5.5×2.1 · nguồn servo 6 V", "base", "jack", jack)
    nodes["jack_nut"] = Node("jack_nut", "Đai ốc jack (siết từ trong)", "base", "jack", nut)
    nodes["power_leads"] = Node("power_leads", "Dây nguồn: jack → cầu đấu V+ / GND", "base", "wire", power_leads())
    for j, route in oc.routes().items():
        pts = cable_points(route)
        nodes[f"cable_{j}"] = Node(f"cable_{j}", f"Dây servo {j} → kênh {CHANNEL[j]}", "base", "wire",
                                   [(tube(pts, oc.R_CABLE), f"c{j}")])
        nodes[f"cable_{j}"].ends = (np.asarray(pts[0]) * MM, np.asarray(pts[-1]) * MM)
    return nodes


def write_glb(nodes, path):
    def linear(c):              # glTF base colours are linear; MATERIALS are sRGB as seen on screen
        c /= 255.0
        return round(255.0 * (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4))
    mats = {}
    for key, (hexc, metal, rough) in MATERIALS.items():
        rgb = [linear(int(hexc[i:i + 2], 16)) for i in (1, 3, 5)]
        mats[key] = trimesh.visual.material.PBRMaterial(name=key, baseColorFactor=rgb + [255],
                                                        metallicFactor=metal, roughnessFactor=rough)
    scene = trimesh.Scene()
    for n in nodes.values():
        for i, (mesh, mat) in enumerate(n.meshes):
            mesh.visual = trimesh.visual.TextureVisuals(material=mats[mat])
            name = n.id if i == 0 else f"{n.id}__{i}"
            scene.add_geometry(mesh, node_name=name, geom_name=name, parent_node_name=None if i == 0 else n.id)
    data = trimesh.exchange.gltf.export_glb(scene, include_normals=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return data


# ----------------------------------------------------------------------------- kinematics
_world = {}


def link_world(link, q):
    """4 x 4 world matrix (metres) of a link for joint values q (degrees), from oa_sweep.world."""
    key = (link, tuple(sorted(q.items())))
    if key not in _world:
        qq = {lk: q[j] for lk, j in JOINT_OF_LINK.items() if j != "grip"}
        grip_val = q.get("grip", 0.0)
        qq["dx"] = grip_val
        qq["gear"] = math.degrees(grip_val / 8.4)
        tr = sw.world(link, qq)
        M = np.eye(4)
        for r in range(3):
            for c in range(4):
                M[r, c] = tr.Value(r + 1, c + 1)
        M[:3, 3] *= MM
        _world[key] = M
    return _world[key]


def links_json():
    out = {}
    for link, spec in sw.LINKS.items():
        if spec is None:
            out[link] = None
            continue
        parent, kind, a, b = spec
        if kind == "rot":
            out[link] = dict(parent=parent, type="rot", q=JOINT_OF_LINK[link],
                             point=[round(v * MM, 6) for v in a], axis=list(map(float, b)))
        else:
            out[link] = dict(parent=parent, type="slide", q="grip", side=a, stroke=1e-3)
    return out


# ----------------------------------------------------------------------------- timeline
def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


class Manual:
    """Imperative timeline in assembly order. A step is the state after its action; `enter`
    gives the path (offsets) the moving nodes follow from the previous state."""

    def __init__(self, nodes):
        self.n = nodes
        self.vis = {k: False for k in nodes}
        self.off = {k: ZERO.copy() for k in nodes}
        self.q = dict(Q0)
        self.steps = []
        self.phase = 0
        self.entered = set()

    def ids(self, prefix):
        out = [k for k, n in self.n.items() if n.cad and n.cad.startswith(prefix) and n.kind.startswith("screw")]
        if not out:
            raise KeyError(prefix)
        return out

    def show(self, ids, off=None):
        for k in ids:
            self.vis[k] = True
            if off is not None:
                self.off[k] = np.asarray(off, float).copy()
            if self.phase >= 1:
                self.entered.add(k)

    def hide(self, ids):
        for k in ids:
            self.vis[k] = False

    def place(self, ids, off):
        for k in ids:
            self.off[k] = np.asarray(off, float).copy()

    def step(self, title, text, notes=(), fasteners=(), focus=None, context=(), labels=None, enter=None,
             ghost=(), view=None, stagger=True):
        focus = list(focus) if focus is not None else [k for k in self.n if self.vis[k]]
        # label: (node, text, anchor point m, direction of the tag from the anchor); None = defaults
        labels = [(k, None, None, None) for k in focus[:1]] if labels is None else \
            [(l, None, None, None) if isinstance(l, str) else tuple(l) + (None,) * (4 - len(l)) for l in labels]
        self.steps.append(dict(
            phase=self.phase, title=title, text=text, notes=list(notes), fasteners=list(fasteners),
            focus=focus, context=list(context), labels=labels, enter=enter or {}, ghost=list(ghost), stagger=stagger,
            view=unit(view if view is not None else DEFAULT_VIEW), q=dict(self.q),
            vis=dict(self.vis), off={k: v.copy() for k, v in self.off.items()}))

    def add(self, ids, d, title, text, notes=(), at=None, path=None, view=None, **kw):
        """Parts appear displaced by d (m) from where they go (or follow `path`, offsets relative
        to it), then slide in; `at` = the offset they go to (a sub-assembly built beside)."""
        if at is not None:
            self.place(ids, at)
        rel = path if path is not None else [d]
        enter = {k: [self.off[k] + np.asarray(p, float) for p in rel] for k in ids}
        self.show(ids)
        kw.setdefault("focus", ids)
        self.step(title, text, notes=notes, enter=enter,
                  view=view if view is not None else DEFAULT_VIEW + 1.0 * unit(rel[0]), **kw)

    def fasten(self, ids, title, text, notes=(), at=None, dist=0.022, extra=(), **kw):
        """Screws appear along their axis, `dist` before the seat, and go in together."""
        if at is not None:
            self.place(ids, at)
        kind = self.n[ids[0]].kind.split(":")[1]
        enter = {k: [self.off[k] - self.n[k].u * dist] for k in ids}
        u = np.mean([self.n[k].u for k in ids], axis=0)
        u = unit(u) if np.linalg.norm(u) > 0.5 else Y
        self.show(ids)
        label = f"{len(ids)} × Vít {kind}" if len(ids) > 1 else f"Vít {kind}"
        kw.setdefault("labels", [(ids[0], label)])
        kw.setdefault("view", DEFAULT_VIEW - 1.4 * u)
        self.step(title, text, notes=notes, fasteners=[{"type": kind, "count": len(ids)}, *extra],
                  focus=ids, enter=enter, **kw)

    def move(self, ids, waypoints, final, title, text, notes=(), **kw):
        """Carry a group already shown: through `waypoints` (absolute offsets) to `final`."""
        enter = {k: [self.off[k].copy()] + [np.asarray(w, float) for w in waypoints] for k in ids}
        self.place(ids, final)
        kw.setdefault("focus", ids)
        self.step(title, text, notes=notes, enter=enter, stagger=False, **kw)


def script(m):
    n = m.n
    S = m.ids
    every = list(n)
    printed = [k for k in n if n[k].kind == "printed"]
    cables = [f"cable_{j}" for j in CHANNEL]
    servos = [f"servo_J{i}" for i in range(1, 7)]
    legs = [f"p01_base_leg_{k}" for k in range(1, 5)]
    leg_screws = S("leg ")
    deck_grp = ["p01_base_deck", "servo_J1", *S("J1 tab M4")]
    link_of = {k: v.link for k, v in n.items()}
    arm_links = {"turret", "upper", "forearm", "wrist", "hand", "gear", "slide_a", "slide_b"}
    arm = [k for k in every if link_of[k] in arm_links]
    structure = [k for k in every if k not in cables and k != "power_leads"]

    def outward(k):
        """Horizontal direction from the J1 axis to a leg (or to the leg a leg screw holds)."""
        cad = n[k].cad or ""
        leg = k if k in legs else f"p01_base_leg_{cad.split()[1]}"
        c = n[leg].bounds.mean(0)
        return unit((c[0], 0.0, c[2]))

    # ------------------------------------------------------------ 0 overview
    m.phase = 0
    m.show(structure)
    m.q = dict(DEMO["pick"])
    m.step("open_arm_5dof — cánh tay robot 5 bậc tự do",
           "Cánh tay khớp nối tiếp 5 bậc tự do và cụm kẹp song song Techniccontroller: 23 file STL in PETG "
           "(26 chi tiết in, gồm 4× 01_base_leg, 3 vòng dưỡng J5 và 3 biến thể bánh răng J6) cộng thêm hộp đế độc lập "
           "a03s_phonebox_stand.stl (1 chi tiết, tổng 24 file STL / 27 chi tiết in). Dùng 4 servo MG996R cho J1 đế, "
           "J2 vai, J3 khuỷu, J4 gập cổ tay và 2 servo MG90S cho J5 xoay cổ tay, J6 kẹp. Tích hợp giá đỡ điện thoại "
           "overhead Samsung Galaxy A03s làm camera thị giác AI. Tầm với thực 337.45 mm tính từ trục vai J2.",
           ["Kéo để xoay mô hình, chụm hai ngón (hoặc cuộn chuột) để thu phóng",
            "Nút ← Trước / Tiếp → hoặc phím mũi tên để chuyển bước"],
           focus=structure, labels=[], view=(0.9, 0.5, 1.0))
    m.q = dict(Q0)
    m.step("Tư thế lắp: mọi servo ở giữa hành trình (1500 µs)",
           "Hình trong hướng dẫn là tư thế 0 của mô hình CAD: cánh tay thẳng đứng, mọi khớp ở giữa "
           "hành trình, kẹp mở tối đa (stroke 0 mm, khoảng hở hàm 45.85 mm). Mỗi servo được đưa về giữa (xung 1500 µs) "
           "trước khi gắn horn và mỗi khâu được gắn đúng như hình, nên khi cấp lệnh 1500 µs cho cả sáu kênh cánh tay đứng đúng "
           "tư thế này.",
           ["Trục J2 cao 128 mm, J3 248 mm, J4 335 mm; mặt horn J5 ở 391.65 mm",
            "Không xoay trục servo bằng tay sau khi đã cân giữa"],
           focus=structure, labels=[])
    explode = {"base": 0.0, "turret": 0.07, "upper": 0.12, "forearm": 0.17, "wrist": 0.215, "hand": 0.255, "gear": 0.29, "slide_a": 0.29, "slide_b": 0.29}
    for k, node in n.items():
        if not m.vis[k]:
            continue
        lk = node.link
        dy = explode.get(lk, 0.29)
        o = dy * Y
        if k in deck_grp or (node.cad or "").startswith("deck M4"):
            o = 0.035 * Y
        if k == "shield":
            o = 0.012 * Y
        if k in legs or (node.cad or "").startswith("leg "):
            o = 0.035 * outward(k)
        if lk == "slide_a":
            o = o - 0.02 * X
        elif lk == "slide_b":
            o = o + 0.02 * X
        if k.startswith("pa03s_stand"):
            o = 0.04 * Y + 0.03 * outward("p01_base_leg_4")
        if node.u is not None:
            o = o - node.u * 0.014
        m.place([k], o)
    m.step("Các khâu của cánh tay và giá đỡ camera",
           "Đế cố định (tháp, sàn đỡ J1, 4 chân, Uno + shield, giá đỡ A03s) · mâm xoay 02 quanh J1 · cánh "
           "tay chính 03 quanh J2 · cẳng tay 04 quanh J3 mang servo J4 inline · khâu cổ tay 05 quanh J4 có "
           "rãnh thoát dây sống lưng · bàn kẹp 06 xoay quanh J5 · cơ cấu kẹp trượt song song 07–10 do servo J6 dẫn động.",
           ["Màu xanh và cam xen kẽ: dễ dàng phân biệt các khâu khi lắp ráp"],
           focus=structure, labels=[], ghost=["p01_base_tower"], view=(0.9, 0.35, 1.0))
    m.place(every, ZERO)
    m.step("Vật tư và vít lắp ráp",
           "Mua sẵn: 4 servo MG996R (J1..J4), 2 servo MG90S (J5, J6), 4 horn nhôm 25T đĩa Ø20 (thêm 1 đĩa cho J4), horn MG90S 4 nhánh "
           "kèm servo, Arduino Uno R3 + shield PCA9685, jack DC 5.5×2.1 bắt panel ren Ø11.8, dây nối dài servo 30 cm, "
           "nguồn bắt buộc 6 V ≥ 5 A (in PETG 30–40% infill, ≥ 4 thành). Tầm với thực 337.45 mm. "
           "Vít lắp ráp: 45× M4×12 tự taro (39 trên cánh tay + 6 cho 3 khớp giá đỡ A03s lỗ mồi mù Ø3.40 mm, 0 đai ốc, 0 M4×16), "
           "17× M3×6, 4× M2×6, 4× M1.7×5 (horn MG90S). "
           "Vít tâm đi kèm servo: 4× vít tâm M3 cho horn 25T (J1–J4) và 2× vít tâm M2.5×6 cho horn J5 & bánh răng J6 (09_tc_spur_gear).",
           ["Cánh tay (64 vít): M4×12 (39: tai MG996R 16, trục phụ J2–J4 3, chân đế 8, sàn đỡ 4, cụm kẹp 06↔07↔08 8) · M3×6 (17: Uno 2, horn 25T 15) · M2×6 (4: tai MG90S J5/J6) · M1.7×5 (4: horn J5 → bích 06)",
            "Giá đỡ A03s 4-module: dùng chung 6× M4×12 tự taro vào lỗ mồi mù Ø3.40 mm (ăn ren 7.4 mm, KHÔNG cần mua thêm M4×16 hay đai ốc M4; chỉ mua duy nhất 1 đĩa tròn kim loại 25T cho J4)",
            "Vít tâm trục servo (vật tư rời đi kèm servo): 4× M3 cho horn 25T J1–J4 và 2× M2.5×6 cho horn J5 & bánh răng J6 (09_tc_spur_gear)",
            "Nguồn & in 3D: bắt buộc nguồn 6 V ≥ 5 A cho tầm với thực 337.45 mm; in PETG 30–40% infill, ≥ 4 walls; dùng lục giác 3 mm cho deck M4",
            "Gói in 3D: open_arm_5dof_one_shot_print.zip (24 file STL / 27 chi tiết) & open_arm_v2_in_3d_lan_2.zip (19 file STL Đợt 2) — 23 file cánh tay/giá đỡ in 0% support; riêng a03s_phonebox_stand.stl BẮT BUỘC bật Support Everywhere (ngưỡng 45°, KHÔNG dùng Normal + Touching Buildplate vì 61.2% / 6,031.2 mm² overhang nằm trên thân nhựa phía dưới)",
            "Bộ in STL và bảng vít chi tiết: cad/stl/README.md"],
           fasteners=[{"type": "M4×12", "count": 39}, {"type": "M3×6", "count": 17},
                      {"type": "M2×6", "count": 4}, {"type": "M1.7×5", "count": 4}],
           focus=structure, labels=[])

    m.hide(every)
    m.show(servos)
    bench = {s: np.array([-0.075 + 0.075 * (i % 3), 0.0, 0.035 - 0.07 * (i // 3)]) for i, s in enumerate(servos)}
    for s in servos:
        b = n[s].bounds
        m.place([s], bench[s] - np.array([(b[0][0] + b[1][0]) / 2, b[0][1], (b[0][2] + b[1][2]) / 2]))
    m.step("Chuẩn bị: cân giữa 6 servo (1500 µs)",
           "Nạp firmware open_arm_test_servos vào Uno: giữ các kênh 8–13 ở xung 1500 µs. Cắm shield, cấp "
           "6 V vào cầu đấu V+/GND của shield và cáp USB cho Uno. Cắm lần lượt từng servo vào kênh tương ứng cho "
           "trục tự quay về giữa rồi rút ra.",
           ["Sau khi cân giữa, tuyệt đối không xoay trục servo bằng tay",
            "Dây servo: nâu/đen → GND, đỏ → V+, cam/vàng → tín hiệu S",
            "J4 dùng MG996R tải cao nên dùng thẳng vít M4x12, không cần khoan tai!"],
           focus=servos, labels=[(s, f"{s[-2:]} · {n[s].label.split()[1]}") for s in servos], view=(0.2, 1.1, 1.0))
    m.place(servos, ZERO)
    m.hide(servos)

    # ------------------------------------------------------------ 1 base floor
    m.phase = 1
    m.add(["p01_base_tower"], 0.05 * Y, "Đặt tháp đế lên bàn",
          "Tháp trụ Ø108 × 83, thành 3 mm. Trên sàn có 4 trụ đỡ Uno và 4 cột đỡ sàn servo J1; cửa USB-B "
          "13 × 12 sát sàn và lỗ jack DC Ø12 ở cùng một phía (+z, gọi là mặt trước). Bốn lưỡi ở chân "
          "tháp nhận 4 chân.", ["In đáy tháp úp bàn, không cần support"])
    m.show(legs)
    enter = {k: [0.045 * Y + 0.03 * outward(k)] for k in legs}
    m.step("Chụp 4 chân 01_base_leg lên 4 lưỡi của tháp",
           "Bốn chân giống hệt nhau. Ngàm ở gốc mỗi chân chụp từ trên xuống một lưỡi ở chân tháp; đầu chân "
           "có lỗ Ø4.5 để bắt bàn bằng bu lông M4 hoặc kẹp C. Sải chân 336 × 320 mm.",
           ["Chân in nằm phẳng, gân hướng lên"], focus=legs, enter=enter, labels=[(legs[0], None)],
           context=["p01_base_tower"], view=(0.6, 1.0, 0.9))
    m.fasten(leg_screws, "Bắt 8 vít M4×12 giữ chân",
             "Mỗi chân 2 vít, vặn từ trên xuống qua lỗ thông Ø4.4 của chân vào lỗ mồi Ø3.4 của lưỡi tháp "
             "(ăn ren 6 mm).", ["Vít tự taro: vặn chậm, dừng khi đầu vít vừa chạm mặt chân"],
             context=legs + ["p01_base_tower"])
    g_tower = ["p01_base_tower"]
    m.add(["uno"], 0.07 * Y, "Đặt Arduino Uno lên 4 trụ trên sàn tháp",
          "Dán một lớp băng cách điện lên đỉnh vỏ USB-B trước (đáy shield nằm trên nó, cách 0.1 mm). "
          "Hạ Uno xuống 4 trụ, cổng USB-B và jack của Uno quay ra mặt trước, vỏ USB-B áp vào cửa 13 × 12. "
          "Hai lỗ bo sát USB và jack lồng vào hai chốt in Ø2.9.",
          ["Cổng USB-B nhìn ra cửa sát sàn: cắm cáp từ ngoài tháp"],
          ghost=g_tower, context=["p01_base_tower"], view=(0.5, 0.9, 1.0))
    m.fasten(S("Uno M3"), "Bắt 2 vít M3×6 giữ Uno",
             "Hai vít ở hai lỗ bo xa cổng, vào lỗ mồi Ø2.5 của trụ Ø6 (ăn ren 4.35 mm sau khi qua bo 1.65).",
             ["Hai lỗ sát USB và jack không đủ chỗ cho đầu vít: chỉ dùng chốt in"],
             ghost=g_tower, context=["uno"])
    m.add(["shield"], 0.05 * Y, "Cắm shield PCA9685 lên Uno",
          "Cắm thẳng các hàng chân của shield vào hàng rào chân của Uno. Cầu đấu nguồn servo V+/GND của "
          "shield nằm ở mép trước, ngay dưới lỗ jack DC. Mô hình shield là khối bao gồm cả giắc servo cắm "
          "đứng (đỉnh cao 37.9 mm).", ["Kiểm tra băng cách điện trên vỏ USB-B trước khi cắm"],
          ghost=g_tower, context=["uno"], view=(0.5, 0.9, 1.0))
    m.add(["jack"], 0.035 * Z, "Lắp jack DC 6 V vào lỗ Ø12",
          "Jack DC 5.5 × 2.1 bắt panel (ren Ø11.8) luồn từ ngoài vào lỗ Ø12 ở thành trước, cao 45 mm; mặt "
          "bích tựa lên mặt phẳng Ø18 của thành tháp.", ["Jack là mô hình minh hoạ, không có trong CAD"],
          context=["p01_base_tower"], view=(0.7, 0.4, 1.0))
    m.add(["jack_nut"], -0.02 * Z, "Siết đai ốc jack từ trong tháp",
          "Luồn đai ốc qua miệng tháp, vặn vào ren của jack từ phía trong cho tới khi jack không xoay.",
          [], ghost=g_tower, context=["jack", "shield"], view=(0.8, 1.0, 0.4),
          fasteners=[{"type": "Đai ốc jack", "count": 1}])
    m.show(["power_leads"])
    m.step("Nối dây jack vào cầu đấu V+ / GND của shield",
           "Hai dây ngắn từ chân jack xuống cầu đấu nguồn servo của shield ngay bên dưới: chân giữa (+) → "
           "V+ bằng dây đỏ, vỏ (−) → GND bằng dây đen. Đây là nguồn 6 V riêng cho servo.",
           ["Kiểm tra cực tính của nguồn trước khi cắm (thường là tâm dương)",
            "Không nối nguồn 6 V vào chân 5V hay jack DC của Uno"],
           focus=["power_leads", "jack"], context=["shield"], ghost=g_tower, view=(1.0, 0.7, 0.6))

    # ------------------------------------------------------------ 2 deck, J1 servo, turret
    m.phase = 2
    B = np.array([0.19, 0.0, 0.0])
    m.add(["p01_base_deck"], 0.04 * Y, "Đặt sàn đỡ 01_base_deck cạnh tháp",
          "Cụm sàn đỡ được lắp ngoài tháp rồi mới đặt vào. Sàn Ø101 × 4 có hai gối đỡ tai servo, ô hở cho "
          "thân servo, rãnh cho khối ra dây và một khe cho bó dây của cánh tay.",
          at=B, context=["p01_base_tower"], view=(0.6, 0.8, 1.0))
    m.add(["servo_J1"], 0.06 * Y, "Đặt servo J1 vào sàn đỡ",
          "Servo MG996R J1 (đã cân giữa) thả từ trên xuống: thân lọt qua ô hở, khối ra dây qua rãnh, hai "
          "tai nằm trên hai gối. Trục ra hướng lên, sẽ nằm đúng trục xoay J1.",
          ["Không dùng đệm cao su của servo"], at=B, context=["p01_base_deck"], view=(0.6, 0.8, 1.0))
    m.fasten(S("J1 tab M4"), "Bắt 4 vít M4×12 qua tai servo J1",
             "Vít qua 4 lỗ tai vào lỗ mồi Ø3.4 xuyên qua sàn và gối đỡ.", at=B,
             context=["servo_J1", "p01_base_deck"])
    m.move(deck_grp, [B + 0.07 * Y, 0.07 * Y], ZERO, "Đưa cụm sàn đỡ vào tháp",
           "Cắm dây servo J1 vào kênh 12 của shield trước (sau bước này shield bị sàn đỡ che). Nhấc cụm "
           "lên trên miệng tháp rồi hạ xuống cho 4 lỗ của sàn trùng 4 cột.",
           ["Dây J1: kênh 12 (như servo đế của v2rad)"], context=["p01_base_tower"], ghost=g_tower,
           labels=[("p01_base_deck", None)], view=(0.8, 0.8, 0.9))
    m.show(["cable_J1"])
    m.fasten(S("deck M4"), "Bắt 4 vít M4×12 giữ sàn đỡ vào 4 cột",
             "Vít qua lỗ thông Ø4.4 của sàn vào lỗ mồi của 4 cột Ø10 (ăn ren 8 mm). Dây servo J1 đi từ khối "
             "ra dây xuống mép shield, ngoài hình chiếu thân servo.",
             ["Dùng chìa lục giác 3 mm để siết thẳng 4 vít deck M4",
              "Giắc cắm trên shield phải nằm ngoài hình chiếu thân servo J1 (|z| > 11 mm)"],
             context=deck_grp + ["cable_J1", "shield"], ghost=g_tower,
             labels=[(S("deck M4")[0], "4 × Vít M4×12"), ("cable_J1", "Dây J1 → kênh 12")])
    m.add(["horn_J1"], 0.04 * Y, "Lắp horn nhôm 25T lên trục servo J1",
          "Horn đĩa Ø20: cổ (r 4.5) quay xuống servo, mặt phẳng hướng lên. Ấn lên then hoa khi servo đang ở "
          "giữa.", context=["servo_J1", "p01_base_deck"], view=(0.6, 0.9, 1.0))
    m.add(["p02_turret_joint1"], 0.07 * Y, "Đặt mâm xoay 02_turret_joint1 lên horn",
          "Đĩa horn lọt vào hốc ở mặt dưới mâm; mâm Ø108 phủ miệng tháp. Xoay mâm cho cổ (khung servo J2) "
          "nằm như hình, ống dây ngầm của mâm thẳng trên khe dây của sàn đỡ.",
          context=["p01_base_tower"], view=(0.7, 0.7, 1.0))
    m.fasten(S("J1 horn M3"), "Bắt vít tâm horn và 3 vít M3×6 giữ mâm",
             "Vít tâm (kèm servo) qua lỗ Ø6.5 ở giữa mâm vào trục servo; 3 vít M3×6 từ trên mâm vào 3 lỗ ren "
             "của horn (vòng lỗ Ø14).",
             ["Làm bước này trước khi lắp servo J2: thân servo J2 sẽ che các vít"],
             extra=[{"type": "Vít tâm horn", "count": 1}], context=["p02_turret_joint1"])

    # ------------------------------------------------------------ 3 shoulder J2, upper arm
    m.phase = 3
    m.add(["servo_J2"], 0.06 * Z, "Đẩy servo J2 vào hốc của mâm xoay",
          "Luồn đầu cắm dây servo J2 xuống ống ngầm 10 × 12 của mâm trước, rồi đẩy servo vào hốc theo chiều "
          "−z cho tới khi tai áp mặt hốc. Trục ra ở trên, đúng trục vai J2 (cao 128 mm).",
          context=["p02_turret_joint1"])
    m.fasten(S("J2 MG996R tab M4"), "Bắt 4 vít M4×12 qua tai servo J2",
             "Vít qua 4 lỗ tai vào lỗ mồi Ø3.4 ở khung servo của mâm.", context=["servo_J2", "p02_turret_joint1"])
    m.add(["horn_J2"], 0.04 * Z, "Lắp horn nhôm 25T lên trục servo J2",
          "Mặt phẳng của horn hướng ra +z, cổ về phía servo; ấn lên then hoa khi servo J2 ở giữa.",
          context=["servo_J2", "p02_turret_joint1"])
    m.add(["p03_upper_arm_joint2"], 0.08 * Y, "Đặt cánh tay chính 03_upper_arm_joint2",
          "Càng chữ U ôm cổ mâm xoay: má A (phía +z) áp lên horn, đĩa horn lọt vào hốc Ø20.6 của má A; má "
          "B ôm vách sau của cổ. Cánh tay thẳng đứng như hình (servo J2 ở giữa). L1 = 120 mm từ J2 tới J3.",
          context=["p02_turret_joint1"], view=(0.8, 0.5, 1.0))
    m.fasten(S("J2 horn M3"), "Bắt 4 vít M3×6 qua má A vào horn J2",
             "Bốn vít qua má A vào 4 lỗ ren của đĩa horn, ăn ren trọn chiều dày đĩa 2.0 mm.",
             context=["p03_upper_arm_joint2"])
    m.fasten(S("J2 pivot M4"), "Bắt vít M4×12 trục phụ qua má B",
             "Vít qua lỗ Ø4.4 của má B vào lỗ mồi mù Ø3.4 sâu 6.7 ở vách sau của cổ, vặn tới khi chạm đáy. "
             "Vít là chốt và cữ chặn: má B còn hở 0.3 mm để khớp quay.",
             ["Không siết thêm sau khi vít chạm đáy", "Kiểm tra: cánh tay quay nhẹ quanh J2 khi servo chưa cấp điện"],
             context=["p03_upper_arm_joint2", "p02_turret_joint1"])

    # ------------------------------------------------------------ 4 elbow J3, forearm & J4 inline
    m.phase = 4
    m.add(["servo_J3"], 0.06 * Z, "Đẩy servo J3 vào buồng khuỷu của 03",
          "Servo MG996R J3 vào buồng servo ở đầu khuỷu của cánh tay chính theo chiều −z, giống servo J2. Dây "
          "của nó đi vào rãnh sống lưng phía sau.", context=["p03_upper_arm_joint2"])
    m.fasten(S("J3 MG996R tab M4"), "Bắt 4 vít M4×12 qua tai servo J3",
             "Vít qua 4 lỗ tai vào lỗ mồi Ø3.4 của buồng servo.", context=["servo_J3", "p03_upper_arm_joint2"])
    m.add(["horn_J3"], 0.04 * Z, "Lắp horn nhôm 25T lên trục servo J3",
          "Mặt phẳng hướng ra +z; ấn lên then hoa khi servo J3 ở giữa.", context=["servo_J3", "p03_upper_arm_joint2"])
    m.add(["p04_forearm_joint3"], 0.07 * Y, "Đặt cẳng tay 04_forearm_joint3",
          "Càng chữ U của 04 ôm đầu khuỷu: má A áp horn J3 (đĩa lọt vào hốc), má B ở mặt sau. Cẳng tay thẳng "
          "đứng như hình. L2 = 87 mm từ J3 tới J4; thân cẳng tay rỗng mang servo J4 đặt dọc bên trong.",
          context=["p03_upper_arm_joint2"], view=(0.8, 0.5, 1.0))
    m.fasten(S("J3 horn M3"), "Bắt 4 vít M3×6 qua má A vào horn J3",
             "Như khớp vai: bốn vít qua má A vào 4 lỗ ren của đĩa horn.", context=["p04_forearm_joint3"])
    m.fasten(S("J3 pivot M4"), "Bắt vít M4×12 trục phụ khuỷu qua má B",
             "Vít qua má B của 04 vào lỗ mồi mù của 03, vặn tới khi chạm đáy (má B hở 0.3 mm).",
             ["Không siết thêm sau khi vít chạm đáy"], context=["p04_forearm_joint3", "p03_upper_arm_joint2"])
    m.add(["servo_J4"], 0.05 * Y, "Thả servo MG996R J4 vào khoang cẳng tay 04",
          "Servo J4 (MG996R kim loại tải cao) đặt thẳng đứng dọc theo thân cẳng tay 04 (kiểu inline), trục then hoa "
          "nhô ra phía má A đúng tâm trục gập cổ tay J4 (cao 335 mm). Dây servo J4 đi ra ngoài sống lưng.",
          context=["p04_forearm_joint3"], view=(0.8, 0.5, 1.0))
    m.fasten(S("J4 tab M4"), "Bắt 4 vít M4×12 qua tai servo J4",
             "Bốn vít M4×12 tự taro vặn qua 4 lỗ tai của MG996R vào lỗ mồi Ø3.4 trên vách cẳng tay 04.",
             context=["servo_J4", "p04_forearm_joint3"])
    m.add(["horn_J4"], 0.04 * Z, "Lắp đĩa horn nhôm 25T lên trục servo J4",
          "Đĩa horn nhôm 25T ấn lên then hoa servo J4 khi servo đang ở góc 1500 µs (giữa hành trình). Mặt phẳng "
          "hướng ra ngoài (+z) để ôm khâu 05.",
          context=["servo_J4", "p04_forearm_joint3"])

    # ------------------------------------------------------------ 5 wrist J4 pitch, J5 roll & rear slot
    m.phase = 5
    m.add(["p05b_j4_bushing"], -0.04 * Z, "Lắp bạc lót 05b_j4_bushing vào trục phụ má B",
          "Bạc lót in 05b đệm giữa lỗ má B của khâu 05 và cẳng tay 04, giúp khớp gập J4 triệt tiêu hoàn toàn "
          "độ rơ cơ khí và xoay êm ái.",
          context=["p04_forearm_joint3"], view=(-0.8, 0.5, -1.0))
    m.add(["p05_wrist_pitch_joint4"], 0.05 * Y, "Lắp khâu cổ tay 05_wrist_pitch_joint4 vào chạc",
          "Càng chữ U của khâu 05 ôm đầu cẳng tay 04: má A tựa lên đĩa horn 25T của J4, má B ôm bạc lót 05b. "
          "Khâu 05 mang khoang đặt servo xoay J5 thẳng đứng.",
          context=["p04_forearm_joint3", "p05b_j4_bushing", "horn_J4"], view=(0.8, 0.5, 1.0))
    m.fasten(S("J4 horn M3"), "Bắt 4 vít M3×6 qua má A vào horn 25T của J4",
             "Bốn vít M3×6 qua 4 lỗ thông của má A vào 4 lỗ ren M3 của đĩa horn nhôm 25T. Khâu 05 liên kết "
             "cứng vững tuyệt đối với trục servo J4, không bị trượt hay rơ.",
             context=["p05_wrist_pitch_joint4", "horn_J4"])
    m.fasten(S("J4 pivot M4"), "Bắt vít M4×12 trục phụ má B qua bạc lót 05b",
             "Vít M4×12 qua má B và bạc lót 05b vào lỗ mồi cẳng tay 04, vặn tới khi chạm đáy cữ chặn.",
             ["Không siết quá chặt sau khi vít chạm đáy: đảm bảo khớp J4 gập nhẹ nhàng"],
             context=["p05_wrist_pitch_joint4", "p05b_j4_bushing", "p04_forearm_joint3"])
    m.add(["servo_J5"], 0.05 * Y, "Thả servo MG90S J5 vào khoang khâu 05",
          "Servo MG90S J5 đặt dọc từ trên xuống trong khoang khâu 05, trục ra hướng lên (+y) đúng tâm trục xoay roll. "
          "Dây servo J5 thoát thẳng ra phía +X qua rãnh thoát dây 10×8 mm!",
          ["Rãnh thoát dây +X 10×8 mm ở khâu 05 giúp đầu cắm DuPont 3-pin lọt qua dễ dàng mà không cắt vào gốc Má B!"],
          context=["p05_wrist_pitch_joint4"], view=(0.7, 0.8, 1.0))
    m.fasten(S("J5 tab M2"), "Bắt 2 vít M2×6 giữ tai servo J5",
             "Hai vít M2×6 từ trên xuống qua tai servo MG90S (lỗ bên +X đi qua giếng Ø4.4 trên cổ bạc) vào lỗ mồi Ø1.7 của khâu 05.",
             context=["servo_J5", "p05_wrist_pitch_joint4"])
    m.add(["horn_J5"], 0.03 * Y, "Lắp horn MG90S 4 nhánh lên trục servo J5",
          "Horn nhựa 4 nhánh ấn lên trục then hoa của MG90S J5 khi servo đang ở góc cân giữa 1500 µs.",
          context=["servo_J5"], view=(0.7, 0.7, 1.0))
    m.add(["p06_wrist_roll_adapter"], 0.04 * Y, "Chụp bàn kẹp xoay 06_wrist_roll_adapter lên horn J5",
          "Khâu 06 có ngàm khít 0.12 mm ôm trọn 4 nhánh của horn J5, cổ trượt Ø32.30 mm ôm kín 5.3 mm + mặt tì dọc trục 0.25 mm lên vai cổ bạc khâu 05 và gờ chặn cữ xoay ±95°. "
          "4 cửa sổ bên hông mở rộng sẵn để lùa đầu vít M4×12 siết từ dưới bích 06 lên đế kẹp 07.",
          context=["p05_wrist_pitch_joint4", "horn_J5"], view=(0.7, 0.6, 1.0),
          fasteners=[{"type": "Vít tâm horn", "count": 1}])
    m.fasten(S("J5 horn M1.7"), "Bắt vít từ mặt dưới horn J5 lên bích 06",
             "Vít nhỏ tự taro M1.7×5 (đi kèm túi servo MG90S) bắt từ mặt dưới cánh horn J5 vào lỗ mồi mù Ø1.40 mm của khâu 06 (hốc thoát đầu vít Ø22.4 trên cổ bạc 05).",
             ["BẮT BUỘC doa lỗ trên sừng nhựa MG90S-Horn-4 từ Ø1.0 mm lên Ø1.8 mm trước khi bắt M1.7×5 vào lỗ mồi Ø1.40 mm trên 06 (khuyên chỉ cần bắt 2 vít ở 2 cánh dài ±X + chấm keo epoxy mỏng vào hốc 0.12 mm của 06 để tránh nứt 2 cánh ngắn ±Z)",
              "Lưu ý bước tiếp theo: xoay cổ tay J5 = ±90° trước khi siết 4 vít TC base M4 (06 → 07) để luồn chìa lục giác 3 mm thẳng trục"],
             context=["p06_wrist_roll_adapter", "horn_J5"])

    # ------------------------------------------------------------ 6 parallel gripper Techniccontroller
    m.phase = 6
    tc_ctx = ["p06_wrist_roll_adapter"]
    m.add(["p07_tc_base_plate"], 0.03 * Y, "Đặt tấm đế kẹp 07_tc_base_plate lên khâu 06",
          "Tấm đế 07 mặt đáy đặc 100% tiếp xúc phẳng lên đỉnh khâu 06, định vị servo J6 và 4 lỗ mồi M4 Ø3.4.",
          context=tc_ctx, view=(0.7, 0.5, 1.0))
    m.fasten(S("TC base M4"), "Bắt 4 vít M4×12 từ dưới bích 06 lên đáy đế 07",
             "Bốn vít M4×12 tự taro luồn qua cửa sổ hai bên của bích 06 lên 4 lỗ mồi Ø3.4 ở đáy đế 07 (ăn ren 10.0 mm).",
             ["Xoay J5 = ±90° trước khi siết 4 vít TC base M4 để lộ hoàn toàn cửa sổ luồn chìa lục giác 3 mm từ dưới bích 06"],
             context=["p07_tc_base_plate", "p06_wrist_roll_adapter"])
    m.add(["servo_J6"], 0.04 * Y, "Đặt servo MG90S J6 vào ổ kẹp",
          "Servo MG90S J6 đặt nằm ngang, trục then hoa hướng lên (+y), dây thoát ra rãnh −X của 07 và 06.",
          context=["p07_tc_base_plate"], view=(0.7, 0.7, 1.0))
    m.fasten(S("J6 tab M2"), "Bắt 2 vít M2×6 giữ tai servo J6",
             "Hai vít M2×6 bắt qua tai servo MG90S vào tấm đế 07.",
             context=["servo_J6", "p07_tc_base_plate"])
    m.add(["p08_tc_rail_base"], 0.03 * Y, "Chụp khung ray trượt 08_tc_rail_base lên đế",
          "Khung 08 mang rãnh trượt chữ T vát tự đỡ 45° dẫn hướng hai ngón kẹp tịnh tiến song song đối xứng.",
          context=["p07_tc_base_plate", "servo_J6"], view=(0.7, 0.6, 1.0))
    m.fasten(S("TC rail M4"), "Bắt 4 vít M4×12 từ sàn ray 08 xuống đỉnh đế 07",
             "Bốn vít M4×12 đầu trụ chìm nằm gọn dưới rãnh ngón kẹp trên sàn ray 08, tự taro 10.6 mm xuống 4 lỗ mồi Ø3.4 đỉnh đế 07.",
             context=["p08_tc_rail_base", "p07_tc_base_plate"])
    m.add(["p09_tc_spur_gear"], 0.02 * Y, "Ấn bánh răng 09_tc_spur_gear lên trục servo J6 và bắt vít tâm M2.5×6",
          "Bánh răng dẫn m=0.7 z=24 (cổ trục tăng cứng Ø6.2, vách vít tâm 2.0 mm) ấn chặt lên trục then hoa đồng của servo MG90S J6, "
          "sau đó siết cố định bằng 1× vít tâm M2.5×6 (kèm servo) để bánh răng không tuột khỏi trục khi kẹp.",
          ["BẮT BUỘC cố định 09_tc_spur_gear lên trục then hoa đồng MG90S bằng 1× vít tâm M2.5×6 (vừa khít không chạm ngón kẹp suốt hành trình)"],
          fasteners=[{"type": "Vít tâm M2.5×6", "count": 1}],
          context=["p08_tc_rail_base", "servo_J6"], view=(0.6, 0.8, 1.0))
    fingers = ["p10_tc_finger_a", "p10_tc_finger_b"]
    m.add(fingers, 0.04 * X, "Lồng hai ngón kẹp thanh răng 10_tc_finger_a và 10_tc_finger_b vào ray",
          "Hai ngón kẹp mang thanh răng đối xứng lồng vào hai rãnh trượt của ray 08, đồng thời ăn khớp với "
          "bánh răng giữa 09. Chuyển động quay của J6 biến đổi thành chuyển động tịnh tiến ngược chiều nhau.",
          context=["p08_tc_rail_base", "p09_tc_spur_gear"], labels=[(fingers[0], None), (fingers[1], None)],
          view=(0.7, 0.6, 1.0))
    m.q["grip"] = 18.0
    m.step("Thử hành trình kẹp song song",
           "Xoay thử cơ cấu: hai ngón kẹp trượt êm ái trên ray, song song tuyệt đối. Hành trình mở tối đa 45.85 mm, "
           "kẹp đóng chặt tới 0 mm. Không còn hiện tượng lệch góc hay rơ lỏng như cơ cấu 4 khâu bản lề v1.",
           ["Cơ cấu thanh răng bánh răng Techniccontroller cho lực kẹp đồng đều và độ cứng vững vượt trội"],
           focus=fingers + ["p09_tc_spur_gear", "p08_tc_rail_base"], labels=[], view=(0.6, 0.7, 1.0))
    m.q["grip"] = 0.0

    # ------------------------------------------------------------ 7 overhead vision camera stand
    m.phase = 7
    m.add(["pa03s_stand_base"], 0.06 * Y, "Gài chân đế giá đỡ A03s vào Chân đế #4",
          "Chân đế giá đỡ (a03s_stand_base) có ngàm chữ C ôm chặt lấy sống tăng cứng của Chân đế #4 (phía sau bên phải), "
          "tạo điểm tựa vững chắc không rung lắc cho hệ thống camera thị giác overhead. Nếu kẹp bàn hoặc đặt bàn thì dùng nguyên không cần bu-lông dài.",
          ["Toàn bộ 3 khớp nối của giá đỡ 4-module dùng chung 6× M4×12 tự taro trực tiếp vào lỗ mồi mù Ø3.40 mm (ăn ren 7.4 mm, 0 đai ốc, 0 M4×16)",
           "Lỗ luồn lục giác Ø9.0 trên a03s_stand_base cho phép siết thẳng vít chân đế #4 không cần tháo giá đỡ"],
          context=["p01_base_leg_4", "p01_base_tower"], view=(0.7, 0.8, 0.8))
    m.add(["pa03s_stand_mast_low"], 0.10 * Y, "Lắp cột dưới giá đỡ A03s và khóa 2× M4×12 tự taro",
          "Cột dưới (a03s_stand_mast_low) ghép chồng vào khớp nối của chân đế rồi siết trực tiếp 2× vít M4×12 tự taro qua mặt bên -X vào lỗ mồi mù Ø3.40 mm trên ngàm chân đế.",
          ["Dùng 2× M4×12 tự taro trực tiếp vào lỗ mồi mù Ø3.40 mm (không cần đai ốc)"],
          fasteners=[{"type": "M4×12", "count": 2}],
          context=["pa03s_stand_base"], view=(0.8, 0.6, 0.8))
    m.add(["pa03s_stand_mast_high"], 0.10 * Y, "Nối cột trên giá đỡ A03s bằng 2× M4×12 tự taro",
          "Cột trên (a03s_stand_mast_high) ghép chồng vào đầu cột dưới, nâng đỉnh cột lên 424 mm ngoài tầm với tay máy (R_cột = 377 mm), "
          "đảm bảo góc nhìn bao quát toàn bộ vùng làm việc (FOV) mà không va chạm cánh tay. Khóa cứng khớp nối bằng 2× vít M4×12 tự taro vào lỗ mồi mù Ø3.40 mm.",
          ["Dùng 2× M4×12 tự taro trực tiếp vào lỗ mồi mù Ø3.40 mm (không cần đai ốc)"],
          fasteners=[{"type": "M4×12", "count": 2}],
          context=["pa03s_stand_mast_low"], view=(0.8, 0.6, 0.8))
    m.add(["pa03s_stand_cradle_boom"], 0.08 * Y, "Gắn tay đòn kẹp điện thoại Galaxy A03s bằng 2× M4×12 tự taro",
          "Tay đòn kẹp (a03s_stand_cradle_boom) ghép vào đầu cột trên bằng 2× vít M4×12 tự taro vào lỗ mồi mù Ø3.40 mm, "
          "giữ Samsung Galaxy A03s ở độ cao 440 mm với góc nghiêng 18.82° (góc chúc 71.18°) hướng thẳng xuống tâm bàn gắp (165, 0, 0). Thiết kế ôm sát thân máy "
          "A03s (164.2 × 75.9 × 9.1 mm), để hở cụm 3 camera sau và cổng sạc USB-C.",
          ["Dùng 2× M4×12 tự taro vào lỗ mồi mù Ø3.40 mm (tổng 6× M4×12 dùng chung cho cả 3 khớp giá đỡ, 0 đai ốc)",
           "Cố định điện thoại bằng ngàm lò xo hoặc băng gai dán tiện lợi",
           "Tuỳ chọn hộp đế độc lập a03s_phonebox_stand.stl (đi kèm trong open_arm_5dof_one_shot_print.zip & open_arm_v2_in_3d_lan_2.zip): BẮT BUỘC bật Support Everywhere (đỡ cả overhang nội bộ, ngưỡng 45°) — KHÔNG dùng Normal + Touching Buildplate vì 61.2% (6,031.2 mm² / 9,860 mm²) overhang nằm trực tiếp phía trên thân nhựa phía dưới"],
          fasteners=[{"type": "M4×12", "count": 2}],
          context=["pa03s_stand_mast_high"], view=(0.8, 0.5, 0.9))

    # ------------------------------------------------------------ 8 external spine wiring & power
    m.phase = 8
    m.q = dict(Q0)
    m.show(cables)
    ghost_all = printed
    m.step("Tuyến bó dây ngoài sống lưng (External Spine Cable Routing)",
           "Toàn bộ dây từ các servo J4, J5, J6 được gom và đi ngoài theo sống lưng sau (-Z) của cánh tay. "
           "Trong thực tế lắp ráp, đầu cắm 3-pin DuPont tiêu chuẩn (kích thước 2.54 × 7.62 mm) quá lớn so với "
           "các lỗ xuyên ngầm bên trong (dễ bị kẹt do sai số co ngót in 3D). Tuyến dây ngoài sống lưng giúp dây "
           "hoàn toàn tự do, không bị ma sát hay uốn gập hiểm hóc khi các khớp chuyển động.",
           ["Sử dụng ống ruột gà bọc dây Ø8–10 mm hoặc dây rút cố định vào sống lưng",
            "Dây liền servo: J4..J6 dùng dây nối dài 30 cm luồn về tháp đế"],
           focus=cables, context=structure, ghost=ghost_all, view=(0.9, 0.5, 1.0),
           labels=[(c, None, n[c].ends[0], (-1.0, 0.1, 0.0) if c == "cable_J5" else None) for c in cables])
    m.step("Rãnh thoát dây +X J5 & Tuyến dây −X J6 với vòng chùng cổ tay",
           "Dây servo J5 thoát ra phía +X qua rãnh 10×8 mm ở khâu 05 (giữ nguyên gốc Má B 98 mm²), còn dây kẹp J6 "
           "thoát qua rãnh −X của đế 07 và bích 06 rồi vòng ra sống lưng sau (−Z) tạo vòng chùng 50 mm quanh khớp gập J4.",
           ["Rãnh thoát 8.5×8 mm ở đế 07 mở thông hoàn toàn ra ngoài nên đầu cắm DuPont lọt qua dễ dàng",
            "Dây servo J4 từ khoang inline cẳng tay 04 đi qua rãnh chevron 45° nhập chung vào bó sống lưng"],
           focus=["cable_J4", "cable_J5", "cable_J6"], context=[], ghost=ghost_all, view=(-0.7, 0.45, -1.0))
    m.step("Vòng chùng vượt khớp khuỷu J3 và vai J2 ở mặt sau",
           "Bó dây sống lưng đi dọc rãnh sau cẳng tay 04, vượt khớp khuỷu J3 qua vòng chùng 80 mm ở mặt sau má B, "
           "tiếp tục đi dọc sống lưng cánh tay chính 03 và vượt khớp vai J2 với vòng chùng 60 mm. Dây hoàn toàn "
           "nằm ở phía sau (-Z), cách xa đĩa horn và then hoa ở mặt trước (+Z), loại bỏ 100% rủi ro dây bị cọ xát.",
           ["Tại mỗi khớp gập, để độ chùng tự nhiên sao cho khớp quay hết biên độ mà dây không bị căng"],
           focus=cables, context=[], labels=[], ghost=ghost_all, view=(-0.6, 0.35, -1.0))
    shield_top = n["shield"].bounds[1]
    ux, uy, uz = om.tower_layout()["uno_t"]
    usb = om.UNO["usb"]
    usb_at = np.array([ux + (usb[0] + usb[1]) / 2, uy + (usb[2] + usb[3]) / 2, uz + usb[4]]) * MM
    jack_at = np.array([0.0, om.DC_JACK["y"], om.TOWER["r"] + 1.0]) * MM
    m.step("Cắm 6 dây servo vào shield PCA9685",
           "Bó dây đi vào cửa khoang tháp đế và cắm vào các hàng cọc 3 chân của shield PCA9685: "
           "J1 đế → kênh 12 · J2 vai → kênh 11 · J3 khuỷu → kênh 10 · J4 gập cổ tay → kênh 9 · "
           "J6 kẹp → kênh 8 · J5 xoay cổ tay → kênh 13. Dây nâu/đen nối hàng GND (dưới), đỏ nối V+ (giữa), "
           "cam/vàng nối Tín hiệu S (trên).",
           ["Sơ đồ kênh giữ nguyên chuẩn v2rad, bổ sung kênh 13 cho J5 roll",
            "Kiểm tra đúng thứ tự chân trước khi bật nguồn"],
           focus=["shield", "uno", "cable_J1"], context=["p01_base_tower"],
           labels=[("shield", "Kênh 8 · 9 · 10 · 11 · 12 · 13", (shield_top[0] - 0.01, shield_top[1], 0.0))],
           ghost=["p01_base_tower", "p01_base_deck", "p02_turret_joint1"], view=(0.8, 1.0, 0.7))
    m.step("Cấp nguồn 6 V DC Jack & Kết nối máy tính qua USB",
           "Cấp nguồn 6 V (từ 5 A) vào jack DC 5.5×2.1 ở thành tháp để nuôi toàn bộ 6 động cơ servo. Cắm cáp USB-B "
           "từ máy tính vào Uno để nạp code và truyền nhận lệnh điều khiển góc khớp.",
           ["Không cấp nguồn 6 V vào cổng VIN hoặc 5V của Uno",
            "Bật nguồn 6 V sau khi Uno đã nhận diện trên máy tính"],
           focus=["jack", "power_leads", "uno", "shield"], context=["p01_base_tower"],
           labels=[("jack", "Jack DC · 6 V nuôi servo", jack_at, (0.6, 0.8, 0.2)),
                   ("uno", "Cổng USB-B · Uno", usb_at, (-0.8, -0.5, 0.3))], ghost=["p01_base_tower"],
           view=(0.6, 0.45, 1.0))
    m.step("Kiểm tra nghiệm thu trước khi vận hành",
           "Kiểm tra đủ 70 vít lắp ráp dùng chung toàn máy (45× M4×12 gồm 39 trên cánh tay + 6 trên giá đỡ A03s lỗ mồi Ø3.40 mm, 0 đai ốc; "
           "17× M3×6, 4× M2×6, 4× M1.7×5 cho horn J5 đã doa Ø1.8 mm), cùng 4× vít tâm M3 cho horn 25T (J1–J4) và 2× vít tâm M2.5×6 giữ horn J5 & bánh răng J6 (09_tc_spur_gear). "
           "Các vít trục phụ chạm đáy, khớp gập chuyển động trơn tru nhẹ nhàng. Bó dây sống lưng đủ độ chùng và không "
           "cọ xát khi J1 xoay ±90°. Kẹp Techniccontroller đóng mở song song không kẹt.",
           ["Nguồn & kết cấu: bắt buộc cấp nguồn 6 V ≥ 5 A cho tầm với thực 337.45 mm; chi tiết in PETG 30–40% infill",
            "Lần chạy thử đầu tiên: đặt tốc độ thấp (10–20%), kiểm tra từng khớp một",
            "Biên độ khớp: J1 ±90°, J2 −90…+90° (lưu ý tránh gập ngược cực đoan fold_neg), J3 −135…+45°, J4 ±90°, J5 ±90°"],
           focus=structure + cables, labels=[], view=(0.9, 0.5, 1.0))

    # ------------------------------------------------------------ 9 done: the arm moves
    m.phase = 9
    m.hide(cables)
    m.q = dict(DEMO["pick"])
    m.step("Hoàn thành: Tư thế gắp vật (Pick Pose)",
           "Cánh tay robot 5-DOF và cụm kẹp hoàn thiện sẵn sàng hoạt động. Tư thế gắp vật mẫu: "
           "J2 = 60°, J3 = 40°, J4 = 80°, kẹp mở thẳng hướng xuống mặt bàn.",
           ["Mô hình đã được kiểm tra va chạm động 3D (oa_sweep.py)"],
           focus=structure, labels=[], view=(0.7, 0.45, 1.0))
    m.q = dict(DEMO["grip"])
    m.step("Kẹp chặt vật thể và xoay cổ tay",
           "J6 đóng hàm kẹp song song Techniccontroller (stroke 18 mm), J5 xoay cổ tay 90° chuyển hướng phôi.",
           focus=[k for k in structure if link_of[k] in arm_links], labels=[], view=(0.7, 0.45, 1.0))
    m.q = dict(DEMO["lift"])
    m.step("Nâng vật và xoay thân J1",
           "Khớp vai J2 và khuỷu J3 nâng bổng vật thể lên cao, mâm xoay J1 quay 90° chuyển phôi sang vị trí mới.",
           focus=structure, labels=[], view=(0.9, 0.5, 0.8))
    m.q = dict(Q0)
    m.step("Trở về vị trí chuẩn bị (Home Pose)",
           "Tất cả 6 khớp trở về trạng thái cân bằng giữa hành trình (1500 µs). Hệ thống sẵn sàng kết nối "
           "với mô hình thị giác AI của Samsung Galaxy A03s để tự động hóa gắp đặt.",
           ["Mô hình và hướng dẫn sinh tự động từ CAD: cad/tools/make_manual_5dof.py"],
           focus=structure, labels=[], view=(0.9, 0.5, 1.0))

    missing = [k for k in every if k not in m.entered and not k.startswith("cable_")]
    if missing:
        raise SystemExit(f"components without an assembly step: {missing}")


# ----------------------------------------------------------------------------- export
PHASES = [
    "Tổng quan & chuẩn bị",
    "GĐ1 · Tầng đáy đế",
    "GĐ2 · Sàn đỡ, servo J1, mâm xoay",
    "GĐ3 · Khớp vai J2 & cánh tay chính",
    "GĐ4 · Khớp khuỷu J3 & cẳng tay (servo J4 inline)",
    "GĐ5 · Cổ tay J4 (gập) & J5 (xoay) + Khe dây sống lưng",
    "GĐ6 · Cụm kẹp song song Techniccontroller",
    "GĐ7 · Giá đỡ điện thoại Galaxy A03s",
    "GĐ8 · Dây ngoài sống lưng & Cấp nguồn",
    "Hoàn thành",
]


def node_box(node, off, q):
    M = link_world(node.link, q)
    lo, hi = node.bounds
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    p = corners @ M[:3, :3].T + M[:3, 3] + off
    return p.min(0), p.max(0)


def camera(nodes, s):
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    keys = [k for k in s["focus"] + s["context"] if s["vis"].get(k)] or [k for k in nodes if s["vis"][k]]
    for k in keys:
        offs = [s["off"][k]] + (list(s["enter"].get(k, [])) if k in s["focus"] else [])
        for o in offs:
            a, b = node_box(nodes[k], o, s["q"])
            lo, hi = np.minimum(lo, a), np.maximum(hi, b)
    return dict(target=r5((lo + hi) / 2), dir=r5(s["view"]), radius=round(max(np.linalg.norm(hi - lo) / 2, 0.025), 5))


def r5(v):
    return [round(float(c), 5) for c in v]


def export(nodes, m):
    labels, label_ids = OrderedDict(), {}
    out_steps = []
    for s in m.steps:
        ids = []
        for key, text, at, ldir in s["labels"]:
            text = text or nodes[key].label
            lk = (key, text)
            if lk not in label_ids:
                node = nodes[key]
                if at is not None:
                    attach = np.asarray(at, float)
                    pos = attach + unit(ldir if ldir is not None else (0.55, 0.6, 0.35)) * 0.03
                else:
                    attach = node.bounds.mean(0)
                    size = np.linalg.norm(node.bounds[1] - node.bounds[0])
                    pos = attach + unit((0.45, 0.85, 0.3)) * (0.3 * size + 0.016)
                label_ids[lk] = f"L{len(label_ids) + 1}"
                labels[label_ids[lk]] = dict(node=key, text=text, at=r5(attach), pos=r5(pos))
            ids.append(label_ids[lk])
        out_steps.append(dict(
            phase=s["phase"], title=s["title"], text=s["text"], notes=s["notes"], fasteners=s["fasteners"],
            visible=[k for k in nodes if s["vis"][k]],
            offsets={k: r5(v) for k, v in s["off"].items() if s["vis"][k] and np.linalg.norm(v) > 1e-9},
            enter={k: [r5(p) for p in path] for k, path in s["enter"].items()}, stagger=s["stagger"],
            q={k: v for k, v in s["q"].items() if abs(v) > 1e-9},
            focus=[k for k in s["focus"] if s["vis"].get(k)], ghost=s["ghost"], labels=ids,
            camera=camera(nodes, s)))
    return dict(
        format="open-arm-manual/1",
        generator="cad/tools/make_manual_5dof.py",
        generated=date.today().isoformat(),
        title="open_arm_5dof · Hướng dẫn lắp ráp 3D",
        subtitle="Cánh tay robot 5 bậc tự do + cụm kẹp song song xoay tròn",
        model=GLB_NAME,
        units="m",
        phases=PHASES,
        channels=CHANNEL,
        fastenerTypes=FASTENER_TYPES,
        links=links_json(),
        nodes={k: dict(label=v.label, link=v.link, kind=v.kind.split(":")[0]) for k, v in nodes.items()},
        labels=labels,
        steps=out_steps)


def check_poses():
    """Every pair of bodies on different links at the demo poses and halfway between them."""
    shapes = sw.load()
    seq = [Q0, DEMO["pick"], DEMO["grip"], DEMO["lift"], Q0]
    poses = []
    for a, b in zip(seq, seq[1:]):
        poses += [{k: (a[k] + b[k]) / 2 for k in Q0}, b]
    bad = 0
    for q in poses:
        qq = {lk: q[j] for lk, j in JOINT_OF_LINK.items() if j != "grip"}
        grip_val = q.get("grip", 0.0)
        qq["dx"] = grip_val
        qq["gear"] = math.degrees(grip_val / 8.4)
        hits = sw.collisions(shapes, qq)
        bad += len(hits)
        print(q, "->", hits or "no overlap")
    return bad


def main(argv):
    nodes = build_nodes()
    m = Manual(nodes)
    script(m)
    data = write_glb(nodes, OUT / GLB_NAME)
    manual = export(nodes, m)
    (OUT / "viewer.json").write_text(json.dumps(manual, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tris = sum(len(mesh.faces) for nd in nodes.values() for mesh, _ in nd.meshes)
    print(f"{OUT.relative_to(om.REPO) / GLB_NAME}: {len(data) / 1e6:.2f} MB, {len(nodes)} nodes, {tris} triangles")
    print(f"{OUT.relative_to(om.REPO) / 'viewer.json'}: {len(manual['steps'])} steps, {len(manual['labels'])} labels")
    if "--check-poses" in argv:
        bad = check_poses()
        print("demo poses:", "no overlap" if not bad else f"{bad} overlapping pairs")
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
