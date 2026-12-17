"""Servo cable route of open_arm_5dof, checked over the joint ranges (v2 architecture).

Each servo lead is a chain of waypoints, each fixed to a link (zero-pose world coordinates, mm).
Consecutive waypoints on one link run through a duct, a hole or along a face of that link;
waypoints on two links cross the joint between them. At every pose of the sweeps, every segment
is turned into a tube of the cable radius and intersected with every body of the arm.

Route (v2 architecture):
- J4 (MG996R): lead exits top cable stub inside 04 bay at y=349.5, z=-28, exits via 45 deg chevron bypass at y=335, x=12.5, z=-45.2 into 04 forearm back groove.
- J5 (MG90S): lead leaves +X side through 05 wrist +X 10x8 notch (x=10..17, y=362, z=Z5), routes behind J4 into 04 groove.
- J6 (MG90S): lead leaves gripper MG90S through 07 base plate -X 8.5x8.0 Dupont slot (x=-25, y=400, z=Z5) and 06 -X notch, crosses J5 along -X/back into 04 groove.

    python oa_cables.py            # report every clash and the slack of every crossing
    python oa_cables.py --twin     # use the OCP twins instead of the SolidWorks STEP
"""
import math
import sys

import oa_model as om
import oa_sweep as sw
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Fuse
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeSphere
from OCP.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf

R_CABLE = 1.2                      # one servo lead, 3-core 0.6 mm flat, bent into a bundle
C = om.CABLE
Z5 = om.Z5
Y_FLANGE = om.Y_FLANGE


def routes():
    """{cable: [(link, (x, y, z)), ...]} from the servo's lead exit to the shield's header."""
    H2, J3Y, J4Y = om.H2, om.H2 + om.L1, om.H2 + om.L1 + om.L2
    x, zb, zd, zs, xd, xh = C["x"], C["z_back"], C["z_duct"], C["z_slot"], C["x_duct"], C["x_hole"]
    m, n = om.MG996R, om.MG90S
    z_exit = om.J2_TAB_Z + sum(m["exit_s"]) / 2            # MG996R lead, J2/J3: into the duct
    y_br = (J3Y + 43.5 + J4Y - 33.0) / 2                    # middle of the forearm bridge
    t = om.tower_layout()
    shield = (0.0, t["shield_top"] + 2.0, -18.0)            # plugs beside the J1 servo footprint

    down = [("turret", (0.0, om.TURRET_Y0 + 2.0, zd)), ("turret", (0.0, om.TURRET_Y0 - 3.0, zd)),
            ("base", (0.0, om.J1_TAB_Y + 3.0, -39.5)), ("base", (0.0, t["deck_y0"] - 3.0, -39.5)),
            ("base", shield)]
    j2 = [("upper", (xd, H2 + C["y2_out"], zd)), ("upper", (x, H2 + C["y2_out"], zb)),
          ("turret", (x, H2 - C["r_in"], zb)), ("turret", (xd, H2 - C["r_in"], zd)),
          ("turret", (xd, om.TURRET_Y0 + 8.0, zd))] + down
    j3 = [("forearm", (xd, y_br, zs)), ("forearm", (x, y_br, zb)),
          ("upper", (C["x3"], J3Y - C["r_in"], zb)), ("upper", (-xd, J3Y - C["r_in"], zd))] + j2

    # J4/J5/J6 v2 cable waypoints (aligned with real CAD slots and notches; 0 edge clips on 04)
    # J4 MG996R: exits stub behind servo (z=-36.5 < -34.7) -> chevron bypass centerline (z=-41.5) -> back groove -> exit -Z
    p4_stub = ("forearm", (0.0, 348.5, -36.5))
    p4_turn = ("forearm", (2.25, 347.25, -41.5))
    p4_chev_hi = ("forearm", (12.5, 337.0, -41.5))
    p4_chev_lo = ("forearm", (12.5, 332.75, -41.5))
    p4_back = ("forearm", (1.25, 321.5, -41.5))
    p4_low = ("forearm", (1.25, 298.0, -41.5))
    p4_exit = ("forearm", (1.25, 298.0, -50.5))

    # Back crossing across J4: outside Plate B (-49.1) and clear of J4 pivot screw head (X<=3.5) at X=12.0, Z=-53.5
    z_cross_j4 = -53.5
    cross_j4_wrist = ("wrist", (12.0, J4Y + 14.0, z_cross_j4))
    cross_j4_forearm = ("forearm", (12.0, J4Y - 14.0, z_cross_j4))

    # J5 MG90S lead: exits +X side through 05 +X 10x8 notch -> stays X=21.0 outside bridge -> behind Plate B at Z=-53.5
    p5_exit = ("wrist", (12.0, 361.5, Z5))
    p5_out = ("wrist", (21.0, 361.5, Z5))
    p5_back = ("wrist", (21.0, 355.0, z_cross_j4))

    # J6 MG90S lead on gripper: exits -X 8.5x7.2 gable horizontally past -27.5 flange -> drops at x=-29.2 past 06/M4 -> behind Plate B
    p6_hand = ("hand", (-25.0, Y_FLANGE + 4.0, Z5))
    p6_out07 = ("hand", (-29.2, Y_FLANGE + 4.0, Z5))
    p6_notch06 = ("hand", (-29.2, 384.5, Z5))
    p6_wrist_side = ("wrist", (-27.5, 368.0, Z5))
    p6_wrist_back = ("wrist", (-27.5, 368.0, z_cross_j4))
    p6_wrist_rear = ("wrist", (-12.0, 349.0, z_cross_j4))

    return {
        "J1": [("base", (C["u_lead"], om.J1_TAB_Y + sum(m["exit_s"]) / 2, 0.0)),
               ("base", (C["u_lead"], t["shield_top"] + 3.6, -14.0)), ("base", shield)],
        "J2": [("turret", (0.0, H2 - C["u_lead"], z_exit))] + j2[3:],
        "J3": [("upper", (0.0, J3Y - C["u_lead"], z_exit))] + j3[3:],
        "J4": [p4_stub, p4_turn, p4_chev_hi, p4_chev_lo, p4_back, p4_low, p4_exit] + j3[1:],
        "J5": [p5_exit, p5_out, p5_back, cross_j4_wrist, cross_j4_forearm] + j3[1:],
        "J6": [p6_hand, p6_out07, p6_notch06, p6_wrist_side, p6_wrist_back, p6_wrist_rear, cross_j4_wrist, cross_j4_forearm] + j3[1:],
    }


def tube(a, b, r):
    v = [b[i] - a[i] for i in range(3)]
    L = math.sqrt(sum(c * c for c in v))
    if L < 1e-6:
        return BRepPrimAPI_MakeSphere(gp_Pnt(*a), r).Shape(), 0.0
    cyl = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*a), gp_Dir(*[c / L for c in v])), r, L).Shape()
    end = BRepPrimAPI_MakeSphere(gp_Pnt(*b), r).Shape()
    return BRepAlgoAPI_Fuse(cyl, end).Shape(), L


def crossing_path(a, b, q, n=16):
    pa, pb = posed_point(*a, q), posed_point(*b, q)
    straight = [(pa.X(), pa.Y(), pa.Z()), (pb.X(), pb.Y(), pb.Z())]
    la, lb = a[0], b[0]
    if la == lb:
        return straight
    child = la if sw.LINKS[la] and sw.LINKS[la][0] == lb else (
        lb if sw.LINKS[lb] and sw.LINKS[lb][0] == la else None)
    if child is None or sw.LINKS[child][1] != "rot":
        return straight
    parent, _, pt, d = sw.LINKS[child]
    tr = sw.world(parent, q)
    c = gp_Pnt(*pt).Transformed(tr)
    e3 = gp_Dir(*d).Transformed(tr)
    e1 = gp_Dir(1, 0, 0).Transformed(tr)
    e2 = e3.Crossed(e1)

    def loc(p):
        v = (p.X() - c.X(), p.Y() - c.Y(), p.Z() - c.Z())
        return tuple(v[0] * e.X() + v[1] * e.Y() + v[2] * e.Z() for e in (e1, e2, e3))

    A, B = loc(pa), loc(pb)
    ra, rb = math.hypot(A[0], A[1]), math.hypot(B[0], B[1])
    aa, ab = math.atan2(A[1], A[0]), math.atan2(B[1], B[0])
    dd = (ab - aa + math.pi) % (2 * math.pi) - math.pi
    out = []
    for i in range(n + 1):
        f = i / n
        r, ang, h = ra + (rb - ra) * f, aa + dd * f, A[2] + (B[2] - A[2]) * f
        u, w = r * math.cos(ang), r * math.sin(ang)
        out.append(tuple(getattr(c, k)() + u * getattr(e1, k)() + w * getattr(e2, k)() + h * getattr(e3, k)()
                         for k in ("X", "Y", "Z")))
    return out


def posed_point(link, p, q):
    return gp_Pnt(*p).Transformed(sw.world(link, q))


def poses():
    out = [("zero", {})]
    for joint, link, angles in sw.SWEEPS:
        out += [(f"{joint}{a:+d}", {link: float(a)}) for a in angles if a != 0]
    out += list(sw.PICK_POSES)
    # Reachable multi-axis extreme folds & wrist-pitch+roll combos (J2=+90,J3=-135,J4=-90 is a rigid-body
    # self-collision where 07 enters 02 by 6,358 mm3, so multi-axis sweeps cover collision-free bounds)
    out += [
        ("fold_pos_max", {"upper": 90.0, "forearm": -135.0, "wrist": 90.0}),
        ("fold_neg_max", {"upper": -90.0, "forearm": 45.0, "wrist": -90.0}),
        ("fold_pos_stow", {"upper": 60.0, "forearm": -135.0, "wrist": 45.0}),
        ("fold_high_u", {"upper": 45.0, "forearm": -135.0, "wrist": 0.0}),
        ("j4_90_j5_p90", {"wrist": 90.0, "hand": 90.0}),
        ("j4_90_j5_m90", {"wrist": 90.0, "hand": -90.0}),
    ]
    return out


def main(argv):
    shapes = sw.load()
    R = routes()
    segs = {}
    for cable, pts in R.items():
        for a, b in zip(pts, pts[1:]):
            segs.setdefault((a, b), []).append(cable)
    lengths = {k: [] for k in segs}
    clashes = []
    for label, q in poses():
        posed = sw.posed(shapes, q)
        boxes = {n: sw.box(s) for n, s in posed.items()}
        for (a, b), cables in segs.items():
            pts = crossing_path(a, b, q)
            L = 0.0
            hit = {}
            for u, w in zip(pts, pts[1:]):
                t, l = tube(u, w, R_CABLE)
                L += l
                tb = sw.box(t)
                for n, s in posed.items():
                    # Cable crossing body of its own hosting link is expected in internal channels
                    if tb.IsOut(boxes[n]):
                        continue
                    v = om.volume(BRepAlgoAPI_Common(t, s).Shape())
                    if v > 0.05:
                        hit[n] = hit.get(n, 0.0) + v
            lengths[(a, b)].append(L)
            for n, v in hit.items():
                # Never mask cross-link clashes: only skip a segment inside its own hosting link's duct
                if a[0] == b[0] and sw.BODIES[n][0] == a[0] and n.startswith(("02_", "03_")):
                    continue
                clashes.append((label, a[0], b[0], n, v, cables))

    print(f"clashes: {len(clashes)}")
    for c in clashes[:20]:
        print("  CLASH:", c)
    lines = ["", "crossings (taut length over the travel, mm):"]
    print("\ncrossings (taut length over the travel, mm):")
    for (a, b), Ls in lengths.items():
        if a[0] != b[0]:
            row = (
                f"  {a[0]} -> {b[0]} : {min(Ls):6.1f} .. {max(Ls):6.1f}  slack {max(Ls) - min(Ls):5.1f}  "
                f"({', '.join(segs[(a, b)])})"
            )
            print(row)
            lines.append(row)
    total = {c: sum(math.dist(posed_point(*a, {}).Coord(), posed_point(*b, {}).Coord()) for a, b in zip(p, p[1:]))
             for c, p in R.items()}
    lead_line = "lead lengths: " + ", ".join(f"{c} {v:.0f}" for c, v in total.items())
    print("\n" + lead_line)
    lines.extend(["", lead_line, f"clashes: {len(clashes)}"])
    out_file = om.ROOT / "interference" / "cables.txt"
    out_file.parent.mkdir(exist_ok=True)
    out_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Cable route verification completed (wrote {out_file.relative_to(om.REPO)}).")
    return 1 if clashes else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
