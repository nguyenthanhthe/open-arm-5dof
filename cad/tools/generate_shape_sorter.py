"""Five blind pockets, four matching blocks and an assembled open_arm_5dof preview."""

import numpy as np
import trimesh as tm
from generate_mini_model import KIN, ROOT, STL_DIR, box, disk, mesh

NAMES = ("block_cylinder", "block_square", "block_hexagon", "block_triangle")
XS = (-82, -41, 0, 41, 82)
FLOOR, HEIGHT = 6, 50
CLEARANCE = 0.55


def profile(i, z0, z1, extra=0):
    if i == 1:
        r = 10.75 + extra
        return box(-r, r, -r, r, z0, z1)
    # Offset the apothem so even the triangular well has the full side allowance.
    n, r = ((96, 10.75), None, (6, 11.65), (3, 12.7))[i]
    return disk(r + extra / np.cos(np.pi / n), z0, z1, n=n).rotate(
        (0, 0, 90 if i == 3 else 0)
    )


def build_tray():
    tray = box(-110, 110, -26, 26, 0, 22)
    for i, x in enumerate(XS[:-1]):
        tray -= profile(i, FLOOR, 23, CLEARANCE).translate((x, 0, 0))
    return mesh(tray - disk(18, FLOOR, 23, XS[-1], n=96))


def build_blocks():
    return {name: mesh(profile(i, 0, HEIGHT)) for i, name in enumerate(NAMES)}


def main():
    STL_DIR.mkdir(parents=True, exist_ok=True)
    tray, blocks = build_tray(), build_blocks()
    tray.export(STL_DIR / "shape_sorter_tray.stl")
    # The official STLs are bed-centred, the assembled manual is Y-up in metres.
    scene = tm.load_scene(ROOT / "manual" / "open_arm_5dof_manual.glb")
    if any("egg" in name.lower() for name in scene.graph.nodes_geometry):
        raise ValueError("Unexpected test component")
    tray.visual.face_colors = [255, 202, 18, 255]
    scene.add_geometry(
        tray.apply_scale(0.001)
        .apply_transform(tm.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
        .apply_translation([0.18, 0, 0]),
        node_name="shape_sorter_tray",
    )
    for (name, part), x in zip(blocks.items(), XS):
        if np.linalg.norm(part.extents[:2]) >= KIN["gripper_gap_mm"][1]:
            raise ValueError(name)
        part.export(STL_DIR / (name + ".stl"))
        part.visual.face_colors = [30, 80, 220, 255]
        part.apply_scale(0.001).apply_transform(
            tm.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0])
        )
        scene.add_geometry(
            part.apply_translation([0.18 + x / 1000, FLOOR / 1000, 0]), node_name=name
        )
    scene.export(STL_DIR / "assembly_open_arm_5dof_shape_sorter.glb")


if __name__ == "__main__":
    main()
