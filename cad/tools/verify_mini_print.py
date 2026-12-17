"""Quality gate on the actual ZIP bytes. No automatic repair or removal of faces."""

import io
import json
import zipfile
from hashlib import sha256

import fcl
import generate_mini_model as g
import generate_shape_sorter as shapes
import numpy as np
import trimesh as tm
from meshlib import mrmeshnumpy as mn
from meshlib import mrmeshpy as mr


def mrmesh(m):
    return mn.meshFromFacesVerts(m.faces.astype("int32"), m.vertices.astype("float32"))


def bvh(m):
    model = fcl.BVHModel()
    model.beginModel(len(m.faces), len(m.vertices))
    model.addSubModel(np.asarray(m.vertices), np.asarray(m.faces, dtype=np.int32))
    model.endModel()
    return fcl.CollisionObject(model)


def inspect(data):
    m = tm.load_mesh(io.BytesIO(data), file_type="stl", process=False)
    if not np.isfinite(m.vertices).all():
        raise ValueError("Non-finite input")
    m.merge_vertices(digits_vertex=10)
    a = mrmesh(m)
    metrics = {
        "sha256": sha256(data).hexdigest(),
        "faces": len(m.faces),
        "size_mm": m.extents.round(4).tolist(),
        "volume_mm3": round(float(m.volume), 3),
        "watertight": bool(m.is_watertight),
        "volume": bool(m.is_volume),
        "shells": len(m.split(only_watertight=False, repair=False)),
        "euler": int(m.euler_number),
        "degenerate": int((~m.nondegenerate_faces(height=1e-6)).sum()),
        "duplicate": int((~m.unique_faces()).sum()),
        "bad_edges": int((np.bincount(m.edges_unique_inverse) != 2).sum()),
        "self_intersections": len(
            mr.findSelfCollidingTriangles(a, touchIsIntersection=True)
        ),
    }
    if (
        not m.is_volume
        or not m.is_watertight
        or not m.is_winding_consistent
        or metrics["shells"] != 1
        or metrics["euler"] != 2
        or m.body_count != 1
        or a.topology.numValidFaces() != len(m.faces)
        or a.topology.numValidVerts() != len(m.vertices)
        or any(
            metrics[k]
            for k in ("degenerate", "duplicate", "bad_edges", "self_intersections")
        )
    ):
        raise ValueError(metrics)
    return metrics, m


def verify(data):
    metrics, meshes = {}, {}
    for name, payload in data.items():
        if name.endswith(".stl"):
            metrics[name], meshes[name] = inspect(payload)
    tray = bvh(meshes["shapes/shape_sorter_tray.stl"])
    for x, block in zip(shapes.XS, shapes.NAMES):
        name = "shapes/" + block + ".stl"
        m = meshes[name]
        # Raise 1 mm off the bottom, so the nearest surface must be the wall.
        obj = bvh(m.copy().apply_translation([x, 0, shapes.FLOOR + 1]))
        d = fcl.distance(tray, obj, fcl.DistanceRequest(), fcl.DistanceResult())
        if not np.isclose(d, shapes.CLEARANCE, atol=1e-4):
            raise ValueError((name, d))
        metric = metrics[name]
        metric["side_mm"] = round(d, 5)
        pts = np.unique(m.vertices[:, :2], axis=0)
        metric["max_width_mm"] = round(
            float(np.linalg.norm(pts[:, None] - pts, axis=2).max()), 5
        )
        if metric["max_width_mm"] >= g.KIN["gripper_gap_mm"][1]:
            raise ValueError(name)
    return metrics


def package():
    data = {
        "shapes/" + n + ".stl": (g.STL_DIR / (n + ".stl")).read_bytes()
        for n in ("shape_sorter_tray", *shapes.NAMES)
    }
    data.update(
        {
            "mini_model/" + n + ".stl": (g.MINI_DIR / (n + ".stl")).read_bytes()
            for n in (*g.NAMES, g.RISER)
        }
    )
    data["PRINT_README.txt"] = (g.ROOT / "tools" / "mini_print_readme.txt").read_bytes()
    path = g.ZIP_PATH
    tmp = path.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp, "w") as z:
        for n, payload in data.items():
            z.writestr(zipfile.ZipInfo(n), payload, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(tmp) as z:
        if z.testzip() or z.namelist() != list(data) or len(data) != 14:
            raise ValueError("ZIP contents")
        contents = {n: z.read(n) for n in z.namelist()}
        if contents != data:
            raise ValueError("ZIP byte mismatch")
        metrics = verify(contents)
    for n, payload in contents.items():
        dest = path.with_suffix("") / n
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(payload)
    tmp.replace(path)
    report = {"archive_sha256": sha256(path.read_bytes()).hexdigest(), "files": metrics}
    (g.MINI_DIR / "print_verification.json").write_text(json.dumps(report, indent=2))
    print(path, report["archive_sha256"])
