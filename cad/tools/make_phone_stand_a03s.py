"""Anchored 3-part modular flat-print support-free overhead camera stand for Samsung Galaxy A03s.

World frame (open_arm_5dof): Y up, table at y = 0, +X pick zone (X in [80, 260], Z in [-120, 120]).
Anchored directly onto 01_base_leg #4 at world (154.0, 0..4, 146.0) with +0.25 mm datum saddle fit
and 0.000 mm3 collision. Holds Samsung Galaxy A03s (164.2 x 75.9 x 9.1 mm, pocket 165.4 x 77.1 x 10.2)
face-up / rear-camera-down, tilted ~8.13 deg from horizontal (81.87 deg depression) so the 13 MP main
lens sits at world (165.0, 385.0, 55.0) aimed at (165.0, 0.0, 0.0).

Parts (pure Python + OCP + gmsh + trimesh, zero SolidWorks calls):
1. a03s_stand_base        - Leg 4 datum saddle + outrigger + 36x36 keyed mast socket (prints Y_UP)
2. a03s_stand_mast        - 2 identical 209 mm ribbed U-channel segments with 30 mm keyed lap joint
3. a03s_stand_cradle_boom - Keyed top mast socket at (165, 395, 235) + 45-deg I-beam boom + A03s cradle

    python cad/tools/make_phone_stand_a03s.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import gmsh
import numpy as np
import trimesh
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBuilderAPI import (
    BRepBuilderAPI_MakeEdge,
    BRepBuilderAPI_MakeFace,
    BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_Transform,
)
from OCP.BRepGProp import BRepGProp
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakePrism
from OCP.GProp import GProp_GProps
from OCP.GC import GC_MakeArcOfCircle
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
from OCP.gp import gp_Ax1, gp_Ax2, gp_Circ, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oa_model as om  # noqa: E402

ROOT = om.ROOT
REPO = om.REPO
PARAMS_PATH = ROOT / "params.json"
OUT_TWIN = ROOT / "twin"
OUT_ACC = REPO / "cad" / "accessories" / "phone_stand_a03s"

BED = (220.0, 220.0, 250.0)
R2 = math.sqrt(2.0)

# --------------------------------------------------------------------------- parameters
LEG4_XZ = (154.0, 146.0)
LEG4_L = math.hypot(*LEG4_XZ)                                # 212.2074 mm
LEG4_ANG = math.atan2(LEG4_XZ[1], LEG4_XZ[0])               # +43.4725 deg in world XZ

MAST_XZ = (231.0, 298.0)
MAST_OUTER = 28.0                                           # 28.0 x 28.0 mast -> 28.4 x 28.4 socket ID
SOCKET_ID = 28.4
BASE_SOCKET_OD = 38.0
BASE_H = 68.0
BASE_FLOOR_Y = 36.0                                         # mast bottom sits at Y = 36.0 (R_sock_inner = 350.4 mm)
MAST_SEG_LEN = 209.0                                        # <= 210.0 mm
LAP_LEN = 30.0                                              # 30 mm keyed lap overlap
MAST_TOP_Y = BASE_FLOOR_Y + 2 * MAST_SEG_LEN - LAP_LEN      # 36 + 418 - 30 = 424.0 mm exact!

LENS_XYZ = np.array([165.0, 440.0, 150.0], float)
AIM_XYZ = np.array([165.0, 0.0, 0.0], float)
FOV_DEG = (69.6, 54.6)                                      # (HFOV along X, VFOV along Z)
TILT_RAD = math.atan2(LENS_XYZ[2] - AIM_XYZ[2], LENS_XYZ[1] - AIM_XYZ[1])  # 18.8240 deg

# Samsung Galaxy A03s (SM-A037F) body & 13 MP main rear lens offset from rear top-left corner
PHONE_L, PHONE_W, PHONE_T = 164.2, 75.9, 9.1
POCKET_L, POCKET_W, POCKET_T = 165.4, 77.1, 10.2
LENS_U = 16.0                                               # from top (-X) edge of phone
LENS_V = 12.0                                               # from button-side (-Z) edge of phone
CRADLE_FLOOR = 4.0
WALL_T = 3.0
FRONT_WALL_T = 2.3                                          # keeps cradle_boom <= 210 mm

# Bolts: ISO 4762 M4x12 self-tapping (shared with arm: Ø4.5 clear, Ø8.2 head CB, Ø3.4 blind PETG pilot)
M4_CLEAR = 4.5
M4_PILOT = 3.4
M4_CB_D = 8.2
M4_ACCESS_D = 9.0
LAP_Z_HOLES = (15.0, 24.5)                                  # relative to lap bottom (clears 45-deg socket key)
KEY_DEPTH = 3.0
KEY_WIDTH = 8.0
KEY_CLEAR = 0.20


# --------------------------------------------------------------------------- OCP geometry helpers
def _vol(shape) -> float:
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, p)
    return p.Mass()


def _fuse(*shapes):
    res = shapes[0]
    for s in shapes[1:]:
        if s is not None:
            res = BRepAlgoAPI_Fuse(res, s).Shape()
    return res


def _cut(shape, *cutters):
    res = shape
    for c in cutters:
        if c is not None:
            res = BRepAlgoAPI_Cut(res, c).Shape()
    return res


def _xform_mat(shape, mat4: np.ndarray):
    tr = gp_Trsf()
    tr.SetValues(
        float(mat4[0, 0]), float(mat4[0, 1]), float(mat4[0, 2]), float(mat4[0, 3]),
        float(mat4[1, 0]), float(mat4[1, 1]), float(mat4[1, 2]), float(mat4[1, 3]),
        float(mat4[2, 0]), float(mat4[2, 1]), float(mat4[2, 2]), float(mat4[2, 3]),
    )
    return BRepBuilderAPI_Transform(shape, tr, True).Shape()


def _rot_y(shape, rad: float):
    tr = gp_Trsf()
    tr.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 1, 0)), float(rad))
    return BRepBuilderAPI_Transform(shape, tr, True).Shape()


def _translate(shape, dx: float, dy: float, dz: float):
    tr = gp_Trsf()
    tr.SetTranslation(gp_Vec(float(dx), float(dy), float(dz)))
    return BRepBuilderAPI_Transform(shape, tr, True).Shape()


def _box(x0, x1, y0, y1, z0, z1):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    return BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), x1 - x0, y1 - y0, z1 - z0).Shape()


def _prism_pts(pts, map_pt, vec):
    for p_list in (pts, list(reversed(pts))):
        mw = BRepBuilderAPI_MakeWire()
        for a, b in zip(p_list, p_list[1:] + p_list[:1]):
            mw.Add(BRepBuilderAPI_MakeEdge(map_pt(*a), map_pt(*b)).Edge())
        f = BRepBuilderAPI_MakeFace(mw.Wire(), True).Face()
        s = BRepPrimAPI_MakePrism(f, vec).Shape()
        if _vol(s) > 0:
            return s
    return s


def _prism_xz(pts, y0, y1):
    return _prism_pts(pts, lambda x, z: gp_Pnt(x, y0, z), gp_Vec(0, y1 - y0, 0))


def _prism_xy(pts, z0, z1):
    return _prism_pts(pts, lambda x, y: gp_Pnt(x, y, z0), gp_Vec(0, 0, z1 - z0))


def _prism_yz(pts, x0, x1):
    return _prism_pts(pts, lambda y, z: gp_Pnt(x0, y, z), gp_Vec(x1 - x0, 0, 0))


def _cyl_y(cx, cz, d, y0, y1):
    c = gp_Circ(gp_Ax2(gp_Pnt(cx, y0, cz), gp_Dir(0, 1, 0)), d / 2.0)
    w = BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(c).Edge()).Wire()
    return BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(w, True).Face(), gp_Vec(0, y1 - y0, 0)).Shape()


def _teardrop_wire_2d(c0, c1, d, up_dir, map_pt):
    """45-deg self-supporting teardrop wire pointing toward unit 2D vector `up_dir`."""
    r = d / 2.0
    ux, uy = up_dir
    nx, ny = -uy, ux
    s, tip = r / R2, r * R2
    p1 = (c0 + s * (ux + nx), c1 + s * (uy + ny))
    p2 = (c0 + s * (ux - nx), c1 + s * (uy - ny))
    pk = (c0 + tip * ux, c1 + tip * uy)
    # mid-point of circular arc on the -up side
    pm = (c0 - r * ux, c1 - r * uy)
    arc = GC_MakeArcOfCircle(map_pt(*p1), map_pt(*pm), map_pt(*p2)).Value()
    mw = BRepBuilderAPI_MakeWire()
    mw.Add(BRepBuilderAPI_MakeEdge(arc).Edge())
    mw.Add(BRepBuilderAPI_MakeEdge(map_pt(*p2), map_pt(*pk)).Edge())
    mw.Add(BRepBuilderAPI_MakeEdge(map_pt(*pk), map_pt(*p1)).Edge())
    return mw.Wire()


def _teardrop_x(cy, cz, d, x0, x1, up_yz=(1.0, 0.0)):
    """Teardrop hole extruded along X from x0 to x1, crown pointing along up_yz in (Y, Z)."""
    map_pt = lambda y, z: gp_Pnt(x0, y, z)
    w = _teardrop_wire_2d(cy, cz, d, up_yz, map_pt)
    f = BRepBuilderAPI_MakeFace(w, True).Face()
    s = BRepPrimAPI_MakePrism(f, gp_Vec(x1 - x0, 0, 0)).Shape()
    if _vol(s) < 0:
        w = _teardrop_wire_2d(cy, cz, d, up_yz, map_pt)
        f = BRepBuilderAPI_MakeFace(w.Reversed(), True).Face()
        s = BRepPrimAPI_MakePrism(f, gp_Vec(x1 - x0, 0, 0)).Shape()
    return s


def _extrude_wire(wire, vec):
    f = BRepBuilderAPI_MakeFace(wire, True).Face()
    s = BRepPrimAPI_MakePrism(f, vec).Shape()
    if _vol(s) < 0:
        f = BRepBuilderAPI_MakeFace(wire.Reversed(), True).Face()
        s = BRepPrimAPI_MakePrism(f, vec).Shape()
    return s


def _chamfer_rect_xz(x0, x1, z0, z1, ch=3.0):
    return [
        (x0 + ch, z0), (x1 - ch, z0), (x1, z0 + ch), (x1, z1 - ch),
        (x1 - ch, z1), (x0 + ch, z1), (x0, z1 - ch), (x0, z0 + ch),
    ]


# --------------------------------------------------------------------------- Part 1: a03s_stand_base
def _leg4_world_shape():
    step = ROOT / "step" / "01_base_leg.step"
    raw = om.read_step(step) if step.exists() else om.twin("01_base_leg")
    return _rot_y(raw, -LEG4_ANG)


def _leg4_clearance_solid():
    """Exact +0.25 mm fit pocket around 01_base_leg #4's Ø28 pad, 22 mm neck, and rib tip."""
    L = LEG4_L
    r0, r1 = om.LEG["root"]
    c_pad = _cyl_y(L, 0.0, 28.50, -0.5, 4.25)

    def half_w(s):
        return 0.5 * (22.0 + 14.0 * (L - s) / (L - (r1 - 1.0))) + 0.25

    s_neck0 = L - 28.0
    neck = _prism_xz([
        (s_neck0, -half_w(s_neck0)), (L, -half_w(L)),
        (L, half_w(L)), (s_neck0, half_w(s_neck0)),
    ], -0.5, 4.25)
    # Open-top clearance slot over the leg's 3.5 mm rib (ends at s = 200.0)
    rib_slot = _box(s_neck0, 201.0, 3.6, 20.0, -2.15, 2.15)
    return _rot_y(_fuse(c_pad, neck, rib_slot), -LEG4_ANG)


def build_base():
    """a03s_stand_base: Leg 4 datum saddle + low-profile tie-bar + 38x38 elevated keyed mast socket (prints Y_UP)."""
    mx, mz = MAST_XZ
    lx, lz = LEG4_XZ
    hs_out = BASE_SOCKET_OD / 2.0                          # 19.0
    hs_in = SOCKET_ID / 2.0                                # 14.2

    # 1. Leg 4 datum saddle collar (keying pad + neck while staying compact at Z >= 122.5 mm outside pick zone)
    # Build saddle in leg-local frame, rotate to world, then clip Z >= 122.5 mm.
    L = LEG4_L
    pad_collar = _cyl_y(L, 0.0, 39.0, 0.0, 10.0)
    neck_collar = _prism_xz([
        (L - 22.0, -16.8), (L, -15.5), (L, 15.5), (L - 22.0, 16.8),
    ], 0.0, 10.0)
    saddle_leg = _rot_y(_fuse(pad_collar, neck_collar), -LEG4_ANG)
    # Trim any inward protrusion past Z = 122.5 mm so pick-zone frustum Z in [-120, 120] has 0 occlusion
    saddle_leg = _cut(saddle_leg, _box(80.0, 220.0, -1.0, 20.0, 90.0, 122.5))

    # 2. Two-zone base plate:
    #    - Ultra-low-profile datum tie-bar (Y = 0..4.5 mm) locking Leg 4 (154,146) to mast foot (R_arm clearance!)
    #    - Rigid winged mast foot (Y = 0..9.0 mm) centered at (mx, mz) strictly outside arm reach (R >= 335 mm)
    tie_bar = _prism_xz([
        (lx - 15.0, lz + 6.0), (lx + 15.0, lz + 6.0),
        (mx + 18.0, mz - 16.0), (mx - 12.0, mz - 16.0),
    ], 0.0, 4.5)
    mast_foot = _prism_xz([
        (mx - 20.0, mz - 22.0), (mx + 20.0, mz - 22.0),
        (mx + 54.0, mz - 14.0), (mx + 54.0, mz + 12.0),
        (mx + 20.0, mz + 19.0), (mx - 20.0, mz + 19.0),
        (mx - 54.0, mz + 12.0), (mx - 54.0, mz - 12.0),
    ], 0.0, 9.0)

    # 3. 38 x 38 mm elevated vertical mast socket (X=231 +- 19, Z=298 +- 19, Y=0..68)
    socket_outer = _prism_xz(
        _chamfer_rect_xz(mx - hs_out, mx + hs_out, mz - hs_out, mz + hs_out, ch=2.5),
        0.0, BASE_H,
    )

    # Stiffening 45-deg buttresses (all strictly outside arm reach R >= 335 mm and slope >= 45 deg!)
    # Keep g_left at Z = mz-15..-7 (clears Ø9.0 bores at Z=mz) and g_right at Z = mz-12..-4 (clears table bolts at mz+5!)
    # Run/rise: 26 mm horizontally (44 -> 18) and rise 26 mm (8.5 -> 34.5) -> 45 deg exact inside mast_foot!
    g_left = _prism_xy([
        (mx - 44.0, 8.5), (mx - hs_out + 1.0, 8.5),
        (mx - hs_out + 1.0, 34.5),
    ], mz - 15.0, mz - 7.0)
    g_right = _prism_xy([
        (mx + hs_out - 1.0, 8.5), (mx + 44.0, 8.5),
        (mx + hs_out - 1.0, 34.5),
    ], mz - 12.0, mz - 4.0)
    # Forward rib spans 18 mm forward of socket (mz - 36 -> mz - 18) and rises 18 mm (4.0 -> 22.0) -> 45 deg!
    g_fwd = _prism_yz([
        (4.0, mz - 36.0), (4.0, mz - hs_out + 1.0),
        (22.0, mz - hs_out + 1.0),
    ], mx - 4.0, mx + 4.0)

    solid = _fuse(saddle_leg, tie_bar, mast_foot, socket_outer, g_left, g_right, g_fwd)

    # Relief windows over neck & outer pad rim (leave an 11.5 mm clamping strap across the Ø28 pad
    # so the only horizontal bridge is a compact ~215 mm2 M4 clamping seat, and neck cheeks stay open-top)
    wing_cut1 = _box(L + 5.75, L + 16.0, 4.25, 12.0, -14.5, 14.5)
    wing_cut2 = _box(L - 28.0, L - 5.75, 4.25, 12.0, -14.5, 14.5)
    solid = _cut(solid, _rot_y(_fuse(wing_cut1, wing_cut2), -LEG4_ANG))

    # 4. Subtract Leg 4 +0.25 mm clearance pocket & concentric M4 bolt hole (Ø4.5 + Ø8.2 CB)
    solid = _cut(solid, _leg4_clearance_solid())
    solid = _cut(solid, _cyl_y(lx, lz, M4_CLEAR, -0.5, 12.0))
    solid = _cut(solid, _cyl_y(lx, lz, M4_CB_D, 6.0, 12.0))

    # 5. Subtract 2x optional table bolt holes (Ø4.5 + Ø8.2 CB) on lateral wings (clear of gussets!)
    for tx in (mx - 44.0, mx + 44.0):
        tz = mz + 5.0
        solid = _cut(solid, _cyl_y(tx, tz, M4_CLEAR, -0.5, 15.0))
        solid = _cut(solid, _cyl_y(tx, tz, M4_CB_D, 5.5, 15.0))

    # 6. Cut keyed mast socket pocket (ID = 28.4 x 28.4, Y = 36..68) leaving +X keyed lap block!
    # The mast's bottom 30 mm (Y=36..66) occupies -X half (X=mx-14..mx).
    # Above Y = 66.0, cut the full 28.4 x 28.4 collar; from Y = 36.0..66.0, cut only the -X half + key groove!
    pocket_top = _box(mx - hs_in, mx + hs_in, BASE_FLOOR_Y + LAP_LEN, BASE_H + 1.0, mz - hs_in, mz + hs_in)
    pocket_lap = _box(mx - hs_in, mx + 0.15, BASE_FLOOR_Y, BASE_H + 1.0, mz - hs_in, mz + hs_in)
    # 45-deg dovetail groove in +X internal key block to receive mast's -X lap tongue
    kw = KEY_WIDTH / 2.0 + KEY_CLEAR
    kd = KEY_DEPTH + KEY_CLEAR
    key_groove = _prism_xz([
        (mx, mz - kw), (mx + kd, mz - kw + kd), (mx + kd, mz + kw - kd), (mx, mz + kw),
    ], BASE_FLOOR_Y, BASE_FLOOR_Y + LAP_LEN + 0.5)
    solid = _cut(solid, pocket_top, pocket_lap, key_groove)

    # 7. Cut 2x horizontal M4x12 cross-screw holes (45-deg teardrops!) into Ø3.40 blind PETG pilots (no nuts!)
    # M4x12 seated at mx - 4.5 reaches mx + 7.5 (7.35 mm engagement = 1.84d); pilot goes to mx + 9.5 (chip clearance)
    for dy in LAP_Z_HOLES:
        by = BASE_FLOOR_Y + dy
        solid = _cut(solid, _teardrop_x(by, mz, M4_PILOT, mx - 0.5, mx + 9.5, up_yz=(1.0, 0.0)))
        # Screw head access bore through -X outer socket wall & -X buttress span (Ø9.0 teardrop)
        solid = _cut(solid, _teardrop_x(by, mz, M4_ACCESS_D, mx - 60.0, mx - hs_in + 0.5, up_yz=(1.0, 0.0)))

    return solid


# --------------------------------------------------------------------------- Part 2: a03s_stand_mast
def build_mast_segment(y_bottom_world: float = BASE_FLOOR_Y):
    """Identical 209 mm flanged/ribbed U-channel mast segment with 30 mm keyed lap joint & USB-C clips.

    Built in world pose starting at y_bottom_world at (X=231, Z=298), open U-channel toward +Z.
    Prints flat on -Z front web (Z_world = 284.0 on bed, +Z_world = print +Z).
    """
    mx, mz = MAST_XZ
    hw = MAST_OUTER / 2.0                                   # 14.0
    wall = 5.0
    y0, y1 = y_bottom_world, y_bottom_world + MAST_SEG_LEN
    lap_bot_top = y0 + LAP_LEN
    lap_top_bot = y1 - LAP_LEN

    # 1. Middle shaft (Y = lap_bot_top .. lap_top_bot): ribbed U-channel opening toward +Z
    u_pts = [
        (mx - hw, mz - hw), (mx + hw, mz - hw),
        (mx + hw, mz + hw), (mx + hw - wall, mz + hw),
        (mx + hw - wall, mz - hw + wall), (mx - hw + wall, mz - hw + wall),
        (mx - hw + wall, mz + hw), (mx - hw, mz + hw),
    ]
    shaft = _prism_xz(u_pts, lap_bot_top, lap_top_bot)

    # External stiffening flange ribs on -X and +X sides (outside socket ends, 45-deg tapered!)
    rib_y0, rib_y1 = y0 + 38.0, y1 - 48.0
    rib_l = _prism_xy([
        (mx - hw, rib_y0), (mx - hw - 2.0, rib_y0 + 2.0),
        (mx - hw - 2.0, rib_y1 - 2.0), (mx - hw, rib_y1),
    ], mz - hw, mz + hw)
    rib_r = _prism_xy([
        (mx + hw, rib_y0), (mx + hw + 2.0, rib_y0 + 2.0),
        (mx + hw + 2.0, rib_y1 - 2.0), (mx + hw, rib_y1),
    ], mz - hw, mz + hw)

    # 2. Integrated USB-C cable clips down the rear (+Z) channel (48-deg flanks -> 0 overhang!)
    clips = []
    for cy in (y0 + 55.0, y0 + 100.0, y0 + 145.0):
        # Protrude 4.0 mm inward from inner side walls at Z = mz + hw - 6.5 .. mz + hw
        clip_l = _prism_xz([
            (mx - hw + wall - 0.3, mz + hw - 6.5),
            (mx - hw + wall + 4.0, mz + hw - 2.0),
            (mx - hw + wall - 0.3, mz + hw),
        ], cy - 4.0, cy + 4.0)
        clip_r = _prism_xz([
            (mx + hw - wall + 0.3, mz + hw - 6.5),
            (mx + hw - wall - 4.0, mz + hw - 2.0),
            (mx + hw - wall + 0.3, mz + hw),
        ], cy - 4.0, cy + 4.0)
        clips.extend([clip_l, clip_r])

    # 3. Bottom 30 mm keyed lap (-X half: X = mx-hw .. mx-0.10) with 45-deg dovetail tongue
    kw = KEY_WIDTH / 2.0
    kd = KEY_DEPTH
    lap_bot_pts = [
        (mx - hw, mz - hw), (mx - 0.10, mz - hw),
        (mx - 0.10, mz - kw), (mx - 0.10 + kd, mz - kw + kd),
        (mx - 0.10 + kd, mz + kw - kd), (mx - 0.10, mz + kw),
        (mx - 0.10, mz + hw), (mx - hw, mz + hw),
    ]
    lap_bot = _prism_xz(lap_bot_pts, y0, lap_bot_top)

    # 4. Top 30 mm keyed lap (+X half: X = mx+0.10 .. mx+hw) with complementary 45-deg groove
    kwg = kw + KEY_CLEAR
    kdg = kd + KEY_CLEAR
    lap_top_pts = [
        (mx + 0.10, mz - hw), (mx + hw, mz - hw),
        (mx + hw, mz + hw), (mx + 0.10, mz + hw),
        (mx + 0.10, mz + kwg), (mx + 0.10 + kdg, mz + kwg - kdg),
        (mx + 0.10 + kdg, mz - kwg + kdg), (mx + 0.10, mz - kwg),
    ]
    lap_top = _prism_xz(lap_top_pts, lap_top_bot, y1)

    solid = _fuse(shaft, rib_l, rib_r, lap_bot, lap_top, *clips)

    # 5. Cut bolt holes & counterbores on bottom (-X) lap (45-deg teardrops pointing +Z_world!)
    for dy in LAP_Z_HOLES:
        by = y0 + dy
        # Clear Ø4.5 from X = mx-4.5 to mx+kd+0.5
        solid = _cut(solid, _teardrop_x(by, mz, M4_CLEAR, mx - 4.8, mx + kd + 0.5, up_yz=(0.0, 1.0)))
        # Counterbore Ø8.2 from X = mx-hw to mx-4.5 (leaves 4.4 mm clamped plastic wall!)
        solid = _cut(solid, _teardrop_x(by, mz, M4_CB_D, mx - hw - 1.0, mx - 4.5, up_yz=(0.0, 1.0)))

    # 6. Cut Ø3.40 blind self-tapping M4x12 pilot holes on top (+X) lap (7.4 mm engagement, 4.5 mm solid back wall)
    for dy in LAP_Z_HOLES:
        by = lap_top_bot + dy
        solid = _cut(solid, _teardrop_x(by, mz, M4_PILOT, mx - 0.5, mx + 9.5, up_yz=(0.0, 1.0)))

    return solid


# --------------------------------------------------------------------------- Part 3: a03s_stand_cradle_boom
def cradle_to_world_uvz() -> np.ndarray:
    """4x4 matrix mapping print-bed cradle frame (u_c, v_c, w_c) -> world (X, Y, Z).

    In print-bed cradle frame:
    - u_c (print X): along world +X (0 at lens X = 165)
    - v_c (print Y): along boom direction (0 at lens, + toward mast)
    - w_c (print Z): normal out of phone screen (+UP during print, w_c = -4.0 flat on bed)
    Determinant = +1 (right-handed: e_u x e_v = e_w!).
    """
    c, s = math.cos(TILT_RAD), math.sin(TILT_RAD)
    # e_u = (1, 0, 0)
    # e_v = (0, -s, c)
    # e_w = e_u x e_v = (0, -c, -s)? Wait: (1,0,0) x (0,-s,c) = (0, -c, -s) (DOWN!)
    # Instead, let e_u = (1, 0, 0), e_w = (0, c, s) (UP out of screen!),
    # then for right-handed (e_u, e_v, e_w) with e_u x e_v = e_w:
    # e_v = e_w x e_u = (0, c, s) x (1, 0, 0) = (0, s, -c) (points -Z!).
    # So use (u_c, v_c, w_c) = (X, Z_cradle, Y_cradle) with e_u = (-1,0,0), e_v = (0,-s,c), e_w = (0,c,s)!
    # Check: (-1,0,0) x (0,-s,c) = (0, c, s) = e_w! det = +1!
    # Wait: if e_u = (-1, 0, 0), then u_c increases toward -X, which is confusing;
    # or simply transform points directly with explicit basis M_local_to_world:
    # p_world = LENS_XYZ + u_c*(1,0,0) + v_c*(0,-s,c) + w_c*(0,c,s), det = -1? No, check!
    # Wait: (1,0,0), (0,-s,c), (0,c,s) -> det = 1*(-s^2 - c^2) = -1 (reflection)!
    # In OCP gp_Trsf.SetValues, gp_Trsf MUST be proper (det = +1) for B-rep orientation!
    # With e_u = (1, 0, 0), e_v = (0, s, -c) [points -Z], e_w = (0, c, s) [points +Y]: det = +1!
    # Let's use (x_p, y_p, z_p) in print frame where:
    #   x_p along -X_world: e_xp = (-1, 0, 0)
    #   y_p along boom (+Z_world): e_yp = (0, -s, c)
    #   z_p along screen UP (+Y_world): e_zp = (0, c, s)
    # Check: e_xp x e_yp = (-1,0,0) x (0,-s,c) = (0, +c, +s) = e_zp! det = +1 exact!
    M = np.eye(4)
    M[:3, 0] = [-1.0, 0.0, 0.0]
    M[:3, 1] = [0.0, -s, c]
    M[:3, 2] = [0.0, c, s]
    M[:3, 3] = LENS_XYZ
    return M


def build_cradle_boom():
    """a03s_stand_cradle_boom: A03s tilted cradle + 45-deg I-beam boom + keyed top mast socket.

    Built in world frame by constructing cradle & I-beam in print-bed frame (z_p = -4.0 on bed),
    transforming to world, fusing with top mast socket at (165, 395, 235) trimmed cleanly at z_p >= -4.0,
    and cutting all pockets/holes with zero overhangs (>45 deg == 0 mm2).
    """
    M_cw = cradle_to_world_uvz()
    M_wc = np.linalg.inv(M_cw)

    # Note: in cradle print frame (x_p, y_p, z_p):
    #   x_p = -(X_world - 165.0): phone top (-X) is at x_p = +16.0, USB-C bottom (+X) at x_p = -148.2
    #   y_p = along boom toward mast (+Z_world): -Z edge at y_p = -12.0, +Z edge at y_p = +63.9
    #   z_p = normal out of screen (+Y_world): phone back at z_p = 0.0, cradle floor bottom at z_p = -4.0
    xp0, xp1 = LENS_U - POCKET_L + 0.6, LENS_U + 0.6            # [-148.8, +16.6] (165.4 mm pocket)
    yp0, yp1 = -LENS_V - 0.6, -LENS_V - 0.6 + POCKET_W          # [-12.6, +64.5]  (77.1 mm pocket)
    zp_bot, zp_top = -CRADLE_FLOOR, POCKET_T                    # [-4.0, +10.2]

    # 1. Cradle tray outer block & pocket
    outer_box = _box(xp0 - WALL_T, xp1 + WALL_T, yp0 - FRONT_WALL_T, yp1 + WALL_T, zp_bot, zp_top)
    pocket_cut = _box(xp0, xp1, yp0, yp1, 0.0, zp_top + 1.0)

    # Open USB-C end (xp0 = -148.8) & open button side (yp0 = -12.6)
    usbc_cut = _box(xp0 - WALL_T - 1.0, xp0 + 1.0, yp0 + 22.0, yp1 - 22.0, 0.0, zp_top + 1.0)
    btn_cut = _box(xp1 - 90.0, xp1 - 28.0, yp0 - FRONT_WALL_T - 1.0, yp0 + 1.0, 0.0, zp_top + 1.0)

    # Corner-aligned 65 x 55 mm rear camera cutout (clears lens at (0,0) with >10 mm margin)
    cam_cut = _box(xp1 - 65.0 - 1.5, xp1 - 1.5, yp0 + 1.5, yp0 + 55.0 + 1.5, zp_bot - 1.0, 1.0)
    cradle = _cut(outer_box, pocket_cut, usbc_cut, btn_cut, cam_cut)

    # 4-corner retention tabs (4.0 mm lip, 45-deg flared underside starting at z_p = 9.4 -> 0 overhang!)
    # Corner span: 18 mm in x_p and 16 mm in y_p
    tab_h = 4.0
    z_tab0, z_tab1 = 9.4, 9.4 + tab_h
    # Build corner tabs with 45-deg inward slope along x_p (from outer wall inward 4.0 mm at top)
    corners = [
        (xp0 - WALL_T, xp0 + 18.0, yp0 - FRONT_WALL_T, yp0 + 16.0, +1, 0),
        (xp0 - WALL_T, xp0 + 18.0, yp1 - 16.0, yp1 + WALL_T, +1, 0),
        (xp1 - 18.0, xp1 + WALL_T, yp0 - FRONT_WALL_T, yp0 + 16.0, -1, 0),
        (xp1 - 18.0, xp1 + WALL_T, yp1 - 16.0, yp1 + WALL_T, -1, 0),
    ]
    tabs = []
    for cx0, cx1, cy0, cy1, sx, _ in corners:
        if sx > 0:
            # inner wall at xp0 = cx0 + WALL_T; overhang goes +4.0 mm to xp0 + 4.0
            in_x = cx0 + WALL_T
            prof = [(cx0, zp_top - 0.5), (in_x, zp_top - 0.5), (in_x, z_tab0),
                    (in_x + tab_h, z_tab1), (cx0, z_tab1)]
        else:
            in_x = cx1 - WALL_T
            prof = [(in_x, zp_top - 0.5), (cx1, zp_top - 0.5), (cx1, z_tab1),
                    (in_x - tab_h, z_tab1), (in_x, z_tab0)]
        tabs.append(_prism_pts(prof, lambda x, z: gp_Pnt(x, cy0, z), gp_Vec(0, cy1 - cy0, 0)))

    # 2. Stiff ribbed 45-deg I-beam boom aligned with mast X (xp_m = -(MAST_XZ[0] - LENS_XYZ[0]) = -66.0 mm)
    mx, mz = MAST_XZ
    xp_m = -(mx - LENS_XYZ[0])
    yp_m = -math.sin(TILT_RAD) * (MAST_TOP_Y - LENS_XYZ[1]) + math.cos(TILT_RAD) * (mz - LENS_XYZ[2])
    y_boom0 = yp1 - 0.5
    y_boom1 = yp_m + 5.0
    # Cross-section in (x_p, z_p) with bottom flange flat on z_p = -4.0 and 45-deg flared top flange!
    ibeam_prof = [
        (xp_m - 13.5, -4.0), (xp_m + 13.5, -4.0),
        (xp_m + 13.5, 0.0), (xp_m + 3.5, 0.0),
        (xp_m + 3.5, 10.0), (xp_m + 11.5, 18.0),
        (xp_m + 11.5, 22.0), (xp_m - 11.5, 22.0),
        (xp_m - 11.5, 18.0), (xp_m - 3.5, 10.0),
        (xp_m - 3.5, 0.0), (xp_m - 13.5, 0.0),
    ]
    ibeam = _prism_pts(ibeam_prof, lambda x, z: gp_Pnt(x, y_boom0, z), gp_Vec(0, y_boom1 - y_boom0, 0))

    # Lateral spreader gussets where boom meets cradle +Z wall (symmetrically braced around xp_m = -66.0!)
    spreader = _prism_xy([
        (xp_m - 36.0, yp1), (xp_m + 36.0, yp1), (xp_m + 14.0, yp1 + 26.0), (xp_m - 14.0, yp1 + 26.0),
    ], zp_bot, 6.0)

    # Transverse 45-deg web stiffener ribs on boom
    web_ribs = []
    for ry in (88.0, 114.0):
        web_ribs.append(_box(xp_m - 10.0, xp_m + 10.0, ry - 2.0, ry + 2.0, 0.0, 18.0))

    cradle_local = _fuse(cradle, *tabs, ibeam, spreader, *web_ribs)
    cradle_world = _xform_mat(cradle_local, M_cw)

    # 3. Top mast socket in world frame at (231.0, 424.0, 298.0)
    # Build socket outer block in world frame, transform to cradle frame to trim z_p >= -4.0 cleanly!
    hs_in = SOCKET_ID / 2.0                                # 14.2
    sx_out = hs_in + 4.5                                   # 18.7 -> 37.4 wide in X
    sz_fwd = hs_in + 3.5                                   # 17.7 on -Z
    sz_back = hs_in + 3.0                                  # 17.2 on +Z
    # Socket spans Y = 376..426 (excess below z_p=-4.0 gets clipped flat on print bed!)
    sock_world_raw = _prism_xz(
        _chamfer_rect_xz(mx - sx_out, mx + sx_out, mz - sz_fwd, mz + sz_back, ch=2.0),
        MAST_TOP_Y - 48.0, MAST_TOP_Y + 2.0,
    )
    # Clip cleanly at z_p >= -4.0 in cradle print frame so bottom is 100% coplanar on bed!
    sock_local = _cut(_xform_mat(sock_world_raw, M_wc), _box(-250.0, 250.0, -50.0, 300.0, -120.0, -CRADLE_FLOOR))
    # Ensure y_p_max stays well inside bed (yp_m + 34 <= 180 mm -> total length ~191 mm <= 210 mm)
    sock_local = _cut(sock_local, _box(-250.0, 250.0, yp_m + 34.0, 300.0, -120.0, 200.0))

    solid_world = _fuse(cradle_world, _xform_mat(sock_local, M_cw))

    # 4. Cut keyed top mast socket cavity (Y = 364..429, +X mast top lap X=mx..mx+hs_in, -X internal key!)
    # Below Y = MAST_TOP_Y - LAP_LEN (394.0): cut full 28.4 x 28.4 socket pocket.
    # For Y = 394.0 .. 426.0: cut +X half (X = mx - 0.15 .. mx + hs_in) + 45-deg tongue key on -X key!
    cut_full = _box(mx - hs_in, mx + hs_in, MAST_TOP_Y - 60.0, MAST_TOP_Y - LAP_LEN, mz - hs_in, mz + hs_in)
    key_bevel_cut = _prism_xy([
        (mx - hs_in, MAST_TOP_Y - LAP_LEN - 0.2),
        (mx + KEY_DEPTH + 0.1, MAST_TOP_Y - LAP_LEN - 0.2),
        (mx + KEY_DEPTH + 0.1, MAST_TOP_Y - LAP_LEN + hs_in + KEY_DEPTH + 0.1),
    ], mz - hs_in, mz + hs_in)
    cut_lap = _box(mx - 0.15, mx + hs_in, MAST_TOP_Y - LAP_LEN - 0.5, MAST_TOP_Y + 5.0, mz - hs_in, mz + hs_in)
    tongue_keep = _prism_xz([
        (mx - 0.25, mz - (KEY_WIDTH / 2.0)),
        (mx + KEY_DEPTH - 0.10, mz - (KEY_WIDTH / 2.0) + KEY_DEPTH),
        (mx + KEY_DEPTH - 0.10, mz + (KEY_WIDTH / 2.0) - KEY_DEPTH),
        (mx - 0.25, mz + (KEY_WIDTH / 2.0)),
    ], MAST_TOP_Y - LAP_LEN - 0.5, MAST_TOP_Y + 2.0)
    cut_lap = _cut(cut_lap, tongue_keep)
    # Rear USB-C cable exit slot on +Z wall with 45-deg peaked roof -> 0.0 mm2 overhang!
    rear_slot = _prism_xy([
        (mx - 7.5, MAST_TOP_Y - 60.0), (mx + 7.5, MAST_TOP_Y - 60.0),
        (mx + 7.5, MAST_TOP_Y - 14.0), (mx, MAST_TOP_Y - 6.5), (mx - 7.5, MAST_TOP_Y - 14.0),
    ], mz + 5.0, mz + sz_back + 5.0)
    solid_world = _cut(solid_world, cut_full, cut_lap, key_bevel_cut, rear_slot)

    # 5. Cut 2x horizontal M4x12 cross-screw clearance & Ø8.2 CB on -X key (teardrops pointing +z_p in print!)
    up_print_yz = (math.cos(TILT_RAD), math.sin(TILT_RAD))
    for dy in LAP_Z_HOLES:
        by = (MAST_TOP_Y - LAP_LEN) + dy                     # 409.0 and 418.5 (above Y=411.2 key bevel!)
        solid_world = _cut(solid_world, _teardrop_x(by, mz, M4_CLEAR, mx - 5.0, mx + 3.5, up_yz=up_print_yz))
        solid_world = _cut(solid_world, _teardrop_x(by, mz, M4_CB_D, mx - sx_out - 2.0, mx - 4.5, up_yz=up_print_yz))

    return solid_world


# --------------------------------------------------------------------------- FOV, Parallax, Mesh Checks
def _make_fov_pyramid(fov_x_deg: float, fov_z_deg: float, y_bottom: float = 0.0):
    """Exact 3D FOV pyramid solid from LENS_XYZ aimed at AIM_XYZ down to y = y_bottom."""
    fwd = AIM_XYZ - LENS_XYZ
    fwd = fwd / np.linalg.norm(fwd)
    right = np.array([1.0, 0.0, 0.0])
    up = np.cross(right, fwd)                               # points toward -Z
    tx = math.tan(math.radians(fov_x_deg / 2.0))
    tz = math.tan(math.radians(fov_z_deg / 2.0))

    top_pts, bot_pts = [], []
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        ray = fwd + sx * tx * right + sz * tz * up
        top_pts.append(LENS_XYZ + 12.0 * ray)               # near clip 12 mm below lens
        t = (y_bottom - LENS_XYZ[1]) / ray[1]
        bot_pts.append(LENS_XYZ + t * ray)

    def _wire(pts):
        mw = BRepBuilderAPI_MakeWire()
        for a, b in zip(pts, pts[1:] + pts[:1]):
            mw.Add(BRepBuilderAPI_MakeEdge(gp_Pnt(*a), gp_Pnt(*b)).Edge())
        return mw.Wire()

    ts = BRepOffsetAPI_ThruSections(True, True)
    ts.AddWire(_wire(top_pts))
    ts.AddWire(_wire(bot_pts))
    return ts.Shape(), bot_pts


def _make_pick_zone_frustum(x0=80.0, x1=260.0, z0=-120.0, z1=120.0, y_bottom=0.0):
    """Workspace pick-zone pyramid from LENS_XYZ down to X in [80,260], Z in [-120,120] on y=0."""
    corners = [np.array([x0, y_bottom, z0]), np.array([x1, y_bottom, z0]),
               np.array([x1, y_bottom, z1]), np.array([x0, y_bottom, z1])]
    top_pts = [LENS_XYZ + 0.04 * (c - LENS_XYZ) for c in corners]

    def _wire(pts):
        mw = BRepBuilderAPI_MakeWire()
        for a, b in zip(pts, pts[1:] + pts[:1]):
            mw.Add(BRepBuilderAPI_MakeEdge(gp_Pnt(*a), gp_Pnt(*b)).Edge())
        return mw.Wire()

    ts = BRepOffsetAPI_ThruSections(True, True)
    ts.AddWire(_wire(top_pts))
    ts.AddWire(_wire(corners))
    return ts.Shape()


def _common_vol(a, b) -> float:
    return _vol(BRepAlgoAPI_Common(a, b).Shape())


def _write_step(shape, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    w = STEPControl_Writer()
    w.Transfer(shape, STEPControl_AsIs)
    w.Write(str(path))


def _mesh_and_check(name: str, shape_world, mat_world_to_print: np.ndarray,
                    step_print: Path, stl_print: Path, mesh_size: float = 1.6):
    shape_print = _xform_mat(shape_world, mat_world_to_print)
    _write_step(shape_print, step_print)
    v_cad = _vol(shape_print)

    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.option.setNumber("Mesh.MeshSizeMax", mesh_size)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 20)
    gmsh.option.setNumber("Mesh.MinimumElementsPerTwoPi", 20)
    gmsh.model.occ.importShapes(str(step_print))
    gmsh.model.occ.synchronize()
    gmsh.model.mesh.generate(2)
    tags, coords, _ = gmsh.model.mesh.getNodes()
    idx = {t: i for i, t in enumerate(tags)}
    pts = coords.reshape(-1, 3)
    faces = [np.array([idx[n] for n in nd]).reshape(-1, 3)
             for et, _, nd in zip(*gmsh.model.mesh.getElements(2)) if et == 2]
    gmsh.finalize()

    m = trimesh.Trimesh(pts, np.vstack(faces), process=True)
    m.merge_vertices()
    trimesh.repair.fix_normals(m)
    lo, hi = m.bounds
    m.apply_translation([-(lo[0] + hi[0]) / 2.0, -(lo[1] + hi[1]) / 2.0, -lo[2]])
    # Center print STEP on bed too
    step_centered = _translate(shape_print, -(lo[0] + hi[0]) / 2.0, -(lo[1] + hi[1]) / 2.0, -lo[2])
    _write_step(step_centered, step_print)
    m.export(stl_print, file_type="stl")

    size = m.bounds[1] - m.bounds[0]
    err_pct = abs(m.volume - v_cad) / v_cad * 100.0
    bed_mm2 = m.area_faces[(m.face_normals[:, 2] < -0.999) & (m.triangles_center[:, 2] < 1e-3)].sum()
    down = (m.face_normals[:, 2] < -math.cos(math.radians(44.5))) & (m.triangles_center[:, 2] > 0.2)
    over_mm2 = m.area_faces[down].sum()

    print(f"{name:24s} vol={v_cad/1000:6.2f} cm3  size={size[0]:5.1f} x {size[1]:5.1f} x {size[2]:5.1f} mm  "
          f"wt={m.is_watertight}  vol_err={err_pct:.3f}%  bed={bed_mm2:.0f} mm2  over>45={over_mm2:.1f} mm2")

    assert m.is_watertight, f"{name} is not watertight!"
    assert err_pct < 0.2, f"{name} vol_err {err_pct:.3f}% >= 0.2%"
    assert size[0] <= BED[0] and size[1] <= BED[1] and size[2] <= BED[2], f"{name} exceeds 220x220x250 bed: {size}"
    return dict(vol_cm3=round(v_cad / 1000.0, 2), size=np.round(size, 2).tolist(),
                watertight=bool(m.is_watertight), vol_err_pct=round(err_pct, 4),
                bed_mm2=round(float(bed_mm2), 1), overhang_gt45_mm2=round(float(over_mm2), 2))


def compute_T_base_to_camera() -> np.ndarray:
    """4x4 pose matrix (mm) of OpenCV camera optical frame in world/base frame.

    +Z_cam along optical axis toward (165, 0, 0), +X_cam = +X_world, +Y_cam = Z_cam x X_cam (~+Z_world).
    Maps camera point p_cam (mm) -> world point p_world (mm) via p_world = T_base_to_camera @ p_cam.
    """
    z_cam = AIM_XYZ - LENS_XYZ
    z_cam /= np.linalg.norm(z_cam)
    x_cam = np.array([1.0, 0.0, 0.0])
    y_cam = np.cross(z_cam, x_cam)
    T = np.eye(4)
    T[:3, 0] = x_cam
    T[:3, 1] = y_cam
    T[:3, 2] = z_cam
    T[:3, 3] = LENS_XYZ
    return T


def main():
    print("Building anchored 3-part Galaxy A03s overhead stand...")
    base = build_base()
    mast_low = build_mast_segment(BASE_FLOOR_Y)
    mast_high = build_mast_segment(BASE_FLOOR_Y + MAST_SEG_LEN - LAP_LEN)
    cradle_boom = build_cradle_boom()
    leg4 = _leg4_world_shape()
    tower = om.read_step(ROOT / "step" / "01_base_tower.step") if (ROOT / "step" / "01_base_tower.step").exists() else om.twin("01_base_tower")

    # 1. Export world-pose STEPs to BOTH cad/twin/ AND cad/step/
    for fname, shp in [
        ("a03s_stand_base.step", base),
        ("a03s_stand_mast_low.step", mast_low),
        ("a03s_stand_mast_high.step", mast_high),
        ("a03s_stand_cradle_boom.step", cradle_boom),
    ]:
        _write_step(shp, OUT_TWIN / fname)
        _write_step(shp, ROOT / "step" / fname)

    # 2. Export print-pose STEPs/STLs + DFM mesh checks
    Y_UP = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
    MAST_PRINT = np.eye(4)                                  # world X->X, world Y->Y, world Z->Z (bed at Z=222)
    M_wc = np.linalg.inv(cradle_to_world_uvz())

    OUT_ACC.mkdir(parents=True, exist_ok=True)
    stats = {}
    stats["a03s_stand_base"] = _mesh_and_check(
        "a03s_stand_base", base, Y_UP,
        OUT_ACC / "a03s_stand_base.step", OUT_ACC / "a03s_stand_base.stl",
    )
    stats["a03s_stand_mast"] = _mesh_and_check(
        "a03s_stand_mast", mast_low, MAST_PRINT,
        OUT_ACC / "a03s_stand_mast.step", OUT_ACC / "a03s_stand_mast.stl",
    )
    stats["a03s_stand_cradle_boom"] = _mesh_and_check(
        "a03s_stand_cradle_boom", cradle_boom, M_wc,
        OUT_ACC / "a03s_stand_cradle_boom.step", OUT_ACC / "a03s_stand_cradle_boom.stl",
    )

    assert stats["a03s_stand_mast"]["size"][1] <= 210.0, "Mast segment exceeds 210 mm!"
    assert stats["a03s_stand_cradle_boom"]["size"][1] <= 210.0, "Cradle boom exceeds 210 mm!"

    # 3. Inter-part & Leg 4 collision checks (0.000 mm3!)
    print("\n--- Collision Checks ---")
    coll_pairs = [
        ("base x leg4", base, leg4),
        ("mast_low x leg4", mast_low, leg4),
        ("mast_high x leg4", mast_high, leg4),
        ("cradle_boom x leg4", cradle_boom, leg4),
        ("base x tower", base, tower),
        ("base x mast_low", base, mast_low),
        ("mast_low x mast_high", mast_low, mast_high),
        ("mast_high x cradle_boom", mast_high, cradle_boom),
    ]
    for label, a, b in coll_pairs:
        v = _common_vol(a, b)
        print(f"  {label:24s}: {v:.4f} mm3")
        assert v < 1e-3, f"Collision detected on {label}: {v:.4f} mm3"

    # 4. 3D FOV pyramid occlusion & table coverage & parallax checks
    print("\n--- FOV Pyramid & Parallax Checks ---")
    fov_full, bot_pts = _make_fov_pyramid(*FOV_DEG, y_bottom=0.0)
    fov_pick = _make_pick_zone_frustum(80.0, 260.0, -120.0, 120.0, y_bottom=0.0)

    xs_bot = [p[0] for p in bot_pts]
    zs_bot = [p[2] for p in bot_pts]
    x_cov_min = max(bot_pts[0][0], bot_pts[3][0])
    x_cov_max = min(bot_pts[1][0], bot_pts[2][0])
    z_cov_min = max(bot_pts[2][2], bot_pts[3][2])            # -Z edge (sz = +1)
    z_cov_max = min(bot_pts[0][2], bot_pts[1][2])            # +Z edge (sz = -1)
    print(f"  Table y=0 FOV full footprint: X in [{min(xs_bot):.1f}, {max(xs_bot):.1f}] "
          f"(inner [{x_cov_min:.1f}, {x_cov_max:.1f}]), Z in [{z_cov_min:.1f}, {z_cov_max:.1f}] mm")
    assert x_cov_min <= 80.0 and x_cov_max >= 260.0, "Table X in [80, 260] not fully covered!"
    assert z_cov_min <= -120.0 and z_cov_max >= 120.0, "Table Z in [-120, 120] not fully covered!"

    for label, shp in [
        ("mast_low", mast_low),
        ("mast_high", mast_high),
        ("cradle_boom", cradle_boom),
        ("base", base),
        ("01_base_leg #4", leg4),
    ]:
        v_full = _common_vol(fov_full, shp)
        v_pick = _common_vol(fov_pick, shp)
        print(f"  {label:18s}: full_FOV={v_full:10.3f} mm3  |  pick_zone_FOV={v_pick:8.3f} mm3")
        if label in ("mast_low", "mast_high", "cradle_boom"):
            assert v_full < 1e-3, f"{label} occludes full 69.6x54.6 FOV: {v_full:.3f} mm3"
        if label != "01_base_leg #4":
            assert v_pick < 1e-3, f"{label} occludes pick-zone FOV [80..260]x[-120..120]: {v_pick:.3f} mm3"

    # Parallax for 25 mm tall block with +-1.5 mm height uncertainty across X in [80, 260], Z in [-120, 120]
    h_blk, dh = 25.0, 1.5
    denom = LENS_XYZ[1] - h_blk
    dx_max = max(abs(80.0 - LENS_XYZ[0]), abs(260.0 - LENS_XYZ[0]))
    dz_max = max(abs(-120.0 - LENS_XYZ[2]), abs(120.0 - LENS_XYZ[2]))
    dr_max = math.hypot(dx_max, dz_max)
    parallax_center = abs(AIM_XYZ[2] - LENS_XYZ[2]) * dh / denom
    parallax_worst = dr_max * dh / denom
    print(f"  Parallax (H=25mm, +-1.5mm): at aim (165,0) = {parallax_center:.3f} mm; "
          f"worst pick-zone corner (260,-120) = {parallax_worst:.3f} mm")

    # 5. Update params.json with T_base_to_camera + lens_world_xyz
    T_b2c = compute_T_base_to_camera()
    params = json.loads(PARAMS_PATH.read_text(encoding="utf-8"))
    stand_cfg = params.setdefault("a03s_stand", {})
    stand_cfg.update({
        "phone_mm": [PHONE_L, PHONE_W, PHONE_T],
        "cradle_mm": [POCKET_L, POCKET_W, POCKET_T],
        "anchor_leg": 4,
        "anchor_xz": list(LEG4_XZ),
        "mast_xz": list(MAST_XZ),
        "mast_outer_mm": MAST_OUTER,
        "base_floor_y": BASE_FLOOR_Y,
        "base_h": BASE_H,
        "mast_top_y": MAST_TOP_Y,
        "mast_segment_len_mm": MAST_SEG_LEN,
        "mast_lap_overlap_mm": LAP_LEN,
        "lens_world_xyz": [round(float(v), 4) for v in LENS_XYZ],
        "aim_world_xyz": [round(float(v), 4) for v in AIM_XYZ],
        "fov_deg": list(FOV_DEG),
        "tilt_from_horizontal_deg": round(math.degrees(TILT_RAD), 4),
        "depression_deg": round(90.0 - math.degrees(TILT_RAD), 4),
        "phone_lens_offset_mm": {"from_top_u": LENS_U, "from_button_side_v": LENS_V},
        "T_base_to_camera": [[round(float(c), 7) for c in row] for row in T_b2c],
        "camera_frame": "OpenCV optical frame (+X_cam=+X_world, +Y_cam~+Z_world, +Z_cam=optical_axis); p_world_mm = T_base_to_camera @ p_cam_mm",
        "parallax_25mm_pm1p5_mm": {
            "aim_center": round(parallax_center, 4),
            "worst_pick_corner": round(parallax_worst, 4),
        },
        "parts_dfm": stats,
    })
    PARAMS_PATH.write_text(json.dumps(params, indent=2) + "\n", encoding="utf-8")
    print(f"\nUpdated {PARAMS_PATH.relative_to(REPO)} and exported all STEPs/STLs.")


if __name__ == "__main__":
    main()
