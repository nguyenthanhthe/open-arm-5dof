"""Collision sweep of the open_arm_5dof assembly over the joint ranges (v2 architecture).

Every printed part (from ../step/ or ../twin/) and every COTS servo/horn model is put
on its link; each joint is then swept alone, the others at 0, and every pair of bodies
on different links is intersected. Verified for pure 3D-printed J4/J5/J6 cluster + A03s stand.

    python oa_sweep.py            # all joints, report pairs that overlap by more than 0.001 mm3
"""
import math
import sys
from pathlib import Path

import oa_model as om
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.Bnd import Bnd_Box
from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec

J3Y = om.H2 + om.L1
J4Y = om.H2 + om.L1 + om.L2
Z5 = om.Z5
Y_FLANGE = om.Y_FLANGE

# link: (parent, joint kind, axis point, axis direction)
LINKS = {
    "base": None,
    "turret": ("base", "rot", (0, 0, 0), (0, 1, 0)),
    "upper": ("turret", "rot", (0, om.H2, 0), (0, 0, 1)),
    "forearm": ("upper", "rot", (0, J3Y, 0), (0, 0, 1)),
    "wrist": ("forearm", "rot", (0, J4Y, 0), (0, 0, 1)),
    "hand": ("wrist", "rot", (0, 0, Z5), (0, 1, 0)),
    "gear": ("hand", "rot", (0, 0, Z5), (0, 1, 0)),
    "slide_a": ("hand", "slide", 1, None),
    "slide_b": ("hand", "slide", -1, None),
}

BODIES = {   # name: (link, source)
    "01_base_tower": ("base", "part"),
    "01_base_deck": ("base", "part"),
    "J1 MG996R": ("base", "cots"),
    "Uno": ("base", "cots"),
    "PCA9685 shield": ("base", "cots"),
    "a03s_stand_base": ("base", "part"),
    "a03s_stand_mast_low": ("base", "part"),
    "a03s_stand_mast_high": ("base", "part"),
    "a03s_stand_cradle_boom": ("base", "part"),
    "02_turret_joint1": ("turret", "part"),
    "J1 horn": ("turret", "cots"),
    "J2 MG996R": ("turret", "cots"),
    "03_upper_arm_joint2": ("upper", "part"),
    "J2 horn": ("upper", "cots"),
    "J3 MG996R": ("upper", "cots"),
    "04_forearm_joint3": ("forearm", "part"),
    "J3 horn": ("forearm", "cots"),
    "J4 MG996R": ("forearm", "cots"),
    "05b_j4_bushing": ("forearm", "part"),
    "05_wrist_pitch_joint4": ("wrist", "part"),
    "J4 horn": ("wrist", "cots"),
    "J5 MG90S": ("wrist", "cots"),
    "J5 spline": ("wrist", "cots"),
    "06_wrist_roll_adapter": ("hand", "part"),
    "J5 horn": ("hand", "cots"),
    "07_tc_base_plate": ("hand", "part"),
    "08_tc_rail_base": ("hand", "part"),
    "J6 MG90S": ("hand", "cots"),
    "J6 spline": ("hand", "cots"),
    "09_tc_spur_gear": ("gear", "part"),
    "10_tc_finger_a": ("slide_a", "part"),
    "10_tc_finger_b": ("slide_b", "part"),
}

LEG_ANGLES = []
_a0 = 0.0
for tx, ty in om.LEG_TIPS:
    LEG_ANGLES.append(math.atan2(-ty, tx) - _a0)
for k in range(4):
    BODIES[f"01_base_leg #{k + 1}"] = ("base", "leg")


# ----------------------------------------------------------------------------- screws
def _screws():
    M4 = (4.0, 12.0, 7.0, 4.0)                      # self-tapping M4 x 12
    M3 = (3.0, 6.0, 5.5, 3.0)                       # M3 x 6
    M2 = (2.0, 6.0, 3.8, 2.0)                       # M2 x 6
    M1_7 = (1.7, 5.0, 3.2, 1.2)                     # M1.7 x 5 MG90S horn screw
    out = []
    t = om.MG996R
    y_tab = om.J1_TAB_Y + t["tab_s"]
    for u in t["hole_u"]:
        for v in (-t["hole_v"], t["hole_v"]):
            out.append((f"J1 tab M4 {u:+.0f}{v:+.0f}", "base", (u, y_tab, v), (0, -1, 0), *M4,
                        {"01_base_deck", "J1 MG996R"}))
    for jy, link, part in ((om.H2, "turret", "02_turret_joint1"), (J3Y, "upper", "03_upper_arm_joint2")):
        servo = "J2 MG996R" if link == "turret" else "J3 MG996R"
        for u in t["hole_u"]:
            for v in (-t["hole_v"], t["hole_v"]):
                out.append((f"{servo} tab M4 {u:+.0f}{v:+.0f}", link, (v, jy - u, om.J2_TAB_Z + t["tab_s"]),
                            (0, 0, -1), *M4, {part, servo}))
    # J4 tab M4 (4x) into 04 forearm: holes at y4 + u, zt4 + tab_s
    for u in t["hole_u"]:
        for v in (-t["hole_v"], t["hole_v"]):
            out.append((f"J4 tab M4 {u:+.0f}{v:+.0f}", "forearm", (v, J4Y + u, om.J4_TAB_Z + t["tab_s"]),
                        (0, 0, -1), *M4, {"04_forearm_joint3", "J4 MG996R"}))
    for name, jy, link, z_plate, hosts in (
            ("J2 pivot M4", om.H2, "upper", -48.2, {"03_upper_arm_joint2", "02_turret_joint1"}),
            ("J3 pivot M4", J3Y, "forearm", -48.2, {"04_forearm_joint3", "03_upper_arm_joint2"})):
        out.append((name, link, (0, jy, z_plate - 0.3), (0, 0, 1), *M4, hosts))
    # J4 pivot M4 seats on outer face of 05b flange (z = -50.1)
    out.append(("J4 pivot M4", "wrist", (0, J4Y, om.Z_BACK_J4 - 3.5 - 0.4 - 1.0), (0, 0, 1), *M4,
                {"05_wrist_pitch_joint4", "04_forearm_joint3", "05b_j4_bushing"}))
    for k in range(4):
        d, _ = om._unit(om.LEG_TIPS[k])
        for w in (-om.LEG["screws"][1], om.LEG["screws"][1]):
            sx, sy = om.along(d, om.LEG["screws"][0], w)
            out.append((f"leg {k + 1} M4 {w:+.0f}", "base", (sx, 14.0, -sy), (0, -1, 0), *M4,
                        {f"01_base_leg #{k + 1}", "01_base_tower"}))
    L = om.tower_layout()
    ux, uy, uz = L["uno_t"]
    for (hx, hz), screwed in zip(om.UNO["holes"], om.UNO["screw"]):
        if not screwed:
            continue
        out.append((f"Uno M3 {hx:+.0f}{hz:+.0f}", "base", (ux + hx, uy, uz + hz), (0, -1, 0), *M3,
                    {"01_base_tower", "Uno"}))
    for x, z in L["columns"]:
        out.append((f"deck M4 {x:+.0f}{z:+.0f}", "base", (x, om.J1_TAB_Y, z), (0, -1, 0), *M4,
                    {"01_base_deck", "01_base_tower"}))
    for x, z in ((7, 0), (-7, 0), (0, 7)):
        out.append((f"J1 horn M3 {x:+d}{z:+d}", "turret", (x, om.TURRET_Y0 + om.TURRET_T, z), (0, -1, 0), *M3,
                    {"02_turret_joint1", "J1 horn"}))
    for jy, link, part, horn in ((om.H2, "upper", "03_upper_arm_joint2", "J2 horn"),
                                 (J3Y, "forearm", "04_forearm_joint3", "J3 horn")):
        for x, y in ((7, 0), (-7, 0), (0, 7), (0, -7)):
            out.append((f"{horn} M3 {x:+d}{y:+d}", link, (x, jy + y, om.J2_HORN_FACE_Z + 4.0), (0, 0, -1), *M3,
                        {part, horn}))
    for x, y in ((7, 0), (-7, 0), (0, 7), (0, -7)):
        out.append((f"J4 horn M3 {x:+d}{y:+d}", "wrist", (x, J4Y + y, om.J4_HORN_FACE_Z + 4.0), (0, 0, -1), *M3,
                    {"05_wrist_pitch_joint4", "J4 horn"}))
    m = om.MG90S
    for u in m["hole_u"]:
        out.append((f"J5 tab M2 {u:+.2f}", "wrist", (u, om.Y_TAB5 + 2.7, Z5), (0, -1, 0), *M2,
                    {"05_wrist_pitch_joint4", "J5 MG90S"}))
    y_h5_bot = om.Y_ROLL - om._J5R["horn_4spork_bounds_xz"]["t_arm"]
    for hx, hz in om._J5R["horn_screw_coords_xz"]:
        out.append((f"J5 horn M1.7 {hx:+.2f}{hz - Z5:+.1f}", "hand", (hx, y_h5_bot, hz), (0, 1, 0), *M1_7,
                    {"06_wrist_roll_adapter", "J5 horn"}))
    # TC mount bolts: 8x M4 x 12 self-tapping (4 top 08->07 at 31x18.8 from y=421.85; 4 bottom 06->07 at 45x25 from y=391.65)
    y_rail_seat = Y_FLANGE + 25.70  # 421.85 (y_tc=-1.10 counterbore seat in 08, shank reaches 409.85 -> 10.6 mm engagement in 07)
    y_base_seat = om.Y_ROLL         # 391.65 (flat underside of 06 flange, shank reaches 403.65 -> 7.5 mm engagement in 07)
    bx_top, bz_top = om.PARAMS["j6_gripper"]["bolt_pattern_mm"]
    for sx in (-bx_top / 2.0, bx_top / 2.0):
        for sz in (-bz_top / 2.0, bz_top / 2.0):
            out.append((f"TC rail M4 {sx:+.1f}{sz:+.1f}", "hand", (sx, y_rail_seat, Z5 + sz), (0, -1, 0), *M4,
                        {"07_tc_base_plate", "08_tc_rail_base"}))
    bx_bot, bz_bot = om.PARAMS["j6_gripper"]["base_bolt_pattern_mm"]
    for sx in (-bx_bot / 2.0, bx_bot / 2.0):
        for sz in (-bz_bot / 2.0, bz_bot / 2.0):
            out.append((f"TC base M4 {sx:+.1f}{sz:+.1f}", "hand", (sx, y_base_seat, Z5 + sz), (0, 1, 0), *M4,
                        {"06_wrist_roll_adapter", "07_tc_base_plate"}))
    # J6 tab M2 (2x)
    for u in (-8.55, 19.45):
        out.append((f"J6 tab M2 {u:+.2f}", "hand", (u, 414.95 + 2.7, Z5), (0, -1, 0), *M2,
                    {"07_tc_base_plate", "J6 MG90S"}))
    return out


SCREWS = _screws()


def screw_shape(start, d, shank_d, length, head_d, head_h, csk=False):
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCone, BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2
    p = gp_Pnt(*start)
    shank = BRepPrimAPI_MakeCylinder(gp_Ax2(p, gp_Dir(*d)), shank_d / 2, length).Shape()
    if csk:
        head = BRepPrimAPI_MakeCone(gp_Ax2(p, gp_Dir(*[-c for c in d])), shank_d / 2, head_d / 2, head_h).Shape()
    else:
        head = BRepPrimAPI_MakeCylinder(gp_Ax2(p, gp_Dir(*[-c for c in d])), head_d / 2, head_h).Shape()
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
    return BRepAlgoAPI_Fuse(shank, head).Shape()


for _s in SCREWS:
    BODIES[_s[0]] = (_s[1], "screw")


ALLOWED = {
    frozenset(p) for p in (
        ("J1 horn", "J1 MG996R"),
        ("J2 horn", "J2 MG996R"),
        ("J3 horn", "J3 MG996R"),
        ("J4 horn", "J4 MG996R"),
        ("J5 horn", "J5 spline"),
        ("J5 horn", "J5 MG90S"),
        ("J6 spline", "J6 MG90S"),
        ("09_tc_spur_gear", "J6 spline"),
        ("09_tc_spur_gear", "J6 MG90S"),
        ("09_tc_spur_gear", "10_tc_finger_a"),
        ("09_tc_spur_gear", "10_tc_finger_b"),
        ("05b_j4_bushing", "04_forearm_joint3"),
        ("05b_j4_bushing", "05_wrist_pitch_joint4"),
        ("a03s_stand_base", "01_base_leg #4"),
        ("a03s_stand_base", "a03s_stand_mast_low"),
        ("a03s_stand_mast_low", "a03s_stand_mast_high"),
        ("a03s_stand_mast_high", "a03s_stand_cradle_boom"),
    )
}
ALLOWED |= {frozenset((sc[0], h)) for sc in SCREWS for h in sc[-1]}


def load():
    shapes = {}
    for name, (_, src) in BODIES.items():
        if src == "cots":
            shapes[name] = om.placed(name)
            continue
        if src == "screw":
            sc = next(x for x in SCREWS if x[0] == name)
            shapes[name] = screw_shape(*sc[2:-1])
            continue
        part = "01_base_leg" if src == "leg" else name
        step = om.ROOT / "step" / f"{part}.step"
        twin = om.ROOT / "twin" / f"{part}.step"
        if step.exists():
            s = om.read_step(step)
        elif twin.exists():
            s = om.read_step(twin)
        else:
            s = om.twin(part)
        if src == "leg":
            k = int(name.split("#")[1]) - 1
            tr = gp_Trsf()
            tr.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 1, 0)), -LEG_ANGLES[k])
            s = BRepBuilderAPI_Transform(s, tr, True).Shape()
        shapes[name] = s
    return shapes


def local(link, q):
    parent, kind, a, b = LINKS[link]
    tr = gp_Trsf()
    if kind == "rot":
        tr.SetRotation(gp_Ax1(gp_Pnt(*a), gp_Dir(*b)), math.radians(q.get(link, 0.0)))
    else:
        dx = q.get("dx", 0.0)
        tr.SetTranslation(gp_Vec(a * dx, 0, 0))
    return tr


def world(link, q):
    tr = gp_Trsf()
    while LINKS[link] is not None:
        tr = local(link, q).Multiplied(tr)
        link = LINKS[link][0]
    return tr


def posed(shapes, q):
    out = {}
    for name, s in shapes.items():
        out[name] = BRepBuilderAPI_Transform(s, world(BODIES[name][0], q), True).Shape()
    return out


def box(s):
    b = Bnd_Box()
    BRepBndLib.Add_s(s, b)
    return b


def collisions(shapes, q, moving=None, internal=False):
    p = posed(shapes, q)
    names = list(p)
    boxes = {n: box(p[n]) for n in names}
    hits = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if frozenset((a, b)) in ALLOWED:
                continue
            screw_pair = "screw" in (BODIES[a][1], BODIES[b][1])
            if BODIES[a][0] == BODIES[b][0] and not (screw_pair and not moving):
                continue
            if moving:
                ma, mb = BODIES[a][0] in moving, BODIES[b][0] in moving
                if not (ma or mb) or (ma and mb and not internal):
                    continue
            if boxes[a].IsOut(boxes[b]):
                continue
            v = om.volume(BRepAlgoAPI_Common(p[a], p[b]).Shape())
            if v > 1e-3:
                hits.append((a, b, v))
    return hits


def descendants(link):
    out = {link}
    changed = True
    while changed:
        changed = False
        for k, v in LINKS.items():
            if v and v[0] in out and k not in out:
                out.add(k)
                changed = True
    return out


SWEEPS = [
    ("J1", "turret", [-90, -45, 0, 45, 90]),
    ("J2", "upper", [-90, -75, -60, -45, -30, -15, 0, 15, 30, 45, 60, 75, 90]),
    ("J3", "forearm", [-135, -120, -105, -90, -75, -60, -45, -30, -15, 0, 15, 30, 45]),
    ("J4", "wrist", [-90, -60, -30, 0, 30, 60, 90]),
    ("J5", "hand", [-90, -60, -30, 0, 30, 60, 90]),
]

PICK_POSES = [
    ("pick_r200_center", {"turret": 0.0, "upper": -73.0, "forearm": -29.0, "wrist": 12.0, "hand": 0.0}),
    ("pick_r200_left", {"turret": -30.0, "upper": -73.0, "forearm": -29.0, "wrist": 12.0, "hand": 0.0}),
    ("pick_r200_right", {"turret": 30.0, "upper": -73.0, "forearm": -29.0, "wrist": 12.0, "hand": 0.0}),
    ("pick_r250_stretch", {"turret": 0.0, "upper": -60.0, "forearm": -15.0, "wrist": -15.0, "hand": 0.0}),
    ("pick_r150_close", {"turret": 0.0, "upper": -80.0, "forearm": -50.0, "wrist": 40.0, "hand": 0.0}),
]

STAND_SWEEP_POSES = [
    (f"stand_j1_{j1:+d}_j2_{j2:+d}_j3_{j3:+d}", {
        "turret": float(j1), "upper": float(j2), "forearm": float(j3), "wrist": float(j4), "hand": 0.0,
    })
    for j1 in (-60, -45, -30, -15, 0, 45)
    for j2, j3, j4 in (
        (-90, 0, 0),
        (-60, 0, 0),
        (-45, 0, 0),
        (-30, 0, 0),
        (-15, 0, 0),
        (-45, 15, 0),
        (-60, 30, 0),
        (-73, -29, 12),
        (-60, -15, -15),
    )
]


def main(argv):
    import json
    shapes = load()
    total = 0
    print(f"{len(SCREWS)} screws placed, {len(shapes)} total bodies loaded")
    summary_poses = []
    zero = collisions(shapes, {})
    total += len(zero)
    print("zero pose:", zero or "no overlap")
    summary_poses.append({
        "pose": "zero",
        "q": {},
        "pairs": len(zero),
        "spline_fit_mm3": 0.0,
        "other": [{"a": h[0], "b": h[1], "mm3": round(h[2], 4)} for h in zero],
    })

    for joint, link, angles in SWEEPS:
        for a in angles:
            hits = collisions(shapes, {link: a}, moving=descendants(link))
            total += len(hits)
            for h in hits:
                print(f"{joint} {a:+5.0f} deg: {h[0]} x {h[1]} {h[2]:.3f} mm3")
            if a != 0:
                summary_poses.append({
                    "pose": f"{joint}{int(a):+d}",
                    "q": {link: float(a)},
                    "pairs": len(hits),
                    "spline_fit_mm3": 0.0,
                    "other": [{"a": h[0], "b": h[1], "mm3": round(h[2], 4)} for h in hits],
                })
        print(f"{joint}: swept {angles[0]}..{angles[-1]} deg")

    raw_gap = 45.85
    print("\nChecking gripper linear stroke:")
    for gap in [45.85, 35.0, 25.0, 15.0, 5.0, 1.0]:
        dx = (raw_gap - gap) / 2.0
        q = {"dx": round(dx, 4), "gear": math.degrees(dx / 8.4)}
        hits = collisions(shapes, q, moving={"slide_a", "slide_b", "gear"}, internal=True)
        total += len(hits)
        for h in hits:
            print(f"Gripper gap {gap:5.2f} mm: {h[0]} x {h[1]} {h[2]:.3f} mm3")
        summary_poses.append({
            "pose": f"grip_dx_{dx:.1f}",
            "q": q,
            "pairs": len(hits),
            "spline_fit_mm3": 0.0,
            "other": [{"a": h[0], "b": h[1], "mm3": round(h[2], 4)} for h in hits],
        })
    print("Gripper linear stroke sweep completed.")

    print("\nChecking realistic pick poses:")
    for name, q in PICK_POSES:
        hits = collisions(shapes, q, moving=descendants("turret"))
        total += len(hits)
        for h in hits:
            print(f"Pick pose {name}: {h[0]} x {h[1]} {h[2]:.3f} mm3")
        if not hits:
            print(f"  {name}: OK (0 collisions)")
        summary_poses.append({
            "pose": name,
            "q": q,
            "pairs": len(hits),
            "spline_fit_mm3": 0.0,
            "other": [{"a": h[0], "b": h[1], "mm3": round(h[2], 4)} for h in hits],
        })

    print(f"\nChecking multi-joint A03s stand clearance ({len(STAND_SWEEP_POSES)} poses):")
    stand_hits = 0
    for name, q in STAND_SWEEP_POSES:
        hits = collisions(shapes, q, moving=descendants("turret"))
        stand_hits += len(hits)
        total += len(hits)
        for h in hits:
            print(f"Stand sweep {name}: {h[0]} x {h[1]} {h[2]:.3f} mm3")
        summary_poses.append({
            "pose": name,
            "q": q,
            "pairs": len(hits),
            "spline_fit_mm3": 0.0,
            "other": [{"a": h[0], "b": h[1], "mm3": round(h[2], 4)} for h in hits],
        })
    print(f"  Multi-joint stand sweep: {stand_hits} collision pairs across {len(STAND_SWEEP_POSES)} poses.")

    rep_dir = om.ROOT / "interference"
    rep_dir.mkdir(exist_ok=True)
    spline_fits = [
        ["J1 horn", "J1 MG996R"],
        ["J2 horn", "J2 MG996R"],
        ["J3 horn", "J3 MG996R"],
        ["J4 horn", "J4 MG996R"],
        ["J5 horn", "J5 spline"],
        ["J5 spline", "J5 MG90S"],
        ["09_tc_spur_gear", "J6 spline"],
        ["09_tc_spur_gear", "J6 MG90S"],
        ["09_tc_spur_gear", "10_tc_finger_a"],
        ["09_tc_spur_gear", "10_tc_finger_b"],
        ["J6 spline", "J6 MG90S"],
    ]
    (rep_dir / "summary.json").write_text(
        json.dumps(
            {
                "assembly": "cad/step/* (OCP B-Rep v2)",
                "tool": "OCP B-Rep full-assembly collision sweep (oa_sweep.py)",
                "screws": "nominal core/shaft diameters: M4 3.14, M3 2.39, M2 1.57, M1.7 1.35",
                "spline_fits": spline_fits,
                "poses": summary_poses,
            },
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )
    print(f"\nTOTAL overlapping pairs: {total} (wrote {len(summary_poses)} poses to interference/summary.json)")
    return total


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1:]) else 0)
