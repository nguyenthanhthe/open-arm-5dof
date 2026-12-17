"""WH148 leader. All local dimensions are mm. Run simulate_mini_model to release the ZIP."""

import json
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh as tm

ROOT = Path(__file__).resolve().parents[1]
STL_DIR = ROOT / "stl"
MINI_DIR = STL_DIR / "mini_model"
ZIP_PATH = STL_DIR / "open_arm_5dof_mini_and_shapes_print.zip"
KIN = json.loads((ROOT / "params.json").read_text(encoding="utf8"))["kinematics"]
H, L1, L2, L3, L4 = (KIN[k] / 2 for k in ("H2", "L1", "L2", "L3_flange", "L4_gripper"))
NAMES = (
    "mini_01_base_pot_housing",
    "mini_02_turret_j1_j2",
    "mini_03_upper_arm_j2_j3",
    "mini_04_forearm_j3_j4",
    "mini_05_wrist_j4_j5",
    "mini_06_gripper_handle_j6",
    "mini_07_gripper_knob_j6",
)

# z=0 at the bushing shoulder (STEP z=3.20). No nut supplied in STEP.
PANEL, THREAD_END, TIP = 2.8, 6.6, 19.8
HUB_START, BORE, DEPTH = 10.6, 5.85, 9.8
BASE_Z, SHOULDER_Y, OFFSET, ROLL_Z = 19.4, -7.0, 9.0, 22.0
SHOULDER_Z = H - BASE_Z - HUB_START
ROLL_X = L3 - HUB_START
PADDLE = 26.0
M = md.Manifold


def box(x0, x1, y0, y1, z0, z1):
    return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def disk(r, z0, z1, x=0, n=80):
    return M.cylinder(z1 - z0, r, r, n).translate((x, 0, z0))


def mesh(solid):
    if solid.status() != md.Error.NoError or solid.is_empty():
        raise ValueError(solid.status())
    raw = solid.to_mesh()
    return tm.Trimesh(raw.vert_properties[:, :3], raw.tri_verts, process=False)


def mount(solid):
    # 1.6 mm radial slit keeps the circular seat captive but opens its topology.
    # Rear blind recess for the STEP anti-rotation tab, opposite local +X.
    return (
        solid
        - disk(3.7, -1, PANEL + 1)
        - box(-0.8, 0.8, 2, 16, -1, PANEL + 1)
        - box(-9.1, -6.9, -1.6, 1.6, -0.1, 2.1)
    )


def socket(body, diameter):
    lead = M.cylinder(0.7, 3.55, diameter / 2, 80).translate((0, 0, -0.1))
    return body - disk(diameter / 2, -1, DEPTH) - lead


def base():
    foot = disk(45, 0, 5, n=128)
    for angle in range(45, 360, 90):
        notch = disk(2.3, -1, 6, 38) + box(38, 48, -2.3, 2.3, -1, 6)
        foot -= notch.rotate((0, 0, angle))
    # Insert J1 from underneath, pass the already soldered wires through the open channel.
    foot -= disk(11, -1, 6) + box(-9, 9, -47, 0, -1, 6)
    pillar = box(-23, -14, -10, 10, 4, BASE_Z + PANEL)
    shelf = disk(12, 0, PANEL) + box(-18, 0, -10, 10, 0, PANEL)
    return foot + pillar + mount(shelf).translate((0, 0, BASE_Z))


def turret(d):
    # A side plate in the XZ plane, local normal along world -Y.
    plate = disk(11, 0, PANEL) + box(-9, 9, 7 - SHOULDER_Z, 0, 0, PANEL)
    upright = mount(plate).rotate((90, 0, 0)).translate((0, SHOULDER_Y, SHOULDER_Z))
    return socket(disk(15, 0, 12) + upright, d)


def link(length, d):
    # Step the panel outward so its potentiometer clears the previous link.
    beam = disk(9, 0, 11.8) + box(0, length - 11, -8, 8, 0, 11.8)
    plate = disk(11, 0, PANEL) + box(-15, 0, -8, 8, 0, PANEL)
    return socket(beam + mount(plate).translate((length, 0, OFFSET)), d)


def wrist(d):
    beam = disk(9, 0, 12) + box(0, ROLL_X + PANEL, -8, 8, 0, 5.5)
    plate = disk(11, 0, PANEL) + box(0, ROLL_Z - 4, -8, 8, 0, PANEL)
    return socket(
        beam + mount(plate).rotate((0, 90, 0)).translate((ROLL_X, 0, ROLL_Z)), d
    )


def parts(d=BORE):
    paddle = disk(8, 0, 12) + box(0, PADDLE, -5, 5, 0, 12) + disk(6, 0, 12, PADDLE)
    return dict(
        zip(
            NAMES,
            map(
                mesh,
                (
                    base(),
                    turret(d),
                    link(L1, d),
                    link(L2, d),
                    wrist(d),
                    link(L4, d),
                    socket(paddle, d),
                ),
            ),
            strict=True,
        )
    )


def hardware():
    # Fixed keep-out, rear 10 mm from datum. Cover terminal board and all three pins.
    body = (
        disk(8.51, -10, 0)
        + box(-7.6, 7.6, -11.55, -4, -3.3, -1.55)
        + box(-8.55, -7.35, -1.25, 1.25, -1, 1.7)
    )
    for x in (-5.12, 0, 5.12):
        body += box(x - 1.75, x + 1.75, -16.55, -7, -4, -1.6)
    # Union fixed parts into a single envelope. Hex AF11 + OD13 washer.
    nut = disk(11 / np.sqrt(3), PANEL + 0.5, PANEL + 3, n=6)
    fixed = body + disk(3.5, -1, THREAD_END) + disk(6.5, PANEL, PANEL + 0.5) + nut
    return mesh(fixed), mesh(disk(3, THREAD_END, TIP))


RISER = "mini_08_optional_riser_110"


def riser():
    # Four blind M4 tapping pilots per end, on the same PCD as the base slots.
    body = disk(44.95, 0, 110, n=128)
    for angle in range(45, 360, 90):
        for lo, hi in ((-1, 16), (94, 111)):
            body -= disk(1.65, lo, hi, 38, n=48).rotate((0, 0, angle))
    return mesh(body)


def main():
    MINI_DIR.mkdir(parents=True, exist_ok=True)
    riser().export(MINI_DIR / (RISER + ".stl"))
    for name, part in parts().items():
        part.export(MINI_DIR / (name + ".stl"))


if __name__ == "__main__":
    main()
