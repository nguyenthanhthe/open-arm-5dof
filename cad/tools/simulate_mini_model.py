"""Run from tools with Python 3.12. Rebuild, check the STL round trip, then replace ZIP."""

import csv
import itertools
import json
from collections import defaultdict

import fcl
import generate_mini_model as g
import generate_shape_sorter as shapes
import numpy as np
import trimesh as tm
from meshlib import mrmeshpy as mr
from trimesh.transformations import rotation_matrix, translation_matrix
from verify_mini_print import bvh, mrmesh, package
from verify_mini_range import full_range

OUT = g.MINI_DIR
LIMITS = [g.KIN["joint_limits_deg"][f"J{i}"] for i in range(1, 6)] + [[0, 180]]
HOME = (0, 0, 0, 0, 0, 90)
GRASP = 180 * 21.5 / g.KIN["gripper_gap_mm"][1]
POSES = {
    "01_home": HOME,
    "02_open": (-35, -30, -45, -15, -10, 180),
    "03_reach": (-35, -55, -65, -35, -10, 180),
    "04_grasp": (-35, -55, -65, -35, -10, GRASP),
    "05_lift": (-35, -35, -50, -20, -10, GRASP),
    "06_transfer": (35, -35, -50, -20, 10, GRASP),
    "07_lower": (35, -55, -65, -35, 10, GRASP),
    "08_release": (35, -55, -65, -35, 10, 180),
    "09_retreat": (35, -30, -45, -15, 10, 180),
    "10_return": HOME,
}


def tr(x=0, y=0, z=0):
    return translation_matrix((x, y, z))


def rot(angle, axis=(0, 0, 1)):
    return rotation_matrix(np.deg2rad(angle), axis)


def fk(q):
    # Terminal board along local -Y, key along -X. World Z up, shoulder zero upright.
    a, b, c, d, e, f = q
    fixed, moving = {}, {"L0": np.eye(4)}

    def joint(i, seat, angle):
        fixed[f"P{i}"] = seat
        moving[f"S{i}"] = seat @ rot(angle)
        moving[f"L{i}"] = moving[f"S{i}"] @ tr(z=g.HUB_START)
        return moving[f"L{i}"]

    turret = joint(1, tr(z=g.BASE_Z), a)
    upper = joint(
        2, turret @ tr(0, g.SHOULDER_Y, g.SHOULDER_Z) @ rot(90, (1, 0, 0)), 90 + b
    )
    fore = joint(3, upper @ tr(g.L1, 0, g.OFFSET), c)
    wrist = joint(4, fore @ tr(g.L2, 0, g.OFFSET), d)
    grip = joint(5, wrist @ tr(g.ROLL_X, 0, g.ROLL_Z) @ rot(90, (0, 1, 0)), 180 + e)
    joint(6, grip @ tr(g.L4, 0, g.OFFSET), f - 90)
    return moving | fixed


def load_parts():
    parts = {f"L{i}": tm.load_mesh(OUT / (n + ".stl")) for i, n in enumerate(g.NAMES)}
    body, shaft = g.hardware()
    for i in range(1, 7):
        parts[f"P{i}"], parts[f"S{i}"] = body, shaft
    return parts


def scene(parts, tfs):
    out = tm.Scene()
    for name, m in parts.items():
        part = m.copy()
        color = {"P": [100, 121, 139], "S": [241, 190, 74]}.get(
            name[0], ([52, 65, 78] if name in ("L0", "L3", "L5") else [235, 116, 42])
        )
        part.visual.face_colors = color + [255]
        matrix = tfs[name].copy()
        matrix[:3, 3] /= 1000
        out.add_geometry(
            part.apply_scale(0.001),
            node_name=name,
            geom_name=name,
            transform=rot(-90, (1, 0, 0)) @ matrix,
        )
    return out


def group(k):
    return int(k[1]) - int(k.startswith("P"))


def ordered(a, b):
    return tuple(sorted((a, b), key=lambda k: (group(k), k)))


# Only these interfaces touch. Check the actual intersected volume separately.
MATES = {}
for j in range(1, 7):
    MATES[ordered(f"L{j - 1}", f"P{j}")] = "seat"
    MATES[ordered(f"P{j}", f"S{j}")] = "bearing"
    MATES[ordered(f"S{j}", f"L{j}")] = "press"


def check_mates(parts):
    t = fk(HOME)
    result = {}
    for (a, b), kind in MATES.items():
        relative = np.linalg.inv(t[a]) @ t[b]
        relative = relative.round(9)
        second = parts[b].copy().apply_transform(relative)
        overlap = tm.boolean.intersection([parts[a], second], engine="manifold")
        volume = float(abs(overlap.volume))
        if kind == "press":
            # Only the intended interference annulus can penetrate. Check a
            # relieved shaft too, to reject bottoming or a blocked socket.
            if not 10 < volume < 14:
                raise ValueError((a, b, volume))
            core = g.mesh(g.disk(2.91, g.THREAD_END, g.TIP)).apply_transform(relative)
            if (
                tm.boolean.intersection([parts[a], core], engine="manifold").volume
                > 0.001
            ):
                raise ValueError("Blocked bore")
        elif volume > 0.001:
            raise ValueError((a, b, volume))
        result[a + "-" + b] = round(volume, 5)
    return result


class Checker:
    def __init__(self, parts):
        self.parts = parts
        self.objects = {k: bvh(m) for k, m in parts.items()}
        self.closed = {k: mrmesh(m) for k, m in parts.items()}
        self.pairs = [ordered(a, b) for a, b in itertools.combinations(parts, 2)]
        self.cache = {}
        self.minimum = defaultdict(dict)
        self.rows = []

    def distance(self, a, b, t, q):
        # A common upstream rigid transform cancels, as do downstream joints.
        key = (a, b, *q[group(a) : group(b)])
        if key in self.cache:
            return self.cache[key]
        x, y = self.objects[a], self.objects[b]
        dist = fcl.distance(x, y, fcl.DistanceRequest(), fcl.DistanceResult())
        if dist <= 1e-4 or fcl.collide(
            x, y, fcl.CollisionRequest(), fcl.CollisionResult()
        ):
            raise ValueError(("contact", a, b, q, dist))
        # Disjoint boundaries could still mean full containment of one shell.
        for u, v in ((a, b), (b, a)):
            point = t[u][:3, :3] @ self.parts[u].vertices[0] + t[u][:3, 3]
            p = t[v][:3, :3].T @ (point - t[v][:3, 3])
            lo, hi = self.parts[v].bounds
            if (
                (p > lo).all()
                and (p < hi).all()
                and mr.findSignedDistance(mr.Vector3f(*p), self.closed[v]).dist < 0
            ):
                raise ValueError(("contained", a, b, q))
        self.cache[key] = dist
        return dist

    def test(self, label, q):
        t = fk(q)
        for k, obj in self.objects.items():
            obj.setTransform(fcl.Transform(t[k][:3, :3].copy(), t[k][:3, 3].copy()))
        gaps = {p: self.distance(*p, t, q) for p in self.pairs if p not in MATES}
        for k, m in self.parts.items():
            if group(k) != 0:
                gaps["table", k] = float((m.vertices @ t[k][2, :3]).min() + t[k][2, 3])
        if min(gaps.values()) <= 0:
            raise ValueError((label, q, min(gaps, key=gaps.get), min(gaps.values())))
        for p, gap in gaps.items():
            if p not in self.minimum[label] or gap < self.minimum[label][p][0]:
                self.minimum[label][p] = (gap, q)
        tip = (t["L6"] @ [g.PADDLE, 0, 6, 1])[:3]
        self.rows.append(
            [
                label,
                *q,
                q[-1] * g.KIN["gripper_gap_mm"][1] / 180,
                *tip,
                min(gaps.values()),
            ]
        )
        return gaps


def run_paths(parts):
    ck = Checker(parts)
    summary = {}
    # Upper bound for any vertex radius about any upstream axis. Triangle
    # inequality along rigid segments between the axes (posture independent).
    t = fk(HOME)
    axes = np.array([t[f"S{i}"][:3, 3] for i in range(1, 7)])
    lengths = np.r_[0.0, np.linalg.norm(np.diff(axes, axis=0), axis=1).cumsum()]
    radius = max(
        lengths[group(k) - 1]
        + np.linalg.norm(
            tm.transform_points(m.vertices, t[k]) - axes[group(k) - 1], axis=1
        ).max()
        for k, m in parts.items()
        if group(k)
    )

    def path(label, knots):
        start = len(ck.rows)
        lower = float("inf")
        prev, prev_gap = None, float("inf")
        for first, last in itertools.pairwise(knots):
            # At most one degree summed across ALL joints between samples.
            steps = int(np.ceil(np.abs(np.subtract(first, last)).sum()))
            for point in np.linspace(first, last, steps + 1):
                q = tuple(float(x) for x in point)
                if q == prev:
                    continue
                if any(
                    not lo - 1e-9 <= x <= hi + 1e-9 for x, (lo, hi) in zip(q, LIMITS)
                ):
                    raise ValueError(q)
                gap = min(ck.test(label, q).values())
                if prev is not None:
                    # Nearest endpoint within half a step. For each pair, only
                    # one side moves after cancelling the shared upstream frame.
                    reach = radius * np.deg2rad(np.abs(np.subtract(prev, q)).sum()) / 2
                    lower = min(lower, min(gap, prev_gap) - reach)
                prev, prev_gap = q, gap
        if lower <= 0:
            raise ValueError(("Refine sampling", label, lower))
        d = ck.minimum[label]

        def minimum(predicate):
            return round(min(v[0] for (a, b), v in d.items() if predicate(a, b)), 5)

        summary[label] = {
            "samples": len(ck.rows) - start,
            "links": minimum(lambda a, b: a[0] == b[0] == "L"),
            "non_adjacent": minimum(
                lambda a, b: a[0] == b[0] == "L" and group(b) - group(a) > 1
            ),
            "fixed_WH148": minimum(lambda a, b: a != "table" and "P" in (a[0], b[0])),
            "free": minimum(lambda a, b: a != "table"),
            "table": minimum(lambda a, b: a == "table"),
            "continuous_lower_bound": round(float(lower), 5),
        }
        print(label, summary[label], flush=True)

    for i, limits in enumerate(LIMITS):
        path(f"J{i + 1}", [HOME[:i] + (x,) + HOME[i + 1 :] for x in limits])
    path("PickPlace", list(POSES.values()))
    with (OUT / "trajectory.csv").open("w", newline="") as f:
        csv.writer(f).writerows(
            [
                [
                    "test",
                    *[f"J{i}_deg" for i in range(1, 7)],
                    "gap_mm",
                    "paddle_x",
                    "paddle_y",
                    "paddle_z",
                    "min_mm",
                ],
                *ck.rows,
            ]
        )
    with (OUT / "clearances.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["test", "a", "b", "min_mm", "J1", "J2", "J3", "J4", "J5", "J6"]
        )
        for label, pairs in ck.minimum.items():
            for (a, b), (gap, q) in sorted(pairs.items()):
                writer.writerow([label, a, b, round(gap, 6), *q])
    return {
        "results": summary,
        "radius_bound_mm": float(radius),
        "fcl_unique": len(ck.cache),
        "limits_deg": LIMITS,
        "gap_mm": g.KIN["gripper_gap_mm"],
        "poses": POSES,
    }


def verify_support(parts):
    support = tm.load_mesh(OUT / (g.RISER + ".stl")).apply_translation([0, 0, -110])
    if np.linalg.norm(support.vertices[:, :2], axis=1).max() > 45 or not np.allclose(
        support.bounds[:, 2], [-110, 0]
    ):
        raise ValueError("Riser outside checked cylinder")
    if (
        tm.boolean.intersection([parts["L0"], support], engine="manifold").volume
        > 0.001
    ):
        raise ValueError("Base penetration")
    poses = {"home": HOME, "folded": (0, -90, -90, 0, 0, 90)}
    distances = {}
    for name, q in poses.items():
        t = fk(q)
        stand = bvh(support)
        for k, m in parts.items():
            if k == "L0":
                continue
            obj = bvh(m.copy().apply_transform(t[k]))
            distance = fcl.distance(
                stand, obj, fcl.DistanceRequest(), fcl.DistanceResult()
            )
            if distance <= 0:
                raise ValueError((name, k, "riser"))
            distances[name + "-" + k] = distance
        assembly = scene(parts, t)
        stand_mesh = support.copy().apply_scale(0.001)
        stand_mesh.visual.face_colors = [76, 95, 110, 255]
        assembly.add_geometry(
            stand_mesh, node_name="Riser", transform=rot(-90, (1, 0, 0))
        )
        assembly.export(OUT / f"assembly_riser_{name}.glb")
    (OUT / "riser_clearances.json").write_text(json.dumps(distances, indent=2))


def simulate():
    parts = load_parts()
    mates = check_mates(parts)
    full_range(parts, fk, group, ordered, LIMITS, MATES, g.H, OUT)
    verify_support(parts)
    results = run_paths(parts)
    results["mate_overlap_mm3"] = mates
    (OUT / "poses").mkdir(exist_ok=True)
    for label, q in POSES.items():
        view = scene(parts, fk(q))
        view.export(OUT / "poses" / (label + ".glb"))
        if q == HOME and label == "01_home":
            view.export(OUT / "assembly_mini_model_home.glb")
    (OUT / "simulation.json").write_text(json.dumps(results, indent=2))
    return results


def animate():
    """Use a rigid scene hierarchy. Only the six shaft nodes rotate locally."""
    import pygltflib as gl
    from scipy.spatial.transform import Rotation

    model = gl.GLTF2().load(str(OUT / "assembly_mini_model_home.glb"))
    blob = bytearray(model.binary_blob())
    ids = {node.name: i for i, node in enumerate(model.nodes)}
    model.scenes[0].nodes = [ids["L0"]]
    animation = gl.Animation(name="Pick & Place")

    def accessor(data, kind):
        arr = np.array(data, dtype="<f4")
        model.bufferViews.append(
            gl.BufferView(buffer=0, byteOffset=len(blob), byteLength=arr.nbytes)
        )
        blob.extend(arr.tobytes())
        model.accessors.append(
            gl.Accessor(
                bufferView=len(model.bufferViews) - 1,
                componentType=gl.FLOAT,
                count=len(arr),
                type=kind,
                min=arr.min(axis=0).tolist(),
                max=arr.max(axis=0).tolist(),
            )
        )
        return len(model.accessors) - 1

    times = accessor([[i * 1.5] for i in range(len(POSES))], gl.SCALAR)
    frames = [fk(q) for q in POSES.values()]
    for i in range(1, 7):
        parent, pot, shaft, child = f"L{i - 1}", f"P{i}", f"S{i}", f"L{i}"
        for a, b in ((parent, pot), (pot, shaft), (shaft, child)):
            model.nodes[ids[a]].children = [ids[b]]
            node = model.nodes[ids[b]]
            poses = np.array([np.linalg.inv(t[a]) @ t[b] for t in frames])
            rotations = Rotation.from_matrix(poses[:, :3, :3]).as_quat()
            for j in range(1, len(rotations)):
                if rotations[j - 1] @ rotations[j] < 0:
                    rotations[j] *= -1
            node.matrix = None
            node.translation = (poses[0, :3, 3] / 1000).tolist()
            node.rotation = rotations[0].tolist()
            if b == shaft:
                values = accessor(rotations, gl.VEC4)
                animation.channels.append(
                    gl.AnimationChannel(
                        sampler=len(animation.samplers),
                        target=gl.AnimationChannelTarget(node=ids[b], path="rotation"),
                    )
                )
                animation.samplers.append(
                    gl.AnimationSampler(
                        input=times, output=values, interpolation="LINEAR"
                    )
                )
    model.animations = [animation]
    model.buffers[0].byteLength = len(blob)
    model.set_binary_blob(bytes(blob))
    model.save_binary(str(OUT / "assembly_mini_model_motions.glb"))


if __name__ == "__main__":
    shapes.main()
    g.main()
    simulate()
    animate()
    package()
