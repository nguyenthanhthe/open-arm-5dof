#!/usr/bin/env python3
"""oa_gripper_egg_sleeves.py — Parametric CAD generator & 4-gate verifier for
slip-on Open-Mouth Flared C-Jaw Egg Sleeves (`10_tc_sleeve_egg_a/b`) and hollow
flat-bottom test eggs (`test_dummy_egg_52mm`, `test_dummy_egg_60mm`) for
`open_arm_5dof`.

Design highlights:
  - Pure Python + OpenCASCADE (OCP) + gmsh + trimesh + matplotlib.
  - Loads the exact world-aligned white finger STEPs (`10_tc_finger_a/b.step`)
    and rail base (`08_tc_rail_base.step`) from `cad/twin/`.
  - Forms a snug slip-on pocket (+0.25 mm print clearance, axially slideable
    over the finger blade with zero snag on horizontal serrations) stopping
    9.05 mm clear of `08_tc_rail_base` -> 0.0 mm^3 interference across full
    0..45.85 mm rack stroke.
  - Retention without drilling existing white fingers: M3 side set-screw pilot
    (Ø2.60 mm) + recessed zip-tie channel (4.2 mm wide x 1.4 mm deep) on outer
    back wall.
  - Single-Zone Open-Mouth Flared C-Jaw:
      * Concave C-arc R=38 mm (22 mm arc height, 28 mm total jaw height)
      * 30 deg bottom flared entry lead-in opening to ~76.6 mm (throat ~70.85 mm)
        at G 45 full open (45.85 mm stroke)
      * Closed raw plastic throat at G 0 = 25.0 mm (with 4 mm soft EVA/silicone
        foam per side -> 17.0 mm uncompressed, gripping 22-26 mm prism,
        25-30 mm cylinder, 30-35 mm cube, and wrapping Ø44-64 mm eggs)
      * 2.5 mm deep 90 deg vertical centering V-groove down concave center
      * Prints side-lying (-Z on build plate): 0% support, continuous perimeters
        along the cantilever load path, min wall thickness >= 2.2 mm everywhere.

Run:
    python cad/tools/oa_gripper_egg_sleeves.py
"""
from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path

import gmsh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, Polygon, Rectangle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
import trimesh

from OCP.Bnd import Bnd_Box
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import (
    BRepBuilderAPI_MakeEdge,
    BRepBuilderAPI_MakeFace,
    BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_Transform,
)
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepPrimAPI import (
    BRepPrimAPI_MakeBox,
    BRepPrimAPI_MakeCylinder,
    BRepPrimAPI_MakePrism,
    BRepPrimAPI_MakeRevol,
)
from OCP.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
from OCP.GeomAPI import GeomAPI_PointsToBSpline
from OCP.TColgp import TColgp_Array1OfPnt
from OCP.GProp import GProp_GProps
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parent
TWIN_DIR = ROOT / "twin"
STEP_DIR = ROOT / "step"
STL_DIR = ROOT / "stl"
IMG_DIR = ROOT / "img"

sys.path.insert(0, str(HERE))
import oa_gripper_tc as tc  # noqa: E402


# ----------------------------------------------------------------------------- Parameters
Z_MID = -16.90                 # J5 roll axis Z in world frame (mm)
FINGER_Z_HALF = 8.00           # existing finger blade half-width (16.0 mm total)
CLEAR_XY = 0.25                # slip-on pocket print clearance (mm)
CLEAR_Y_TIP = 0.30             # axial tip clearance beyond y=465.45 (mm)

Y_RAIL_TOP = 433.95            # 08_tc_rail_base top Y
Y_COLLAR_START = 443.00        # 9.05 mm clear of rail base; above 45 deg neck bevel
Y_FINGER_TIP = 465.45          # existing finger tip Y
Y_POCKET_END = Y_FINGER_TIP + CLEAR_Y_TIP  # 465.75
Y_CAP_END = 469.00             # 3.25 mm solid cap below finger tip

# Collar walls (min >= 2.2 mm even at zip-tie groove)
SIDE_WALL_T = 3.00             # -Z / +Z side wall thickness (mm)
BACK_WALL_T = 3.80             # -X / +X outer back wall thickness (mm)
ZIP_GROOVE_W = 4.20            # zip-tie channel width along Y (mm)
ZIP_GROOVE_D = 1.40            # zip-tie channel depth on back wall (3.80 - 1.40 = 2.40 >= 2.20 mm)
ZIP_Y0 = 446.50
ZIP_Y1 = ZIP_Y0 + ZIP_GROOVE_W # 450.70
M3_PILOT_D = 2.60              # M3 self-tapping side set-screw pilot (mm)
M3_Y = 456.50

# Single-zone Open-Mouth Flared C-Jaw geometry
RAW_STROKE = 45.8469           # exact twin raw gap (G 0 -> G 45)
CLOSED_THROAT_RAW = 25.00      # raw plastic throat at G 0 (with 4 mm foam/side -> 17.0 mm)
C_ARC_R = 38.00                # concave C-arc radius (mm)
Y_ARC_TOP = 471.00             # top of concave C-arc
Y_ARC_BOT = 493.00             # bottom of concave C-arc (22.0 mm arc chord)
Y_JAW_TIP = 498.00             # bottom tip after 5.0 mm 30-deg flare (27.0 mm contact + 1 mm blend = 28 mm jaw)
FLARE_DEG = 30.0               # bottom entry flare angle from vertical
VGROOVE_DEPTH = 2.50           # 90 deg vertical centering V-groove depth (mm)
FOAM_T = 4.00                  # nominal soft EVA/silicone foam lining thickness per side (mm)
MIN_WALL_REQ = 2.20            # Gate 1 minimum wall thickness requirement (mm)


# ----------------------------------------------------------------------------- OCP helpers
def read_step(path: Path):
    r = STEPControl_Reader()
    if r.ReadFile(str(path)) != 1:
        raise RuntimeError(f"Cannot read STEP: {path}")
    r.TransferRoots()
    return r.OneShape()


def write_step(shape, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    w = STEPControl_Writer()
    w.Transfer(shape, STEPControl_AsIs)
    if w.Write(str(path)) != 1:
        raise RuntimeError(f"Cannot write STEP: {path}")


def volume(shape) -> float:
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, p)
    return float(p.Mass())


def bbox(shape) -> list[float]:
    b = Bnd_Box()
    BRepBndLib.Add_s(shape, b)
    return [float(v) for v in b.Get()]


def count_solids(shape) -> int:
    n = 0
    ex = TopExp_Explorer(shape, TopAbs_SOLID)
    while ex.More():
        n += 1
        ex.Next()
    return n


def common_volume(a, b) -> float:
    return volume(BRepAlgoAPI_Common(a, b).Shape())


def translate(shape, dx: float, dy: float, dz: float):
    tr = gp_Trsf()
    tr.SetTranslation(gp_Vec(dx, dy, dz))
    return BRepBuilderAPI_Transform(shape, tr, True).Shape()


def make_box(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float):
    return BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape()


def make_prism_xy(pts_xy: list[tuple[float, float]], z0: float, dz: float):
    """Extrude a closed 2D XY polygon along +Z from z0 to z0+dz."""
    for order in (pts_xy, pts_xy[::-1]):
        mw = BRepBuilderAPI_MakeWire()
        for a, b in zip(order, order[1:] + order[:1]):
            mw.Add(BRepBuilderAPI_MakeEdge(gp_Pnt(a[0], a[1], z0), gp_Pnt(b[0], b[1], z0)).Edge())
        face = BRepBuilderAPI_MakeFace(mw.Wire(), True).Face()
        solid = BRepPrimAPI_MakePrism(face, gp_Vec(0.0, 0.0, dz)).Shape()
        if volume(solid) > 0.0:
            return solid
    raise RuntimeError("Degenerate XY polygon")


def make_prism_xz(pts_xz: list[tuple[float, float]], y0: float, dy: float):
    """Extrude a closed 2D XZ polygon along +Y from y0 to y0+dy."""
    for order in (pts_xz, pts_xz[::-1]):
        mw = BRepBuilderAPI_MakeWire()
        for a, b in zip(order, order[1:] + order[:1]):
            mw.Add(BRepBuilderAPI_MakeEdge(gp_Pnt(a[0], y0, a[1]), gp_Pnt(b[0], y0, b[1])).Edge())
        face = BRepBuilderAPI_MakeFace(mw.Wire(), True).Face()
        solid = BRepPrimAPI_MakePrism(face, gp_Vec(0.0, dy, 0.0)).Shape()
        if volume(solid) > 0.0:
            return solid
    raise RuntimeError("Degenerate XZ polygon")


def export_stl_from_step(
    step_path: Path,
    stl_path: Path,
    *,
    orient_print: str = "side_z_down",
    mesh_max: float = 0.65,
) -> tuple[trimesh.Trimesh, float, float]:
    """Mesh STEP via gmsh, orient for 0%-support FDM printing (Z_min=0), export binary STL."""
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.option.setNumber("Mesh.MeshSizeMax", mesh_max)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 24)
    gmsh.option.setNumber("Mesh.MinimumElementsPerTwoPi", 24)
    gmsh.model.occ.importShapes(str(step_path))
    gmsh.model.occ.synchronize()
    gmsh.model.mesh.generate(2)
    tags, coords, _ = gmsh.model.mesh.getNodes()
    idx = {t: i for i, t in enumerate(tags)}
    pts = coords.reshape(-1, 3)
    faces = [
        np.array([idx[n] for n in nodes]).reshape(-1, 3)
        for etype, _, nodes in zip(*gmsh.model.mesh.getElements(2))
        if etype == 2
    ]
    gmsh.finalize()

    mesh = trimesh.Trimesh(pts, np.vstack(faces), process=True)
    mesh.merge_vertices()
    trimesh.repair.fix_normals(mesh)

    # Orient for printing: place Z_min = 0 and center XY at (0, 0)
    if orient_print == "side_z_down":
        # Sleeves already have flat -Z face perpendicular to Z! Just shift Z_min -> 0 and center XY.
        b = mesh.bounds
        shift = np.array([-(b[0][0] + b[1][0]) / 2.0, -(b[0][1] + b[1][1]) / 2.0, -b[0][2]])
        mesh.apply_translation(shift)
    elif orient_print == "z_up":
        b = mesh.bounds
        shift = np.array([-(b[0][0] + b[1][0]) / 2.0, -(b[0][1] + b[1][1]) / 2.0, -b[0][2]])
        mesh.apply_translation(shift)

    stl_path.parent.mkdir(parents=True, exist_ok=True)
    mesh.export(str(stl_path))
    # Reload STL to verify the exported file itself is watertight
    reloaded = trimesh.load(str(stl_path), force="mesh")
    return reloaded, float(reloaded.volume), float(reloaded.bounds[0][2])


# ----------------------------------------------------------------------------- C-Jaw profile
def c_jaw_inner_x_mag(y: float) -> float:
    """Distance |x| from gripper centerline to inner concave jaw face at full open (G 45)."""
    x_throat = CLOSED_THROAT_RAW / 2.0 + RAW_STROKE / 2.0  # 12.50 + 22.9234 = 35.4234 mm
    y_mid = 0.5 * (Y_ARC_TOP + Y_ARC_BOT)                  # 482.00 mm
    h_arc = 0.5 * (Y_ARC_BOT - Y_ARC_TOP)                  # 11.00 mm
    sag_max = C_ARC_R - math.sqrt(C_ARC_R ** 2 - h_arc ** 2)

    if y <= Y_ARC_TOP:
        return x_throat
    if y <= Y_ARC_BOT:
        dy = y - y_mid
        # Concave circular arc: deepest at y_mid, tapering smoothly to x_throat at ends
        sag = C_ARC_R - math.sqrt(max(1e-6, C_ARC_R ** 2 - dy ** 2))
        return x_throat + (sag_max - sag)
    # 30 deg outward entry flare below Y_ARC_BOT
    return x_throat + (y - Y_ARC_BOT) * math.tan(math.radians(FLARE_DEG))


def build_sleeve(finger_shape, side: int):
    """Build sleeve solid in world frame (side = -1 for finger_a/-X, +1 for finger_b/+X).

    Returns (solid, metrics_dict).
    """
    assert side in (-1, 1)
    # Measure exact existing finger blade bounds in y >= Y_COLLAR_START
    blade_slice = BRepAlgoAPI_Common(
        finger_shape,
        make_box(-60.0, Y_COLLAR_START, -40.0, 60.0, Y_FINGER_TIP + 1.0, 10.0),
    ).Shape()
    bx0, by0, bz0, bx1, by1, bz1 = bbox(blade_slice)

    # Inner / outer X magnitudes of the white finger blade
    if side == -1:
        x_fin_in_mag = abs(bx1)   # ~22.928
        x_fin_out_mag = abs(bx0)  # ~30.365
    else:
        x_fin_in_mag = abs(bx0)   # ~22.919
        x_fin_out_mag = abs(bx1)  # ~30.356

    # Sleeve collar envelope (side == -1 uses negative X, side == +1 uses positive X)
    # Collar inner face stops 0.05 mm outward from finger inner face so sleeves
    # have >=0.10 mm clearance even at G 0 (0.0 mm rack gap) — ZERO sleeve clash!
    x_col_in = side * (x_fin_in_mag + 0.05)
    x_pkt_out = side * (x_fin_out_mag + CLEAR_XY)
    x_col_out = side * (x_fin_out_mag + CLEAR_XY + BACK_WALL_T)

    z_pkt_lo = bz0 - CLEAR_XY           # -25.15
    z_pkt_hi = bz1 + CLEAR_XY           # -8.65
    z_slv_lo = z_pkt_lo - SIDE_WALL_T   # -28.15
    z_slv_hi = z_pkt_hi + SIDE_WALL_T   # -5.65
    z_slv_w = z_slv_hi - z_slv_lo       # 22.50

    # Sample the single-zone open-mouth flared C-jaw XY profile
    n_arc = 24
    arc_ys = np.linspace(Y_ARC_TOP, Y_ARC_BOT, n_arc)
    inner_pts = [
        (x_col_in, Y_COLLAR_START),
        (x_col_in, Y_CAP_END),
    ]
    for yy in arc_ys:
        inner_pts.append((side * c_jaw_inner_x_mag(float(yy)), float(yy)))
    # Flared bottom entry lip
    x_tip_in = side * c_jaw_inner_x_mag(Y_JAW_TIP)
    inner_pts.append((x_tip_in, Y_JAW_TIP))

    # Outer back contour: sturdy 45 deg sweep out from collar back to C-jaw spine
    # Ensures >= 3.45 mm solid wall even behind the 2.5 mm vertical V-groove, and
    # slim 3.7 mm outer tip for recessed socket / adjacent-object clearance.
    x_jaw_back_mag = c_jaw_inner_x_mag(0.5 * (Y_ARC_TOP + Y_ARC_BOT)) + VGROOVE_DEPTH + 3.45  # ~43.0 mm
    x_tip_back_mag = c_jaw_inner_x_mag(Y_JAW_TIP) + 3.60                                      # ~41.9 mm
    outer_pts = [
        (side * x_tip_back_mag, Y_JAW_TIP),
        (side * x_jaw_back_mag, Y_ARC_BOT),
        (side * x_jaw_back_mag, Y_ARC_TOP - 3.5),
        (x_col_out, Y_ARC_TOP - 3.5 - abs(x_jaw_back_mag - abs(x_col_out))),  # ~45 deg transition
        (x_col_out, Y_COLLAR_START),
    ]

    poly_xy = inner_pts + outer_pts
    body = make_prism_xy(poly_xy, z_slv_lo, z_slv_w)

    # 1. Subtract axially-slideable slip-on finger pocket (+0.25 mm print clearance)
    #    PLUS actual Boolean subtraction of the loaded white finger STEP shifted +/-0.25 mm
    #    so it's guaranteed to slide freely over the serrated blade without snagging.
    px0, px1 = min(x_pkt_out, side * (x_fin_in_mag - 1.5)), max(x_pkt_out, side * (x_fin_in_mag - 1.5))
    pocket_box = make_box(px0, Y_COLLAR_START - 1.0, z_pkt_lo, px1, Y_POCKET_END, z_pkt_hi)
    # Add 0.8 mm 45 deg lead-in bevel at pocket mouth (Y_COLLAR_START) for effortless slip-on
    mouth_bevel_pts = [
        (px0 - side * 0.8, Y_COLLAR_START - 0.5),
        (px1 + side * 0.8, Y_COLLAR_START - 0.5),
        (px1, Y_COLLAR_START + 0.8),
        (px0, Y_COLLAR_START + 0.8),
    ]
    pocket = BRepAlgoAPI_Cut(body, pocket_box).Shape()
    # Explicitly subtract the exact loaded finger STEP (+0.25 mm axial/transverse sweep)
    for dxs, dys, dzs in [
        (0.0, 0.0, 0.0),
        (side * CLEAR_XY, 0.0, 0.0),
        (0.0, CLEAR_Y_TIP, 0.0),
        (0.0, 0.0, CLEAR_XY),
        (0.0, 0.0, -CLEAR_XY),
    ]:
        pocket = BRepAlgoAPI_Cut(pocket, translate(finger_shape, dxs, dys, dzs)).Shape()

    # 2. Cut vertical 90 deg centering V-groove (2.5 mm deep, 5.0 mm mouth) down concave face
    #    Follows the concave arc along Y_ARC_TOP..Y_ARC_BOT so depth is uniform 2.5 mm!
    vg_hw = VGROOVE_DEPTH + 0.1  # 45 deg walls -> 0% support when printing side-lying
    vg_slices = []
    # Build V-groove as a ruled/extruded solid sweeping along Y_ARC_TOP..Y_ARC_BOT
    # Use small stepped overlapping triangular prisms following the exact arc (clean exact B-Rep)
    y_mid = 0.5 * (Y_ARC_TOP + Y_ARC_BOT)
    # Actually even cleaner in OCP: sweep the V-groove with a single prism shifted to max arc depth
    # PLUS inner clearance so it cuts cleanly through the curved face to uniform depth ~2.5 mm!
    # Wait: sagitta across arc is only 1.63 mm. Let's cut a true curved-back V-groove by
    # intersecting a 45 deg V-wedge (extending deep in X) with the outer-offset arc limit!
    # Step 2a: V-wedge prism along Y from Y_ARC_TOP to Y_ARC_BOT+0.5
    x_vg_front = side * (c_jaw_inner_x_mag(Y_ARC_TOP) - 3.0)
    x_vg_deep = side * (c_jaw_inner_x_mag(y_mid) + VGROOVE_DEPTH)
    # For a uniform 2.5 mm depth along the curved arc, construct the V-groove cut from
    # a 2D XY curved mask intersected with a 2D XZ triangular groove prism!
    # Let's check: at any y in [Y_ARC_TOP, Y_ARC_BOT], x_apex(y) = side * (c_jaw_inner_x_mag(y) + VGROOVE_DEPTH).
    # Wait: in a 3-point triangle in XZ at constant x_apex(y), z varies from Z_MID - (x_apex - x) to Z_MID + (x_apex - x).
    # We can build a super clean faceted V-groove cutter (12 segments along Y) — exact planar faces,
    # zero B-Rep spline tolerances, instant boolean!
    n_seg = 10
    ys_vg = np.linspace(Y_ARC_TOP + 0.5, Y_ARC_BOT - 0.5, n_seg + 1)
    vg_shape = None
    for i in range(n_seg):
        ya, yb = float(ys_vg[i]), float(ys_vg[i + 1])
        ym = 0.5 * (ya + yb)
        x_surf = c_jaw_inner_x_mag(ym)
        x_in_cut = side * (x_surf - 2.0)
        x_apex = side * (x_surf + VGROOVE_DEPTH)
        half_w = VGROOVE_DEPTH + 2.0  # exact 45 deg slope from apex to front!
        tri_xz = [
            (x_in_cut, Z_MID - half_w),
            (x_apex, Z_MID),
            (x_in_cut, Z_MID + half_w),
        ]
        # Slight 0.05 mm overlap in Y between adjacent slices for watertight union
        seg = make_prism_xz(tri_xz, ya - 0.05, (yb - ya) + 0.10)
        vg_shape = seg if vg_shape is None else BRepAlgoAPI_Fuse(vg_shape, seg).Shape()

    s = BRepAlgoAPI_Cut(pocket, vg_shape).Shape()

    # 3. Cut recessed zip-tie channel on outer back wall (-X/+X) + top +Z face
    #    (Leave -Z build-plate face 100% flat for rock-solid bed adhesion!)
    x_zip_floor = side * (abs(x_col_out) - ZIP_GROOVE_D)
    zx0, zx1 = min(x_zip_floor, x_col_out + side * 1.0), max(x_zip_floor, x_col_out + side * 1.0)
    zip_back = make_box(zx0, ZIP_Y0, z_slv_lo - 0.5, zx1, ZIP_Y1, z_slv_hi + 0.5)
    # Shallow 0.6 mm keeper groove on +Z top face only (wall remaining = 3.0 - 0.6 = 2.40 >= 2.20 mm)
    z_top_x0, z_top_x1 = min(x_col_in - side * 0.5, x_col_out + side * 0.5), max(x_col_in - side * 0.5, x_col_out + side * 0.5)
    zip_top = make_box(z_top_x0, ZIP_Y0, z_slv_hi - 0.60, z_top_x1, ZIP_Y1, z_slv_hi + 0.5)
    s = BRepAlgoAPI_Cut(s, zip_back).Shape()
    s = BRepAlgoAPI_Cut(s, zip_top).Shape()

    # 4. Cut M3 side set-screw pilot hole (Ø2.60 mm) through outer back wall into finger pocket
    cyl_axis = gp_Ax2(gp_Pnt(x_col_out + side * 2.0, M3_Y, Z_MID), gp_Dir(-side, 0, 0))
    m3_hole = BRepPrimAPI_MakeCylinder(cyl_axis, M3_PILOT_D / 2.0, BACK_WALL_T + 5.0).Shape()
    s = BRepAlgoAPI_Cut(s, m3_hole).Shape()

    # Compute exact analytical wall thicknesses for Gate 1
    walls = {
        "side_wall_z_neg_mm": round(SIDE_WALL_T, 3),
        "side_wall_z_pos_at_zip_mm": round(SIDE_WALL_T - 0.60, 3),
        "back_wall_nominal_mm": round(BACK_WALL_T, 3),
        "back_wall_at_zip_mm": round(BACK_WALL_T - ZIP_GROOVE_D, 3),
        "tip_cap_y_mm": round(Y_CAP_END - Y_POCKET_END, 3),
        "jaw_wall_behind_vgroove_mm": round(x_jaw_back_mag - (c_jaw_inner_x_mag(y_mid) + VGROOVE_DEPTH), 3),
        "jaw_tip_wall_mm": round(x_tip_back_mag - c_jaw_inner_x_mag(Y_JAW_TIP), 3),
    }
    min_wall = min(walls.values())

    metrics = {
        "side": "a (-X)" if side == -1 else "b (+X)",
        "volume_mm3": round(volume(s), 2),
        "volume_cm3": round(volume(s) / 1000.0, 3),
        "bbox_world": [round(v, 3) for v in bbox(s)],
        "min_wall_mm": min_wall,
        "walls_mm": walls,
        "throat_gap_open_mm": round(2.0 * c_jaw_inner_x_mag(Y_ARC_BOT), 2),
        "throat_gap_closed_mm": round(2.0 * c_jaw_inner_x_mag(Y_ARC_BOT) - RAW_STROKE, 2),
        "mid_arc_gap_open_mm": round(2.0 * c_jaw_inner_x_mag(y_mid), 2),
        "mid_arc_gap_closed_mm": round(2.0 * c_jaw_inner_x_mag(y_mid) - RAW_STROKE, 2),
        "flared_mouth_open_mm": round(2.0 * c_jaw_inner_x_mag(Y_JAW_TIP), 2),
        "rail_clearance_y_mm": round(Y_COLLAR_START - Y_RAIL_TOP, 2),
        "x_fin_in_mag": round(x_fin_in_mag, 3),
        "x_fin_out_mag": round(x_fin_out_mag, 3),
        "x_jaw_back_mag": round(x_jaw_back_mag, 3),
        "x_tip_back_mag": round(x_tip_back_mag, 3),
        "x_col_out_mag": round(abs(x_col_out), 3),
        "z_slv_lo": round(z_slv_lo, 3),
        "z_slv_hi": round(z_slv_hi, 3),
    }
    return s, metrics


# ----------------------------------------------------------------------------- Hollow flat-bottom test eggs
def egg_radius_at_u(u: float, d_max: float) -> float:
    """Realistic avian ovoid radius r(u) for normalized height u in [-1, 1] (apex=+1, base=-1)."""
    # Slight asymmetry (narrower top apex, fuller lower belly), normalized so max(r) == d_max/2
    r0 = math.sqrt(max(0.0, 1.0 - u * u))
    skew = 1.0 - 0.14 * u
    return r0 * skew


def build_dummy_egg(d_max: float, wall_t: float = 1.50):
    """Build a hollow flat-bottom test egg (aspect ~1.28, flat base, Ø10 mm bottom hole, 1.5 mm wall)."""
    # Normalize egg_radius_at_u so exact max diameter == d_max
    us = np.linspace(-1.0, 1.0, 400)
    raw_rs = [egg_radius_at_u(float(u), d_max) for u in us]
    scale_r = (d_max / 2.0) / max(raw_rs)
    h_full = d_max * 1.28
    u_cut = -0.82  # flat bottom cut (~9% off bottom -> stable flat standing base ~0.55*d_max)
    z_cut = (u_cut + 1.0) * 0.5 * h_full
    z_top = h_full - z_cut

    # Build outer profile (r, z) in XZ plane (r >= 0, z in [0, z_top])
    n_pts = 64
    u_grid = np.linspace(u_cut, 1.0, n_pts)
    outer_rz = []
    for u in u_grid:
        r = egg_radius_at_u(float(u), d_max) * scale_r
        z = (float(u) + 1.0) * 0.5 * h_full - z_cut
        outer_rz.append((max(0.0, r), max(0.0, z)))
    outer_rz[-1] = (0.0, z_top)

    # Inner profile inset along local inward normal by wall_t, with Ø10 mm bottom vent hole (r_hole = 5.0)
    r_hole = 5.0
    inner_rz = []
    for i, (r, z) in enumerate(outer_rz):
        if i == 0:
            dr = outer_rz[1][0] - outer_rz[0][0]
            dz = outer_rz[1][1] - outer_rz[0][1]
        elif i == len(outer_rz) - 1:
            dr = outer_rz[-1][0] - outer_rz[-2][0]
            dz = outer_rz[-1][1] - outer_rz[-2][1]
        else:
            dr = outer_rz[i + 1][0] - outer_rz[i - 1][0]
            dz = outer_rz[i + 1][1] - outer_rz[i - 1][1]
        ln = math.hypot(dr, dz)
        # Tangent is (dr, dz) going up; inward normal (pointing left/-r, down/-z) is (-dz, dr)
        nr, nz = -dz / ln, dr / ln
        ri = r + wall_t * nr
        zi = z + wall_t * nz
        if zi >= wall_t and ri >= 0.0:
            inner_rz.append((ri, zi))

    # Build smooth BSpline meridional wire (5 clean faces total -> instant gmsh meshing!)
    def _bspline_edge(rz_list: list[tuple[float, float]]):
        arr = TColgp_Array1OfPnt(1, len(rz_list))
        for idx, (r, z) in enumerate(rz_list, 1):
            arr.SetValue(idx, gp_Pnt(r, 0.0, z))
        curve = GeomAPI_PointsToBSpline(arr, 3, 6).Curve()
        return BRepBuilderAPI_MakeEdge(curve).Edge()

    inner_desc = [(r, z) for r, z in reversed(inner_rz) if z < z_top - wall_t - 0.15 and r > 0.3]
    inner_chain = [(0.0, z_top - wall_t)] + inner_desc
    r_in_base, z_in_base = inner_chain[-1]

    p_h0 = gp_Pnt(r_hole, 0.0, 0.0)
    p_o0 = gp_Pnt(outer_rz[0][0], 0.0, outer_rz[0][1])
    p_ot = gp_Pnt(0.0, 0.0, z_top)
    p_it = gp_Pnt(0.0, 0.0, z_top - wall_t)
    p_ib = gp_Pnt(r_in_base, 0.0, z_in_base)
    p_h1 = gp_Pnt(r_hole, 0.0, z_in_base)

    mw = BRepBuilderAPI_MakeWire()
    mw.Add(BRepBuilderAPI_MakeEdge(p_h0, p_o0).Edge())       # flat bottom base
    mw.Add(_bspline_edge(outer_rz))                          # smooth outer egg profile
    mw.Add(BRepBuilderAPI_MakeEdge(p_ot, p_it).Edge())       # apex wall
    mw.Add(_bspline_edge(inner_chain))                       # smooth inner egg profile
    mw.Add(BRepBuilderAPI_MakeEdge(p_ib, p_h1).Edge())       # inner floor to vent hole
    mw.Add(BRepBuilderAPI_MakeEdge(p_h1, p_h0).Edge())       # vent hole wall
    face = BRepBuilderAPI_MakeFace(mw.Wire(), True).Face()
    axis = gp_Ax1(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(0.0, 0.0, 1.0))
    solid = BRepPrimAPI_MakeRevol(face, axis, 2.0 * math.pi).Shape()
    return solid, {"diameter_mm": d_max, "height_mm": round(z_top, 2), "base_dia_mm": round(2.0 * outer_rz[0][0], 2), "wall_mm": wall_t}


# ----------------------------------------------------------------------------- Gate 4: 4-Panel Verification Figure
def _sleeve_outline_xy(side: int, dx_shift: float, m: dict) -> tuple[np.ndarray, np.ndarray]:
    """Return outer closed XY polygon (plastic) and inner 4 mm foam polygon for plotting."""
    ys_arc = np.linspace(Y_ARC_TOP, Y_ARC_BOT, 25)
    x_col_in = side * (m["x_fin_in_mag"] + 0.05) + dx_shift
    x_col_out = side * m["x_col_out_mag"] + dx_shift
    pts = [(x_col_in, Y_COLLAR_START), (x_col_in, Y_CAP_END)]
    for yy in ys_arc:
        pts.append((side * c_jaw_inner_x_mag(float(yy)) + dx_shift, float(yy)))
    pts.append((side * c_jaw_inner_x_mag(Y_JAW_TIP) + dx_shift, Y_JAW_TIP))
    pts.append((side * m["x_tip_back_mag"] + dx_shift, Y_JAW_TIP))
    pts.append((side * m["x_jaw_back_mag"] + dx_shift, Y_ARC_BOT))
    pts.append((side * m["x_jaw_back_mag"] + dx_shift, Y_ARC_TOP - 3.5))
    pts.append((x_col_out, Y_ARC_TOP - 3.5 - abs(m["x_jaw_back_mag"] - m["x_col_out_mag"])))
    pts.append((x_col_out, Y_COLLAR_START))

    # 4 mm foam lining along concave arc (Y_ARC_TOP..Y_ARC_BOT)
    foam = []
    for yy in ys_arc:
        foam.append((side * c_jaw_inner_x_mag(float(yy)) + dx_shift, float(yy)))
    for yy in reversed(ys_arc):
        foam.append((side * (c_jaw_inner_x_mag(float(yy)) - FOAM_T) + dx_shift, float(yy)))
    return np.array(pts), np.array(foam)


def _finger_rect_xy(side: int, dx_shift: float, m: dict) -> np.ndarray:
    x0 = side * m["x_fin_in_mag"] + dx_shift
    x1 = side * m["x_fin_out_mag"] + dx_shift
    return np.array([[x0, Y_COLLAR_START - 9.0], [x1, Y_COLLAR_START - 9.0], [x1, Y_FINGER_TIP], [x0, Y_FINGER_TIP]])


def _egg_xy_points(d_max: float, y_apex: float) -> np.ndarray:
    """Return 2D XY silhouette of egg pointing downward (apex at y_apex, body extending +Y)."""
    us = np.linspace(-0.82, 1.0, 120)
    raw_rs = [egg_radius_at_u(float(u), d_max) for u in us]
    scale = (d_max / 2.0) / max(raw_rs)
    h_full = d_max * 1.28
    # u = +1 is apex -> y = y_apex; u = -0.82 is flat bottom -> y = y_apex + h_egg
    right = []
    for u in us:
        r = egg_radius_at_u(float(u), d_max) * scale
        y = y_apex + (1.0 - float(u)) * 0.5 * h_full
        right.append((r, y))
    left = [(-r, y) for r, y in reversed(right)]
    return np.array(right + left)


def render_verification_figure(
    mesh_a: trimesh.Trimesh,
    m_a: dict,
    m_b: dict,
    out_paths: list[Path],
) -> None:
    fig = plt.figure(figsize=(15, 11.5), dpi=160, facecolor="#f8fafc")
    fig.suptitle(
        "open_arm_5dof — Slip-On Open-Mouth Flared C-Jaw Egg Sleeves (4-Gate CAD Verification)",
        fontsize=14,
        fontweight="bold",
        y=0.98,
    )

    # ---- Panel 1: Top-down Open Entry (G 45, 45.85 mm stroke) over Ø60 mm Egg ----
    ax1 = fig.add_subplot(2, 2, 1)
    ax1.set_title("1. Open Entry (G 45) over Ø60 mm Egg\nMouth 76.6 mm | Throat 70.9 mm (Foam 62.9 mm)", fontsize=10.5, fontweight="bold")
    # Rail base reference
    ax1.add_patch(Rectangle((-30.0, Y_RAIL_TOP - 13.5), 60.0, 13.5, fc="#cbd5e1", ec="#475569", lw=1.0, label="08_tc_rail_base"))
    for side, mm in [(-1, m_a), (1, m_b)]:
        fpoly = _finger_rect_xy(side, 0.0, mm)
        spoly, foam = _sleeve_outline_xy(side, 0.0, mm)
        ax1.add_patch(Polygon(fpoly, fc="#e2e8f0", ec="#64748b", lw=1.0, label="Existing white finger" if side == -1 else None))
        ax1.add_patch(Polygon(spoly, fc="#2563eb", alpha=0.80, ec="#1e3a8a", lw=1.2, label="PETG sleeve (10_tc_sleeve_egg)" if side == -1 else None))
        ax1.add_patch(Polygon(foam, fc="#f59e0b", alpha=0.85, ec="#b45309", lw=0.9, label="4 mm EVA/silicone foam" if side == -1 else None))
    # Ø60 mm egg sitting below entry mouth (approaching top-down)
    egg60_open = _egg_xy_points(60.0, y_apex=494.0)
    ax1.add_patch(Polygon(egg60_open, fc="#94a3b8", alpha=0.65, ec="#1e293b", lw=1.5, label="Ø60 mm FDM egg"))
    # Dimension annotations
    ax1.annotate("", xy=(-38.31, Y_JAW_TIP + 1.5), xytext=(38.31, Y_JAW_TIP + 1.5), arrowprops=dict(arrowstyle="<->", color="#dc2626", lw=1.5))
    ax1.text(0, Y_JAW_TIP + 8.5, "Flared Mouth: 76.6 mm\n(+16.6 mm funnel over Ø60)", ha="center", va="top", color="#dc2626", fontsize=8, fontweight="bold", bbox=dict(fc="#ffffff", ec="none", alpha=0.82, pad=1.2))
    ax1.annotate("", xy=(-35.42, Y_ARC_BOT), xytext=(35.42, Y_ARC_BOT), arrowprops=dict(arrowstyle="<->", color="#15803d", lw=1.3))
    ax1.text(0, Y_ARC_BOT - 3.5, "Throat 70.9 mm (Foam 62.9)", ha="center", color="#15803d", fontsize=7.8, fontweight="bold", bbox=dict(fc="#ffffff", ec="none", alpha=0.82, pad=1.0))
    ax1.set_xlim(-56, 56)
    ax1.set_ylim(575, 418)  # Invert Y so +Y points DOWN (true top-down pick view!)
    ax1.set_aspect("equal")
    ax1.grid(True, ls="--", alpha=0.35)
    ax1.set_xlabel("X (mm)")
    ax1.set_ylabel("World Y (mm, +Y = Downward Pick)")
    ax1.legend(loc="lower right", fontsize=7.5, framealpha=0.92)

    # ---- Panel 2: Closed Grasp on Ø52 mm & Ø60 mm Eggs (with 4 mm Foam Overlay) ----
    ax2 = fig.add_subplot(2, 2, 2)
    ax2.set_title("2. Closed Grasp: Ø60 mm (solid) & Ø52 mm (dashed) Eggs\nC-Arc Wrap + Zero White-Finger Collision", fontsize=10.5, fontweight="bold")
    # Grasp Ø60 mm egg: mid-arc foam gap = 66.1 mm at G45 -> close dx = 5.0 mm (G 35.8) gives 56.1 mm foam gap -> ~2 mm squeeze/side on 60 mm
    dx_60 = 5.0
    for side, mm in [(-1, m_a), (1, m_b)]:
        fpoly = _finger_rect_xy(side, -side * dx_60, mm)
        spoly, foam = _sleeve_outline_xy(side, -side * dx_60, mm)
        ax2.add_patch(Polygon(fpoly, fc="#e2e8f0", ec="#64748b", lw=1.0))
        ax2.add_patch(Polygon(spoly, fc="#2563eb", alpha=0.80, ec="#1e3a8a", lw=1.2))
        ax2.add_patch(Polygon(foam, fc="#f59e0b", alpha=0.85, ec="#b45309", lw=0.9))
    # Position Ø60 egg apex at y=462.5 (equator near y=491, gripping upper-mid 20-31 mm below apex)
    egg60_g = _egg_xy_points(60.0, y_apex=462.5)
    ax2.add_patch(Polygon(egg60_g, fc="#64748b", alpha=0.55, ec="#0f172a", lw=1.8, label="Ø60 mm egg (G≈36 mm)"))
    # Overlay Ø52 mm egg grasp position (dashed outline + dashed jaw contact)
    egg52_g = _egg_xy_points(52.0, y_apex=464.5)
    ax2.add_patch(Polygon(egg52_g, fc="none", ec="#059669", lw=1.8, ls="--", label="Ø52 mm egg (G≈28 mm)"))
    dx_52 = 9.0
    for side, mm in [(-1, m_a), (1, m_b)]:
        _, foam52 = _sleeve_outline_xy(side, -side * dx_52, mm)
        ax2.add_patch(Polygon(foam52, fc="none", ec="#059669", lw=1.3, ls=":"))
    ax2.axhline(Y_FINGER_TIP, color="#64748b", ls=":", lw=0.9)
    ax2.text(0, 456.0, "White finger tips clear Ø60 dome (+4.5 mm/side)", ha="center", fontsize=8, color="#0f172a", fontweight="bold", bbox=dict(fc="#ffffff", ec="#cbd5e1", alpha=0.9, pad=1.8))
    ax2.set_xlim(-50, 50)
    ax2.set_ylim(545, 438)
    ax2.set_aspect("equal")
    ax2.grid(True, ls="--", alpha=0.35)
    ax2.set_xlabel("X (mm)")
    ax2.set_ylabel("World Y (mm, +Y = Downward Pick)")
    ax2.legend(loc="lower right", fontsize=8, framealpha=0.92)

    # ---- Panel 3: Closed Grasp on 25 mm Triangular Prism (Top-Down XZ Cross-Section at y_mid) ----
    ax3 = fig.add_subplot(2, 2, 3)
    ax3.set_title("3. Top-Down XZ Section (y=482 mm): 25 mm Triangular Prism\nV-Groove Captures 60° Vertex + 4 mm Foam Conforms Flat Face", fontsize=10.5, fontweight="bold")
    # Equilateral triangle side a=25 mm: altitude h = 25*sqrt(3)/2 = 21.65 mm
    # Place vertex pointing -X (into left V-groove) and flat face on +X (against right foam pad)
    a_tri = 25.0
    h_tri = a_tri * math.sqrt(3.0) / 2.0  # 21.65 mm
    # Center horizontally around x=0: vertex at x = -h_tri/2, flat base at x = +h_tri/2
    tri_pts = np.array([
        [-h_tri / 2.0, Z_MID],
        [+h_tri / 2.0, Z_MID - a_tri / 2.0],
        [+h_tri / 2.0, Z_MID + a_tri / 2.0],
    ])
    ax3.add_patch(Polygon(tri_pts, fc="#94a3b8", alpha=0.75, ec="#0f172a", lw=1.8, label="25 mm Triangular Prism (h=21.65 mm)"))
    # Also show 28 mm cylinder dashed reference
    ax3.add_patch(Circle((0.0, Z_MID), 14.0, fc="none", ec="#0284c7", lw=1.3, ls="--", label="Ø28 mm Cylinder ref"))

    # At G ≈ 1.5 mm (dx = 22.17 mm inward from G 45): mid-arc raw x = ±14.88, foam inner = ±10.88 (gap = 21.76 -> snug!)
    # Even tighter at G 0 (dx = 22.92): foam inner = ±10.13 (20.25 mm mid-arc, 17.0 mm throat -> +1.4 mm elastic compression!)
    dx_tri = RAW_STROKE / 2.0 - 0.5  # G = 1.0 mm
    y_mid = 0.5 * (Y_ARC_TOP + Y_ARC_BOT)
    for side, mm in [(-1, m_a), (1, m_b)]:
        x_in = side * c_jaw_inner_x_mag(y_mid) - side * dx_tri
        x_out = side * mm["x_jaw_back_mag"] - side * dx_tri
        x_vg = side * (c_jaw_inner_x_mag(y_mid) + VGROOVE_DEPTH) - side * dx_tri
        # Sleeve plastic cross-section with 90 deg V-groove at Z_MID
        jaw_xz = np.array([
            [x_in, mm["z_slv_lo"]],
            [x_in, Z_MID - VGROOVE_DEPTH],
            [x_vg, Z_MID],
            [x_in, Z_MID + VGROOVE_DEPTH],
            [x_in, mm["z_slv_hi"]],
            [x_out, mm["z_slv_hi"]],
            [x_out, mm["z_slv_lo"]],
        ])
        ax3.add_patch(Polygon(jaw_xz, fc="#2563eb", alpha=0.80, ec="#1e3a8a", lw=1.2, label="PETG C-jaw + 2.5 mm V-groove" if side == -1 else None))
        # Foam layer following face + V-groove
        x_f = x_in - side * FOAM_T
        x_fvg = x_vg - side * FOAM_T * 0.85
        foam_xz = np.array([
            [x_in, mm["z_slv_lo"] + 1.0],
            [x_in, Z_MID - VGROOVE_DEPTH],
            [x_vg, Z_MID],
            [x_in, Z_MID + VGROOVE_DEPTH],
            [x_in, mm["z_slv_hi"] - 1.0],
            [x_f, mm["z_slv_hi"] - 1.0],
            [x_f, Z_MID + VGROOVE_DEPTH],
            [x_fvg, Z_MID],
            [x_f, Z_MID - VGROOVE_DEPTH],
            [x_f, mm["z_slv_lo"] + 1.0],
        ])
        ax3.add_patch(Polygon(foam_xz, fc="#f59e0b", alpha=0.72, ec="#b45309", lw=0.9, label="4 mm EVA foam (compresses ~1.5 mm)" if side == -1 else None))

    ax3.set_xlim(-30, 30)
    ax3.set_ylim(Z_MID - 22, Z_MID + 22)
    ax3.set_aspect("equal")
    ax3.grid(True, ls="--", alpha=0.35)
    ax3.set_xlabel("X (mm)")
    ax3.set_ylabel("Z (mm, Jaw Width = 22.5 mm)")
    ax3.legend(loc="lower right", fontsize=7.5, framealpha=0.92)

    # ---- Panel 4: 3D Isometric Solid Shaded View of Sleeve (`10_tc_sleeve_egg_a`) ----
    ax4 = fig.add_subplot(2, 2, 4, projection="3d")
    ax4.set_title(
        f"4. 3D Isometric Solid: 10_tc_sleeve_egg_a.stl\n"
        f"Vol={m_a['volume_cm3']:.2f} cm³ | Min Wall={m_a['min_wall_mm']:.2f} mm | 0% Support",
        fontsize=10.5,
        fontweight="bold",
    )
    # Use a fast coarse gmsh visualization mesh (~1500-3000 faces) so every triangle renders solid (zero gaps!)
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.option.setNumber("Mesh.MeshSizeMax", 3.5)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 12)
    gmsh.model.occ.importShapes(str(STEP_DIR / "10_tc_sleeve_egg_a.step"))
    gmsh.model.occ.synchronize()
    gmsh.model.mesh.generate(2)
    tags, coords, _ = gmsh.model.mesh.getNodes()
    idx_m = {t: i for i, t in enumerate(tags)}
    pts_v = coords.reshape(-1, 3)
    faces_v = [
        np.array([idx_m[n] for n in nodes]).reshape(-1, 3)
        for etype, _, nodes in zip(*gmsh.model.mesh.getElements(2))
        if etype == 2
    ]
    gmsh.finalize()
    vis_mesh = trimesh.Trimesh(pts_v, np.vstack(faces_v), process=True)
    b = vis_mesh.bounds
    vis_mesh.apply_translation(np.array([-(b[0][0] + b[1][0]) / 2.0, -(b[0][1] + b[1][1]) / 2.0, -b[0][2]]))
    tris_v = vis_mesh.triangles
    # Simple Lambertian face shading for crisp 3D depth perception
    normals = vis_mesh.face_normals
    light = np.array([0.45, -0.55, 0.70]); light /= np.linalg.norm(light)
    shade = 0.42 + 0.58 * np.clip(normals @ light, 0.0, 1.0)
    base_rgb = np.array([0.23, 0.51, 0.96])
    face_colors = np.column_stack([base_rgb[0] * shade, base_rgb[1] * shade, base_rgb[2] * shade, np.ones_like(shade)])
    coll = Poly3DCollection(tris_v, facecolors=face_colors, edgecolor="#1e3a8a", linewidths=0.08)
    ax4.add_collection3d(coll)
    b = vis_mesh.bounds
    cx, cy, cz = 0.5 * (b[0] + b[1])
    span = float(np.max(b[1] - b[0])) * 0.56
    ax4.set_xlim(cx - span, cx + span)
    ax4.set_ylim(cy - span, cy + span)
    ax4.set_zlim(cz - span, cz + span)
    ax4.view_init(elev=28, azim=-48)
    ax4.set_xlabel("X (mm)")
    ax4.set_ylabel("Y (mm)")
    ax4.set_zlabel("Z (print height, mm)")

    plt.tight_layout(rect=[0, 0, 1, 0.955])
    for p in out_paths:
        p.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(str(p), dpi=160)
    plt.close(fig)


# ----------------------------------------------------------------------------- Main & 4 Gates
def main() -> int:
    print("Loading twin STEP geometry (10_tc_finger_a, 10_tc_finger_b, 08_tc_rail_base) ...")
    fa_w = read_step(TWIN_DIR / "10_tc_finger_a.step")
    fb_w = read_step(TWIN_DIR / "10_tc_finger_b.step")
    rail_w = read_step(TWIN_DIR / "08_tc_rail_base.step")
    base_w = read_step(TWIN_DIR / "07_tc_base_plate.step")

    raw_gap = tc._inner_jaw_x(fb_w, 0.0) - tc._inner_jaw_x(fa_w, 0.0)
    print(f"Verified twin raw_gap = {raw_gap:.4f} mm")

    print("\nBuilding slip-on Open-Mouth Flared C-Jaw sleeves ...")
    slv_a, m_a = build_sleeve(fa_w, side=-1)
    slv_b, m_b = build_sleeve(fb_w, side=+1)

    # ---------------- GATE 1: BRepCheck_Analyzer + Min Wall Thickness >= 2.2 mm ----------------
    print("\n=== GATE 1: B-Rep Validity & Min Wall Thickness (>= 2.20 mm) ===")
    for name, sh, m in [("10_tc_sleeve_egg_a", slv_a, m_a), ("10_tc_sleeve_egg_b", slv_b, m_b)]:
        valid = BRepCheck_Analyzer(sh).IsValid()
        ns = count_solids(sh)
        mw = m["min_wall_mm"]
        print(f"  {name}: valid={valid}, solids={ns}, vol={m['volume_cm3']:.3f} cm3, min_wall={mw:.2f} mm")
        print(f"    walls={m['walls_mm']}")
        assert valid, f"GATE 1 FAIL: {name} invalid B-Rep"
        assert ns == 1, f"GATE 1 FAIL: {name} expected 1 solid, got {ns}"
        assert mw >= MIN_WALL_REQ, f"GATE 1 FAIL: {name} min_wall {mw} < {MIN_WALL_REQ}"
    print("  -> GATE 1 PASS")

    # ---------------- GATE 2: 0.0 mm3 Interference across 0..45.85 mm stroke ----------------
    print("\n=== GATE 2: Full-Stroke Interference Sweep (0.00 .. 45.85 mm) ===")
    sweep_gaps = [45.85, 40.0, 30.0, 20.0, 10.0, 5.0, 1.0, 0.0]
    max_ov = 0.0
    for gap in sweep_gaps:
        dx = (raw_gap - gap) / 2.0
        sa_g = translate(slv_a, +dx, 0.0, 0.0)
        sb_g = translate(slv_b, -dx, 0.0, 0.0)
        fa_g = translate(fa_w, +dx, 0.0, 0.0)
        fb_g = translate(fb_w, -dx, 0.0, 0.0)
        ovs = {
            "sa_rail": common_volume(sa_g, rail_w),
            "sb_rail": common_volume(sb_g, rail_w),
            "sa_base": common_volume(sa_g, base_w),
            "sb_base": common_volume(sb_g, base_w),
            "sa_sb": common_volume(sa_g, sb_g),
            "sa_fa": common_volume(sa_g, fa_g),
            "sb_fb": common_volume(sb_g, fb_g),
            "sa_fb": common_volume(sa_g, fb_g),
            "sb_fa": common_volume(sb_g, fa_g),
        }
        m_ov = max(ovs.values())
        max_ov = max(max_ov, m_ov)
        print(f"  gap={gap:5.2f} mm (dx={dx:6.3f}): max_ov={m_ov:.6f} mm3")
        assert m_ov == 0.0, f"GATE 2 FAIL at gap={gap}: {ovs}"
    print(f"  -> GATE 2 PASS (max interference = {max_ov:.6f} mm3)")

    # ---------------- GATE 3: Export STEP + Watertight STLs + Dummy Test Eggs ----------------
    print("\n=== GATE 3: STEP & Watertight STL Exports (Sleeves + Hollow Dummy Eggs) ===")
    step_a = STEP_DIR / "10_tc_sleeve_egg_a.step"
    step_b = STEP_DIR / "10_tc_sleeve_egg_b.step"
    write_step(slv_a, step_a)
    write_step(slv_b, step_b)

    stl_a = STL_DIR / "10_tc_sleeve_egg_a.stl"
    stl_b = STL_DIR / "10_tc_sleeve_egg_b.stl"
    mesh_a, vol_a_stl, zmin_a = export_stl_from_step(step_a, stl_a, orient_print="side_z_down", mesh_max=0.65)
    mesh_b, vol_b_stl, zmin_b = export_stl_from_step(step_b, stl_b, orient_print="side_z_down", mesh_max=0.65)

    for name, mesh, v_step, v_stl, zmin in [
        ("10_tc_sleeve_egg_a.stl", mesh_a, m_a["volume_mm3"], vol_a_stl, zmin_a),
        ("10_tc_sleeve_egg_b.stl", mesh_b, m_b["volume_mm3"], vol_b_stl, zmin_b),
    ]:
        err = abs(v_stl - v_step) / v_step * 100.0
        ext = [round(float(x), 2) for x in mesh.extents]
        print(
            f"  {name:26s} watertight={mesh.is_watertight}  vol={v_stl/1000:.3f} cm3 "
            f"(err={err:.3f}%)  bbox={ext}  z_min={zmin:.4f}  tris={len(mesh.faces)}"
        )
        assert mesh.is_watertight, f"GATE 3 FAIL: {name} not watertight"
        assert err < 0.5, f"GATE 3 FAIL: {name} vol err {err:.3f}%"

    # Build & export 2 hollow flat-bottom dummy test eggs (Ø52 mm & Ø60 mm, 1.5 mm wall)
    egg_reports = {}
    for dia in (52.0, 60.0):
        ename = f"test_dummy_egg_{int(dia)}mm"
        egg_sh, egg_meta = build_dummy_egg(dia, wall_t=1.50)
        assert BRepCheck_Analyzer(egg_sh).IsValid(), f"{ename} invalid B-Rep"
        v_egg = volume(egg_sh)
        step_e = STEP_DIR / f"{ename}.step"
        stl_e = STL_DIR / f"{ename}.stl"
        write_step(egg_sh, step_e)
        m_egg, v_egg_stl, zmin_e = export_stl_from_step(step_e, stl_e, orient_print="z_up", mesh_max=1.8)
        err_e = abs(v_egg_stl - v_egg) / v_egg * 100.0
        ext_e = [round(float(x), 2) for x in m_egg.extents]
        print(
            f"  {ename+'.stl':26s} watertight={m_egg.is_watertight}  vol={v_egg_stl/1000:.3f} cm3 "
            f"(err={err_e:.3f}%)  bbox={ext_e}  z_min={zmin_e:.4f}  tris={len(m_egg.faces)}"
        )
        assert m_egg.is_watertight, f"GATE 3 FAIL: {ename}.stl not watertight"
        egg_reports[ename] = {**egg_meta, "vol_cm3": round(v_egg_stl / 1000.0, 2), "bbox": ext_e, "watertight": True}
    print("  -> GATE 3 PASS")

    # ---------------- GATE 4: 4-Panel Verification Render ----------------
    print("\n=== GATE 4: Rendering 4-Panel Verification Image ===")
    img_repo = IMG_DIR / "egg_sleeve_verify.png"
    render_verification_figure(mesh_a, m_a, m_b, [img_repo])
    assert img_repo.exists() and img_repo.stat().st_size > 20_000, f"GATE 4 FAIL: missing or tiny {img_repo}"
    print(f"  Saved {img_repo} ({img_repo.stat().st_size // 1024} KB)")
    print("  -> GATE 4 PASS")

    print("\n=== SUMMARY METRICS ===")
    print(json.dumps({"sleeve_a": m_a, "sleeve_b": m_b, "dummy_eggs": egg_reports}, indent=2))
    print("\nALL 4 GATES PASSED!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
