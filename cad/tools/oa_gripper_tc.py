#!/usr/bin/env python3
"""oa_gripper_tc.py — Pure Python + OCP B-Rep editor for the MIT Techniccontroller J6 gripper.

Directly extracts the 5 printed solids from
`vendor/techniccontroller/gripper v1.step` (MIT license), applies all J6 wrist/MG90S/jaw
modifications in B-Rep, transforms them into `open_arm_5dof` zero-pose world coordinates
from `params.json` (mapping TC `(30.0, -26.8, 20.0)` onto `(0.0, Y_FLANGE, Z5)`), exports
world-aligned STEPs into `twin/`, and verifies COTS fit, full-stroke clearances, and
watertight gmsh meshes.

Run:
    python3 cad/tools/oa_gripper_tc.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import gmsh
import numpy as np
import trimesh
from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace,
                                BRepBuilderAPI_MakeWire, BRepBuilderAPI_Transform)
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCone, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakePrism
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane
from OCP.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
from OCP.GProp import GProp_GProps
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parent
VENDOR_STEP = ROOT / "vendor" / "techniccontroller" / "gripper v1.step"
PARAMS_PATH = ROOT / "params.json"
TWIN_DIR = ROOT / "twin"
COTS_DIR = ROOT / "cots" / "step"

TC_SHAFT_XZ = (30.0, 20.0)
TC_Y_TAB = -8.0

# Solid indices in vendor/techniccontroller/gripper v1.step
SOLID_RAIL_BASE = 0
SOLID_SPUR_GEAR = 15
SOLID_FINGER_A = 16
SOLID_FINGER_B = 17
SOLID_BASE_PLATE = 18


# ----------------------------------------------------------------------------- B-Rep helpers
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
        raise RuntimeError(f"Failed to write STEP: {path}")


def extract_solids(shape) -> list:
    solids = []
    ex = TopExp_Explorer(shape, TopAbs_SOLID)
    while ex.More():
        solids.append(TopoDS.Solid_s(ex.Current()))
        ex.Next()
    return solids


def count_solids(shape) -> int:
    return len(extract_solids(shape))


def volume(shape) -> float:
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, p)
    return float(p.Mass())


def bbox(shape) -> list[float]:
    b = Bnd_Box()
    BRepBndLib.Add_s(shape, b)
    return [float(v) for v in b.Get()]


def common_volume(a, b) -> float:
    return volume(BRepAlgoAPI_Common(a, b).Shape())


def make_box(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float):
    return BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape()


def make_cyl_y(cx: float, y0: float, cz: float, radius: float, length: float):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(cx, y0, cz), gp_Dir(0, 1, 0)), radius, length).Shape()


def prism_poly(pts: list[tuple[float, float]], map_pt, vec: gp_Vec):
    """Build a positive-volume prism from a closed 2D polygon."""
    for order in (pts, pts[::-1]):
        mw = BRepBuilderAPI_MakeWire()
        for a, b in zip(order, order[1:] + order[:1]):
            mw.Add(BRepBuilderAPI_MakeEdge(map_pt(*a), map_pt(*b)).Edge())
        face = BRepBuilderAPI_MakeFace(mw.Wire(), True).Face()
        solid = BRepPrimAPI_MakePrism(face, vec).Shape()
        if volume(solid) > 0.0:
            return solid
    raise RuntimeError("Degenerate prism polygon")


def translate_shape(shape, dx: float, dy: float, dz: float):
    tr = gp_Trsf()
    tr.SetTranslation(gp_Vec(dx, dy, dz))
    return BRepBuilderAPI_Transform(shape, tr, True).Shape()


def mg90s_in_tc(cots_name: str, y_tab: float = TC_Y_TAB):
    """Place MG90S.step or MG90S-Shaft.step in TC frame: shaft at (30, y, 20) along +Y, X_m -> -X_tc."""
    tr = gp_Trsf()
    tr.SetValues(-1.0, 0.0, 0.0, TC_SHAFT_XZ[0],
                 0.0, 0.0, 1.0, y_tab,
                 0.0, 1.0, 0.0, TC_SHAFT_XZ[1])
    return BRepBuilderAPI_Transform(read_step(COTS_DIR / cots_name), tr, True).Shape()


# ----------------------------------------------------------------------------- part editors (TC frame)
def _make_chamf_wire(x0: float, z0: float, x1: float, z1: float, ch: float, y: float):
    """Build a closed 3D chamfered-rectangle wire in the X-Z plane at height y."""
    pts = [(x0 + ch, z0), (x1 - ch, z0), (x1, z0 + ch), (x1, z1 - ch),
           (x1 - ch, z1), (x0 + ch, z1), (x0, z1 - ch), (x0, z0 + ch)]
    mw = BRepBuilderAPI_MakeWire()
    for a, b in zip(pts, pts[1:] + pts[:1]):
        mw.Add(BRepBuilderAPI_MakeEdge(gp_Pnt(a[0], y, a[1]), gp_Pnt(b[0], y, b[1])).Edge())
    return mw.Wire()


def edit_base_plate(solid, trim_y: float):
    """Trim AS5600 skirt (y<-26.8) and top rim (y>-2.50), add 55x34 chamfered bottom flange (45x25 M4 pilots) + 31x18.8 top M4 pilots."""
    # 1. Trim AS5600 rear skirt at y < trim_y (-26.8 mm) and upper collar rim y > -2.50 mm (1.0 mm above J6 MG90S at -3.50)
    s = BRepAlgoAPI_Cut(solid, make_box(-100.0, -100.0, -100.0, 200.0, trim_y, 200.0)).Shape()
    s = BRepAlgoAPI_Cut(s, make_box(-100.0, -2.50, -100.0, 200.0, 50.0, 200.0)).Shape()
    # 2. Fill unused AS5600 bottom cavity completely ([10.5..49.5] x [7.5..32.5] flush to -24.8 -> 0 mm2 border ledge)
    s = BRepAlgoAPI_Fuse(s, make_box(10.5, trim_y, 7.5, 49.5, -24.8, 32.5)).Shape()
    # 2b. Reinforce -X MG90S pocket wall (vendor pocket was x=23.00 vs MG90S x=24.10): fill up to x=23.90
    #     leaving 0.20 mm clearance to MG90S body (matching +X side 47.0-46.8=0.20 mm) and 1.60 mm radial wall
    #     around J6 tab M2 -8.55 pilot (x=21.45, r=0.85 -> edge at x=22.30).
    s = BRepAlgoAPI_Fuse(s, make_box(22.5, -26.40, 13.7, 23.90, -8.00, 26.3)).Shape()
    # 3. Re-cut MG90S bottom clearance starting at y=-26.40 (leaves 0.40 mm closing bed skin + 0.10 mm below MG90S at -26.30)
    s = BRepAlgoAPI_Cut(s, make_box(23.90, -26.40, 13.7, 47.0, -24.0, 26.3)).Shape()
    # 4. Open rear -X Dupont cable exit slot above 1.8 mm bed floor (y=-25.0..-22.2 vertical, 46.0 deg gable peak y=-17.8
    #    leaving 2.30 mm solid axial wall below J6 tab M2 -8.55 pilot bottom at y=-15.5)
    cable_gable = prism_poly(
        [(-25.0, 15.75), (-25.0, 24.25), (-22.2, 24.25), (-17.8, 20.0), (-22.2, 15.75)],
        lambda yy, zz: gp_Pnt(-5.0, yy, zz),
        gp_Vec(29.5, 0.0, 0.0),
    )
    s = BRepAlgoAPI_Cut(s, cable_gable).Shape()
    # 5. Relieve upstream TC zero-thickness tangency along x=45.5 where mounting holes kiss z=13.75/26.25
    s = BRepAlgoAPI_Cut(s, make_box(43.5, -26.40, 13.55, 47.0, 0.1, 26.45)).Shape()
    # 6. Plug old Ø3.5 M3 holes at (12.0, 28.0) completely and drill 4x top blind Ø3.40 M4 pilots at (10.6, 29.4)
    for mx in (14.5, 45.5):
        for mz in (12.0, 28.0):
            plug = BRepAlgoAPI_Cut(
                make_cyl_y(mx, trim_y, mz, 1.80, 24.3),
                make_box(43.5, -26.40, 13.75, 47.0, 0.1, 26.25),
            ).Shape()
            s = BRepAlgoAPI_Fuse(s, plug).Shape()
    # 7. Fuse chamfered 55x34 bottom mounting flange (45x25 mm M4x12 pattern outside 06 skirt) with 45 deg top bevel
    lo1 = BRepOffsetAPI_ThruSections(True, True)
    lo1.AddWire(_make_chamf_wire(2.5, 3.0, 57.5, 37.0, 3.0, trim_y))
    lo1.AddWire(_make_chamf_wire(2.5, 3.0, 57.5, 37.0, 3.0, -17.12))
    lo1.Build()
    lo2 = BRepOffsetAPI_ThruSections(True, True)
    lo2.AddWire(_make_chamf_wire(2.5, 3.0, 57.5, 37.0, 3.0, -17.12))
    lo2.AddWire(_make_chamf_wire(8.5, 8.5, 51.5, 31.5, 2.0, -11.12))
    lo2.Build()
    flange = BRepAlgoAPI_Cut(BRepAlgoAPI_Fuse(lo1.Shape(), lo2.Shape()).Shape(), cable_gable).Shape()
    flange = BRepAlgoAPI_Cut(flange, make_box(23.90, -26.40, 13.7, 47.0, -10.0, 26.3)).Shape()
    s = BRepAlgoAPI_Fuse(s, flange).Shape()
    for mx in (14.5, 45.5):
        for mz in (10.6, 29.4):
            s = BRepAlgoAPI_Cut(s, make_cyl_y(mx, -15.50, mz, 1.70, 13.20)).Shape()
    for mx in (7.5, 52.5):
        for mz in (7.5, 32.5):
            s = BRepAlgoAPI_Cut(s, make_cyl_y(mx, trim_y - 0.2, mz, 1.70, 8.70)).Shape()
    # 8. Plug slightly offset old Ø2.0 tab holes (21.1, 48.9) from y=-18.5 flush to tab face y=-8.0
    for x_old in (21.1, 48.9):
        s = BRepAlgoAPI_Fuse(s, make_cyl_y(x_old, -18.5, TC_SHAFT_XZ[1], 1.2, 10.5)).Shape()
    # 9. Drill 2x M2 self-tapping pilot holes (Ø1.7 mm x 7.5 mm deep, y=-15.5..-8.0; M2x6 tip ends at y=-11.3)
    for x_new in (21.45, 49.45):
        s = BRepAlgoAPI_Cut(s, make_cyl_y(x_new, -15.5, TC_SHAFT_XZ[1], 0.85, 7.55)).Shape()
    return s


def edit_rail_base(solid):
    """Extend floor down 2.50 mm for M4x12 counterbores (Ø7.6 to y=-1.10, Ø4.4 through y=-2.5..-1.1) and add 45 deg self-supporting T-slot gussets."""
    floor_slice = BRepAlgoAPI_Common(solid, make_box(-1.0, 0.0, -1.0, 61.0, 3.0, 41.0)).Shape()
    s = BRepAlgoAPI_Fuse(solid, translate_shape(floor_slice, 0.0, -2.50, 0.0)).Shape()
    g_out1 = prism_poly([(6.4, 2.0), (9.0, 2.0), (9.0, 4.5)], lambda y, z: gp_Pnt(1.65, y, z), gp_Vec(56.7, 0.0, 0.0))
    g_out2 = prism_poly([(6.4, 38.0), (9.0, 38.0), (9.0, 35.5)], lambda y, z: gp_Pnt(1.65, y, z), gp_Vec(56.7, 0.0, 0.0))
    s = BRepAlgoAPI_Fuse(BRepAlgoAPI_Fuse(s, g_out1).Shape(), g_out2).Shape()
    for x0, dx in ((0.0, 20.0), (40.0, 20.0)):
        gi1 = prism_poly([(6.4, 17.0), (9.0, 17.0), (9.0, 14.5)], lambda y, z: gp_Pnt(x0, y, z), gp_Vec(dx, 0.0, 0.0))
        gi2 = prism_poly([(6.4, 23.0), (9.0, 23.0), (9.0, 25.5)], lambda y, z: gp_Pnt(x0, y, z), gp_Vec(dx, 0.0, 0.0))
        s = BRepAlgoAPI_Fuse(BRepAlgoAPI_Fuse(s, gi1).Shape(), gi2).Shape()
    ch1 = prism_poly([(8.9, 13.9), (8.9, 14.5), (9.55, 13.9)], lambda y, z: gp_Pnt(-1.0, y, z), gp_Vec(62.0, 0.0, 0.0))
    ch2 = prism_poly([(8.9, 26.1), (8.9, 25.5), (9.55, 26.1)], lambda y, z: gp_Pnt(-1.0, y, z), gp_Vec(62.0, 0.0, 0.0))
    s = BRepAlgoAPI_Cut(BRepAlgoAPI_Cut(s, ch1).Shape(), ch2).Shape()
    for mx in (14.5, 45.5):
        for mz in (12.0, 28.0):
            s = BRepAlgoAPI_Fuse(s, make_cyl_y(mx, -2.50, mz, 3.80, 5.50)).Shape()
    for mx in (14.5, 45.5):
        for mz in (10.6, 29.4):
            s = BRepAlgoAPI_Fuse(s, make_cyl_y(mx, -2.50, mz, 3.85, 5.50)).Shape()
            s = BRepAlgoAPI_Cut(s, make_cyl_y(mx, -1.10, mz, 3.80, 12.50)).Shape()
            s = BRepAlgoAPI_Cut(s, make_cyl_y(mx, -2.70, mz, 2.20, 2.00)).Shape()
    return s


def spline_profile_2d(clear: float, tip_r: float, root_r: float, land_deg: float, n_teeth: int):
    """Exact 20-tooth female MG90S spline outline (mitre offset by `clear`), matching sw_features.py."""
    pts = []
    half = math.radians(land_deg / 2.0)
    pitch = 2.0 * math.pi / n_teeth
    for k in range(n_teeth):
        c = (k + 0.5) * pitch
        for t in (c - half, c, c + half):
            pts.append((tip_r * math.cos(t), tip_r * math.sin(t)))
        g = c + pitch / 2.0
        pts.append((root_r * math.cos(g), root_r * math.sin(g)))
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sgn = 1.0 if area > 0 else -1.0
    lines = []
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        ln = math.hypot(x1 - x0, y1 - y0)
        nx, ny = sgn * (y1 - y0) / ln, -sgn * (x1 - x0) / ln
        lines.append(((x0 + clear * nx, y0 + clear * ny), (x1 - x0, y1 - y0)))
    out = []
    for i in range(n):
        (p, d), (q, e) = lines[i - 1], lines[i]
        den = d[0] * e[1] - d[1] * e[0]
        if abs(den) < 1e-12:
            out.append(q)
        else:
            t = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / den
            out.append((p[0] + t * d[0], p[1] + t * d[1]))
    return out


def _gear_y_bounds(solid) -> tuple[float, float]:
    ys = []
    ex = TopExp_Explorer(solid, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face_s(ex.Current())
        ex.Next()
        surf = BRepAdaptor_Surface(f)
        if surf.GetType() == GeomAbs_Plane:
            pr = GProp_GProps()
            BRepGProp.SurfaceProperties_s(f, pr)
            if pr.Mass() > 100.0:
                ys.append(surf.Plane().Location().Y())
    return min(ys), max(ys)


def edit_spur_gear(solid, clear: float | None, sp: dict, broach_d: float | None = None, hub_od: float = 6.2, hub_top_y: float = 8.5):
    """Plug Ø5.0 mm bore, add Ø6.2 top hub boss (2.0 mm screw web), cut 20T spline or Ø4.80 broach bore + 45 deg cone + Ø2.6 M2.5 hole."""
    y0, y1 = _gear_y_bounds(solid)
    cx, cz = TC_SHAFT_XZ
    s = BRepAlgoAPI_Fuse(solid, make_cyl_y(cx, y0, cz, 2.8, y1 - y0)).Shape()
    s = BRepAlgoAPI_Fuse(s, make_cyl_y(cx, y0, cz, hub_od / 2.0, hub_top_y - y0)).Shape()
    y_spl_top = 6.50
    if broach_d is not None:
        r_b = broach_d / 2.0
        s = BRepAlgoAPI_Cut(s, make_cyl_y(cx, y0 - 0.1, cz, r_b, y_spl_top - (y0 - 0.1))).Shape()
        # 0.45 x 0.55 mm (~39 deg) bottom lead-in chamfer for easy press-fit onto MG90S brass spline with 0 ov45
        lead_cone = BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(cx, y0 - 0.05, cz), gp_Dir(0, 1, 0)), r_b + 0.45, r_b, 0.55).Shape()
        s = BRepAlgoAPI_Cut(s, lead_cone).Shape()
        r_cone_base = r_b + 0.10
    else:
        assert clear is not None
        poly = spline_profile_2d(clear, sp["tip_r"], sp["root_r"], sp["land_deg"], sp["n_teeth"])
        spline_prism = prism_poly(
            poly,
            lambda sx, sy: gp_Pnt(cx - sx, y0 - 0.1, cz + sy),
            gp_Vec(0.0, y_spl_top - (y0 - 0.1), 0.0),
        )
        s = BRepAlgoAPI_Cut(s, spline_prism).Shape()
        r_cone_base = sp["tip_r"] + clear + 0.10
    # ~41 deg internal conical roof from spline/broach top to Ø2.6 screw bore -> 0.0 mm2 ov45 (ends y <= 8.05 < 8.50)
    cone_h = (r_cone_base - 1.30) * 1.15
    roof_cone = BRepPrimAPI_MakeCone(
        gp_Ax2(gp_Pnt(cx, y_spl_top - 0.02, cz), gp_Dir(0, 1, 0)),
        r_cone_base, 1.30, cone_h + 0.02,
    ).Shape()
    s = BRepAlgoAPI_Cut(s, roof_cone).Shape()
    screw = make_cyl_y(cx, y_spl_top - 0.05, cz, 1.3, hub_top_y + 0.1 - (y_spl_top - 0.05))
    return BRepAlgoAPI_Cut(s, screw).Shape()


def _inner_jaw_x(solid, x_mid: float = TC_SHAFT_XZ[0]) -> float:
    y_cut = bbox(solid)[1] + 10.0
    cands = []
    ex = TopExp_Explorer(solid, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face_s(ex.Current())
        ex.Next()
        surf = BRepAdaptor_Surface(f)
        if surf.GetType() == GeomAbs_Plane:
            pl = surf.Plane()
            if abs(pl.Axis().Direction().X()) > 0.99:
                pr = GProp_GProps()
                BRepGProp.SurfaceProperties_s(f, pr)
                bb = bbox(f)
                if pr.Mass() > 15.0 and bb[4] > y_cut:
                    cands.append((abs(pl.Location().X() - x_mid), float(pl.Location().X())))
    if not cands:
        raise RuntimeError("Inner jaw face not found")
    return min(cands)[1]


def edit_finger(solid, is_a: bool, z_width: float, tip_y: float):
    """Slim jaw pad to `z_width` (16 mm, z in [12, 28]) with 45 deg transition, trim tip, V-groove + serrations."""
    z_mid = TC_SHAFT_XZ[1]
    z_lo, z_hi = z_mid - z_width / 2.0, z_mid + z_width / 2.0
    x_in = _inner_jaw_x(solid)
    # Outer sloped plane of finger blade: x_outer(z) = x_ref - (z - z_ref) / 9.0
    if is_a:
        x_ref, z_ref, z_rib_edge, z_rib_far, x_lo, x_hi = 3.072011, 17.75, 26.75, 34.75, -5.0, 15.0
        z_g0, z_g1, z_cut_top, sg = z_lo, 27.5, 42.0, -1.0
        bevel_pts = [(11.4, 11.5), (28.0, 11.5), (28.0, z_lo), (11.5, z_rib_edge), (11.4, z_rib_edge)]
        cut_outer_box = make_box(x_lo, 17.0, 0.0, x_hi, 50.0, z_lo)
        chamfer_pts = [(11.25, z_rib_far), (18.0, z_hi), (50.0, z_hi), (50.0, z_cut_top), (11.25, z_cut_top)]
        c_out = prism_poly([(5.9, 38.0), (8.6, 38.0), (8.6, 35.0)], lambda y, z: gp_Pnt(-5.0, y, z), gp_Vec(70.0, 0.0, 0.0))
        c_in = prism_poly([(7.35, 23.0), (7.35, 26.30), (8.60, 25.20), (8.60, 23.0)], lambda y, z: gp_Pnt(-5.0, y, z), gp_Vec(70.0, 0.0, 0.0))
    else:
        x_ref, z_ref, z_rib_edge, z_rib_far, x_lo, x_hi = 56.918898, 22.25, 13.25, 5.25, 45.0, 65.0
        z_g0, z_g1, z_cut_top, sg = 12.5, z_hi, 0.0, 1.0
        bevel_pts = [(11.4, 28.5), (28.0, 28.5), (28.0, z_hi), (11.5, z_rib_edge), (11.4, z_rib_edge)]
        cut_outer_box = make_box(x_lo, 17.0, z_hi, x_hi, 50.0, 45.0)
        chamfer_pts = [(11.25, z_rib_far), (18.0, z_lo), (50.0, z_lo), (50.0, z_cut_top), (11.25, z_cut_top)]
        c_out = prism_poly([(5.9, 2.0), (8.6, 2.0), (8.6, 5.0)], lambda y, z: gp_Pnt(-5.0, y, z), gp_Vec(70.0, 0.0, 0.0))
        c_in = prism_poly([(7.35, 17.0), (7.35, 13.70), (8.60, 14.80), (8.60, 17.0)], lambda y, z: gp_Pnt(-5.0, y, z), gp_Vec(70.0, 0.0, 0.0))

    # Bridge T-slot carriage neck into slimmed jaw pad (y=11.5..28.1, >41 deg self-supporting transition)
    x_outer_g0 = x_ref - (z_g0 - z_ref) / 9.0
    x_outer_g1 = x_ref - (z_g1 - z_ref) / 9.0
    x_rib = x_ref - (z_rib_edge - z_ref) / 9.0
    if is_a:
        xz_pts = [(x_in, z_g0), (x_outer_g0, z_g0), (x_rib, z_rib_edge), (x_rib, z_g1), (x_in, z_g1)]
    else:
        xz_pts = [(x_in, z_g1), (x_outer_g1, z_g1), (x_rib, z_rib_edge), (x_rib, z_g0), (x_in, z_g0)]

    gusset = prism_poly(xz_pts, lambda x, z: gp_Pnt(x, 11.5, z), gp_Vec(0.0, 16.6, 0.0))
    bevel = prism_poly(bevel_pts, lambda y, z: gp_Pnt(x_lo, y, z), gp_Vec(x_hi - x_lo, 0.0, 0.0))
    gusset = BRepAlgoAPI_Cut(gusset, bevel).Shape()
    s = BRepAlgoAPI_Fuse(solid, gusset).Shape()

    # Slim projecting jaw pad to z in [12.0, 28.0] with 45 deg chamfer from T-slot neck
    s = BRepAlgoAPI_Cut(s, cut_outer_box).Shape()
    chamfer = prism_poly(chamfer_pts, lambda y, z: gp_Pnt(x_lo, y, z), gp_Vec(x_hi - x_lo, 0.0, 0.0))
    s = BRepAlgoAPI_Cut(s, chamfer).Shape()

    # Trim finger tip y=47.5 -> 42.5 and cut 45 deg self-supporting rail chamfers clearing 08 gussets
    s = BRepAlgoAPI_Cut(s, make_box(-5.0, tip_y, 0.0, 65.0, 55.0, 45.0)).Shape()
    s = BRepAlgoAPI_Cut(BRepAlgoAPI_Cut(s, c_out).Shape(), c_in).Shape()

    # 90 deg vertical centering V-groove (depth 1.5 mm at z=20.0, y=18..41)
    vg = prism_poly(
        [(x_in - sg * 0.1, z_mid - 1.6), (x_in + sg * 1.5, z_mid), (x_in - sg * 0.1, z_mid + 1.6)],
        lambda x, z: gp_Pnt(x, 18.0, z),
        gp_Vec(0.0, 23.0, 0.0),
    )
    s = BRepAlgoAPI_Cut(s, vg).Shape()

    # 45 deg horizontal serrations (pitch 2.0 mm, depth 0.7 mm) across y=18..41
    yy = 17.8
    while yy + 1.6 <= 41.4:
        tooth = prism_poly(
            [(x_in - sg * 0.1, yy), (x_in + sg * 0.7, yy + 0.8), (x_in - sg * 0.1, yy + 1.6)],
            lambda x, y: gp_Pnt(x, y, z_lo - 0.5),
            gp_Vec(0.0, 0.0, z_width + 1.0),
        )
        s = BRepAlgoAPI_Cut(s, tooth).Shape()
        yy += 2.0
    return s


# ----------------------------------------------------------------------------- verification
def verify_bolt_alignment(base_plate, rail_base, top_dx: float, top_dz: float, bot_dx: float, bot_dz: float):
    """Verify top (31.0 x 18.8) and bottom (45.0 x 25.0) M4 mounting hole patterns."""
    def _extract_pts(shape, target_r: float) -> set[tuple[float, float]]:
        pts = set()
        ex = TopExp_Explorer(shape, TopAbs_FACE)
        while ex.More():
            f = TopoDS.Face_s(ex.Current())
            ex.Next()
            surf = BRepAdaptor_Surface(f)
            if surf.GetType() == GeomAbs_Cylinder:
                c = surf.Cylinder()
                if abs(c.Radius() - target_r) < 0.02:
                    o = c.Axis().Location()
                    pts.add((round(o.X(), 3), round(o.Z(), 3)))
        return pts

    rail_pts = _extract_pts(rail_base, 2.20)
    assert len(rail_pts) == 4, f"rail_base M4 holes count != 4: {rail_pts}"
    rxs, rzs = sorted({p[0] for p in rail_pts}), sorted({p[1] for p in rail_pts})
    assert abs((rxs[-1] - rxs[0]) - top_dx) < 1e-3 and abs((rzs[-1] - rzs[0]) - top_dz) < 1e-3, (
        f"rail_base M4 bolt pattern mismatch: {rail_pts}"
    )
    base_pts = _extract_pts(base_plate, 1.70)
    assert rail_pts.issubset(base_pts), f"base_plate missing top M4 pilots {rail_pts} in {base_pts}"
    bot_pts = base_pts - rail_pts
    assert len(bot_pts) == 4, f"base_plate bottom M4 pilots count != 4: {bot_pts}"
    bxs, bzs = sorted({p[0] for p in bot_pts}), sorted({p[1] for p in bot_pts})
    assert abs((bxs[-1] - bxs[0]) - bot_dx) < 1e-3 and abs((bzs[-1] - bzs[0]) - bot_dz) < 1e-3, (
        f"base_plate bottom M4 bolt pattern mismatch: {bot_pts}"
    )
    return {
        "rail_top": (rxs[-1] - rxs[0], rzs[-1] - rzs[0], sorted(rail_pts)),
        "base_bot": (bxs[-1] - bxs[0], bzs[-1] - bzs[0], sorted(bot_pts)),
    }


def mesh_check(step_path: Path, v_step: float) -> tuple[bool, float, int]:
    """Generate 2D gmsh surface mesh and check watertightness and volume error < 0.2%."""
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.option.setNumber("Mesh.MeshSizeMax", 0.35 if v_step < 1000.0 else 0.9)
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
    m = trimesh.Trimesh(pts, np.vstack(faces), process=True)
    m.merge_vertices()
    trimesh.repair.fix_normals(m)
    err_pct = abs(float(m.volume) - v_step) / v_step * 100.0
    return bool(m.is_watertight), err_pct, int(len(m.faces))


# ----------------------------------------------------------------------------- main
def main() -> int:
    params = json.loads(PARAMS_PATH.read_text(encoding="utf-8"))
    kin = params["kinematics"]
    jg = params["j6_gripper"]
    y_flange = float(kin["Y_FLANGE"])
    z5 = float(kin["Z5"])
    trim_y = float(jg["trim_y"])
    bolt_dx, bolt_dz = [float(v) for v in jg["bolt_pattern_mm"]]
    bot_dx, bot_dz = [float(v) for v in jg["base_bolt_pattern_mm"]]
    spline_params = jg["spline_params"]
    spline_vars = [float(v) for v in jg["spline_variants"]]
    finger_z_w = float(jg["finger_z_width"])
    finger_tip_y = float(jg["finger_tip_y"])

    print(f"Loading {VENDOR_STEP.relative_to(REPO)} ...")
    solids = extract_solids(read_step(VENDOR_STEP))
    rail_tc = solids[SOLID_RAIL_BASE]
    gear_raw = solids[SOLID_SPUR_GEAR]
    fa_raw = solids[SOLID_FINGER_A]
    fb_raw = solids[SOLID_FINGER_B]
    base_raw = solids[SOLID_BASE_PLATE]

    print("Editing solids in TC frame ...")
    base_tc = edit_base_plate(base_raw, trim_y)
    rail_tc = edit_rail_base(rail_tc)
    fa_tc = edit_finger(fa_raw, True, finger_z_w, finger_tip_y)
    fb_tc = edit_finger(fb_raw, False, finger_z_w, finger_tip_y)
    hub_od = float(jg.get("gear_hub_od", 6.2))
    hub_top_y = float(jg.get("gear_hub_top_y_tc", 8.5))
    broach_d = float(jg.get("broach_bore_d", 4.8))
    gears_tc = {cl: edit_spur_gear(gear_raw, cl, spline_params, hub_od=hub_od, hub_top_y=hub_top_y) for cl in spline_vars}
    gear_broach_tc = edit_spur_gear(gear_raw, None, spline_params, broach_d=broach_d, hub_od=hub_od, hub_top_y=hub_top_y)

    # World transform: map TC (30.0, -26.8, 20.0) -> (0.0, Y_FLANGE, Z5), +X->+X, +Y->+Y, +Z->+Z
    shift = (-TC_SHAFT_XZ[0], y_flange - trim_y, z5 - TC_SHAFT_XZ[1])

    exports = {
        "07_tc_base_plate": base_tc,
        "08_tc_rail_base": rail_tc,
        "09_tc_spur_gear": gears_tc[0.05],
        "09_tc_spur_gear_spline0.05": gears_tc[0.05],
        "09_tc_spur_gear_spline0.10": gears_tc[0.1],
        "09_tc_spur_gear_broach480": gear_broach_tc,
        "10_tc_finger_a": fa_tc,
        "10_tc_finger_b": fb_tc,
    }

    world_shapes = {}
    print(f"\nExporting world-aligned STEPs (shift={shift}) -> {TWIN_DIR.relative_to(REPO)}/")
    for name, sh_tc in exports.items():
        assert BRepCheck_Analyzer(sh_tc).IsValid(), f"{name} failed BRepCheck_Analyzer"
        assert count_solids(sh_tc) == 1, f"{name} expected 1 solid, got {count_solids(sh_tc)}"
        sh_w = translate_shape(sh_tc, *shift)
        out_path = TWIN_DIR / f"{name}.step"
        write_step(sh_w, out_path)
        world_shapes[name] = (out_path, sh_w)

    # Quantitative checks
    print("\n=== VERIFICATION ===")
    mg90s_tc = mg90s_in_tc("MG90S.step")
    ov_mg = common_volume(base_tc, mg90s_tc)
    print(f"MG90S.step x 07_tc_base_plate = {ov_mg:.6f} mm3")
    assert ov_mg == 0.0, f"MG90S clash detected: {ov_mg} mm3"

    # Also verify world MG90S against world base plate
    mg90s_w = translate_shape(mg90s_tc, *shift)
    ov_mg_w = common_volume(world_shapes["07_tc_base_plate"][1], mg90s_w)
    assert ov_mg_w == 0.0, f"World MG90S clash detected: {ov_mg_w} mm3"

    # Verify M4 mounting bolt patterns (31.0 x 18.8 mm top + 45.0 x 25.0 mm bottom)
    bolt_info = verify_bolt_alignment(
        world_shapes["07_tc_base_plate"][1], world_shapes["08_tc_rail_base"][1], bolt_dx, bolt_dz, bot_dx, bot_dz
    )
    for k, (dx, dz, pts) in bolt_info.items():
        print(f"M4 bolts ({k}): {dx:.2f} x {dz:.2f} mm at {pts}")

    # Verify MG90S-Shaft.step spline intersection for all 3 clearance variants + 9 deg interlock test
    shaft_tc = mg90s_in_tc("MG90S-Shaft.step")
    tr9 = gp_Trsf()
    tr9.SetRotation(gp_Ax1(gp_Pnt(TC_SHAFT_XZ[0], 0.0, TC_SHAFT_XZ[1]), gp_Dir(0, 1, 0)), math.radians(9.0))
    shaft_rot9 = BRepBuilderAPI_Transform(shaft_tc, tr9, True).Shape()
    for cl, g_tc in gears_tc.items():
        ov_sh = common_volume(g_tc, shaft_tc)
        ov_rot = common_volume(g_tc, shaft_rot9)
        print(f"Spline clear={cl:.2f}: MG90S-Shaft overlap={ov_sh:.6f} mm3 (rotated +9 deg interlock={ov_rot:.3f} mm3)")
        if cl > 0.0:
            assert ov_sh == 0.0, f"Spline clear={cl} interfered with MG90S-Shaft: {ov_sh}"
        assert ov_rot > 0.01, f"Spline clear={cl} did not interlock teeth when rotated 9 deg"

    # Verify broach480 self-broaching bore vs MG90S-Shaft spline (tip_r=2.45 > r=2.40 > root_r=2.15)
    ov_br = common_volume(gear_broach_tc, shaft_tc)
    print(f"Broach Ø4.80: MG90S-Shaft tooth interference (expected bite) = {ov_br:.4f} mm3")
    assert 0.05 < ov_br < 3.0, f"Unexpected broach480 overlap: {ov_br}"

    # Full stroke sweep gap = 1.0 .. 45.85 mm in world frame (including gear top hub Ø6.2 check)
    fa_w = world_shapes["10_tc_finger_a"][1]
    fb_w = world_shapes["10_tc_finger_b"][1]
    rail_w = world_shapes["08_tc_rail_base"][1]
    base_w = world_shapes["07_tc_base_plate"][1]
    gear_w = world_shapes["09_tc_spur_gear"][1]
    hub_cyl = make_cyl_y(0.0, y_flange - trim_y + 7.28, z5, hub_od / 2.0, hub_top_y - 7.28)
    assert common_volume(gear_w, rail_w) == 0.0, "Gear overlaps rail_base"
    assert common_volume(hub_cyl, rail_w) == 0.0, "Gear hub overlaps rail_base"
    raw_gap = _inner_jaw_x(fb_w, 0.0) - _inner_jaw_x(fa_w, 0.0)
    print(f"\nFull stroke sweep (raw_gap={raw_gap:.4f} mm):")
    sweep_gaps = [45.85, 40.0, 30.0, 20.0, 10.0, 5.0, 2.0, 1.0]
    max_sweep_ov = 0.0
    for gap in sweep_gaps:
        dx = (raw_gap - gap) / 2.0
        fa_g = translate_shape(fa_w, dx, 0.0, 0.0)
        fb_g = translate_shape(fb_w, -dx, 0.0, 0.0)
        ovs = [
            common_volume(fa_g, rail_w),
            common_volume(fb_g, rail_w),
            common_volume(fa_g, fb_g),
            common_volume(fa_g, base_w),
            common_volume(fb_g, base_w),
            common_volume(fa_g, hub_cyl),
            common_volume(fb_g, hub_cyl),
        ]
        m_ov = max(ovs)
        max_sweep_ov = max(max_sweep_ov, m_ov)
        print(f"  gap={gap:5.2f} mm (dx={dx:6.3f}): max_overlap={m_ov:.6f} mm3")
        assert m_ov == 0.0, f"Stroke sweep overlap at gap={gap}: {ovs}"

    # Part summary + watertight gmsh verification
    print("\n=== EXPORTED PARTS & GMSH MESH CHECK ===")
    for name, (step_path, sh_w) in world_shapes.items():
        v = volume(sh_w)
        bb = [round(x, 3) for x in bbox(sh_w)]
        wt, err_pct, n_tri = mesh_check(step_path, v)
        print(
            f"  {name:28s} vol={v:9.3f} mm3 ({v / 1000.0:6.3f} cm3)  "
            f"bbox={bb}  watertight={wt}  vol_err={err_pct:.4f}%  tris={n_tri}"
        )
        assert wt and err_pct < 0.2, f"{name} mesh check failed: watertight={wt}, err={err_pct:.4f}%"

    print("\nALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
