"""Regression checks on generated deliverables, including a negative collision control."""

import csv
import json
import zipfile
from hashlib import sha256
from pathlib import Path

import generate_mini_model as g
import numpy as np
import pygltflib as gl
import simulate_mini_model as sim
import trimesh as tm
from scipy.spatial.transform import Rotation, Slerp
from verify_mini_print import verify


def check_animation():
    model = gl.GLTF2().load(str(sim.OUT / "assembly_mini_model_motions.glb"))
    blob = model.binary_blob()
    (anim,) = model.animations
    assert len(anim.channels) == 6

    def values(index, n):
        a = model.accessors[index]
        b = model.bufferViews[a.bufferView]
        return np.frombuffer(
            blob,
            dtype="<f4",
            count=n * a.count,
            offset=(a.byteOffset or 0) + (b.byteOffset or 0),
        ).reshape(-1, n)

    channels = {}
    for c in anim.channels:
        sampler = anim.samplers[c.sampler]
        assert c.target.path == "rotation" and sampler.interpolation == "LINEAR"
        times = values(sampler.input, 1).ravel()
        channels[c.target.node] = Slerp(
            times, Rotation.from_quat(values(sampler.output, 4))
        )

    def visit(i, parent, time, matrices):
        node = model.nodes[i]
        if node.matrix:
            local = np.array(node.matrix).reshape(4, 4).T
        else:
            local = np.eye(4)
            local[:3, 3] = node.translation
            r = (
                channels[i](time)
                if i in channels
                else Rotation.from_quat(node.rotation)
            )
            local[:3, :3] = r.as_matrix()
        matrices[node.name] = parent @ local
        for child in node.children:
            visit(child, matrices[node.name], time, matrices)

    (root,) = model.scenes[0].nodes
    knots = np.array(list(sim.POSES.values()))
    for k in range(2 * len(knots) - 1):
        q = (knots[k // 2] + knots[(k + 1) // 2]) / 2
        transforms = {}
        visit(root, np.eye(4), 0.75 * k, transforms)
        assert len(transforms) == 19
        if k % 2 == 0:
            label = list(sim.POSES)[k // 2]
            single = tm.load_scene(sim.OUT / "poses" / (label + ".glb"))
            assert len(single.geometry) == 19
        for name, t in sim.fk(q).items():
            t[:3, 3] /= 1000
            expected = sim.rot(-90, (1, 0, 0)) @ t
            np.testing.assert_allclose(transforms[name], expected, atol=2e-6)
            if k % 2 == 0:
                np.testing.assert_allclose(single.graph[name][0], expected, atol=2e-6)
    print("Animation, 10 poses and 9 midpoints OK")


def check():
    check_animation()
    report = json.loads((sim.OUT / "print_verification.json").read_text())
    assert report["archive_sha256"] == sha256(g.ZIP_PATH.read_bytes()).hexdigest()
    with zipfile.ZipFile(g.ZIP_PATH) as z:
        assert len(z.namelist()) == 14 and not z.testzip()
        content = {name: z.read(name) for name in z.namelist()}
        assert verify(content) == report["files"]
        for name, data in content.items():
            assert data == (g.ZIP_PATH.with_suffix("") / name).read_bytes()
            if name.endswith(".stl"):
                folder = sim.OUT if name.startswith("mini_model/") else g.STL_DIR
                assert data == (folder / Path(name).name).read_bytes()
    with (sim.OUT / "trajectory.csv").open() as f:
        samples = list(csv.DictReader(f))
    assert min(float(r["min_mm"]) for r in samples) > 0
    for i, (lo, hi) in enumerate(sim.LIMITS, 1):
        label = f"J{i}"
        values = [float(r[label + "_deg"]) for r in samples if r["test"] == label]
        np.testing.assert_allclose(values, np.arange(lo, hi + 1))
    print("ZIP, unpacked files, sweeps and trajectory OK", len(samples))
    # Deliberately put the whole assembly through the table without its riser.
    checker = sim.Checker(sim.load_parts())
    try:
        checker.test("negative", (0, -90, -90, 0, 0, 90))
    except ValueError as e:
        assert e.args[0][2] == ("table", "L6")
    else:
        raise AssertionError("Missed table collision")
    bad = sim.load_parts()
    bad["L6"].apply_translation((0, 0, -12))
    try:
        sim.Checker(bad).test("negative", sim.HOME)
    except ValueError as e:
        assert e.args[0][0] in ("contact", "contained")
    else:
        raise AssertionError("Missed component collision")
    print("Both negative controls detected")


if __name__ == "__main__":
    check()
