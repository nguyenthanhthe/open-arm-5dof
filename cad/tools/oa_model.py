"""open_arm_5dof: parametric model of an original 5-DOF arm with a parallel gripper.

The arm is our own design (3 x MG996R for J1-J3, 3 x MG90S for J4-J6). Only the joint layout
and the link lengths follow the reference `fabri-brazo41.glb`; no outline is traced from its
meshes. Requirements: ../SPEC_CAD_IMPLEMENTATION.md.

Every printed part is a list of features (a profile on a datum plane extruded, a loft between
two profiles, an edge fillet), written once in PARTS and lowered two ways:
  * `graph`: a SolidWorks Feature Graph for the MCP tool `submit_feature_graph`, which builds a
    native .SLDPRT with its own feature tree;
  * `twin`:  the same features in OCP, the expected solid. `check` compares the STEP exported
    from SolidWorks with it (volume of the symmetric difference) and fits the purchased
    servo models in their pockets.

Frame (all parts, all files): the assembly at the zero pose, arm straight up. Y up, table at
y = 0, J1 is the Y axis, the pitch axes J2-J4 are parallel to Z. Millimetres here, metres in
the graphs. Sketch coordinates: top (sx, sy) = (X, -Z), front (X, Y), right (-Z, Y).

    python oa_model.py graph 01_base_mount        # write graphs/<part>.json
    python oa_model.py check 01_base_mount        # compare step/<part>.step with the twin
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # cad/
REPO = ROOT.parent                      # repo root
COTS = ROOT / "cots" / "step"
PARAMS = json.loads((ROOT / "params.json").read_text(encoding="utf-8"))

# ----------------------------------------------------------------------------- parameters
# Purchased parts, measured on cad/cots/step/*.step (OCP, 2026-11-08).
MG996R = dict(
    shaft_x=10.1,             # model frame: shaft axis along +y at (x, z) = (10.1, 0)
    body_u=(-30.05, 9.85),    # body ends along the long axis, from the shaft
    body_v=9.85,              # half thickness
    bottom_s=-28.3,           # body bottom below the tab underside (s = 0)
    tab_s=2.4,                # tab thickness
    tab_u=(-37.1, 16.9),      # tab ends from the shaft
    hole_u=(-34.81, 14.61),   # tab holes (diameter 4.2) from the shaft
    hole_v=4.92,
    case_top_s=10.3,
    exit_u=(9.85, 14.86),     # cable exit block, from the shaft
    exit_s=(-25.55, -21.3),
    exit_v=3.35,
)
HORN25 = dict(                # 25T aluminium disc horn, Servo-Horn-25T.step: flat face at y = 0 (on the link),
    d=20.0,                   # disc d 20 x 2.0 with the 4 tapped holes, collar r 4.5 at y 2.0..4.5 toward the
    face_s=18.2,              # servo holding the spline socket (floor y 1.0); flat face above the tab underside
    t=4.5,                    # flat face to collar end
    t_disc=2.0,
    pcd=14.0,                 # 4 x M3 tapped holes
)
MG90S = dict(                 # MG90S.step: shaft along +z at (0, 0), tab underside z = 0
    body_u=(-16.8, 5.9),      # body ends along the long axis, from the shaft
    body_v=6.1,               # half thickness
    bottom_s=-18.3,
    tab_u=(-21.6, 10.7),
    hole_u=(-19.45, 8.55),    # tab holes, diameter 2.0 with a 1.2 slot to the end: drilled to 3.6 for M3
    # Pilots of the M3 x 6 tab screws, 0.25 outward of the tab holes: an ISO 4762 M3 head (r 2.75)
    # centred on a hole would reach 0.1 into the body (2.65 away) and 0.2 into the gear-case cap,
    # which stands out to u = 6.0 above the tab (the body ends at 5.9 below it). In the 3.6 hole
    # the screw sits 0.25 off centre: head 0.05 clear of the cap, thread 0.05 clear of the hole.
    pilot_u=(-19.45 - 0.25, 8.55 + 0.25),
    gear_top_s=10.2,
    exit_s=-13.3,             # cable leaves the short end (u = 5.9) at this depth
)
HORN9 = dict(                 # MG90S plastic horns, "MG90S Servo Horn (1|2 spork).step"
    hub_r=3.4, tip_r=1.8,
    arm2=13.7, arm1=16.4,     # tip-circle centres from the hub
    holes1=(8.97, 14.77),     # arm holes used for the supplied screws
    t_arm=2.3,                # arm plate thickness (top of the horn)
    # Seat: the spline (full section, root r ~1.8, up to z 14.45) cannot pass the hub web (y -1.9..-0.7,
    # hole r 1.3), so the web's underside rests on the shaft tip: horn top = 14.45 + 1.9.
    face_s=16.35,             # horn top above the tab underside
    arm_bottom_s=14.05,       # arm underside (face_s - t_arm)
)
# Electronics: Arduino Uno R3 + stacked PCA9685 servo
# shield, measured on cad/cots/step/Arduino-Uno.step (model frame: board x -53.34..0, top at
# y = 0, connector edge at z = 0) and PCA9685-Shield.step (block 68.6 x 53.3 x 18.1 incl. standing plugs).
UNO = dict(w=53.34, l=68.58, t=1.65, pins=2.55,
           holes=((-50.8, -15.24), (-35.56, -66.04), (-7.62, -66.04), (-2.54, -13.97)),  # d 3.18 (M3)
           # Free head d above the board, measured on the model: 4.1 at hole 0 (digital header), 7.1 at
           # holes 1 and 2, none at hole 3 (the jack body covers the edge of the hole). So M3 x 6 at 1 and 2,
           # a printed locating pin d 2.9 stopping 0.1 under the board top at 0 and 3.
           screw=(False, True, True, False),
           standoff_d=(5.4, 6.0, 6.0, 6.0),            # under the board: d 5.6 clear at hole 0, 6.3 at hole 3
           usb=(-44.5, -33.0, 0.43, 11.05, 6.35),      # x0, x1, y0, y1 above the board top, front z
           jack=(-12.18, -3.17, 0.0, 11.0, 1.91))
SHIELD_GAP = 11.15            # Uno board top to shield block bottom: USB-B shell top 11.05 + 0.1
# Tower (user's request 2026-11-08): a plain cylinder d 108, wall 3, the Uno + shield lying on its floor
# under the J1 servo, which stands on a separate deck (two tab supports) carried by four columns.
TOWER = dict(r=54.0, wall=3.0, floor=3.0, standoff=4.0, column_r=47.5, column_d=10.0,
             deck_t=4.0, deck_boss=4.0, deck_clear=0.5)
# Servo-supply panel jack (user's request): hole d 12 at y 45 above the shield's terminal block, flat
# spot face d 18 leaving a wall of 2.5 for the nut.
DC_JACK = dict(hole_d=12.0, spot_d=18.0, wall_left=2.5, y=45.0, x=0.0)
SCREW = dict(m4_pilot=3.4, m4_clear=4.4, m3_pilot=2.5, m3_clear=3.4, table=4.5)
# Horn ring + aesthetic shroud of plate A (J2, J3; Phase 3): the 2.5 ring that held the 25T disc is
# carried on 3.5 toward the servo, so it hides the gap between the disc (16.2..18.2 above the tab) and
# the servo case: its end (12.2) stops 1.3 above the highest point of the MG996R model inside the
# annulus it sweeps (r 10.8..17.6: 10.9, measured). Bore 0.8 radially off the d 20 disc (no contact
# anywhere); 45 deg foot to the bed side and a flat-topped point in the bore.
SHROUD = dict(h=3.5, clear=0.8, d=30.0)
# Servo cable route (oa_cables.py): the bundle runs in the ducts of 02 and 03 (x +-5, z -22..-34) and
# the slot of 04 (x +-5, z -14..-28) and crosses J2 and J3 on the back of the arm, behind plate B of
# the moving link (outer face z -48.2) and beside its pivot screw head (d 7), through holes d 8
# 22 below each joint and past the end of plate B.
CABLE = dict(x=6.5, z_back=-50.5, z_duct=-28.0, z_slot=-21.0, x_duct=3.0, x_hole=5.0, hole_d=8.0,
             r_in=22.0, y2_out=66.0, z_front=18.5, x_roll=16.0, r_roll=17.3,  # r_roll: J6 lead clears the 45 deg flange cone of 06
             u_lead=21.5,           # MG996R lead leaves the model's cable stub (ends at u 19.85)
             x3=-11.0)              # J3 port of 03: the forearm's plate B sweeps -45..135 deg round J3,
                                    # a port 116 deg below J3 on the -x side stays clear of it

# Layout of the zero pose (shared constants loaded from params.json, mm).
# The J1 servo stands above the Uno + shield: its body (28.3 under the tabs) must end above the shield
# block (top 37.9), so the tabs are at 67.8 and the tower, the turret and the arm are 28 higher than in
# the first layout (user's decision 2026-11-08).
_KIN = PARAMS["kinematics"]
_J4W = PARAMS["j4_wrist"]
_J5R = PARAMS["j5_roll"]
_J6G = PARAMS["j6_gripper"]
BASE_TOP = 83.0               # rim of the tower
TURRET_Y0 = 83.5              # underside of the turret disc
TURRET_T = 6.0
TURRET_D = 108.0              # covers the rim of the d 108 tower
HORN_POCKET = 2.5
J1_HORN_FACE = TURRET_Y0 + HORN_POCKET                # 58.0
J1_TAB_Y = J1_HORN_FACE - HORN25["face_s"]            # 39.8: tab underside of the J1 servo
H2 = _KIN["H2"]               # 128.0: J2 axis above the table
J2_TAB_Z = -6.4               # tab plane of the J2 servo (its neck lies on the -z side of J1)
J2_HORN_FACE_Z = J2_TAB_Z + HORN25["face_s"]          # 11.8
L1, L2 = _KIN["L1"], _KIN["L2"]                       # 120.0, 87.0
POCKET = (41.0, 20.5)         # MG996R pocket, SPEC (body 39.9 x 19.7)
FOOTPRINT = (336.0, 320.0)    # base legs, overall X x Z, SPEC
Z_BACK = J2_TAB_Z + MG996R["bottom_s"] - 0.5 - 8.0     # -43.2: back wall of the J2 and J3 frames
J4_TAB_Z = _J4W["tab_z"]      # -6.4: inline J4 MG996R tab plane
Z_BACK_J4 = _J4W["z_back_j4"] # -45.2: back face of 04 Cheek B
J4_HORN_FACE_Z = _J4W["horn_face_z"]                  # 11.8: J4 25T horn inner face
Z5 = _KIN["Z5"]               # -16.9: J5 roll axis Z
Y_TAB5 = _KIN["Y_TAB5"]       # 375.3: J5 MG90S tab plane
Y_ROLL = _KIN["Y_ROLL"]       # 391.65: J5 4-spork horn face
Y_FLANGE = _KIN["Y_FLANGE"]   # 396.15: 06 top flange face


# ----------------------------------------------------------------------------- profiles
def poly(*pts):
    return ("poly", [tuple(map(float, p)) for p in pts])


def rect(x0, y0, x1, y1):
    return poly((x0, y0), (x1, y0), (x1, y1), (x0, y1))


def circle(cx, cy, d):
    return ("circle", (float(cx), float(cy), float(d)))


def path(start, *segs):
    """Closed outline from `start`: ("L", x, y) a line to (x, y); ("A", cx, cy, x, y, dir) an
    arc about (cx, cy) to (x, y), dir +1 counter-clockwise, -1 clockwise (sketch axes). The
    last segment must end at `start`."""
    return ("path", (tuple(map(float, start)), [tuple(s) for s in segs]))


def feat(plane, off, loops, op, depth=None, end="blind", dir=1, on_face=False, name=""):
    """One sketch + extrude. dir: +1/-1 along the datum normal (top +Y, front +Z, right +X).
    on_face: the sketch plane is a face of the solid built so far (SolidWorks then picks the
    direction itself: a boss leaves the face, a cut goes into the material)."""
    return dict(kind="extrude", plane=plane, off=float(off), loops=loops, op=op, depth=depth,
                end=end, dir=dir, on_face=on_face, name=name)


def loft(plane, a, b, name="", op="boss"):
    """Loft (boss or cut) between two single-loop profiles a = (offset, loop), b = (offset, loop)."""
    return dict(kind="loft", plane=plane, op=op, a=(float(a[0]), a[1]), b=(float(b[0]), b[1]), name=name)


def fillet(radius, edges, name=""):
    """Edge fillet. Each edge is named by the midpoint of its two end vertices (x, y, z) in the
    solid built so far, the anchor SolidWorks resolves (for an arc: the chord midpoint)."""
    return dict(kind="fillet", radius=float(radius), edges=[tuple(map(float, e)) for e in edges],
                name=name)


# ----------------------------------------------------------------------------- shapes
def stadium(c0, c1, r):
    """Slot between centres c0 and c1 (along any direction), round ends of radius r."""
    (x0, y0), (x1, y1) = c0, c1
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    nx, ny = -uy, ux
    # traversed clockwise: each end arc runs from +n to -n around the far side of its centre
    return path((x0 + r * nx, y0 + r * ny), ("L", x1 + r * nx, y1 + r * ny),
                ("A", x1, y1, x1 - r * nx, y1 - r * ny, -1),
                ("L", x0 - r * nx, y0 - r * ny), ("A", x0, y0, x0 + r * nx, y0 + r * ny, -1))


def round_top(x0, x1, y0, yc):
    """Rectangle x0..x1 from y0 up to yc, closed by a half circle on top (centre (mid, yc))."""
    xm, r = (x0 + x1) / 2, (x1 - x0) / 2
    return path((x0, y0), ("L", x1, y0), ("L", x1, yc), ("A", xm, yc, x0, yc, 1), ("L", x0, y0))


def round_bottom(x0, x1, yc, y1):
    """Rectangle x0..x1 from yc up to y1, closed by a half circle below (centre (mid, yc))."""
    xm = (x0 + x1) / 2
    return path((x1, yc), ("L", x1, y1), ("L", x0, y1), ("L", x0, yc), ("A", xm, yc, x1, yc, 1))


# Self-supporting outlines (Phase 3, no support anywhere): in print every face that looks down
# must be at 45 deg or steeper. Arcs that turn away from the bed and the crowns of holes and
# pockets become 45 deg lines; a point that would reach a face is cut flat (a short bridge).
R2 = math.sqrt(2.0)


def teardrop(cx, cy, d, u, cap=None):
    """Circle d with a 45 deg point toward the unit direction u (sketch axes). A hole points it at
    the print's up, a boss at the bed. cap: the point cut flat at that distance from the centre."""
    r, (ux, uy) = d / 2, u
    nx, ny = -uy, ux
    s, tip = r / R2, r * R2
    t1 = (cx + s * (ux + nx), cy + s * (uy + ny))
    t2 = (cx + s * (ux - nx), cy + s * (uy - ny))
    ax, ay = cx + tip * ux, cy + tip * uy
    if cap is None or cap >= tip:
        ends = [(ax, ay)]
    else:
        k = tip - cap
        ends = [(ax - k * (ux + nx), ay - k * (uy + ny)), (ax - k * (ux - nx), ay - k * (uy - ny))]
    return path(t1, ("A", cx, cy, *t2, 1), *[("L", *p) for p in ends], ("L", *t1))


def slot_teardrop(x_up, x_dn, y, r, cap):
    """Slot along x between the centres x_up < x_dn (round ends r); the x_up end is pointed at
    45 deg toward -x and cut flat at `cap` from its centre."""
    s, k = r / R2, r * R2 - cap
    ax = x_up - r * R2
    return path((x_dn, y + r), ("L", x_up, y + r), ("A", x_up, y, x_up - s, y + s, 1),
                ("L", ax + k, y + k), ("L", ax + k, y - k), ("L", x_up - s, y - s),
                ("A", x_up, y, x_up, y - r, 1), ("L", x_dn, y - r), ("A", x_dn, y, x_dn, y + r, 1))


def mirror_loop(loop):
    kind, data = loop
    if kind == "circle":
        cx, cy, d = data
        return (kind, (-cx, cy, d))
    if kind == "poly":
        return (kind, [(-x, y) for x, y in data])
    (x, y), segs = data
    return (kind, ((-x, y), [("L", -s[1], s[2]) if s[0] == "L"
                             else ("A", -s[1], s[2], -s[3], s[4], -s[5]) for s in segs]))


def round_bottom_foot(hw, yc, y1, bed=1):
    """round_bottom(-hw, hw, yc, y1) whose arc, on the bed side x = bed * hw, ends in a 45 deg
    tangent down to that side: the part of the arc that turned away from the bed is gone."""
    s = hw / R2
    p = path((hw, y1), ("L", -hw, y1), ("L", -hw, yc), ("A", 0.0, yc, s, yc - s, 1),
             ("L", hw, yc - (R2 - 1) * hw), ("L", hw, y1))
    return p if bed > 0 else mirror_loop(p)


def round_top_foot(hw, y0, yc, bed=1):
    """round_top(-hw, hw, y0, yc) with the same 45 deg tangent on the bed side."""
    s = hw / R2
    p = path((-hw, y0), ("L", hw, y0), ("L", hw, yc + (R2 - 1) * hw), ("L", s, yc + s),
             ("A", 0.0, yc, -hw, yc, 1), ("L", -hw, y0))
    return p if bed > 0 else mirror_loop(p)


def cheek(hw, y0, yc, y_neck, x_bed=17.0, x_back=-17.0):
    """Fork cheek of 04 (x -hw..hw, arched about (0, yc)), printed on its side with x = x_bed on the
    bed: widened to x_bed so no edge hangs over the bed, closed toward the arc by a 45 deg line
    tangent to it, and joined to the bridge edge x_back by a 45 deg gusset from y_neck."""
    s = hw / R2
    return path((x_back, y0), ("L", x_bed, y0), ("L", x_bed, yc + R2 * hw - x_bed), ("L", s, yc + s),
                ("A", 0.0, yc, -hw, yc, 1), ("L", -hw, y_neck + (-hw - x_back)), ("L", x_back, y_neck),
                ("L", x_back, y0))


def lips(xc, walls, h=2.0):
    """Cable retention lips: right-angle triangles (base 2h on a duct wall, 45 deg flanks) at x = xc
    on the walls (sketch y, +1 or -1 toward the inside of the duct)."""
    e = 0.3                                    # base sunk into the wall: no edge on its face
    return [poly((xc - h - e, w - s * e), (xc, w + s * h), (xc + h + e, w - s * e)) for w, s in walls]


def horn_pocket(cx, cy, ux, uy, arms, clear=0.2):
    """Pocket of an MG90S plastic horn (1 or 2 arms along (ux, uy)): hub circle and arm tip
    circles joined by their outer tangents, grown by `clear`."""
    R, r = HORN9["hub_r"] + clear, HORN9["tip_r"] + clear
    d = HORN9["arm2"] if arms == 2 else HORN9["arm1"]
    phi = math.acos((R - r) / d)
    a0 = math.atan2(uy, ux)
    P = lambda c, rr, a: (c[0] + rr * math.cos(a), c[1] + rr * math.sin(a))
    hub = (cx, cy)
    tip1 = (cx + d * math.cos(a0), cy + d * math.sin(a0))
    segs = []
    start = P(tip1, r, a0 - phi)
    t1u = P(tip1, r, a0 + phi)
    segs.append(("A", tip1[0], tip1[1], *t1u, 1))
    h1u = P(hub, R, a0 + phi)
    segs.append(("L", *h1u))
    if arms == 2:
        a1 = a0 + math.pi
        tip2 = (cx + d * math.cos(a1), cy + d * math.sin(a1))
        h2l = P(hub, R, a1 - phi)
        segs.append(("A", cx, cy, *h2l, 1))
        segs.append(("L", *P(tip2, r, a1 - phi)))
        segs.append(("A", tip2[0], tip2[1], *P(tip2, r, a1 + phi), 1))
        segs.append(("L", *P(hub, R, a1 + phi)))
    h1l = P(hub, R, a0 - phi)
    segs.append(("A", cx, cy, *h1l, 1))
    segs.append(("L", *start))
    return path(start, *segs)


def gear(cx, cy, z, m, alpha_deg, phase_deg, backlash=0.15, n=4):
    """Stub involute spur gear (addendum 0.8 m, dedendum 1.0 m) as a polygon; a tooth is
    centred on phase_deg."""
    a = math.radians(alpha_deg)
    r = m * z / 2
    rb, ra, rf = r * math.cos(a), r + 0.8 * m, r - 1.0 * m
    inv = lambda x: math.tan(x) - x
    s = math.pi * m / 2 - backlash / 2

    def psi(rho):
        rho = max(rho, rb)
        return s / (2 * r) + inv(a) - inv(math.acos(rb / rho))

    radii = [rf] + [max(rb, rf) + (ra - max(rb, rf)) * k / n for k in range(n + 1)]
    pts = []
    for k in range(z):
        c = math.radians(phase_deg) + 2 * math.pi * k / z
        flank = [(rho, -psi(rho)) for rho in radii]
        for rho, da in flank + [(rho, -da) for rho, da in reversed(flank)]:
            pts.append((cx + rho * math.cos(c + da), cy + rho * math.sin(c + da)))
    out = []
    for p in pts:                                  # drop repeated points
        if not out or math.dist(out[-1], p) > 1e-4:
            out.append(p)
    if math.dist(out[0], out[-1]) < 1e-4:
        out.pop()
    return poly(*out)


def strip_along(d, s0, s1, w0, w1):
    """Quadrilateral along the unit direction d from s0 to s1, widths w0 and w1."""
    n = (-d[1], d[0])
    P = lambda s, w: (s * d[0] + w * n[0], s * d[1] + w * n[1])
    return poly(P(s0, w0 / 2), P(s1, w1 / 2), P(s1, -w1 / 2), P(s0, -w0 / 2))


def along(d, s, w):
    return (s * d[0] - w * d[1], s * d[1] + w * d[0])


# ----------------------------------------------------------------------------- shared joints
def yoke_plates(jy, z_face, z_back_wall, y_top, hw=17.0):
    """Plates A (on a 25T horn) and B (on the M4 pivot) of a U-yoke around the joint at
    (0, jy): plate A z_face..z_face+4 with a 2.5 mm Ø20.6 horn locating pocket and a 3.5 mm
    Ø21.6 shroud collar, plate B 1 mm outside the back wall of the servo frame, 4 thick."""
    zA0, zA1 = z_face, z_face + 4.0
    zB1 = z_back_wall - 1.0
    # 03 and 04 print on their side, x = +hw on the bed (oa_export X_DOWN): every outline gets its
    # 45 deg foot there, holes point up toward -x.
    outline = round_bottom_foot(hw, jy, y_top)
    h_pock = HORN_POCKET
    h_shroud = SHROUD["h"]
    outer = teardrop(0, jy, SHROUD["d"], (1, 0), cap=hw)
    bore_pock = HORN25["d"] + 0.6
    bore_shroud = HORN25["d"] + 2 * SHROUD["clear"]
    ring_pock = [outer, teardrop(0, jy, bore_pock, (-1, 0), cap=SHROUD["d"] / 2 - 1.2)]
    ring_shroud = [outer, teardrop(0, jy, bore_shroud, (-1, 0), cap=SHROUD["d"] / 2 - 1.2)]
    return [
        feat("front", zA0, [outline], "boss", 4.0, name="Plate A (horn side)"),
        feat("front", zA0 - h_pock, ring_pock, "boss", h_pock, name="Horn locating ring (Ø20.6 x 2.5)"),
        feat("front", zA0 - h_pock - h_shroud, ring_shroud, "boss", h_shroud,
             name="Aesthetic shroud collar (Ø21.6 x 3.5)"),
        feat("front", zB1, [outline], "boss", 4.0, dir=-1, name="Plate B (pivot side)"),
    ], (zA0, zA1, zB1 - 4.0, zB1)


def yoke_holes(jy, zA1, zB0):
    return [
        feat("front", zA1, [circle(0, jy, 6.5)] + [circle(x, jy + y, SCREW["m3_clear"])
                                                     for x, y in ((7, 0), (-7, 0), (0, 7), (0, -7))],
             "cut", 4.5, dir=-1, on_face=True, name="Horn screws M3x6 and centre screw access"),
        feat("front", zB0, [circle(0, jy, SCREW["m4_clear"])], "cut", 4.5, dir=1, on_face=True,
             name="Pivot hole M4"),
    ]


def mg996r_frame(jy, hw, y_bottom, name):
    """Neck of an MG996R joint (shaft along +z at (0, jy), body above the shaft): outline
    from y_bottom to an arched head, z J2_TAB_Z..Z_BACK, pocket, tab pilots, exit notch and
    the blind M4 pivot pilot in the back wall."""
    t = MG996R
    zt = J2_TAB_Z
    bu0, bu1 = t["body_u"]
    end_clear = (POCKET[0] - (bu1 - bu0)) / 2
    cav = (-POCKET[1] / 2, jy - bu1 - end_clear, POCKET[1] / 2, jy - bu0 + end_clear)
    z_cav = zt + t["bottom_s"] - 0.5
    yc = jy + 23.5
    holes = [(v, jy - u) for u in t["hole_u"] for v in (-t["hole_v"], t["hole_v"])]
    ex = t["exit_v"] + 0.1
    y_notch = jy - t["exit_u"][1] - 0.5
    pivot_depth = 12.0 - (1.0 + 4.0 + 0.3)
    # Pocket roof (print up = -x): the -x wall over the servo spans 41 x 28.8 and a 45 deg roof over
    # 41 would rise 20.5 in a 6.75 wall, so the roof is opened: two 45 deg hips from the pocket ends
    # run out through the -x face, leaving a window 27.5 long there. The tabs keep their flat ledges
    # beyond the pocket ends.
    xr, xo = cav[0], -hw - 0.5
    roof = poly((xr, cav[1]), (xr, cav[3]), (xo, cav[3] - (xr - xo)), (xo, cav[1] + (xr - xo)))
    feats = [
        feat("front", zt, [round_top_foot(hw, y_bottom, yc)], "boss", zt - Z_BACK, dir=-1,
             name=f"{name} frame"),
        feat("front", zt, [rect(*cav)], "cut", zt - z_cav, dir=-1, on_face=True,
             name=f"{name} servo pocket"),
        feat("front", zt, [circle(x, y, SCREW["m4_pilot"]) for x, y in holes], "cut", 10.0,
             dir=-1, on_face=True, name=f"{name} tab pilots M4"),
        # Stepped below the 10 mm M4 tab pilots (z = -6.4..-16.4) so the +14.61 pilots keep
        # >= 2.56 mm continuous 360 deg radial wall and 3.6 mm axial backing; clears boot at z=-27.7..-31.95.
        feat("front", -20.0, [rect(-ex, y_notch, ex, cav[1])], "cut",
             -t["exit_s"][0] + 2.0 - (20.0 + zt), dir=-1,
             name=f"{name} cable exit notch (stepped below tab pilots)"),
        feat("front", Z_BACK, [circle(0, jy, SCREW["m4_pilot"])], "cut", pivot_depth, dir=1,
             on_face=True, name=f"{name} pivot pilot M4 (blind, screw stop)"),
        # last of the frame: with it before the notch, SolidWorks hung on the notch cut (2026-11-09)
        feat("front", zt, [roof], "cut", zt - z_cav, dir=-1, on_face=True,
             name=f"{name} pocket roof, 45 deg hips open through the -x face"),
    ]
    return feats, yc + hw, y_notch


def mg90s_pocket_feats(plane, off, face_dir, pocket, pilots, name):
    """Pocket and the two tab pilots (M3 x 6, the tab holes opened to 3.2) of an MG90S whose
    tab plane is the face at `off` (looking along face_dir)."""
    return [
        feat(plane, off, [pocket], "cut", -MG90S["bottom_s"] + 0.5, dir=-face_dir, on_face=True,
             name=f"{name} servo pocket"),
        feat(plane, off, [circle(x, y, SCREW["m3_pilot"]) for x, y in pilots], "cut", 8.0,
             dir=-face_dir, on_face=True, name=f"{name} tab pilots M3"),
    ]


# ----------------------------------------------------------------------------- parts
LEG_TIPS = [(sx * (FOOTPRINT[0] / 2 - 14.0), sy * (FOOTPRINT[1] / 2 - 14.0))
            for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]      # top sketch coordinates
LEG = dict(root=(54.3, 84.0), tongue=(52.0, 84.0, 20.0), screws=(69.0, 6.0), pad_r=14.0)


def _unit(p):
    L = math.hypot(*p)
    return (p[0] / L, p[1] / L), L


def tower_layout():
    """Positions inside the tower (world mm). The Uno lies with its connector edge toward +z, the
    board corner 0.5 from the wall, the USB-B shell running into its window; the deck under the J1
    tabs rests on four columns at 45 deg between the axes."""
    t, u = TOWER, UNO
    r_in = t["r"] - t["wall"]
    z_edge = math.sqrt(r_in ** 2 - (u["w"] / 2) ** 2) - 0.5
    y_board = t["floor"] + t["standoff"] + u["t"]
    c = t["column_r"] / math.sqrt(2.0)
    deck_y0 = J1_TAB_Y - t["deck_t"]
    return dict(r_in=r_in, z_edge=z_edge, y_board=y_board, uno_t=(u["w"] / 2, y_board, z_edge),
                columns=[(sx * c, sz * c) for sx in (-1, 1) for sz in (-1, 1)], deck_y0=deck_y0,
                shield_top=y_board + SHIELD_GAP + 18.1)


def part_01_base_tower():
    """Tower: a plain cylinder d 108 x 83 on four leg tongues. Floor: the Uno + shield on four
    standoffs (2 x M3 x 6, 2 locating pins), USB-B window at floor level. Four columns carry the
    J1 servo deck; the servo-supply jack (d 12) is in the wall above the shield's terminal."""
    T_, u = TOWER, UNO
    L = tower_layout()
    r, r_in = T_["r"], L["r_in"]
    s0, s1, tw = LEG["tongue"]
    tongues, pilots = [], []
    for tip in LEG_TIPS:
        d, _ = _unit(tip)
        tongues.append(strip_along(d, s0, s1, tw, tw))
        pilots += [along(d, LEG["screws"][0], w) for w in (-LEG["screws"][1], LEG["screws"][1])]
    ux, uy, uz = L["uno_t"]
    standoffs = [(ux + hx, -(uz + hz)) for hx, hz in u["holes"]]           # top sketch (x, -z)
    screwed = [p for p, k in zip(standoffs, u["screw"]) if k]
    pinned = [p for p, k in zip(standoffs, u["screw"]) if not k]
    usb_x = ux + (u["usb"][0] + u["usb"][1]) / 2
    usb_y = uy + (u["usb"][2] + u["usb"][3]) / 2
    cols = [(x, -z) for x, z in L["columns"]]
    jx, jy = DC_JACK["x"], DC_JACK["y"]
    return [
        feat("top", 4.0, tongues, "boss", 8.0, end="mid_plane", name="Leg tongues"),
        feat("top", T_["floor"] / 2, [circle(0, 0, 2 * r)], "boss", T_["floor"], end="mid_plane", name="Floor"),
        feat("top", T_["floor"], [circle(0, 0, 2 * r), circle(0, 0, 2 * r_in)], "boss", BASE_TOP - T_["floor"],
             on_face=True, name="Tower wall"),
        feat("top", 8.0, [circle(x, y, SCREW["m4_pilot"]) for x, y in pilots], "cut", 8.0, dir=-1,
             on_face=True, name="Leg screw pilots M4"),
        feat("top", T_["floor"], [circle(x, y, T_["column_d"]) for x, y in cols], "boss",
             L["deck_y0"] - T_["floor"], on_face=True, name="Deck columns"),
        feat("top", L["deck_y0"], [circle(x, y, SCREW["m4_pilot"]) for x, y in cols], "cut", 10.0, dir=-1,
             on_face=True, name="Deck pilots M4"),
        feat("top", T_["floor"], [circle(x, y, dd) for (x, y), dd in zip(standoffs, u["standoff_d"])], "boss",
             T_["standoff"], on_face=True, name="Uno standoffs"),
        feat("top", T_["floor"] + T_["standoff"], [circle(x, y, SCREW["m3_pilot"]) for x, y in screwed],
             "cut", 6.5, dir=-1, on_face=True, name="Uno pilots M3"),
        feat("top", T_["floor"] + T_["standoff"], [circle(x, y, 2.9) for x, y in pinned], "boss",
             u["t"] - 0.1, on_face=True, name="Uno locating pins"),
        feat("front", r_in - 10.0, [rect(usb_x - 6.5, usb_y - 6.0, usb_x + 6.5, usb_y + 6.0)], "cut", 20.0,
             dir=1, name="USB-B window 13 x 12"),
        feat("front", r_in + 0.6, [rect(usb_x - 8.5, usb_y - 7.5, usb_x + 8.5, usb_y + 7.5)], "cut", 5.0,
             dir=1, name="USB-B plug recess"),
        feat("front", r_in + DC_JACK["wall_left"], [circle(jx, jy, DC_JACK["spot_d"])], "cut", 5.0, dir=1,
             name="DC jack spot face"),
        feat("front", r_in - 5.0, [circle(jx, jy, DC_JACK["hole_d"])], "cut", 12.0, dir=1, name="DC jack hole"),
    ]


def part_01_base_deck():
    """Deck of the J1 servo (the two tab supports, joined into one plate printed flat): rests on the
    four columns of the tower (4 x M4 x 12), carries the servo tabs (4 x M4 x 12 into the deck and
    the bosses under it), notch for the servo's cable exit, slot for the arm cable bundle under the
    turret duct."""
    T_, m = TOWER, MG996R
    L = tower_layout()
    y1, y0 = J1_TAB_Y, L["deck_y0"]
    bu0, bu1 = m["body_u"]
    ex0, ex1 = m["exit_u"]
    # Narrowed to +-1.50 mm (3.0 x 5.01 mm ribbon slot) so +14.61 Ø3.4 pilots keep 1.72 mm 360 deg wall.
    ev = 1.50
    opening = poly((bu0 - 0.5, -10.25), (bu1 + 0.5, -10.25), (bu1 + 0.5, -ev), (ex1 + 0.5, -ev),
                   (ex1 + 0.5, ev), (bu1 + 0.5, ev), (bu1 + 0.5, 10.25), (bu0 - 0.5, 10.25))
    holes = [(hu, v) for hu in m["hole_u"] for v in (-m["hole_v"], m["hole_v"])]
    cols = [(x, -z) for x, z in L["columns"]]
    return [
        feat("top", y0 + T_["deck_t"] / 2, [circle(0, 0, 2 * (L["r_in"] - T_["deck_clear"]))], "boss",
             T_["deck_t"], end="mid_plane", name="Deck plate"),
        feat("top", y0 - T_["deck_boss"], [rect(m["tab_u"][0] - 2.2, -9.5, bu0 - 0.5, 9.5),
                                            rect(bu1 + 0.5, -9.5, m["tab_u"][1] + 2.2, 9.5)],
             "boss", T_["deck_boss"], name="Tab supports under the deck"),
        feat("top", y1, [opening], "cut", T_["deck_t"] + T_["deck_boss"] + 1.0, dir=-1, on_face=True,
             name="J1 servo opening and cable exit notch"),
        feat("top", y1, [circle(x, -z, SCREW["m4_pilot"]) for x, z in holes], "cut", T_["deck_t"] + T_["deck_boss"],
             dir=-1, on_face=True, name="J1 tab pilots M4"),
        feat("top", y1, [circle(x, y, SCREW["m4_clear"]) for x, y in cols], "cut", T_["deck_t"], dir=-1,
             on_face=True, name="Deck screw holes M4"),
        feat("top", y1, [rect(-12.0, 34.0, 12.0, 45.0)], "cut", T_["deck_t"], dir=-1, on_face=True,
             name="Arm cable slot (under the turret duct)"),
    ]


def part_01_base_leg():
    """One of the four identical legs, modelled along +x (tip at (L, y, 0)) and turned to each
    of LEG_TIPS in the assembly: root block over the tower tongue (2 x M4 x 12 down into it),
    plate to a pad, sloped rib (a front-plane profile, so the part is exact prisms only)."""
    d, L = (1.0, 0.0), _unit(LEG_TIPS[0])[1]
    r0, r1 = LEG["root"]
    s0, s1, tw = LEG["tongue"]
    ss, sw = LEG["screws"]
    return [
        feat("top", 7.0, [strip_along(d, r0, r1, 36.0, 36.0)], "boss", 14.0, end="mid_plane",
             name="Root block"),
        feat("top", 2.0, [strip_along(d, r1 - 1.0, L, 36.0, 22.0)], "boss", 4.0, end="mid_plane",
             name="Plate"),
        feat("top", 2.0, [circle(L, 0, 2 * LEG["pad_r"])], "boss", 4.0, end="mid_plane", name="Pad"),
        feat("front", 0, [poly((r0 + 5.7, 4.0), (200.0, 4.0), (r1 - 2.0, 30.0), (r0 + 5.7, 30.0))], "boss", 3.5,
             end="mid_plane", name="Rib"),
        feat("top", -1.0, [strip_along(d, r0 - 0.5, s1 + 0.3, tw + 0.4, tw + 0.4)], "cut", 9.2,
             dir=1, name="Tongue notch"),
        feat("top", 14.0, [circle(*along(d, ss, w), SCREW["m4_clear"]) for w in (-sw, sw)], "cut",
             6.0, dir=-1, on_face=True, name="Screw holes M4"),
        feat("top", 4.0, [circle(L, 0, SCREW["table"])], "cut", end="through_all", dir=-1,
             on_face=True, name="Table bolt hole"),
    ]


def part_02_turret_joint1():
    """Turret: disc on the J1 horn and a neck that holds the J2 servo (shaft along +z at
    y = H2, body above the shaft so its cable leaves at the bottom into a hidden duct)."""
    t = MG996R
    y0, y1 = TURRET_Y0, TURRET_Y0 + TURRET_T
    zt = J2_TAB_Z
    bu0, bu1 = t["body_u"]
    # J2 servo: long axis along -y from the shaft (y = H2 - u), body above the shaft.
    end_clear = (POCKET[0] - (bu1 - bu0)) / 2         # 0.55
    cav = (-POCKET[1] / 2, H2 - bu1 - end_clear, POCKET[1] / 2, H2 - bu0 + end_clear)
    z_cav = zt + t["bottom_s"] - 0.5                   # pocket floor (servo bottom side)
    z_back = z_cav - 8.0                               # outer face of the back wall, SPEC
    hw = 17.0                                          # neck half width
    yc = H2 + 23.5                                     # centre of the arched head
    head_top = yc + hw
    ex = t["exit_v"] + 0.1
    pivot_depth = 12.0 - (1.0 + 4.0 + 0.3)             # M4 x 12 bottoms: plate B gap + plate + play
    holes = [(v, H2 - u) for u in t["hole_u"] for v in (-t["hole_v"], t["hole_v"])]
    duct = (-5.0, 22.0, 5.0, 34.0)                     # x and -z of the cable duct (top sketch)
    y_duct_top = H2 - t["exit_u"][1] - 0.5             # 84.64: bottom of the exit notch
    neck = path((-hw, y1 - 3.5), ("L", hw, y1 - 3.5), ("L", hw, yc),
                ("A", 0.0, yc, -hw, yc, 1), ("L", -hw, y1 - 3.5))
    y_mid = (y1 + yc) / 2
    rf, rb, rfoot = 3.0, 6.0, 3.0
    return [
        feat("top", y0, [circle(0, 0, TURRET_D)], "boss", TURRET_T, name="Disc"),
        feat("top", y0, [circle(0, 0, HORN25["d"] + 0.6)], "cut", HORN_POCKET, dir=1,
             on_face=True, name="J1 horn pocket"),
        feat("top", y1, [circle(0, 0, 6.5)], "cut", end="through_all", dir=-1, on_face=True,
             name="J1 horn centre screw access"),
        feat("top", y1, [circle(7, 0, SCREW["m3_clear"]), circle(-7, 0, SCREW["m3_clear"]),
                         circle(0, -7, SCREW["m3_clear"])],
             "cut", end="through_all", dir=-1, on_face=True, name="J1 horn screws M3x6"),
        feat("front", zt, [neck], "boss", zt - z_back, dir=-1, name="Neck"),
        fillet(rf, [(hw, y_mid, zt), (0, yc, zt), (-hw, y_mid, zt)], name="Neck front round"),
        fillet(rb, [(hw, y_mid, z_back), (0, yc, z_back), (-hw, y_mid, z_back)],
               name="Neck back round"),
        fillet(rfoot, [(0, y1, zt), (hw, y1, (zt - rf + z_back + rb) / 2), (0, y1, z_back),
                       (-hw, y1, (zt - rf + z_back + rb) / 2)], name="Neck foot"),
        feat("front", zt, [rect(*cav)], "cut", zt - z_cav, dir=-1, on_face=True,
             name="J2 servo pocket"),
        feat("front", zt, [circle(x, y, SCREW["m4_pilot"]) for x, y in holes], "cut", 10.0,
             dir=-1, on_face=True, name="J2 tab pilots M4"),
        # Stepped below the 10 mm M4 tab pilots (z = -6.4..-16.4) so +14.61 pilots keep
        # >= 2.56 mm continuous 360 deg radial wall and 3.6 mm axial backing; clears boot at z=-27.7..-31.95.
        feat("front", -20.0, [rect(-ex, y_duct_top, ex, cav[1])], "cut",
             -t["exit_s"][0] + 2.0 - (20.0 + zt), dir=-1,
             name="J2 cable exit notch (stepped below tab pilots)"),
        feat("top", y0 - 5.0, [rect(*duct)], "cut", y_duct_top + 1.0 - (y0 - 5.0), dir=1,
             name="Cable duct to the base"),        # from a plane below the part, see graph()
        feat("front", Z_BACK - 3.0, [teardrop(CABLE["x_hole"], H2 - CABLE["r_in"], CABLE["hole_d"], (0, 1))],
             "cut", CABLE["z_duct"] - (Z_BACK - 3.0), dir=1,
             name="Cable hole to the back (J2 loop), teardrop"),
        feat("front", z_back, [circle(0, H2, SCREW["m4_pilot"])], "cut", pivot_depth, dir=1,
             on_face=True, name="J2 pivot pilot M4 (blind, screw stop)"),
    ]


def part_03_upper_arm_joint2():
    """Upper arm: U-yoke on J2 (plates outside the turret neck, bridge beyond R 43.5), a
    neck holding the J3 servo like the turret, cable duct with two windows."""
    jy = H2 + L1
    y_b0, y_b1 = H2 + 43.5, H2 + 58.0
    plates, (zA0, zA1, zB0, zB1) = yoke_plates(H2, J2_HORN_FACE_Z, Z_BACK, y_b1)
    frame, top, y_notch = mg996r_frame(jy, 17.0, y_b1 - 8.0, "J3")
    up = (-1, 0)                                   # print up (X_DOWN) in front-sketch axes
    # duct x -5..5, z -22..-34 (top sketch (x, -z)), roof pointed at 45 deg toward -x
    duct = poly((5.0, 22.0), (5.0, 34.0), (-5.0, 34.0), (-11.0, 28.0), (-5.0, 22.0))
    walls = [(22.0, 1), (34.0, -1)]
    return plates + [
        feat("front", (zA1 + zB0) / 2, [rect(-17, y_b0, 17, y_b1)], "boss", zA1 - zB0,
             end="mid_plane", name="Bridge (outside R 43.5 of J2)"),
        frame[0],
    ] + frame[1:] + [
        feat("top", y_b1 + 5.0, [duct], "cut", y_notch + 1.0 - (y_b1 + 5.0),
             dir=1, name="Cable duct, 45 deg roof"),
        feat("front", Z_BACK - 3.0, [teardrop(CABLE["x_hole"], H2 + CABLE["y2_out"], CABLE["hole_d"], up),
                                     slot_teardrop(CABLE["x3"], 0.0, jy - CABLE["r_in"], CABLE["hole_d"] / 2,
                                                   cap=17.0 - 1.0 + CABLE["x3"])],
             "cut", CABLE["z_duct"] - (Z_BACK - 3.0), dir=1,
             name="Cable holes to the back (J2 and J3 loops), teardrop"),
        feat("top", H2 + 77.0, lips(2.0, walls), "boss", 4.0, name="Cable retention tab 1 (two 45 deg lips)"),
        feat("top", H2 + 87.0, lips(2.0, walls), "boss", 4.0, name="Cable retention tab 2 (two 45 deg lips)"),
    ] + yoke_holes(H2, zA1, zB0)


def _chamfer_rect(x0, y0, x1, y1, ch):
    """Rectangle with symmetric 45 deg corner chamfers."""
    return poly((x0 + ch, y0), (x1 - ch, y0), (x1, y0 + ch), (x1, y1 - ch),
                (x1 - ch, y1), (x0 + ch, y1), (x0, y1 - ch), (x0, y0 + ch))


def _hex_poly(cx, cy, af):
    """Regular hexagon centered at (cx, cy) with across-flats width `af`."""
    r = af / math.sqrt(3.0)
    return poly(*[(cx + r * math.cos(math.radians(60 * k + 30)),
                   cy + r * math.sin(math.radians(60 * k + 30))) for k in range(6)])


def _arc_sector_poly(cx, cy, r_in, r_out, a0_deg, a1_deg, n=48):
    """Annular sector polygon from `a0_deg` to `a1_deg` around `(cx, cy)`."""
    pts = [(cx + r_out * math.cos(a), cy + r_out * math.sin(a))
           for a in (math.radians(a0_deg + (a1_deg - a0_deg) * k / n) for k in range(n + 1))]
    pts += [(cx + r_in * math.cos(a), cy + r_in * math.sin(a))
            for a in (math.radians(a0_deg + (a1_deg - a0_deg) * k / n) for k in range(n, -1, -1))]
    return poly(*pts)


def _horn1_pocket(cx, cy, ux, uy, arm_len, clear=0.2):
    """Single-arm MG90S horn pocket loop along `(ux, uy)` with hub `R = 3.4 + clear`."""
    R, r = HORN9["hub_r"] + clear, HORN9["tip_r"] + clear
    phi = math.acos((R - r) / arm_len)
    a0 = math.atan2(uy, ux)
    P = lambda c, rr, a: (c[0] + rr * math.cos(a), c[1] + rr * math.sin(a))
    tip = (cx + arm_len * math.cos(a0), cy + arm_len * math.sin(a0))
    start = P(tip, r, a0 - phi)
    return path(start,
                ("A", tip[0], tip[1], *P(tip, r, a0 + phi), 1),
                ("L", *P((cx, cy), R, a0 + phi)),
                ("A", cx, cy, *P((cx, cy), R, a0 - phi), 1),
                ("L", *start))


def part_04_forearm_joint3():
    """Forearm (prints X_DOWN): identical J3 U-yoke + closed neck (x in [-17,17], z in [-45.2,-6.4],
    R20.5 arched head around J4=(0,335)) carrying 4th MG996R long-body DOWN toward J3, 45 deg
    back-side cable groove bypassing Cheek B counterbore/pilot, and 45 deg weight-relief pockets."""
    j3 = H2 + L1
    y4 = _KIN["J4Y"]
    zt4, zb4 = J4_TAB_Z, Z_BACK_J4
    y_b0, y_b1 = j3 + 43.5, 296.4
    plates, (zA0, zA1, zB0, zB1) = yoke_plates(j3, J2_HORN_FACE_Z, Z_BACK, y_b1)
    hw, r_head = 17.0, 20.5
    y_arc_left = y4 + math.sqrt(r_head ** 2 - hw ** 2)
    x_ch, y_ch = math.sqrt(r_head ** 2 - hw ** 2), y4 + hw
    neck_outline = path(
        (-hw, y_b0), ("L", hw, y_b0), ("L", hw, y_arc_left),
        ("L", x_ch, y_ch), ("A", 0.0, y4, -hw, y_arc_left, 1), ("L", -hw, y_b0),
    )
    t = MG996R
    bu0, bu1 = t["body_u"]
    end_clear = (POCKET[0] - (bu1 - bu0)) / 2
    cav = (-POCKET[1] / 2, y4 + bu0 - end_clear, POCKET[1] / 2, y4 + bu1 + end_clear)
    z_cav = zt4 + t["bottom_s"] - 0.5
    holes4 = [(v, y4 + u) for u in t["hole_u"] for v in (-t["hole_v"], t["hole_v"])]
    xr, xo = cav[0], -hw - 0.5
    roof4 = poly((xr, cav[1]), (xr, cav[3]), (xo, cav[3] - (xr - xo)), (xo, cav[1] + (xr - xo)))
    stub_boot = poly((-3.45, 344.85), (3.45, 344.85), (3.45, 350.5), (-3.45, 350.5), (-6.28, 347.68))
    wire_tip = poly((-2.6, 349.9), (2.6, 349.9), (2.6, 355.8), (-2.6, 355.8), (-5.5, 352.7))
    stub_turn = poly((-3.45, 343.5), (4.5, 343.5), (4.5, 349.5), (-3.45, 349.5), (-6.45, 346.5))
    chevron_bypass = poly(
        (0.0, 345.5), (4.5, 349.5), (14.5, 339.5), (14.5, 330.5),
        (2.5, 318.5), (2.5, 327.0), (10.5, 335.0),
    )
    back_groove_bot = poly((3.0, 37.2), (3.0, -zb4 + 0.5), (-0.5, -zb4 + 0.5), (-5.2, 41.2), (-0.5, 37.2))
    bridge_slot = poly((4.5, 21.0), (4.5, 36.0), (-4.5, 36.0), (-12.5, 28.5), (-4.5, 21.0))
    win1 = _chamfer_rect(9.5, 307.5, 32.0, 329.5, 4.5)
    win2 = _chamfer_rect(9.5, 333.0, 32.0, 342.5, 3.5)
    relief_l = poly((-14.0, 319.0), (-8.0, 313.0), (-8.0, 325.0))
    relief_r = poly((6.0, 315.5), (14.0, 307.5), (14.0, 323.5))
    return plates + [
        feat("front", (zA1 + zB0) / 2, [rect(-17.0, y_b0, 17.0, y_b1)], "boss", zA1 - zB0,
             end="mid_plane", name="Bridge (outside R 43.5 of J3)"),
        feat("front", zt4, [neck_outline], "boss", zt4 - zb4, dir=-1, name="Closed neck (R20.5 head)"),
        feat("front", zt4, [rect(*cav)], "cut", zt4 - z_cav, dir=-1, on_face=True, name="J4 MG996R servo pocket"),
        feat("front", zt4, [circle(x, y, SCREW["m4_pilot"]) for x, y in holes4], "cut", 10.0,
             dir=-1, on_face=True, name="J4 tab pilots M4"),
        feat("front", zt4, [roof4], "cut", zt4 - z_cav, dir=-1, on_face=True,
             name="J4 pocket roof, 45 deg hips open through -x face"),
        feat("front", -27.5, [stub_boot], "cut", 5.0, dir=-1, name="J4 cable stub relief, 45 deg roof"),
        feat("front", -28.7, [wire_tip], "cut", 2.2, dir=-1, name="J4 wire exit slot"),
        feat("front", -27.5, [stub_turn], "cut", -zb4 - 27.5 + 0.5, dir=-1, name="J4 6x6 exit turn to back groove"),
        feat("front", zb4 - 0.5, [chevron_bypass], "cut", 8.5, dir=1, name="Back-side cable groove 45 deg bypass"),
        feat("top", 297.5, [back_groove_bot], "cut", 27.5, dir=1, name="Back-side cable groove lower, 45 deg roof"),
        feat("top", y_b0 - 1.0, [bridge_slot], "cut", 303.0 - (y_b0 - 1.0), dir=1,
             name="Bridge cable slot, 45 deg roof"),
        feat("front", zb4 - 3.5, [teardrop(0.0, 297.5, CABLE["hole_d"], (-1, 0), cap=5.0)], "cut", 28.0,
             dir=1, name="Cross-port Ø8 teardrop"),
        feat("front", zb4, [teardrop(0.0, y4, _J4W["bore_04_cb"], (-1, 0), cap=7.5)], "cut",
             _J4W["bore_04_cb_depth"], dir=1, name="Cheek B Ø10.40 x 1.2 teardrop counterbore"),
        feat("front", zb4 + _J4W["bore_04_cb_depth"], [circle(0.0, y4, _J4W["bore_04_m4_pilot_d"])], "cut",
             _J4W["bore_04_m4_pilot_depth"], dir=1, name="Cheek B blind M4 pilot Ø3.4 x 6.5"),
        feat("right", 9.5, [win1, win2], "cut", 8.5, dir=1, name="+x wall 45 deg weight-relief windows"),
        feat("front", zb4 - 0.5, [relief_l, relief_r], "cut", 6.5, dir=1,
             name="Cheek B 45 deg weight-relief pockets"),
    ] + yoke_holes(j3, zA1, zB0)


def part_05b_j4_bushing():
    """Precision vertical-print journal bushing for J4 pivot (prints Z_UP): OD 10.00, ID 4.30,
    total length 6.10 mm (3.5 Plate B + 0.4 gap + 1.2 counterbore + 1.0 outer flange Ø13)."""
    jw = _J4W
    y4 = _KIN["J4Y"]
    z_top = Z_BACK_J4 + jw["bore_04_cb_depth"]          # -44.0
    z_plt = jw["plate_b_range_z"][0]                    # -49.1
    z_flg = z_plt - jw["bushing_flange_t"]              # -50.1
    return [
        feat("front", z_flg, [circle(0.0, y4, jw["bushing_flange_od"])], "boss", jw["bushing_flange_t"],
             dir=1, name="Outer flange Ø13 x 1.0"),
        feat("front", z_plt, [circle(0.0, y4, jw["bushing_od"])], "boss", z_top - z_plt,
             dir=1, name="Journal cylinder Ø10.00"),
        feat("front", z_flg - 0.5, [circle(0.0, y4, jw["bushing_id"])], "cut", z_top - z_flg + 1.0,
             dir=1, name="M4 through bore Ø4.30"),
    ]


def part_05_wrist_pitch_joint4():
    """Wrist pitch link (prints Y_DOWN): closed U-yoke straddling 04 (Plate A +11.8..+15.8 solid backing
    + 2.5 mm protruding 25T locating ring, Plate B -49.1..-45.6 Ø10.40 teardrop bore), axial open-bottom
    J5 MG90S bay, vertical Ø4.4 M2 access bore, +X Dupont 10x8 cable notch, Ø32.0 x 8.0 collar + +-95 lugs."""
    jw, jr, t = _J4W, _J5R, MG90S
    y4, z5, y_tab = _KIN["J4Y"], Z5, Y_TAB5
    zA0, zA1 = jw["plate_a_range_z"]
    zB0, zB1 = jw["plate_b_range_z"]
    y_col0, y_col1 = y_tab + 2.5, y_tab + 2.5 + jr["collar_h"]  # 377.8 .. 385.8
    hwA, hwB = 18.5, 14.0
    bridge_poly = poly((-12.0, -15.8), (12.0, -15.8), (18.5, -10.5), (18.5, 26.5),
                       (12.0, 49.1), (-12.0, 49.1), (-18.5, 26.5), (-18.5, -10.5))
    plateA_profile = path((-12.0, 358.0), ("L", 12.0, 358.0), ("L", hwA, 351.5), ("L", hwA, y4),
                          ("A", 0.0, y4, -hwA, y4, -1), ("L", -hwA, 351.5), ("L", -12.0, 358.0))
    plateB_profile = path((-12.0, 358.0), ("L", 12.0, 358.0), ("L", hwB, 356.0), ("L", hwB, y4),
                          ("A", 0.0, y4, -hwB, y4, -1), ("L", -hwB, 356.0), ("L", -12.0, 358.0))
    disc_holes = [(7.0, y4), (-7.0, y4), (0.0, y4 + 7.0), (0.0, y4 - 7.0)]
    cheek_negZ = rect(-23.2, 23.3, -20.0, 25.5)
    cheek_posZ = rect(-23.2, 8.3, -20.0, 10.5)
    lug_negZ = rect(-23.2, 23.3, -16.2, 25.5)
    lug_posZ = rect(-23.2, 8.3, -16.2, 10.5)
    ring_loops = [
        teardrop(0.0, y4, jw["plate_a_ring_od"], (0, 1), cap=19.8),
        teardrop(0.0, y4, jw["plate_a_ring_bore"], (0, -1), cap=12.0),
    ]
    return [
        feat("top", y_col0, [circle(0.0, -z5, jr["collar_od"])], "boss", y_col1 - y_col0,
             name="Bearing collar Ø32.0 x 8.0"),
        loft("top", (y_col0, circle(0.0, -z5, jr["collar_od"])), (358.5, bridge_poly),
             name="45 deg collar-to-bridge flare"),
        feat("top", 358.0, [bridge_poly], "boss", 0.5, name="Bridge clearance face (2.5 mm over R20.5)"),
        feat("front", zA0, [plateA_profile], "boss", zA1 - zA0, name="Plate A (+11.8..+15.8)"),
        feat("front", zA0, ring_loops, "boss", jw["plate_a_ring_range_z"][1] - jw["plate_a_ring_range_z"][0],
             dir=-1, name="J4 25T horn locating ring (+9.3..+11.8)"),
        feat("front", zB0, [plateB_profile], "boss", zB1 - zB0, name="Plate B (-49.1..-45.6)"),
        feat("top", 365.5, [rect(-23.2, 8.3, -15.5, 25.5)], "boss", 9.8,
             name="-X MG90S tab boss (y=365.5..375.3)"),
        feat("top", 375.3, [cheek_negZ, cheek_posZ], "boss", y_col1 - 375.3,
             name="-X tab support cheeks (r > 21.0)"),
        feat("top", 377.8, [lug_negZ, lug_posZ], "boss", 2.0, name="+-95 deg stop lugs on rim"),
        loft("top", (379.8, lug_negZ), (383.6, cheek_negZ), name="Stop lug -Z 45 deg bevel"),
        loft("top", (379.8, lug_posZ), (383.6, cheek_posZ), name="Stop lug +Z 45 deg bevel"),
        feat("top", 357.0, [rect(-17.1, 10.55, 6.2, 23.25)], "cut", 375.5 - 357.0, dir=1,
             name="MG90S open-bottom J5 bay"),
        feat("top", 375.3, [rect(-22.0, 10.55, 11.0, 23.25)], "cut", y_col1 - 375.3 + 0.5, dir=1,
             name="MG90S full straight-down drop-in & M2 open access slot"),
        feat("top", 386.6, [circle(0.0, -z5, 22.4)], "cut", y_col1 - 386.6 + 0.2, dir=1,
             name="J5 horn screw-head relief Ø22.4"),
        loft("top", (386.6, circle(0.0, -z5, 22.4)), (381.1, circle(0.0, -z5, 12.7)),
             name="48.6 deg screw-head relief cone", op="cut"),
        feat("top", 375.3, [circle(u, -z5, jr["m2_pilot_d"]) for u in t["hole_u"]], "cut",
             jr["m2_pilot_depth"], dir=-1, name="J5 M2 pilots Ø1.7 x 7.0"),
        feat("top", 357.5, [rect(5.5, 11.9, 20.0, 21.9)], "cut", 8.0, dir=1,
             name="+X Dupont 10x8 mm cable notch"),
        feat("front", zA0 - 0.1, [circle(0.0, y4, jw["center_screw_bore"])]
             + [circle(x, y, 3.4) for x, y in disc_holes],
             "cut", zA1 - zA0 + 0.2, dir=1, name="Plate A center & horn screw holes"),
        feat("front", zB0 - 0.2, [teardrop(0.0, y4, jw["bore_05_plate_b"], (0, -1), cap=7.5)], "cut",
             zB1 - zB0 + 0.4, dir=1, name="Plate B Ø10.40 teardrop bearing bore"),
    ]


def part_06_wrist_roll_adapter():
    """Wrist roll adapter (prints Y_DOWN): intact bearing skirt ID 32.40 / OD 38.0 (y=378.1..391.65),
    asymmetric MG90S 4-spork horn pocket, unobstructed Ø5.5 center + 4x Ø1.40 blind horn screw pilots,
    56x38x4.5 chamfered flat top flange with 45x25 Ø4.4 M4 holes outside Ø38 skirt + -X 8.5mm wire notch + +-95 stop notch."""
    jr, z5 = _J5R, Z5
    y_sk0, y_rol, y_flg = 378.1, Y_ROLL, Y_FLANGE
    r_in, r_out = jr["collar_bore"] / 2.0, jr["skirt_od"] / 2.0
    fw, fd = jr["flange_size_xz"]
    flange_rect = _chamfer_rect(-fw / 2.0, -z5 - fd / 2.0, fw / 2.0, -z5 + fd / 2.0, 3.0)
    skirt_circ = circle(0.0, -z5, jr["skirt_od"])
    bx, bz = PARAMS["j6_gripper"]["base_bolt_pattern_mm"]
    grid = [(sx * bx / 2.0, -z5 + sz * bz / 2.0) for sx in (-1, 1) for sz in (-1, 1)]
    horn_screws = [(hx, -hz) for hx, hz in jr["horn_screw_coords_xz"]]
    stop_notch = _arc_sector_poly(0.0, -z5, r_in - 1.0, r_out + 1.0, 54.2, 305.8)
    t_arm = jr["horn_4spork_bounds_xz"]["t_arm"]
    return [
        feat("top", y_rol, [flange_rect], "boss", y_flg - y_rol, name="Top flange 56 x 38 x 4.5"),
        feat("top", y_sk0, [skirt_circ], "boss", y_rol - y_sk0, name="Bearing skirt OD 38.0"),
        feat("top", y_sk0 - 0.2, [circle(0.0, -z5, jr["collar_bore"])], "cut",
             y_rol - t_arm - y_sk0 + 0.2, dir=1, name="Bearing bore ID 32.30"),
        feat("top", y_rol - t_arm, [_horn1_pocket(0.0, -z5, 1, 0, HORN9["arm1"], clear=0.12)], "cut", t_arm, dir=1,
             name="4-spork +X arm pocket"),
        feat("top", y_rol - t_arm, [_horn1_pocket(0.0, -z5, -1, 0, HORN9["arm2"], clear=0.12)], "cut", t_arm, dir=1,
             name="4-spork -X arm pocket"),
        feat("top", y_rol - t_arm, [_horn1_pocket(0.0, -z5, 0, 1, 6.4, clear=0.12)], "cut", t_arm, dir=1,
             name="4-spork -Z arm pocket"),
        feat("top", y_rol - t_arm, [_horn1_pocket(0.0, -z5, 0, -1, 6.4, clear=0.12)], "cut", t_arm, dir=1,
             name="4-spork +Z arm pocket"),
        feat("front", z5 - 2.6, [poly((16.0, 387.05), (18.4, 389.45), (16.0, 389.45))], "cut", 5.2, dir=1,
             name="+X horn tip 45 deg ceiling relief"),
        feat("top", y_rol - 0.2, [circle(0.0, -z5, 5.5)], "cut", y_flg - y_rol + 0.4, dir=1,
             name="M2.5 center horn screw access Ø5.5"),
        feat("top", y_rol - 0.2, [circle(hx, hy, jr["horn_screw_pilot_d"]) for hx, hy in horn_screws],
             "cut", 3.55, dir=1, name="4x Ø1.40 blind J5 horn screw pilots (stop 1.15 mm below top)"),
        feat("top", y_rol - 0.2, [circle(gx, gy, SCREW["m4_clear"]) for gx, gy in grid], "cut", y_flg - y_rol + 0.4,
             dir=1, name="Gripper M4 bolt holes (45x25)"),
        feat("top", 385.5, [rect(-fw / 2.0 - 1.0, -z5 - 4.25, -20.5, -z5 + 4.25)], "cut",
             y_flg - 385.5 + 0.2, dir=1, name="-X Dupont 8.5 mm side wire notch"),
        feat("top", y_sk0 - 0.2, [stop_notch], "cut", 383.8 - y_sk0 + 0.2, dir=1,
             name="+-95 deg stop notch"),
    ]


def part_06_collar_ring(bore_d):
    """6 mm test ring (OD 38.0, ID `bore_d`) for verifying PETG clearance on 05 collar."""
    return [
        feat("top", 382.5, [circle(0.0, -Z5, _J5R["skirt_od"]), circle(0.0, -Z5, bore_d)],
             "boss", 6.0, name=f"Test collar ring ID {bore_d:.2f}"),
    ]


PARTS = {
    "01_base_tower": part_01_base_tower,
    "01_base_leg": part_01_base_leg,
    "01_base_deck": part_01_base_deck,
    "02_turret_joint1": part_02_turret_joint1,
    "03_upper_arm_joint2": part_03_upper_arm_joint2,
    "04_forearm_joint3": part_04_forearm_joint3,
    "05b_j4_bushing": part_05b_j4_bushing,
    "05_wrist_pitch_joint4": part_05_wrist_pitch_joint4,
    "06_wrist_roll_adapter": part_06_wrist_roll_adapter,
}
for _d in _J5R["ring_variants"]:
    PARTS[f"06_collar_ring_{round(_d * 100)}"] = (lambda d=_d: lambda: part_06_collar_ring(d))()


# Purchased parts in the zero pose: (STEP, 3x3 rotation rows, translation, parts it must fit).
_I = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
_J23 = [[0, 0, -1], [-1, 0, 0], [0, 1, 0]]       # MG996R model: x -> -y (body above), y -> z, z -> -x
_J4 = [[0, 0, 1], [1, 0, 0], [0, 1, 0]]          # MG996R model: x -> +y (long body down), y -> z, z -> +x
_H1 = [[1, 0, 0], [0, -1, 0], [0, 0, -1]]        # 25T horn on J1: flat face up, collar down onto the servo
_H23 = [[0, 0, 1], [-1, 0, 0], [0, -1, 0]]       # 25T horn on J2-J4: flat face toward +z (plate A), collar toward the servo
_RINGS = [f"06_collar_ring_{round(_d * 100)}" for _d in _J5R["ring_variants"]]
_TW = tower_layout()
SERVO_POSES = {
    "Uno": ("Arduino-Uno", _I, _TW["uno_t"], ["01_base_tower", "01_base_deck"]),
    "PCA9685 shield": ("PCA9685-Shield", [[0, 1, 0], [0, 0, 1], [1, 0, 0]],
                       (-UNO["w"] / 2, _TW["y_board"] + SHIELD_GAP, _TW["z_edge"] - UNO["l"]),
                       ["01_base_tower", "01_base_deck"]),
    "J1 MG996R": ("MG996R", _I, (-MG996R["shaft_x"], J1_TAB_Y, 0), ["01_base_tower", "01_base_deck", "02_turret_joint1"]),
    "J1 horn": ("Servo-Horn-25T", _H1, (0, J1_HORN_FACE, 0), ["01_base_tower", "02_turret_joint1"]),
    "J2 MG996R": ("MG996R", _J23, (0, H2 + MG996R["shaft_x"], J2_TAB_Z), ["02_turret_joint1", "03_upper_arm_joint2"]),
    "J2 horn": ("Servo-Horn-25T", _H23, (0, H2, J2_HORN_FACE_Z), ["02_turret_joint1", "03_upper_arm_joint2"]),
    "J3 MG996R": ("MG996R", _J23, (0, H2 + L1 + MG996R["shaft_x"], J2_TAB_Z), ["03_upper_arm_joint2", "04_forearm_joint3"]),
    "J3 horn": ("Servo-Horn-25T", _H23, (0, H2 + L1, J2_HORN_FACE_Z), ["03_upper_arm_joint2", "04_forearm_joint3"]),
    "J4 MG996R": ("MG996R", _J4, (0, _KIN["J4Y"] - MG996R["shaft_x"], J4_TAB_Z), ["04_forearm_joint3", "05_wrist_pitch_joint4"]),
    "J4 horn": ("Servo-Horn-25T", _H23, (0, _KIN["J4Y"], J4_HORN_FACE_Z), ["04_forearm_joint3", "05_wrist_pitch_joint4"]),
    # J5: shaft along +y, long side along +x: model x -> +x, y -> -z, z -> +y
    "J5 MG90S": ("MG90S", [[1, 0, 0], [0, 0, 1], [0, -1, 0]], (0, Y_TAB5, Z5),
                 ["05_wrist_pitch_joint4", "06_wrist_roll_adapter"] + _RINGS),
    "J5 spline": ("MG90S-Shaft", [[1, 0, 0], [0, 0, 1], [0, -1, 0]], (0, Y_TAB5, Z5),
                  ["05_wrist_pitch_joint4", "06_wrist_roll_adapter"] + _RINGS),
    "J5 horn": ("MG90S-Horn-4", _I, (0, Y_ROLL, Z5), ["05_wrist_pitch_joint4", "06_wrist_roll_adapter"]),
    "J6 MG90S": ("MG90S", [[-1, 0, 0], [0, 0, 1], [0, 1, 0]], (0, Y_FLANGE - _J6G["trim_y"] - 8.0, Z5), ["07_tc_base_plate"]),
    "J6 spline": ("MG90S-Shaft", [[-1, 0, 0], [0, 0, 1], [0, 1, 0]], (0, Y_FLANGE - _J6G["trim_y"] - 8.0, Z5), ["07_tc_base_plate"]),
}
COTS_FILES = {"MG90S-Horn-1": COTS / "MG90S Servo Horn (1 spork).step",
              "MG90S-Horn-2": COTS / "MG90S Servo Horn (2 spork).step",
              "MG90S-Horn-4": COTS / "MG90S Servo Horn (4 spork).step"}


# ----------------------------------------------------------------------------- SolidWorks graph
PLANE_MAP = {   # local sketch (sx, sy) at offset o -> world, and the datum normal
    "top": (lambda sx, sy, o: (sx, o, -sy), (0.0, 1.0, 0.0)),
    "front": (lambda sx, sy, o: (sx, sy, o), (0.0, 0.0, 1.0)),
    "right": (lambda sx, sy, o: (o, sy, -sx), (1.0, 0.0, 0.0)),
}


def _m_(v):
    return round(v / 1000.0, 7)


def sketch_profile(loops):
    prof = []
    for kind, data in loops:
        if kind == "circle":
            cx, cy, d = data
            prof.append(dict(kind="circle", diameter=_m_(d), cx=_m_(cx), cy=_m_(cy)))
        elif kind == "poly":
            pts = data
            for a, b in zip(pts, pts[1:] + pts[:1]):
                prof.append(dict(kind="line", x1=_m_(a[0]), y1=_m_(a[1]), x2=_m_(b[0]), y2=_m_(b[1])))
        elif kind == "path":
            (x, y), segs = data
            for s in segs:
                if s[0] == "L":
                    prof.append(dict(kind="line", x1=_m_(x), y1=_m_(y), x2=_m_(s[1]), y2=_m_(s[2])))
                    x, y = s[1], s[2]
                else:
                    _, cx, cy, x2, y2, d = s
                    prof.append(dict(kind="arc", cx=_m_(cx), cy=_m_(cy), x1=_m_(x), y1=_m_(y),
                                     x2=_m_(x2), y2=_m_(y2), dir=int(d)))
                    x, y = x2, y2
        else:
            raise ValueError(kind)
    return prof


def mirror_y(loop):
    kind, data = loop
    if kind == "circle":
        cx, cy, d = data
        return (kind, (cx, -cy, d))
    if kind == "poly":
        return (kind, [(x, -y) for x, y in data])
    (x, y), segs = data
    return (kind, ((x, -y), [("L", s[1], -s[2]) if s[0] == "L"
                             else ("A", s[1], -s[2], s[3], -s[4], -s[5]) for s in segs]))


def _ref(plane, off):
    ref = {"datum": plane}
    if off:
        ref["offset"] = _m_(off)
    return ref


def _mirror_safe(loops):
    """True when every loop is symmetric about the sketch y axis (x -> -x)."""
    for kind, data in loops:
        pts = _outline(kind, data)
        if any(min(math.dist((-x, y), q) for q in pts) > 1e-6 for x, y in pts):
            return False
    return True


def graph(part):
    nodes = []
    for i, f in enumerate(PARTS[part](), 1):
        # A sketch on a face that looks against the datum normal (a cut that goes +normal, a
        # boss that goes -normal) does not get the datum's sketch axes in SolidWorks: on the
        # underside of the turret disc the top sketch's y axis came out as +Z (2026-11-08).
        # Only profiles symmetric about the sketch y axis are allowed there, and on such a top
        # face the y coordinates are mirrored.
        if f["kind"] == "extrude" and f["on_face"] and f["end"] != "mid_plane" \
                and (f["op"] == "cut") == (f["dir"] > 0):
            if f["plane"] == "right" or not _mirror_safe(f["loops"]):
                raise SystemExit(f"{part}: '{f['name']}' is sketched on a face that looks against "
                                 "the datum normal; sketch it on a datum plane off the part")
            if f["plane"] == "top":
                f = dict(f, loops=[mirror_y(l) for l in f["loops"]])
        if f["kind"] == "extrude":
            nodes.append(dict(id=f"s{i}", type="sketch", ref=_ref(f["plane"], f["off"]),
                              profile=sketch_profile(f["loops"])))
            ex = dict(id=f"e{i}", type="extrude", sketch=f"s{i}", operation=f["op"], end=f["end"])
            if f["end"] in ("blind", "mid_plane"):
                ex["depth"] = _m_(f["depth"])
            if f["end"] != "mid_plane" and not f["on_face"] and f["dir"] < 0:
                ex["reversed"] = True
            nodes.append(ex)
        elif f["kind"] == "loft":
            for tag, (off, loop) in (("a", f["a"]), ("b", f["b"])):
                nodes.append(dict(id=f"s{i}{tag}", type="sketch", ref=_ref(f["plane"], off),
                                  profile=sketch_profile([loop])))
            nodes.append(dict(id=f"e{i}", type="loft", profiles=[f"s{i}a", f"s{i}b"]))
        else:
            nodes.append(dict(id=f"e{i}", type="fillet", radius=_m_(f["radius"]),
                              edges=[dict(near=[_m_(v) for v in e]) for e in f["edges"]]))
    return dict(schema_version="0.7.2-draft", units="meters", nodes=nodes,
                _params=dict(part=part, source="cad/tools/oa_model.py"))


# ----------------------------------------------------------------------------- OCP twin
def _arc_points(x, y, cx, cy, x2, y2, d, n=24):
    a0 = math.atan2(y - cy, x - cx)
    a1 = math.atan2(y2 - cy, x2 - cx)
    sweep = (a1 - a0) % (2 * math.pi) if d > 0 else -((a0 - a1) % (2 * math.pi))
    r = math.hypot(x - cx, y - cy)
    return [(cx + r * math.cos(a0 + sweep * k / n), cy + r * math.sin(a0 + sweep * k / n))
            for k in range(1, n + 1)]


def _outline(kind, data):
    """Polygon approximation of a loop (for areas and containment)."""
    if kind == "circle":
        cx, cy, d = data
        return [(cx + d / 2 * math.cos(2 * math.pi * k / 64), cy + d / 2 * math.sin(2 * math.pi * k / 64))
                for k in range(64)]
    if kind == "poly":
        return list(data)
    (x, y), segs = data
    pts = [(x, y)]
    for s in segs:
        if s[0] == "L":
            x, y = s[1], s[2]
            pts.append((x, y))
        else:
            pts += _arc_points(x, y, *s[1:])
            x, y = s[3], s[4]
    return pts[:-1]


def _inside(pts, x, y):
    c = False
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def _area(pts):
    return 0.5 * abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])))


def twin(part):
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace,
                                    BRepBuilderAPI_MakeWire, BRepBuilderAPI_Transform)
    from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
    from OCP.GC import GC_MakeArcOfCircle
    from OCP.gp import gp_Ax2, gp_Circ, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
    from OCP.TopoDS import TopoDS

    def wire(kind, data, plane, off):
        to3, n = PLANE_MAP[plane]
        P = lambda x, y: gp_Pnt(*to3(x, y, off))
        if kind == "circle":
            cx, cy, d = data
            c = gp_Circ(gp_Ax2(P(cx, cy), gp_Dir(*n)), d / 2)
            return BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(c).Edge()).Wire()
        mw = BRepBuilderAPI_MakeWire()
        if kind == "poly":
            pts = data
            for a, b in zip(pts, pts[1:] + pts[:1]):
                mw.Add(BRepBuilderAPI_MakeEdge(P(*a), P(*b)).Edge())
            return mw.Wire()
        (x, y), segs = data
        for s in segs:
            if s[0] == "L":
                mw.Add(BRepBuilderAPI_MakeEdge(P(x, y), P(s[1], s[2])).Edge())
                x, y = s[1], s[2]
            else:
                _, cx, cy, x2, y2, d = s
                mid = _arc_points(x, y, cx, cy, x2, y2, d, n=2)[0]
                arc = GC_MakeArcOfCircle(P(x, y), P(*mid), P(x2, y2)).Value()
                mw.Add(BRepBuilderAPI_MakeEdge(arc).Edge())
                x, y = x2, y2
        return mw.Wire()

    def faces(f):
        info = [(k, d, _outline(k, d)) for k, d in f["loops"]]
        out = []
        for i, (k, d, pts) in enumerate(info):
            a = _area(pts)
            if sum(1 for j, (_, _, q) in enumerate(info)
                   if j != i and _area(q) > a and _inside(q, *pts[0])) % 2:
                continue                                   # an inner loop, added below
            mf = BRepBuilderAPI_MakeFace(wire(k, d, f["plane"], f["off"]), True)
            for j, (k2, d2, q) in enumerate(info):
                if j != i and _area(q) < a and _inside(pts, *q[0]):
                    mf.Add(TopoDS.Wire_s(wire(k2, d2, f["plane"], f["off"]).Reversed()))
            out.append(mf.Face())
        return out

    solid = None
    for f in PARTS[part]():
        if f["kind"] == "fillet":
            mk = BRepFilletAPI_MakeFillet(solid)
            for p in f["edges"]:
                e = find_edge(solid, p)
                if e is None:
                    raise SystemExit(f"{f['name']}: no edge with its midpoint at {p}")
                try:
                    mk.Add(f["radius"], e)
                except Exception:
                    pass                                   # already in a tangent chain
            solid = mk.Shape()
            continue
        if f["kind"] == "loft":
            ts = BRepOffsetAPI_ThruSections(True, True)
            for off, (k, d) in (f["a"], f["b"]):
                ts.AddWire(wire(k, d, f["plane"], off))
            if f.get("op", "boss") == "cut":
                solid = BRepAlgoAPI_Cut(solid, ts.Shape()).Shape()
            else:
                solid = BRepAlgoAPI_Fuse(solid, ts.Shape()).Shape()
            continue
        n = gp_Vec(*PLANE_MAP[f["plane"]][1])
        depth = 500.0 if f["end"] == "through_all" else f["depth"]
        for face in faces(f):
            if f["end"] == "mid_plane":
                tr = gp_Trsf()
                tr.SetTranslation(n.Multiplied(-depth / 2))
                face = BRepBuilderAPI_Transform(face, tr, True).Shape()
                v = n.Multiplied(depth)
            else:
                v = n.Multiplied(depth * f["dir"])
            prism = BRepPrimAPI_MakePrism(face, v).Shape()
            if solid is None:
                solid = prism
                continue
            before = volume(solid)
            if f["op"] == "boss":
                solid = BRepAlgoAPI_Fuse(solid, prism).Shape()
            else:
                solid = BRepAlgoAPI_Cut(solid, prism).Shape()
            if abs(volume(solid) - before) < 1e-6:     # a feature that changes nothing is a mistake
                raise SystemExit(f"{part}: feature '{f['name']}' adds or removes no material")
    return solid


def find_edge(shape, p, tol=0.05):
    """The edge whose end vertices average to p (the SolidWorks edge anchor)."""
    from OCP.BRep import BRep_Tool
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp, TopExp_Explorer
    from OCP.TopoDS import TopoDS
    best, best_d = None, tol
    ex = TopExp_Explorer(shape, TopAbs_EDGE)
    while ex.More():
        e = TopoDS.Edge_s(ex.Current())
        a, b = BRep_Tool.Pnt_s(TopExp.FirstVertex_s(e)), BRep_Tool.Pnt_s(TopExp.LastVertex_s(e))
        q = ((a.X() + b.X()) / 2, (a.Y() + b.Y()) / 2, (a.Z() + b.Z()) / 2)
        d = math.dist(q, p)
        if d < best_d:
            best, best_d = e, d
        ex.Next()
    return best


# ----------------------------------------------------------------------------- checks
def read_step(path):
    from OCP.STEPControl import STEPControl_Reader
    r = STEPControl_Reader()
    if r.ReadFile(str(path)) != 1:
        raise SystemExit(f"cannot read {path}")
    r.TransferRoots()
    return r.OneShape()


def volume(shape):
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, p)
    return p.Mass()


def bbox(shape):
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    b = Bnd_Box()
    BRepBndLib.Add_s(shape, b)
    return b.Get()


def placed(name):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    from OCP.gp import gp_Trsf
    step, rot, t, _ = SERVO_POSES[name]
    tr = gp_Trsf()
    tr.SetValues(*rot[0], t[0], *rot[1], t[1], *rot[2], t[2])
    return BRepBuilderAPI_Transform(read_step(COTS_FILES.get(step, COTS / f"{step}.step")), tr, True).Shape()


def common(a, b):
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    return volume(BRepAlgoAPI_Common(a, b).Shape())


def check(part):
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    ref = twin(part)
    step = ROOT / "step" / f"{part}.step"
    print(f"{part}: twin volume {volume(ref) / 1000:.3f} cm3, bbox {[round(v, 2) for v in bbox(ref)]}")
    def cut(a, b, fuzzy):   # fuzzy: coincident faces leave no zero-thick slivers
        op = BRepAlgoAPI_Cut(a, b)
        if fuzzy:
            op.SetFuzzyValue(fuzzy)
        op.Build()
        return op.Shape()

    if step.exists():
        sw = read_step(step)
        # OCP's booleans fail on some of these shapes in one mode or the other (a failed cut
        # returns the whole solid); take the mode whose result is the smaller difference
        extra, missing = min(((volume(cut(sw, ref, fz)), volume(cut(ref, sw, fz))) for fz in (None, 1e-4)),
                             key=lambda p: abs(p[0]) + abs(p[1]))
        print(f"  SolidWorks {volume(sw) / 1000:.3f} cm3, bbox {[round(v, 2) for v in bbox(sw)]}")
        print(f"  SolidWorks - twin {extra:.3f} mm3, twin - SolidWorks {missing:.3f} mm3")
        body = sw
    else:
        print(f"  no {step.relative_to(REPO)} yet: checking the twin")
        body = ref
    for name, (_, _, _, parts) in SERVO_POSES.items():
        if part in parts:
            print(f"  overlap with {name}: {common(body, placed(name)):.3f} mm3")


def main(argv):
    if len(argv) < 2 or argv[0] not in ("graph", "check", "twin") or argv[1] not in PARTS:
        raise SystemExit(__doc__ + "\nparts: " + ", ".join(PARTS))
    cmd, part = argv[0], argv[1]
    if cmd == "graph":
        out = ROOT / "graphs" / f"{part}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(graph(part), separators=(",", ":")), encoding="utf-8")
        print(out.relative_to(REPO), out.stat().st_size, "bytes")
    elif cmd == "twin":
        from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
        s = twin(part)
        out = Path(argv[2]) if len(argv) > 2 else ROOT / "twin" / f"{part}.step"
        out.parent.mkdir(parents=True, exist_ok=True)
        w = STEPControl_Writer()
        w.Transfer(s, STEPControl_AsIs)
        w.Write(str(out))
        print(out, f"{volume(s) / 1000:.3f} cm3")
    else:
        check(part)


if __name__ == "__main__":
    main(sys.argv[1:])
