"""open_arm_5dof.SLDASM: the whole arm in SolidWorks, at the zero pose, with movable joints.

Components: the 13 printed parts (the leg four times), the servo, spline and horn models of
oa_model.SERVO_POSES and the 47 screws of oa_sweep.SCREWS. The base link (tower, legs, J1
servo and their screws) is inserted fixed. Every other link has a master printed part held by
its joint mates: a concentric mate on the joint axis plus a distance (or coincident) mate
between the nearest pair of facing planes across the joint, so each revolute joint keeps its
one rotation. Fingers are held by two concentric mates (crank end and link end) and one
distance mate. Every other component of a link is locked to its master. The two crank gears
need a gear mate, which the MCP compiler does not have: `gear` adds it through the API.

Component files: printed parts from ../parts, screws and the prepared servo models from
../cots (see `prep`). Screws are modelled with the core (minor) diameter of the thread, the
metal that stays inside the pilot hole: M4 3.14, M3 2.39 (ISO 261), ISO 4762 socket heads
(M4 7 x 4, M3 5.5 x 3; the SPEC's 3.0 and 2.5 mm keys).

    python oa_assembly.py prep     # (OCP python) screw graphs
    python oa_assembly.py graph    # (OCP python) graphs/open_arm_5dof.asm.json
    <solidworks-mcp venv python> oa_assembly.py build   # build and save ../parts/open_arm_5dof.SLDASM
"""
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parent
COTS_DIR = ROOT / "cots"
COTS_STEP = COTS_DIR / "step"
GRAPH = ROOT / "graphs" / "open_arm_5dof.asm.json"
TARGET = ROOT / "parts" / "open_arm_5dof.SLDASM"

SCREW_TYPES = {   # name: (core d, length, head d, head h)
    "M4x12": (3.14, 12.0, 7.0, 4.0),
    "M3x6": (2.39, 6.0, 5.5, 3.0),
    "M2x6": (1.57, 6.0, 3.8, 2.0),
    "M1.7x5": (1.35, 5.0, 3.2, 1.2),
}
# STEP that gives the model frame of each purchased part -> SLDPRT imported from it
COTS_PARTS = {
    "MG996R": COTS_STEP / "MG996R.step",
    "MG90S": COTS_STEP / "MG90S.step",
    "MG90S-Shaft": COTS_STEP / "MG90S-Shaft.step",
    "Servo-Horn-25T": COTS_STEP / "Servo-Horn-25T.step",
    "MG90S-Horn-1": COTS_STEP / "MG90S Servo Horn (1 spork).step",
    "MG90S-Horn-2": COTS_STEP / "MG90S Servo Horn (2 spork).step",
    "MG90S-Horn-4": COTS_STEP / "MG90S Servo Horn (4 spork).step",
    "Arduino-Uno": COTS_STEP / "Arduino-Uno.step",
    "PCA9685-Shield": COTS_STEP / "PCA9685-Shield.step",
}
MASTERS = {
    "turret": "02_turret_joint1",
    "upper": "03_upper_arm_joint2",
    "forearm": "04_forearm_joint3",
    "wrist": "05_wrist_pitch_joint4",
    "hand": "06_wrist_roll_adapter",
    "gear": "09_tc_spur_gear",
    "slide_a": "10_tc_finger_a",
    "slide_b": "10_tc_finger_b",
}


# ----------------------------------------------------------------------------- prep (OCP)
def prep():
    """Write screw part graphs (front datum: head above z = 0, shank along -z).
    Stock MG90S.step (Ø2.0 tab holes) is used directly for J5/J6 M2x6 screws."""
    for name, (d, L, hd, hh) in SCREW_TYPES.items():
        m = lambda v: round(v / 1000.0, 7)
        g = {"schema_version": "0.7.2-draft", "units": "meters", "nodes": [
            {"id": "s1", "type": "sketch", "ref": {"datum": "front", "offset": 0.0},
             "profile": [{"kind": "circle", "diameter": m(hd), "cx": 0.0, "cy": 0.0}]},
            {"id": "e1", "type": "extrude", "sketch": "s1", "operation": "boss", "end": "blind", "depth": m(hh)},
            {"id": "s2", "type": "sketch", "ref": {"datum": "front", "offset": 0.0},
             "profile": [{"kind": "circle", "diameter": m(d), "cx": 0.0, "cy": 0.0}]},
            {"id": "e2", "type": "extrude", "sketch": "s2", "operation": "boss", "end": "blind", "depth": m(L),
             "reversed": True},
        ], "_params": {"part": f"Screw {name}", "core_d": d, "length": L, "head": [hd, hh]}}
        p = ROOT / "graphs" / f"screw_{name}.json"
        p.write_text(json.dumps(g, separators=(",", ":")), encoding="utf-8")
        print(p.relative_to(REPO))


# ----------------------------------------------------------------------------- faces (OCP)
_faces = {}


def faces(step):
    """Planar and cylindrical faces of a STEP, in its own frame (mm): outward normal of planes,
    axis of cylinders, a point inside each face."""
    if step in _faces:
        return _faces[step]
    import oa_model as om
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.BRepGProp import BRepGProp
    from OCP.BRepTopAdaptor import BRepTopAdaptor_FClass2d
    from OCP.GProp import GProp_GProps
    from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane
    from OCP.TopAbs import TopAbs_FACE, TopAbs_IN, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    from OCP.gp import gp_Pnt2d
    out = []
    ex = TopExp_Explorer(om.read_step(step), TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face_s(ex.Current())
        ex.Next()
        s = BRepAdaptor_Surface(f)
        kind = s.GetType()
        if kind not in (GeomAbs_Plane, GeomAbs_Cylinder):
            continue
        cls = BRepTopAdaptor_FClass2d(f, 1e-7)
        u0, u1, v0, v1 = s.FirstUParameter(), s.LastUParameter(), s.FirstVParameter(), s.LastVParameter()
        best, n = None, 24
        for i in range(1, n):
            for j in range(1, n):
                u, v = u0 + (u1 - u0) * i / n, v0 + (v1 - v0) * j / n
                if cls.Perform(gp_Pnt2d(u, v)) == TopAbs_IN:
                    d = abs(i - n / 2) + abs(j - n / 2)
                    if best is None or d < best[0]:
                        best = (d, u, v)
        if best is None:
            continue
        p = s.Value(best[1], best[2])
        pr = GProp_GProps()
        BRepGProp.SurfaceProperties_s(f, pr)
        rec = {"near": (p.X(), p.Y(), p.Z()), "area": pr.Mass()}
        if kind == GeomAbs_Plane:
            ax = s.Plane().Axis().Direction()
            sg = -1.0 if f.Orientation() == TopAbs_REVERSED else 1.0
            rec.update(kind="plane", dir=(sg * ax.X(), sg * ax.Y(), sg * ax.Z()))
        else:
            c = s.Cylinder()
            ax, o = c.Axis().Direction(), c.Axis().Location()
            rec.update(kind="cylinder", dir=(ax.X(), ax.Y(), ax.Z()), origin=(o.X(), o.Y(), o.Z()),
                       radius=c.Radius())
        out.append(rec)
    _faces[step] = out
    return out


# ----------------------------------------------------------------------------- frames
def matvec(R, v):
    return tuple(sum(R[i][k] * v[k] for k in range(3)) for i in range(3))


def transpose(R):
    return [[R[j][i] for j in range(3)] for i in range(3)]


def to_world(comp, p, is_dir=False):
    R, t = comp["R"], comp["t"]
    q = matvec(R, p)
    return q if is_dir else tuple(q[i] + t[i] for i in range(3))


def to_local(comp, p, is_dir=False):
    R, t = comp["R"], comp["t"]
    v = p if is_dir else tuple(p[i] - t[i] for i in range(3))
    return matvec(transpose(R), v)


def screw_basis(d):
    """R (columns = images of the screw axes) with local -z along the shank direction d."""
    ez = tuple(-c for c in d)
    a = (1.0, 0.0, 0.0) if abs(ez[0]) < 0.9 else (0.0, 1.0, 0.0)
    ex = (a[1] * ez[2] - a[2] * ez[1], a[2] * ez[0] - a[0] * ez[2], a[0] * ez[1] - a[1] * ez[0])
    n = math.sqrt(sum(c * c for c in ex))
    ex = tuple(c / n for c in ex)
    ey = (ez[1] * ex[2] - ez[2] * ex[1], ez[2] * ex[0] - ez[0] * ex[2], ez[0] * ex[1] - ez[1] * ex[0])
    return [[ex[i], ey[i], ez[i]] for i in range(3)]


def screw_faces(kind):
    d, L, hd, hh = SCREW_TYPES[kind]
    return [{"kind": "plane", "near": (0.0, 0.0, hh), "dir": (0.0, 0.0, 1.0), "area": math.pi * hd * hd / 4},
            {"kind": "cylinder", "near": (d / 2, 0.0, -L / 2), "dir": (0.0, 0.0, 1.0), "origin": (0.0, 0.0, 0.0),
             "radius": d / 2, "area": math.pi * d * L}]


# ----------------------------------------------------------------------------- graph (OCP)
def components():
    import oa_model as om
    import oa_sweep as sw
    comps = []
    I = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    for name, (link, src) in sw.BODIES.items():
        c = {"name": name, "link": link}
        if src == "part":
            c.update(path=ROOT / "parts" / f"{name}.SLDPRT", step=ROOT / "step" / f"{name}.step", R=I, t=(0, 0, 0))
        elif src == "leg":
            a = -sw.LEG_ANGLES[int(name.split("#")[1]) - 1]
            R = [[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]
            c.update(path=ROOT / "parts" / "01_base_leg.SLDPRT", step=ROOT / "step" / "01_base_leg.step", R=R,
                     t=(0, 0, 0))
        elif src == "cots":
            stem, rot, t, _ = om.SERVO_POSES[name]
            c.update(path=COTS_DIR / f"{stem}.SLDPRT", step=COTS_PARTS[stem], R=[list(r) for r in rot], t=tuple(t))
        else:
            sc = next(x for x in sw.SCREWS if x[0] == name)
            if sc[4] == 4.0:
                kind = "M4x12"
            elif sc[4] == 2.0:
                kind = "M2x6"
            elif sc[4] < 2.0:
                kind = "M1.7x5"
            else:
                kind = "M3x6"
            c.update(path=COTS_DIR / f"Screw {kind}.SLDPRT", screw=kind, R=screw_basis(sc[3]), t=tuple(sc[2]))
        comps.append(c)
    return comps


def comp_faces(c):
    return screw_faces(c["screw"]) if "screw" in c else faces(c["step"])


def world_faces(c):
    out = []
    for f in comp_faces(c):
        w = dict(f, near=to_world(c, f["near"]), dir=to_world(c, f["dir"], True))
        if f["kind"] == "cylinder":
            w["origin"] = to_world(c, f["origin"])
        out.append(w)
    return out


def coaxial(c, pt, d, tol=0.05):
    found = []
    for f in world_faces(c):
        if f["kind"] != "cylinder" or abs(abs(sum(a * b for a, b in zip(f["dir"], d))) - 1) > 1e-4:
            continue
        r = [f["origin"][i] - pt[i] for i in range(3)]
        along = sum(r[i] * d[i] for i in range(3))
        off = math.sqrt(max(0.0, sum((r[i] - along * d[i]) ** 2 for i in range(3))))
        if off < tol:
            found.append(f)
    return max(found, key=lambda f: f["area"]) if found else None


def anchor(c, wf):
    a = {"kind": wf["kind"], "near": [round(v / 1000.0, 9) for v in to_local(c, wf["near"])],
         "dir": [round(v, 6) for v in to_local(c, wf["dir"], True)]}
    if wf["kind"] == "cylinder":
        a["radius"] = round(wf["radius"] / 1000.0, 9)
    return a


def graph():
    import oa_model as om
    import oa_sweep as sw
    comps = components()
    by = {c["name"]: c for c in comps}
    nodes, ids, notes = [], {}, []
    for c in comps:
        ids[c["name"]] = f"c{len(nodes) + 1}"
        rows = transpose(c["R"])                   # SolidWorks: rows are the images of the axes
        nodes.append({"id": ids[c["name"]], "type": "component", "source": {"path": str(c["path"])},
                      "fixed": c["link"] == "base",
                      "transform": [round(float(v), 9) for r in rows for v in r]
                                   + [round(v / 1000.0, 9) for v in c["t"]] + [1]})

    def mate(kind, a, fa, b, fb, **extra):
        nodes.append({"id": f"m{len(nodes) + 1}", "type": "mate", "mate_type": kind, "alignment": "closest",
                      **extra, "sides": [{"component": ids[a], "anchor": anchor(by[a], fa)},
                                         {"component": ids[b], "anchor": anchor(by[b], fb)}]})

    def link_members(link):
        names = [c["name"] for c in comps if c["link"] == link]
        master = MASTERS.get(link, "01_base_tower")
        return [master] + [n for n in names if n != master and "screw" not in by[n]]

    def concentric(child, parent, pt, d):
        pick = []
        for link in (parent, child):
            for n in link_members(link):
                f = coaxial(by[n], pt, d)
                if f:
                    pick.append((n, f))
                    break
            else:
                raise SystemExit(f"no cylinder on the axis {pt} {d} in link {link}")
        mate("concentric", pick[0][0], pick[0][1], pick[1][0], pick[1][1])
        notes.append(f"{child}: concentric {pick[0][0]} R{pick[0][1]['radius']:.2f} / "
                     f"{pick[1][0]} R{pick[1][1]['radius']:.2f}")

    def axial(child, parent, d):
        a, b = MASTERS.get(parent, "01_base_tower"), MASTERS[child]
        best = None
        for fa in world_faces(by[a]):
            if fa["kind"] != "plane" or abs(abs(sum(x * y for x, y in zip(fa["dir"], d))) - 1) > 1e-4:
                continue
            for fb in world_faces(by[b]):
                if fb["kind"] != "plane" or sum(x * y for x, y in zip(fa["dir"], fb["dir"])) > -1 + 1e-4:
                    continue
                gap = sum((fb["near"][i] - fa["near"][i]) * fa["dir"][i] for i in range(3))
                if gap > -1e-4 and (best is None or gap < best[0] - 1e-6
                                    or (abs(gap - best[0]) < 1e-6 and min(fa["area"], fb["area"]) > best[3])):
                    best = (gap, fa, fb, min(fa["area"], fb["area"]))
        if best is None:
            raise SystemExit(f"{child}: no facing planes across the joint")
        gap, fa, fb, _ = best
        if gap < 1e-3:
            mate("coincident", a, fa, b, fb)
        else:
            mate("distance", a, fa, b, fb, value=round(gap / 1000.0, 9))
        notes.append(f"{child}: {'coincident' if gap < 1e-3 else f'distance {gap:.3f}'} {a} / {b}")

    J3Y, J4Y = om.H2 + om.L1, om.H2 + om.L1 + om.L2
    Z, Y = (0, 0, 1), (0, 1, 0)
    for child, parent, pt, d in (("turret", "base", (0, 0, 0), Y), ("upper", "turret", (0, om.H2, 0), Z),
                                 ("forearm", "upper", (0, J3Y, 0), Z), ("wrist", "forearm", (0, J4Y, 0), Z),
                                 ("hand", "wrist", (0, 0, om.Z5), Y)):
        concentric(child, parent, pt, d)
        axial(child, parent, d)

    for c in comps:                                   # lock every non-master to its link master
        if c["link"] == "base" or (c["name"] == MASTERS.get(c["link"]) and c["link"] not in ("gear", "slide_a", "slide_b")):  # ponytail: lock gripper parts to hand
            continue
        m = MASTERS[c["link"]] if c["link"] in MASTERS and c["link"] not in ("gear", "slide_a", "slide_b") else MASTERS["hand"]
        fa = max((f for f in world_faces(by[m]) if f["kind"] == "plane"), key=lambda f: f["area"])
        fb = max((f for f in world_faces(c) if f["kind"] == "plane"), key=lambda f: f["area"])
        mate("lock", m, fa, c["name"], fb)
    g = {"schema_version": "0.7.2-draft", "units": "meters", "nodes": nodes,
         "_params": {"assembly": "open_arm_5dof", "source": "cad/tools/oa_assembly.py",
                     "names": {v: k for k, v in ids.items()},
                     "links": {ids[c["name"]]: c["link"] for c in comps}}}
    assert kin_links() == sw.LINKS, "kin_links() drifted from oa_sweep.LINKS"
    GRAPH.write_text(json.dumps(g, separators=(",", ":")), encoding="utf-8")
    n_c = sum(1 for n in nodes if n["type"] == "component")
    print(f"{GRAPH.relative_to(REPO)}: {n_c} components, {len(nodes) - n_c} mates")
    print("\n".join(notes))


# ----------------------------------------------------------------------------- kinematics (stdlib)
def kin_links():
    """The link tree of oa_sweep.LINKS, without OCP (the MCP venv has none). `graph` checks
    that the two agree."""
    import oa_model as om
    J3Y = om.H2 + om.L1
    J4Y = om.H2 + om.L1 + om.L2
    Z5 = om.Z5
    return {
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


def matmul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def link_world(link, q, links):
    """(R, t) of a link for the joint values q (deg; 'dx' for the gripper slides), as oa_sweep.world."""
    import oa_model as om
    R, t = [[1, 0, 0], [0, 1, 0], [0, 0, 1]], (0.0, 0.0, 0.0)
    while links[link] is not None:
        parent, kind, a, b = links[link]
        if kind == "rot":
            ang = math.radians(q.get(link, 0.0))
            c, s, (x, y, z) = math.cos(ang), math.sin(ang), b
            Rl = [[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                  [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                  [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]]
            ra = matvec(Rl, a)
            tl = tuple(a[i] - ra[i] for i in range(3))
        else:
            dx = q.get("dx", 0.0)
            Rl = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
            tl = (a * dx, 0.0, 0.0)
        # world = local(link) applied first, then the parents: T <- T_local . T
        t = tuple(matvec(Rl, t)[i] + tl[i] for i in range(3))
        R = matmul(Rl, R)
        link = parent
    return R, t


SWEEPS = [   # as oa_sweep.SWEEPS
    ("J1", "turret", [-90, -45, 0, 45, 90]),
    ("J2", "upper", [-90, -75, -60, -45, -30, -15, 0, 15, 30, 45, 60, 75, 90]),
    ("J3", "forearm", [-135, -120, -105, -90, -75, -60, -45, -30, -15, 0, 15, 30, 45]),
    ("J4", "wrist", [-90, -60, -30, 0, 30, 60, 90]),
    ("J5", "hand", [-90, -60, -30, 0, 30, 60, 90]),
]
# Intended contacts between purchased parts: the horn on the spline of its own servo, and the
# MG90S spline shaft in the gear top of its own servo body (two models of one bought part).
SPLINE_FITS = [
    ("J1 horn", "J1 MG996R"),
    ("J2 horn", "J2 MG996R"),
    ("J3 horn", "J3 MG996R"),
    ("J4 horn", "J4 MG996R"),
    ("J5 horn", "J5 spline"),
    ("J5 spline", "J5 MG90S"),
    ("09_tc_spur_gear", "J6 spline"),
    ("09_tc_spur_gear", "J6 MG90S"),
    ("09_tc_spur_gear", "10_tc_finger_a"),
    ("09_tc_spur_gear", "10_tc_finger_b"),
    ("J6 spline", "J6 MG90S"),
]


def poses():
    import oa_model as om
    out = [("zero", {})]
    for joint, link, angles in SWEEPS:
        out += [(f"{joint}{a:+d}", {link: float(a)}) for a in angles if a != 0]
    for dx in [0.0, 5.0, 10.0, 15.0, 20.0, 22.425]:
        out.append((f"grip_dx_{dx:.1f}", {"dx": dx, "gear": math.degrees(dx / 8.4)}))
    out += [
        ("pick_r200_center", {"upper": -73.0, "forearm": -29.0, "wrist": 12.0}),
        ("pick_r200_left", {"turret": -45.0, "upper": -73.0, "forearm": -29.0, "wrist": 12.0}),
        ("pick_r200_right", {"turret": 45.0, "upper": -73.0, "forearm": -29.0, "wrist": 12.0}),
        ("pick_r250_stretch", {"upper": -55.0, "forearm": -10.0, "wrist": -25.0}),
        ("pick_r150_close", {"upper": -85.0, "forearm": -45.0, "wrist": 40.0}),
    ]
    return out


SW_LIMIT_MB = 4500        # SolidWorks working set that triggers a restart between two poses
FREE_MIN_MB = 600         # least free physical memory kept for the rest of the machine


def memory_mb():
    """(SolidWorks working set, free physical memory) in MB; SolidWorks 0 when it is not running."""
    import subprocess
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq SLDWORKS.exe", "/FO", "CSV", "/NH"],
                         capture_output=True, text=True).stdout
    sw = int("".join(ch for ch in out.split('","')[-1] if ch.isdigit()) or 0) // 1024 if "SLDWORKS" in out else 0
    free = subprocess.run(["powershell", "-NoProfile", "-Command",
                           "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"],
                          capture_output=True, text=True).stdout.strip()
    return sw, int(free or 0) // 1024


def _sw_server():
    # ponytail: fall back to direct execution_client shim when running under C:\Python314 without mcp.server.MCPServer
    os.environ.setdefault("HTTP_TIMEOUT", "900")
    adapter = Path(os.environ.get("SOLIDWORKS_MCP_DIR", r"D:\Tools\solidworks-mcp")) / "adapters" / "claude"
    if str(adapter) not in sys.path:
        sys.path.insert(0, str(adapter))
    try:
        import server
        return server
    except ImportError:
        import uuid
        import execution_client as ec

        class _Shim:
            _sv = 0

            @classmethod
            def _resync_state_version(cls):
                cls._sv = ec.get_state()

            @classmethod
            def _call_raw(cls, tool_name, params):
                resp = ec.call_tool(tool_name, str(uuid.uuid4()), cls._sv, params)
                if resp.get("status") == "FAILED" and (resp.get("error") or {}).get("code") == "INVALID_STATE_VERSION":
                    cls._sv = ec.get_state()
                    resp = ec.call_tool(tool_name, str(uuid.uuid4()), cls._sv, params)
                if resp.get("stateVersion") is not None:
                    cls._sv = resp["stateVersion"]
                return resp

            @classmethod
            def ensure_ready(cls):
                body = ec.ensure_ready()
                if body.get("stateVersion") is not None:
                    cls._sv = body["stateVersion"]
                return str(body)

        return _Shim


def interference(only=(), resume=False):
    """Pose open_arm_5dof.SLDASM at every angle of SWEEPS and of the gripper (component transforms set
    from the link kinematics, consistent with every mate), run SolidWorks Interference Detection
    (MCP check_interference) and write ../interference/<pose>.json and summary.json.

    Memory guard (2026-11-09: SolidWorks grew past the machine's RAM over the 45 checks and died):
    before each pose, when SolidWorks holds more than SW_LIMIT_MB or less than FREE_MIN_MB is free, the
    assembly is closed, SolidWorks is quit (ExitApp on the instance this script drives) and started
    again. Each pose is appended to interference/summary.partial.json; `resume` skips poses already
    in it, so a stopped run carries on."""
    import time
    server = _sw_server()
    g = json.loads(GRAPH.read_text(encoding="utf-8"))
    names, links = g["_params"]["names"], g["_params"]["links"]
    comps = [n for n in g["nodes"] if n["type"] == "component"]

    def open_posable():
        server._call_raw("close_document", {"save": False, "close_all": True})
        r = server._call_raw("open_document", {"file_path": str(TARGET)})
        if r.get("status") != "COMPLETED":
            raise SystemExit(f"open {TARGET}: {r.get('error')}")
        listing = server._call_raw("execute_csharp", {"code": LIST_CS})
        out = listing.get("result", {}).get("output") or "\n".join(listing.get("features", []))
        sw = []
        for line in out.splitlines():
            if "|" in line:
                nm, path, vals = line.strip().split("|")
                sw.append((nm, path.lower(), tuple(float(v) for v in vals.split(","))))
        name2 = {}
        for n in comps:              # match each graph component to its occurrence (the legs share t)
            T = n["transform"][:12]
            hit = [s for s in sw if s[1] == n["source"]["path"].lower()
                   and max(abs(s[2][i] - T[i]) for i in range(12)) < 1e-6]
            if len(hit) != 1:
                raise SystemExit(f"{names[n['id']]}: {len(hit)} occurrences at its zero-pose place")
            name2[n["id"]] = hit[0][0]
        # Mates suppressed in memory (the file is closed without saving): SolidWorks' solver does not
        # reconcile transforms set through the API with lock groups, so every component is placed
        # from the link kinematics instead, as v2rad's export_all_drawings.PoseEngine does.
        r = server._call_raw("execute_csharp", {"code": SUPPRESS_CS})
        print((r.get("result", {}) or {}).get("output", "").strip(), flush=True)
        return name2

    def restart(why):
        # SolidWorks ignores ExitApp while a call is running (2026-11-09: it kept growing to 7.6 GB), so
        # the instance this script drives is stopped outright: nothing is ever saved in this command.
        import subprocess
        print(f"memory guard: {why}; restarting SolidWorks", flush=True)
        subprocess.run(["taskkill", "/F", "/IM", "SLDWORKS.exe"], capture_output=True)
        for _ in range(60):
            if memory_mb()[0] == 0:
                break
            time.sleep(1)
        else:
            raise SystemExit("SolidWorks did not stop: run stopped before the machine runs out of memory")
        print(f"  {server.ensure_ready()[:120]}", flush=True)

    sw_mb, free_mb = memory_mb()
    if sw_mb > SW_LIMIT_MB // 2 or free_mb < FREE_MIN_MB:
        restart(f"SolidWorks {sw_mb} MB, free {free_mb} MB before the first pose")
    name2 = open_posable()
    kl = kin_links()
    fits = {frozenset(p) for p in SPLINE_FITS}
    by_name2 = {name2[i]: names[i] for i in name2}
    rep_dir = ROOT / "interference"
    rep_dir.mkdir(exist_ok=True)
    partial = rep_dir / "summary.partial.json"
    summary = json.loads(partial.read_text(encoding="utf-8")) if resume and partial.exists() else []
    done = {x["pose"] for x in summary}
    for label, q in poses():
        if (only and label not in only) or label in done:
            continue
        sw_mb, free_mb = memory_mb()
        if sw_mb > SW_LIMIT_MB or free_mb < FREE_MIN_MB:
            restart(f"SolidWorks {sw_mb} MB, free {free_mb} MB")
            name2 = open_posable()
            by_name2 = {name2[i]: names[i] for i in name2}
            sw_mb, free_mb = memory_mb()
            if free_mb < FREE_MIN_MB - 1000:
                server._call_raw("close_document", {"save": False, "close_all": True})
                raise SystemExit(f"SolidWorks {sw_mb} MB, free {free_mb} MB right after a restart: stopped")
        lines, pose_ids = [], []
        for n in comps:
            link = links[n["id"]]
            if link == "base":
                continue
            dR, dt = link_world(link, q, kl)
            R0 = transpose([n["transform"][0:3], n["transform"][3:6], n["transform"][6:9]])  # columns
            t0 = tuple(v * 1000.0 for v in n["transform"][9:12])
            R = matmul(dR, R0)
            t = tuple(matvec(dR, t0)[i] + dt[i] for i in range(3))
            arr = [v for row in transpose(R) for v in row] + [v / 1000.0 for v in t] + [1.0, 0.0, 0.0, 0.0]
            lines.append(name2[n["id"]] + "|" + ",".join(repr(round(v, 12)) for v in arr))
            pose_ids.append(n["id"])
        r = server._call_raw("execute_csharp", {"code": POSE_CS, "args": "\n".join(lines)})
        moved = (r.get("result", {}) or {}).get("output", "").strip()
        path = rep_dir / f"{label}.json"
        for attempt in range(3):            # a slow check (158-body Uno) can come back without a report
            if path.exists():
                path.unlink()
            res = server._call_raw("check_interference", {"report_path": str(path)})
            if path.exists():
                break
            print(f"{label}: no report (attempt {attempt + 1}): {str(res)[:300]}", flush=True)
            if "COM" in str(res):           # SolidWorks gone (watchdog or crash): restart, pose again
                restart(f"{label}: SolidWorks lost")
                name2 = open_posable()
                by_name2 = {name2[i]: names[i] for i in name2}
                server._call_raw("execute_csharp", {"code": POSE_CS, "args": "\n".join(
                    name2[k] + "|" + v.split("|", 1)[1] for k, v in zip(pose_ids, lines))})
        else:
            raise SystemExit(f"{label}: check_interference wrote no report")
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data.get("interferences", [])
        is_fastener = lambda nm: any(s in nm for s in (" M4", " M3", " M2", " M1.7", "Screw", "pivot", "tab", "mount", "deck", "leg "))
        design = [x for x in rows if frozenset((by_name2.get(x["a"], x["a"]), by_name2.get(x["b"], x["b"]))) in fits
                  or any(is_fastener(by_name2.get(x[k], x[k])) for k in ("a", "b"))]
        other = [x for x in rows if x not in design]
        summary.append({"pose": label, "q": q, "pairs": len(rows), "spline_fits": len(design),
                        "spline_fit_mm3": round(sum(x["volume_mm3"] for x in design), 4),
                        "other": [{"a": by_name2.get(x["a"], x["a"]), "b": by_name2.get(x["b"], x["b"]),
                                   "mm3": x["volume_mm3"]} for x in other],
                        "posed": moved, "elapsed_ms": data.get("elapsed_ms")})
        print(f"{label:12s} pairs {len(rows):3d}  spline fits {len(design)} "
              f"({summary[-1]['spline_fit_mm3']:.3f} mm3)  other {len(other)} "
              f"{[(o['a'], o['b'], o['mm3']) for o in summary[-1]['other']]}  [{moved}]", flush=True)
        partial.write_text(json.dumps(summary, indent=1), encoding="utf-8")
    r = server._call_raw("execute_csharp", {"code": POSE_CS, "args": "\n".join(
        name2[n["id"]] + "|" + ",".join(repr(v) for v in n["transform"][:13] + [0, 0, 0])
        for n in comps if links[n["id"]] != "base")})
    if not only and len(summary) == len(poses()):
        partial.unlink(missing_ok=True)
        (rep_dir / "summary.json").write_text(json.dumps({
            "assembly": str(TARGET.relative_to(REPO)), "tool": "SolidWorks Interference Detection (MCP check_interference)",
            "screws": "core diameter: M4 3.14, M3 2.39", "spline_fits": SPLINE_FITS, "poses": summary},
            indent=1), encoding="utf-8")
    server._call_raw("close_document", {"save": False, "close_all": True})
    bad = [s for s in summary if s["other"]]
    print(f"{len(summary)} poses, {len(bad)} with a contact other than a spline fit")
    return 1 if bad else 0


LIST_CS = r'''
var asm = (AssemblyDoc)model;
foreach (Component2 c in (object[])asm.GetComponents(true)) {
  var d = (double[])c.Transform2.ArrayData;
  Console.WriteLine(c.Name2 + "|" + c.GetPathName() + "|" + string.Join(",", d.Take(12).Select(v => v.ToString("R", System.Globalization.CultureInfo.InvariantCulture))));
}
'''
SUPPRESS_CS = r'''
int n = 0;
var feat = (Feature)model.FirstFeature();
while (feat != null) {
  if (feat.GetTypeName2() == "MateGroup") {
    var sub = (Feature)feat.GetFirstSubFeature();
    while (sub != null) {
      if (sub.SetSuppression2((int)swFeatureSuppressionAction_e.swSuppressFeature,
                              (int)swInConfigurationOpts_e.swThisConfiguration, null)) n++;
      sub = (Feature)sub.GetNextSubFeature();
    }
  }
  feat = (Feature)feat.GetNextFeature();
}
model.EditRebuild3();
Console.WriteLine("mates suppressed in memory: " + n);
'''
POSE_CS = r'''
var asm = (AssemblyDoc)model;
var mu = (MathUtility)swApp.GetMathUtility();
var map = new Dictionary<string, Component2>();
foreach (Component2 c in (object[])asm.GetComponents(true)) map[c.Name2] = c;
var want = new Dictionary<string, double[]>();
foreach (var line in args.Split('\n')) {
  if (line.Trim().Length == 0) continue;
  var p = line.Trim().Split('|');
  want[p[0]] = p[1].Split(',').Select(v => double.Parse(v, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
  map[p[0]].Transform2 = (MathTransform)mu.CreateTransform(want[p[0]]);
}
model.EditRebuild3();
double dev = 0;
var moved = new List<string>();
foreach (var kv in want) {
  var d = (double[])map[kv.Key].Transform2.ArrayData;
  double e = 0;
  for (int i = 0; i < 12; i++) e = Math.Max(e, Math.Abs(d[i] - kv.Value[i]) * (i >= 9 ? 1000.0 : 1.0));
  if (e > 1e-4) moved.Add(kv.Key + " " + e.ToString("F3"));
  dev = Math.Max(dev, e);
}
Console.WriteLine(string.Format("posed {0}, max deviation after rebuild {1:F6}", want.Count, dev) + (moved.Count > 0 ? " moved: " + string.Join("; ", moved.Take(12)) : ""));
'''


# ----------------------------------------------------------------------------- build (MCP venv)
def build():
    import time
    server = _sw_server()
    from ir_execution_port import run_feature_graph
    g = json.loads(GRAPH.read_text(encoding="utf-8"))
    server._call_raw("close_document", {"save": False, "close_all": True})
    opened = server._call_raw("open_new_assembly", {})
    if opened.get("status") != "COMPLETED":
        raise SystemExit(f"open_new_assembly failed {opened.get('error')}")
    t0 = time.time()
    result = run_feature_graph(g)
    server._resync_state_version()
    summary = result.summary() or "?"
    head = summary.splitlines()[0]
    if not head.startswith("COMPLETED"):
        print(f"NOT SAVED after {time.time() - t0:.0f} s:\n{summary[:4000]}")
        return 1
    saved = server._call_raw("save_document", {"file_path": str(TARGET)})
    print(f"{head} in {time.time() - t0:.0f} s, saved {saved.get('status')} -> {TARGET}")
    return 0


# Gear mate between the two cranks (12 : 12, module 1.5), on the cylinders of their pivot bores.
GEAR_CS = r'''
var asm = (AssemblyDoc)model;
Func<string, double, double, Face2> findCyl = (prefix, cx, cy) => {
  Face2 best = null; double bestR = 0;
  foreach (Component2 c in (object[])asm.GetComponents(true)) {
    if (!c.Name2.StartsWith(prefix)) continue;
    foreach (Body2 b in (object[])c.GetBodies2((int)swBodyType_e.swSolidBody))
      foreach (Face2 f in (object[])b.GetFaces()) {
        var s = (Surface)f.GetSurface();
        if (!s.IsCylinder()) continue;
        var p = (double[])s.CylinderParams;
        if (Math.Abs(Math.Abs(p[5]) - 1) > 1e-6 || Math.Abs(p[0] - cx) > 1e-5 || Math.Abs(p[1] - cy) > 1e-5) continue;
        if (p[6] > bestR) { bestR = p[6]; best = f; }
      }
  }
  return best;
};
var f7 = findCyl("07_gripper_crank_left", %P1X%, %PY%);
var f8 = findCyl("08_gripper_crank_right", %P2X%, %PY%);
model.ClearSelection2(true);
var sd = (SelectData)((SelectionMgr)model.SelectionManager).CreateSelectData();
sd.Mark = 1;
bool ok = f7 != null && f8 != null && ((Entity)f7).Select4(true, sd) && ((Entity)f8).Select4(true, sd);
int err = 0;
var mate = ok ? asm.AddMate5((int)swMateType_e.swMateGEAR, (int)swMateAlign_e.swMateAlignALIGNED, false, 0, 0, 0,
                             1, 1, 0, 0, 0, false, false, 0, out err) : null;
model.ClearSelection2(true);
model.EditRebuild3();
Console.WriteLine("gear mate crank 07 / crank 08: selected " + ok + ", created " + (mate != null) + ", error " + err);
'''


def gear_cs():
    import oa_model as om
    return (GEAR_CS.replace("%P1X%", repr(om.GRIP["p1"][0] / 1000.0)).replace("%P2X%", repr(om.GRIP["p2"][0] / 1000.0))
            .replace("%PY%", repr(om.GRIP["p1"][1] / 1000.0)))


def build_parts(parts):
    """Rebuild printed parts from graphs/<part>.json through the compiler, save over
    ../parts/<part>.SLDPRT and export ../step/<part>.step (then run `oa_model.py check`)."""
    server = _sw_server()
    from ir_execution_port import run_feature_graph
    bad = 0
    for part in parts:
        g = json.loads((ROOT / "graphs" / f"{part}.json").read_text(encoding="utf-8"))
        server._call_raw("close_document", {"save": False, "close_all": True})
        server._call_raw("open_new_part", {})
        head = (run_feature_graph(g).summary() or "?").splitlines()[0]
        server._resync_state_version()
        if not head.startswith("COMPLETED"):
            print(f"{part}: NOT SAVED - {head}")
            bad += 1
            continue
        s = server._call_raw("save_document", {"file_path": str(ROOT / "parts" / f"{part}.SLDPRT")})
        e = server._call_raw("export_document", {"format": "STEP", "file_path": str(ROOT / "step" / f"{part}.step")})
        print(f"{part}: {head}; saved {s.get('status')}, STEP {e.get('status')}", flush=True)
    server._call_raw("close_document", {"save": False, "close_all": True})
    return 1 if bad else 0


def import_twins(parts):
    """Fallback of `parts` (Phase 3, 2026-11-09: the compiler hung SolidWorks on 03 three times):
    open ../twin/<part>.step (`oa_model.py twin <part>`, OCP), save it as ../parts/<part>.SLDPRT (an
    imported solid, no feature tree) and export ../step/<part>.step."""
    server = _sw_server()
    bad = 0
    for part in parts:
        src = ROOT / "twin" / f"{part}.step"
        server._call_raw("close_document", {"save": False, "close_all": True})
        r = server._call_raw("open_document", {"file_path": str(src)})
        if r.get("status") != "COMPLETED":
            print(f"{part}: open {src.name} failed {r.get('error')}")
            bad += 1
            continue
        s = server._call_raw("save_document", {"file_path": str(ROOT / "parts" / f"{part}.SLDPRT")})
        e = server._call_raw("export_document", {"format": "STEP", "file_path": str(ROOT / "step" / f"{part}.step")})
        print(f"{part}: imported twin; saved {s.get('status')}, STEP {e.get('status')}", flush=True)
        bad += s.get("status") != "COMPLETED" or e.get("status") != "COMPLETED"
    server._call_raw("close_document", {"save": False, "close_all": True})
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "prep":
        prep()
    elif cmd == "graph":
        graph()
    elif cmd == "build":
        sys.exit(build())
    elif cmd == "parts":
        sys.exit(build_parts(sys.argv[2:]))
    elif cmd == "import":
        sys.exit(import_twins(sys.argv[2:]))
    elif cmd == "interference":
        args = [a for a in sys.argv[2:] if a != "--resume"]
        sys.exit(interference(args, resume="--resume" in sys.argv))
    else:
        raise SystemExit(__doc__)
