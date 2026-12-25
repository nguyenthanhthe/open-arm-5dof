#!/usr/bin/env python3
"""Build MuJoCo MJCF scene for open_arm_5dof + Galaxy A03s overhead stand + shape sorter."""
from pathlib import Path
import json
import numpy as np
import trimesh
import mujoco
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
GLB_PATH = REPO / "cad/manual/open_arm_5dof_manual.glb"
VIEWER_JSON = REPO / "cad/manual/viewer.json"
PARAMS_JSON = REPO / "cad/params.json"
STL_DIR = REPO / "cad/stl"

OUT_DIR = Path(__file__).resolve().parent / "build"
MESH_DIR = OUT_DIR / "meshes"
MESH_DIR.mkdir(parents=True, exist_ok=True)

# Right-handed transform: CAD (X, Y_up, Z) -> MuJoCo (X, -Z, Y_up)
R_C2M = np.array([
    [1.0,  0.0, 0.0],
    [0.0,  0.0, -1.0],
    [0.0,  1.0, 0.0],
], dtype=np.float64)


# Bàn thật ngày 25/12/2026: tháp đế không lắp bốn chân 01_base_leg; giá A03s đã bỏ thanh nối vào chân số 4, đặt đối diện cánh tay.
# Vị trí ống kính và điểm nhìn trên bàn (m) ước lượng từ khung hình camera, lấy khuôn và nóc đế làm mốc.
LENS_REAL, AIM_REAL = np.array([0.158, 0.057, 0.440]), np.array([0.067, 0.031, 0.0])
FOVY_REAL = 39.6
STAND_CUT_Y = -0.262    # bỏ phần chân giá có y lớn hơn mặt này (hệ MuJoCo, vị trí thiết kế)


def cut_stand_base(m):
    """Bỏ thanh nối và ngàm kẹp của chân giá, bịt mặt cắt."""
    m = m.slice_plane([0, STAND_CUT_Y, 0], [0, -1, 0]); m.merge_vertices()
    e = m.edges_sorted[trimesh.grouping.group_rows(m.edges_sorted, require_count=1)]
    n = len(m.vertices); c = m.vertices[np.unique(e)].mean(0)
    return trimesh.Trimesh(np.vstack([m.vertices, c]), np.vstack([m.faces, [[a, b, n] for a, b in e], [[b, a, n] for a, b in e]]), process=False)


def stand_pose(lens_design):
    """Góc quay quanh trục đứng và vị trí đưa giá từ chỗ thiết kế tới chỗ thật (hướng nhìn thiết kế là +Y)."""
    d = AIM_REAL - LENS_REAL; q = np.arctan2(d[1], d[0]) - np.pi / 2
    R = np.array([[np.cos(q), -np.sin(q), 0], [np.sin(q), np.cos(q), 0], [0, 0, 1.0]])
    return q, LENS_REAL * [1, 1, 0] - R @ (np.asarray(lens_design) * [1, 1, 0])


def cad_to_mj(pts: np.ndarray) -> np.ndarray:
    return pts @ R_C2M.T


# Link pivots in MuJoCo world coordinates (meters)
PIVOTS = {
    "base":    np.array([0.0, 0.0, 0.0]),
    "turret":  np.array([0.0, 0.0, 0.0]),
    "upper":   np.array([0.0, 0.0, 0.128]),
    "forearm": np.array([0.0, 0.0, 0.248]),
    "wrist":   np.array([0.0, 0.0, 0.335]),
    "hand":    np.array([0.0, 0.0169, 0.335]),
    "gear":    np.array([0.0, 0.0169, 0.335]),
    "slide_a": np.array([0.0, 0.0169, 0.335]),
    "slide_b": np.array([0.0, 0.0169, 0.335]),
}

# Colors matching the user's real 3D-printed robot in the 5 reference videos
# Purple base & upper arm, tan/beige turret & legs, white forearm/wrist/gripper, dark charcoal A03s stand
PURPLE = "0.48 0.28 0.68 1"
TAN    = "0.78 0.65 0.50 1"
WHITE  = "0.94 0.94 0.96 1"
DARK   = "0.14 0.15 0.17 1"
STAND  = "0.18 0.20 0.23 1"
SILVER = "0.76 0.78 0.82 1"
BLUE_S = "0.12 0.38 0.78 1"
PCB_BL = "0.08 0.32 0.56 1"
GEAR_C = "0.88 0.88 0.90 1"

NODE_COLOR = {
    "p01_base_tower": PURPLE,
    "p01_base_deck": PURPLE,
    "p01_base_leg_1": TAN,
    "p01_base_leg_2": PURPLE,
    "p01_base_leg_3": TAN,
    "p01_base_leg_4": TAN,
    "pa03s_stand_base": STAND,
    "pa03s_stand_mast_low": STAND,
    "pa03s_stand_mast_high": STAND,
    "pa03s_stand_cradle_boom": STAND,
    "p02_turret_joint1": TAN,
    "p03_upper_arm_joint2": PURPLE,
    "p04_forearm_joint3": WHITE,
    "p05b_j4_bushing": WHITE,
    "p05_wrist_pitch_joint4": WHITE,
    "p06_wrist_roll_adapter": WHITE,
    "p07_tc_base_plate": WHITE,
    "p08_tc_rail_base": WHITE,
    "p09_tc_spur_gear": GEAR_C,
    "p10_tc_finger_a": WHITE,
    "p10_tc_finger_b": WHITE,
    "servo_J1": DARK,
    "servo_J2": DARK,
    "servo_J3": DARK,
    "servo_J4": DARK,
    "servo_J5": BLUE_S,
    "servo_J5__1": WHITE,
    "servo_J6": BLUE_S,
    "servo_J6__1": WHITE,
    "horn_J1": SILVER,
    "horn_J2": SILVER,
    "horn_J3": SILVER,
    "horn_J4": SILVER,
    "horn_J5": WHITE,
    "uno": PCB_BL,
    "uno__1": SILVER,
    "shield": PCB_BL,
    "jack": DARK,
    "jack__1": DARK,
    "jack_nut": SILVER,
}

# Map sub-nodes like servo_J5__1 to their parent viewer.json node
def base_node_name(name: str) -> str:
    return name.split("__")[0]


def main():
    viewer = json.loads(VIEWER_JSON.read_text(encoding="utf-8"))
    nodes_meta = viewer["nodes"]
    scene = trimesh.load(GLB_PATH)

    # Group exported meshes by link
    link_geoms = {k: [] for k in PIVOTS}

    finger_bounds = {}
    for gnode in sorted(scene.graph.nodes_geometry):
        if gnode.startswith("s_") or gnode.startswith("cable_") or gnode.startswith("power_leads") or gnode == "uno__2" or gnode.startswith("p01_base_leg"):
            continue
        bname = base_node_name(gnode)
        if bname not in nodes_meta:
            continue
        link = nodes_meta[bname]["link"]
        if link not in PIVOTS:
            continue
        xf, gname = scene.graph[gnode]
        geom = scene.geometry[gname].copy()
        verts_cad = trimesh.transform_points(geom.vertices, xf)
        verts_mj = cad_to_mj(verts_cad) - PIVOTS[link]
        geom.vertices = verts_mj
        if gnode == "pa03s_stand_base":
            geom = cut_stand_base(geom)
            verts_mj = geom.vertices

        # Record fingertip bounds for exact gripper collision pads
        if gnode in ("p10_tc_finger_a", "p10_tc_finger_b"):
            # Upper part of finger (tip region: z > 0.105 in local hand frame)
            tip_v = verts_mj[verts_mj[:, 2] > 0.105]
            finger_bounds[gnode] = (verts_mj.min(0), verts_mj.max(0), tip_v.min(0), tip_v.max(0))
            print(f"{gnode}: full x=[{verts_mj[:,0].min():.4f},{verts_mj[:,0].max():.4f}] "
                  f"y=[{verts_mj[:,1].min():.4f},{verts_mj[:,1].max():.4f}] "
                  f"z=[{verts_mj[:,2].min():.4f},{verts_mj[:,2].max():.4f}] | "
                  f"tip x=[{tip_v[:,0].min():.4f},{tip_v[:,0].max():.4f}]")

        mesh_file = MESH_DIR / f"{gnode}.stl"
        geom.export(mesh_file)
        rgba = NODE_COLOR.get(gnode, NODE_COLOR.get(bname, WHITE))
        link_geoms[link].append((gnode, rgba))

    # Export shape_sorter_tray.stl & all 5 pickable CAD objects in meters (centered in Z for clean CoM)
    for name in ("shape_sorter_tray", "block_square", "block_cylinder", "block_hexagon", "block_triangle", "block_egg_flat_bottom"):
        m = trimesh.load(STL_DIR / f"{name}.stl")
        m.apply_scale(0.001)
        if name != "shape_sorter_tray":
            # Center mesh at origin so body pos = CoM = half-height above table
            lo, hi = m.bounds
            m.apply_translation(-0.5 * (lo + hi))
        lo, hi = m.bounds
        print(f"STL {name:22s} bounds: x=[{lo[0]:.4f},{hi[0]:.4f}] y=[{lo[1]:.4f},{hi[1]:.4f}] z=[{lo[2]:.4f},{hi[2]:.4f}]")
        m.export(MESH_DIR / f"{name}.stl")

    # Compute A03s phone position & orientation from params.json
    params = json.loads(PARAMS_JSON.read_text(encoding="utf-8"))
    st = params["a03s_stand"]
    # lens_world_xyz in CAD: [165, 440, 150] mm -> MuJoCo: [0.165, -0.150, 0.440] m
    lens_mj = cad_to_mj(np.array(st["lens_world_xyz"]) / 1000.0)
    aim_mj = cad_to_mj(np.array(st["aim_world_xyz"]) / 1000.0)

    # MuJoCo camera xyaxes: X_cam right, Y_cam up, -Z_cam forward (pointing lens -> aim)
    fwd = aim_mj - lens_mj
    fwd = fwd / np.linalg.norm(fwd)
    # World +X is camera right (+X_cam = +X_world per params.json)
    cam_x = np.array([1.0, 0.0, 0.0])
    # Wait: if fwd = (0, +0.3227, -0.9465), then -Z_cam = fwd -> Z_cam = -fwd = (0, -0.3227, +0.9465)
    # Y_cam = Z_cam x X_cam = (0, +0.9465, +0.3227) (pointing toward +Y_mj / back-up)
    cam_z = -fwd
    cam_y = np.cross(cam_z, cam_x)
    cam_y = cam_y / np.linalg.norm(cam_y)
    cam_x = np.cross(cam_y, cam_z)
    xyaxes = f"{cam_x[0]:.5f} {cam_x[1]:.5f} {cam_x[2]:.5f} {cam_y[0]:.5f} {cam_y[1]:.5f} {cam_y[2]:.5f}"
    print("A03s lens_mj:", lens_mj, "aim_mj:", aim_mj)

    # Cradle boom bounds in MuJoCo to seat the Galaxy A03s phone nicely inside it
    cradle_m = trimesh.load(MESH_DIR / "pa03s_stand_cradle_boom.stl")
    clo, chi = cradle_m.bounds
    print("Cradle MJ bounds:", clo, chi)
    # Phone dimensions: 164.2 x 75.9 x 9.1 mm -> half-sizes [0.0821, 0.03795, 0.00455]
    # Center phone in cradle X=[0.145, 0.317] -> cx=0.231, Y=[-0.215, -0.140] -> cy=-0.180, Z~0.435
    # Tilt around X axis so underside camera points down-forward toward aim_mj (-18.82 deg around X)
    phone_pos = "0.2310 -0.1766 0.4376"   # ống kính cách tâm máy 66 mm theo chiều dài, 26 mm theo chiều rộng

    # Compute main_cam xyaxes cleanly via lookat so BOTH the A03s overhead stand+phone AND the 5-DOF arm+tray are 100% framed
    stand_q, stand_p = stand_pose(lens_mj)
    cam_z = LENS_REAL - AIM_REAL
    cam_z = cam_z / np.linalg.norm(cam_z)
    cam_x = np.cross([-1.0, 0.0, 0.0], cam_z)
    cam_x /= np.linalg.norm(cam_x)
    cam_y = np.cross(cam_z, cam_x)
    xyaxes = " ".join(f"{v:.5f}" for v in (*cam_x, *cam_y))
    lens_mj = LENS_REAL
    mc_pos = np.array([0.52, -0.66, 0.50])
    mc_tgt = np.array([0.10, 0.03, 0.20])
    mc_fwd = (mc_tgt - mc_pos) / np.linalg.norm(mc_tgt - mc_pos)
    mc_z = -mc_fwd
    mc_x = np.cross(mc_fwd, np.array([0.0, 0.0, 1.0]))
    mc_x /= np.linalg.norm(mc_x)
    mc_y = np.cross(mc_z, mc_x)
    main_xyaxes = f"{mc_x[0]:.5f} {mc_x[1]:.5f} {mc_x[2]:.5f} {mc_y[0]:.5f} {mc_y[1]:.5f} {mc_y[2]:.5f}"
    main_pos_str = f"{mc_pos[0]:.3f} {mc_pos[1]:.3f} {mc_pos[2]:.3f}"

    # Build asset & geom XML snippets
    mesh_assets = []
    for link, items in link_geoms.items():
        for gnode, _ in items:
            mesh_assets.append(f'    <mesh name="{gnode}" file="meshes/{gnode}.stl"/>')
    for name in ("shape_sorter_tray", "block_square", "block_cylinder", "block_hexagon", "block_triangle", "block_egg_flat_bottom"):
        mesh_assets.append(f'    <mesh name="{name}" file="meshes/{name}.stl"/>')

    def geoms_xml(link, indent="      ", stand=False):
        out = []
        for gnode, rgba in link_geoms[link]:
            if gnode.startswith("pa03s_stand") != stand:
                continue
            out.append(f'{indent}<geom type="mesh" mesh="{gnode}" rgba="{rgba}" contype="0" conaffinity="0"/>')
        return "\n".join(out)

    # Finger tip collision box geometry:
    # From GLB bounds:
    # finger_a tip inner face is near x ~ -0.023 (need exact from finger_bounds)
    # Wait: let's inspect tip inner face carefully!
    # At open pose (q_grip = 0), gap is 45.85 mm -> inner faces at x = -0.022925 and x = +0.022925!
    # Wait: let's verify against actual STL tip vertices printed above.
    fa_lo, fa_hi, fa_tlo, fa_thi = finger_bounds["p10_tc_finger_a"]
    fb_lo, fb_hi, fb_tlo, fb_thi = finger_bounds["p10_tc_finger_b"]
    # Finger A is on -X side (tip x_min ~ -0.031, tip x_max ~ -0.0229)
    # Finger B is on +X side (tip x_min ~ +0.0229, tip x_max ~ +0.031)
    # Let's place thin collision pads matching the actual tip x-range!
    pad_z_mid = (fa_tlo[2] + fa_thi[2]) / 2.0
    pad_z_half = (fa_thi[2] - fa_tlo[2]) / 2.0
    pad_a_x = (fa_tlo[0] + fa_thi[0]) / 2.0
    pad_a_hx = max((fa_thi[0] - fa_tlo[0]) / 2.0, 0.0025)
    pad_b_x = (fb_tlo[0] + fb_thi[0]) / 2.0
    pad_b_hx = max((fb_thi[0] - fb_tlo[0]) / 2.0, 0.0025)
    pad_a_y = (fa_tlo[1] + fa_thi[1]) / 2.0
    pad_b_y = (fb_tlo[1] + fb_thi[1]) / 2.0
    print(f"Finger A pad: x={pad_a_x:.4f}Â±{pad_a_hx:.4f}, y={pad_a_y:.4f}, z={pad_z_mid:.4f}Â±{pad_z_half:.4f}")
    print(f"Finger B pad: x={pad_b_x:.4f}Â±{pad_b_hx:.4f}, y={pad_b_y:.4f}, z={pad_z_mid:.4f}Â±{pad_z_half:.4f}")

    # Tray placement: place black shape-sorter tray at x=0.165, y=0.075 (in front-left of arm, inside A03s view!)
    # Rotate tray 90 deg around Z or keep along X? Along X: tray is 220mm long (x in [-0.11, +0.11]) x 52mm wide (y in [-0.026, +0.026]).
    # At pos=(0.165, 0.090, 0.0), pockets are at y=0.090, x = 0.165 + [-0.082, -0.041, 0, +0.041, +0.082]
    # Wait: pocket 1 (cylinder) at x=0.083, pocket 2 (square) at x=0.124, pocket 3 (hex) at x=0.165, pocket 4 (tri) at x=0.206!
    # Pick zone: blocks start at y = -0.020 (right in front of arm, inside A03s camera view!)
    # Let's check reachability: distance from (0,0) to (0.165, 0.090) = 0.188 m!
    # Arm reach from J2 (z=0.128) is L1(0.120) + L2(0.087) + L3+L4(0.130) = 0.337 m -> 0.188 m is dead-center of sweet spot!

    xml = f"""<mujoco model="open_arm_5dof_a03s_sim">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.002" gravity="0 0 -9.81" integrator="implicitfast" cone="elliptic" noslip_iterations="4"/>

  <visual>
    <global offwidth="1280" offheight="720"/>
    <quality shadowsize="4096" offsamples="4"/>
    <headlight diffuse="0.45 0.45 0.48" ambient="0.28 0.28 0.30" specular="0.15 0.15 0.15"/>
    <rgba haze="0.90 0.93 0.96 1"/>
  </visual>

  <asset>
    <texture type="skybox" builtin="gradient" rgb1="0.88 0.92 0.96" rgb2="0.96 0.97 0.99" width="512" height="512"/>
    <texture name="desk_tex" type="2d" builtin="checker" rgb1="0.93 0.94 0.95" rgb2="0.89 0.90 0.92" width="512" height="512" mark="edge" markrgb="0.82 0.84 0.87"/>
    <material name="desk_mat" texture="desk_tex" texrepeat="16 16" texuniform="true" reflectance="0.08" specular="0.2" shininess="0.3"/>
    <material name="tray_mat" rgba="0.11 0.12 0.14 1" specular="0.35" shininess="0.4"/>
    <material name="phone_body" rgba="0.09 0.10 0.13 1" specular="0.6" shininess="0.7"/>
    <material name="phone_screen" rgba="0.05 0.16 0.28 1" specular="0.8" shininess="0.9" emission="0.15"/>
    <material name="lens_mat" rgba="0.02 0.03 0.05 1" specular="0.9" shininess="1.0"/>
    <material name="zone_mat" rgba="0.16 0.52 0.92 0.16" specular="0.0"/>
{chr(10).join(mesh_assets)}
  </asset>

  <worldbody>
    <!-- Studio / Classroom Lab Lighting -->
    <light name="key" pos="0.45 -0.45 0.95" dir="-0.35 0.35 -0.85" diffuse="0.62 0.61 0.60" specular="0.28 0.28 0.28" castshadow="true"/>
    <light name="fill" pos="-0.45 0.35 0.75" dir="0.45 -0.30 -0.80" diffuse="0.28 0.30 0.36" specular="0.08 0.08 0.08" castshadow="false"/>
    <light name="rim" pos="0.15 0.55 0.65" dir="0.0 -0.65 -0.75" diffuse="0.22 0.22 0.25" specular="0.15 0.15 0.15" castshadow="false"/>

    <!-- Cameras: hero 3/4 view showing arm + A03s overhead stand + phone + tray + blocks unobstructed -->
    <camera name="main_cam" pos="{main_pos_str}" xyaxes="{main_xyaxes}" fovy="45"/>
    <camera name="a03s_cam" pos="{lens_mj[0]:.5f} {lens_mj[1]:.5f} {lens_mj[2]:.5f}" xyaxes="{xyaxes}" fovy="{FOVY_REAL}"/>
    <camera name="side_cam" pos="0.18 -0.52 0.26" xyaxes="1 0 0 0 0.30 0.95" fovy="46"/>

    <!-- Lab Table Surface -->
    <geom name="table" type="plane" size="2.0 2.0 0.05" material="desk_mat" friction="1.0 0.02 0.01" solref="0.005 1"/>

    <!-- Subtle A03s Vision Workspace Mat Outline -->
    <geom name="vision_zone" type="box" pos="0.165 0.005 0.0002" size="0.095 0.125 0.0002" material="zone_mat" contype="0" conaffinity="0"/>

    <!-- FIXED BASE + ANCHORED GALAXY A03S OVERHEAD STAND -->
    <body name="base" pos="0 0 0">
{geoms_xml("base")}

      <body name="a03s_stand" pos="{stand_p[0]:.5f} {stand_p[1]:.5f} 0" euler="0 0 {stand_q:.5f}">
{geoms_xml("base", "        ", True)}
      <!-- Samsung Galaxy A03s Smartphone seated in the overhead cradle -->
      <body name="galaxy_a03s" pos="{phone_pos}" euler="0.3285 0 0">
        <geom name="a03s_chassis" type="box" size="0.0821 0.03795 0.00455" material="phone_body" contype="0" conaffinity="0"/>
        <geom name="a03s_screen" type="box" pos="0 0 0.0046" size="0.075 0.034 0.0003" material="phone_screen" contype="0" conaffinity="0"/>
        <geom name="a03s_cam_island" type="box" pos="-0.062 0.020 -0.0052" size="0.015 0.011 0.0012" rgba="0.05 0.05 0.06 1" contype="0" conaffinity="0"/>
        <geom name="a03s_lens_main" type="cylinder" pos="-0.066 0.022 -0.0063" size="0.0042 0.0008" material="lens_mat" contype="0" conaffinity="0"/>
        <geom name="a03s_lens_ring" type="cylinder" pos="-0.066 0.022 -0.0060" size="0.0050 0.0005" rgba="0.35 0.65 0.95 1" contype="0" conaffinity="0"/>
      </body>
      </body>

      <!-- J1: TURRET (YAW) -->
      <body name="turret" pos="0 0 0">
        <inertial pos="0 0 0.12" mass="0.25" diaginertia="0.0005 0.0005 0.0005"/>
        <joint name="J1" type="hinge" axis="0 0 1" range="-2.4 2.4" damping="0.35" armature="0.02"/>
{geoms_xml("turret", "        ")}

        <!-- J2: UPPER ARM (SHOULDER PITCH) -->
        <body name="upper" pos="0 0 0.128">
          <inertial pos="0 0 0.06" mass="0.22" diaginertia="0.0004 0.0004 0.0004"/>
          <joint name="J2" type="hinge" axis="0 1 0" range="-1.65 1.65" damping="0.35" armature="0.02"/>
{geoms_xml("upper", "          ")}

          <!-- J3: FOREARM (ELBOW PITCH) -->
          <body name="forearm" pos="0 0 0.120">
            <inertial pos="0 0 0.045" mass="0.18" diaginertia="0.0003 0.0003 0.0003"/>
            <joint name="J3" type="hinge" axis="0 1 0" range="-2.35 2.0" damping="0.30" armature="0.015"/>
{geoms_xml("forearm", "            ")}

            <!-- J4: WRIST PITCH -->
            <body name="wrist" pos="0 0 0.087">
              <inertial pos="0 0 0.025" mass="0.10" diaginertia="0.00015 0.00015 0.00015"/>
              <joint name="J4" type="hinge" axis="0 1 0" range="-2.1 2.1" damping="0.20" armature="0.01"/>
{geoms_xml("wrist", "              ")}

              <!-- J5: WRIST ROLL + GRIPPER BASE -->
              <body name="hand" pos="0 0.0169 0">
                <inertial pos="0 0 0.065" mass="0.12" diaginertia="0.00015 0.00015 0.00015"/>
                <joint name="J5" type="hinge" axis="0 0 1" range="-2.4 2.4" damping="0.15" armature="0.008"/>
{geoms_xml("hand", "                ")}
{geoms_xml("gear", "                ")}
                <site name="ee_tip" pos="0 0 {pad_z_mid:.4f}" size="0.003" rgba="0.1 0.9 0.4 0.0"/>

                <!-- J6a: FINGER A (-X side, slides +X to close) -->
                <body name="finger_a" pos="0 0 0">
                  <inertial pos="{pad_a_x:.4f} {pad_a_y:.4f} {pad_z_mid:.4f}" mass="0.025" diaginertia="0.00002 0.00002 0.00002"/>
                  <joint name="J6_a" type="slide" axis="1 0 0" range="0.0 0.024" damping="0.8" armature="0.005"/>
{geoms_xml("slide_a", "                  ")}
                  <geom name="pad_a" type="box" pos="{pad_a_x:.4f} 0.0 {pad_z_mid:.4f}" size="{pad_a_hx:.4f} 0.009 {pad_z_half:.4f}" rgba="0.2 0.8 0.3 0.0" friction="2.2 0.02 0.01" condim="4" solref="0.004 1"/>
                </body>

                <!-- J6b: FINGER B (+X side, slides -X to close) -->
                <body name="finger_b" pos="0 0 0">
                  <inertial pos="{pad_b_x:.4f} {pad_b_y:.4f} {pad_z_mid:.4f}" mass="0.025" diaginertia="0.00002 0.00002 0.00002"/>
                  <joint name="J6_b" type="slide" axis="-1 0 0" range="0.0 0.024" damping="0.8" armature="0.005"/>
{geoms_xml("slide_b", "                  ")}
                  <geom name="pad_b" type="box" pos="{pad_b_x:.4f} 0.0 {pad_z_mid:.4f}" size="{pad_b_hx:.4f} 0.009 {pad_z_half:.4f}" rgba="0.2 0.8 0.3 0.0" friction="2.2 0.02 0.01" condim="4" solref="0.004 1"/>
                </body>
              </body>
            </body>
          </body>
        </body>
      </body>
    </body>

    <!-- BLACK 3D-PRINTED SHAPE-SORTER TARGET TRAY (5 pockets along Y, centered at y=0, clear of all legs) -->
    <body name="shape_sorter_tray" pos="0.175 0.000 0.0" euler="0 0 1.5708">
      <!-- Visual STL mesh -->
      <geom name="tray_vis" type="mesh" mesh="shape_sorter_tray" material="tray_mat" contype="0" conaffinity="0"/>
      <!-- Real physics floor & pocket walls (38mm Y-interior so 32mm egg + all 4 blocks seat cleanly) -->
      <geom name="tray_floor" type="box" pos="0 0 0.003" size="0.110 0.026 0.003" rgba="0 0 0 0" friction="1.0 0.02 0.01"/>
      <geom name="tray_wall_front" type="box" pos="0 -0.0225 0.011" size="0.110 0.0035 0.011" rgba="0 0 0 0"/>
      <geom name="tray_wall_back"  type="box" pos="0  0.0225 0.011" size="0.110 0.0035 0.011" rgba="0 0 0 0"/>
      <geom name="tray_div_0" type="box" pos="-0.105 0 0.011" size="0.005 0.026 0.011" rgba="0 0 0 0"/>
      <geom name="tray_div_1" type="box" pos="-0.0615 0 0.011" size="0.005 0.026 0.011" rgba="0 0 0 0"/>
      <geom name="tray_div_2" type="box" pos="-0.0205 0 0.011" size="0.005 0.026 0.011" rgba="0 0 0 0"/>
      <geom name="tray_div_3" type="box" pos="0.0205 0 0.011" size="0.005 0.026 0.011" rgba="0 0 0 0"/>
      <geom name="tray_div_4" type="box" pos="0.0605 0 0.011" size="0.004 0.026 0.011" rgba="0 0 0 0"/>
      <geom name="tray_div_5" type="box" pos="0.106 0 0.011" size="0.004 0.026 0.011" rgba="0 0 0 0"/>
    </body>

    <!-- 5 PICKABLE OBJECTS MATCHING ALL 5 POCKETS OF SHAPE_SORTER_TRAY -->
    <!-- 1. BLUE CYLINDER -> Slot #1 (y=-0.082) -->
    <body name="block_blue" pos="0.116 -0.076 0.025">
      <freejoint name="fj_blue"/>
      <inertial pos="0 0 0" mass="0.030" diaginertia="0.000008 0.000008 0.000004"/>
      <geom name="block_blue_vis" type="mesh" mesh="block_cylinder" rgba="0.14 0.56 0.88 1" contype="0" conaffinity="0"/>
      <geom name="block_blue_col" type="cylinder" size="0.01075 0.025" rgba="0 0 0 0" friction="1.8 0.02 0.01" condim="4" solref="0.004 1"/>
    </body>

    <!-- 2. PURPLE SQUARE -> Slot #2 (y=-0.041) -->
    <body name="block_purple" pos="0.122 -0.038 0.025">
      <freejoint name="fj_purple"/>
      <inertial pos="0 0 0" mass="0.032" diaginertia="0.000009 0.000009 0.000005"/>
      <geom name="block_purple_vis" type="mesh" mesh="block_square" rgba="0.52 0.25 0.78 1" contype="0" conaffinity="0"/>
      <geom name="block_purple_col" type="box" size="0.01075 0.01075 0.025" rgba="0 0 0 0" friction="1.8 0.02 0.01" condim="4" solref="0.004 1"/>
    </body>

    <!-- 3. EMERALD HEXAGON -> Slot #3 (y=0.000) -->
    <body name="block_green" pos="0.116 0.000 0.025">
      <freejoint name="fj_green"/>
      <inertial pos="0 0 0" mass="0.030" diaginertia="0.000008 0.000008 0.000004"/>
      <geom name="block_green_vis" type="mesh" mesh="block_hexagon" rgba="0.16 0.68 0.44 1" contype="0" conaffinity="0"/>
      <geom name="block_green_col" type="cylinder" size="0.0102 0.025" rgba="0 0 0 0" friction="1.8 0.02 0.01" condim="4" solref="0.004 1"/>
    </body>

    <!-- 4. AMBER TRIANGLE -> Slot #4 (y=+0.041) -->
    <body name="block_orange" pos="0.122 0.038 0.025">
      <freejoint name="fj_orange"/>
      <inertial pos="0 0 0" mass="0.028" diaginertia="0.000008 0.000008 0.000004"/>
      <geom name="block_orange_vis" type="mesh" mesh="block_triangle" rgba="0.92 0.50 0.14 1" contype="0" conaffinity="0"/>
      <geom name="block_orange_col" type="cylinder" size="0.0098 0.025" rgba="0 0 0 0" friction="1.8 0.02 0.01" condim="4" solref="0.004 1"/>
    </body>

    <!-- 5. CREAM FLAT-BOTTOM EGG -> Slot #5 (y=+0.082) -->
    <body name="block_egg" pos="0.118 0.078 0.0183">
      <freejoint name="fj_egg"/>
      <inertial pos="0 0 0" mass="0.034" diaginertia="0.000010 0.000010 0.000006"/>
      <geom name="block_egg_vis" type="mesh" mesh="block_egg_flat_bottom" rgba="0.96 0.89 0.76 1" contype="0" conaffinity="0"/>
      <geom name="block_egg_col" type="cylinder" size="0.0155 0.0183" rgba="0 0 0 0" friction="2.0 0.02 0.01" condim="4" solref="0.004 1"/>
    </body>
  </worldbody>

  <actuator>
    <position name="act_J1" joint="J1" kp="18" kv="2.5" forcerange="-8 8"/>
    <position name="act_J2" joint="J2" kp="24" kv="3.5" forcerange="-10 10"/>
    <position name="act_J3" joint="J3" kp="22" kv="3.0" forcerange="-10 10"/>
    <position name="act_J4" joint="J4" kp="14" kv="2.0" forcerange="-6 6"/>
    <position name="act_J5" joint="J5" kp="8"  kv="1.2" forcerange="-4 4"/>
    <position name="act_J6a" joint="J6_a" kp="120" kv="8.0" forcerange="-12 12"/>
    <position name="act_J6b" joint="J6_b" kp="120" kv="8.0" forcerange="-12 12"/>
  </actuator>
</mujoco>
"""
    xml_path = OUT_DIR / "open_arm_5dof_scene.xml"
    xml_path.write_text(xml, encoding="utf-8")
    print(f"Wrote {xml_path}")

    # Verify load + render test frames
    model = mujoco.MjModel.from_xml_path(str(xml_path))
    data = mujoco.MjData(model)
    # Give arm a nice ready pose
    data.qpos[0:5] = [0.0, 0.35, 0.65, 0.55, 0.0]
    data.ctrl[0:5] = [0.0, 0.35, 0.65, 0.55, 0.0]
    mujoco.mj_forward(model, data)

    with mujoco.Renderer(model, height=540, width=960) as r:
        r.update_scene(data, camera="main_cam")
        Image.fromarray(r.render()).save(OUT_DIR / "test_main.png")
        r.update_scene(data, camera="a03s_cam")
        Image.fromarray(r.render()).save(OUT_DIR / "test_a03s.png")
    print("Saved test_main.png and test_a03s.png successfully!")


if __name__ == "__main__":
    main()

