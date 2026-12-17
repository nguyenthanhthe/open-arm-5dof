#!/usr/bin/env python3
"""
MuJoCo 3D Physics Simulation & HD Video Renderer for open_arm_5dof + Galaxy A03s Overhead Vision + Web Control.
Full 5-object Shape Sorter sequence:
  1. Blue Cylinder   -> Slot #1 (y=-82mm)
  2. Purple Square   -> Slot #2 (y=-41mm)
  3. Green Hexagon   -> Slot #3 (y=  0mm)
  4. Orange Triangle -> Slot #4 (y=+41mm)
  5. Cream Egg       -> Slot #5 (y=+82mm)
"""
from __future__ import annotations

import math
import subprocess
from pathlib import Path
import numpy as np
import mujoco
import cv2
from PIL import Image, ImageDraw, ImageFont

SIM_DIR = Path(__file__).resolve().parent / "build"
XML_PATH = SIM_DIR / "open_arm_5dof_scene.xml"
ARTIFACT_DIR = Path(__file__).resolve().parent
OUT_MP4 = ARTIFACT_DIR / "open_arm_5dof_mujoco_a03s_5objects.mp4"
OUT_GRID = ARTIFACT_DIR / "demo_5objects_keyframes_grid.png"

# Exact CAD link parameters (meters)
H2 = 0.128
L1 = 0.120
L2 = 0.087
Y_OFF = 0.0169
L_TIP = 0.1179  # ee_tip offset below J4 along hand +Z

GRIP_OPEN = 0.001       # ~43.8 mm gap
GRIP_CLOSE_BLK = 0.0155 # ~14.8 mm commanded -> clamps ~20-21.5 mm blocks tightly
GRIP_CLOSE_EGG = 0.0105 # ~24.8 mm commanded -> clamps 31.0 mm egg cleanly


def solve_ik(x: float, y: float, z: float, yaw_tool: float = 0.0) -> np.ndarray:
    """Analytical 5-DOF IK with gripper pointing straight vertically down (q2+q3+q4 = pi)."""
    R = math.hypot(x, y)
    if R < Y_OFF + 0.02:
        raise ValueError(f"Target too close to base: R={R:.4f}")
    q1 = math.atan2(y, x) - math.asin(Y_OFF / R)
    r = math.sqrt(max(R * R - Y_OFF * Y_OFF, 1e-9))

    z4 = z + L_TIP
    dr = r
    dz = z4 - H2
    d = math.hypot(dr, dz)
    d_clamped = min(d, L1 + L2 - 1e-4)

    cos_q3 = (d_clamped * d_clamped - L1 * L1 - L2 * L2) / (2.0 * L1 * L2)
    cos_q3 = max(-1.0, min(1.0, cos_q3))
    q3 = math.acos(cos_q3)  # elbow-up (>= 0)

    alpha = math.atan2(dr, dz)
    beta = math.atan2(L2 * math.sin(q3), L1 + L2 * math.cos(q3))
    q2 = alpha - beta
    q4 = math.pi - q2 - q3
    q5 = q1 + yaw_tool
    return np.array([q1, q2, q3, q4, q5], dtype=np.float64)


def quintic(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * u * (10.0 + u * (-15.0 + 6.0 * u))


def project_world_to_cam(model: mujoco.MjModel, data: mujoco.MjData, cam_name: str,
                         pt_world: np.ndarray, width: int, height: int) -> tuple[int, int] | None:
    cid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, cam_name)
    cam_pos = data.cam_xpos[cid]
    cam_mat = data.cam_xmat[cid].reshape(3, 3)
    p_cam = cam_mat.T @ (pt_world - cam_pos)
    if p_cam[2] >= -1e-4:
        return None
    fovy_rad = math.radians(model.cam_fovy[cid])
    f = 0.5 * height / math.tan(0.5 * fovy_rad)
    u = width * 0.5 + f * (p_cam[0] / (-p_cam[2]))
    v = height * 0.5 - f * (p_cam[1] / (-p_cam[2]))
    return int(round(u)), int(round(v))


def load_font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/consolab.ttf" if bold else "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


FONT_TITLE = load_font(15, bold=True)
FONT_SUB = load_font(11, bold=False)
FONT_MONO = load_font(12, bold=False)
FONT_BADGE = load_font(12, bold=True)
FONT_SMALL = load_font(10, bold=True)

OBJ_STYLE = {
    "block_blue":   ("CYL", (70, 195, 255)),
    "block_purple": ("SQ",  (210, 110, 255)),
    "block_green":  ("HEX", (75, 225, 145)),
    "block_orange": ("TRI", (255, 165, 65)),
    "block_egg":    ("EGG", (245, 228, 185)),
}


def draw_hud_and_pip(main_rgb: np.ndarray, a03s_rgb: np.ndarray,
                     model: mujoco.MjModel, data: mujoco.MjData,
                     state_text: str, task_text: str,
                     block_positions: dict[str, np.ndarray],
                     pockets: list[tuple[str, np.ndarray, tuple[int, int, int]]],
                     sim_time: float, holding: bool, sorted_count: int) -> np.ndarray:
    H, W = main_rgb.shape[:2]
    img = Image.fromarray(main_rgb).convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # 1. Left Open-Arm Web Control Panel
    px, py, pw, ph = 18, 18, 268, 452
    draw.rounded_rectangle([px, py, px + pw, py + ph], radius=12,
                           fill=(15, 20, 30, 205), outline=(72, 130, 210, 180), width=2)
    draw.text((px + 14, py + 12), "OPEN-ARM 5DOF Â· WEB CTRL", font=FONT_TITLE, fill=(235, 242, 255, 255))
    draw.text((px + 14, py + 33), "MuJoCo 3D Physics + Galaxy A03s", font=FONT_SUB, fill=(145, 175, 215, 255))
    draw.line([px + 14, py + 53, px + pw - 14, py + 53], fill=(60, 80, 110, 180), width=1)

    state_colors = {
        "VISION DETECT": (38, 132, 235, 235),
        "APPROACH": (55, 160, 210, 235),
        "GRASP": (230, 145, 35, 235),
        "LIFT": (155, 95, 225, 235),
        "TRANSFER": (115, 105, 235, 235),
        "INSERT TRAY": (45, 185, 125, 235),
        "RELEASE": (45, 185, 125, 235),
        "HOME": (90, 110, 135, 235),
    }
    scol = state_colors.get(state_text, (60, 130, 220, 235))
    draw.rounded_rectangle([px + 14, py + 62, px + pw - 14, py + 90], radius=6, fill=scol)
    draw.text((px + 24, py + 68), f"STATE: {state_text}", font=FONT_BADGE, fill=(255, 255, 255, 255))
    draw.text((px + 14, py + 98), task_text, font=FONT_SUB, fill=(215, 225, 240, 255))

    # Progress bar (0..5 objects sorted)
    bx0, bx1, by0, by1 = px + 14, px + pw - 14, py + 116, py + 123
    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=3, fill=(35, 45, 62, 220))
    if sorted_count > 0:
        draw.rounded_rectangle([bx0, by0, int(bx0 + (sorted_count / 5.0) * (bx1 - bx0)), by1],
                               radius=3, fill=(75, 215, 135, 240))

    # Joint telemetry bars
    q_deg = np.degrees(data.qpos[0:5])
    grip_gap_mm = max(0.0, 45.85 - (data.qpos[5] + data.qpos[6]) * 1000.0)
    joints_info = [
        ("J1 Base",     q_deg[0], -90, 90),
        ("J2 Shoulder", q_deg[1], -90, 90),
        ("J3 Elbow",    q_deg[2], -135, 135),
        ("J4 Wrist P",  q_deg[3], -90, 90),
        ("J5 Wrist R",  q_deg[4], -90, 90),
    ]
    y0 = py + 136
    for name, val, lo, hi in joints_info:
        draw.text((px + 14, y0), name, font=FONT_SUB, fill=(180, 198, 222, 255))
        draw.text((px + pw - 62, y0), f"{val:+6.1f}Â°", font=FONT_MONO, fill=(235, 244, 255, 255))
        bx0, bx1, by0, by1 = px + 14, px + pw - 14, y0 + 16, y0 + 23
        draw.rounded_rectangle([bx0, by0, bx1, by1], radius=3, fill=(35, 45, 62, 220))
        frac = max(0.0, min(1.0, (val - lo) / (hi - lo)))
        fx = int(bx0 + frac * (bx1 - bx0))
        mid = int((bx0 + bx1) / 2)
        draw.rounded_rectangle([min(mid, fx), by0, max(mid, fx), by1], radius=3, fill=(85, 175, 255, 240))
        y0 += 33

    # Gripper bar
    draw.text((px + 14, y0), "J6 Gripper", font=FONT_SUB, fill=(180, 198, 222, 255))
    draw.text((px + pw - 68, y0), f"{grip_gap_mm:4.1f} mm", font=FONT_MONO,
              fill=(115, 235, 165, 255) if holding else (235, 244, 255, 255))
    bx0, bx1, by0, by1 = px + 14, px + pw - 14, y0 + 16, y0 + 23
    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=3, fill=(35, 45, 62, 220))
    gfrac = max(0.0, min(1.0, grip_gap_mm / 46.0))
    draw.rounded_rectangle([bx0, by0, int(bx0 + gfrac * (bx1 - bx0)), by1], radius=3,
                           fill=(75, 215, 135, 240) if holding else (240, 175, 65, 240))

    # End-Effector XYZ + Sim Time
    ee_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, "ee_tip")
    ee_mm = data.site_xpos[ee_id] * 1000.0
    y_ee = y0 + 36
    draw.line([px + 14, y_ee - 6, px + pw - 14, y_ee - 6], fill=(60, 80, 110, 180), width=1)
    draw.text((px + 14, y_ee),
              f"EE: X={ee_mm[0]:5.1f}  Y={ee_mm[1]:+5.1f}  Z={ee_mm[2]:4.1f} mm",
              font=FONT_SMALL, fill=(195, 215, 240, 255))
    grip_st = "CONTACT: HOLDING" if holding else "CONTACT: OPEN"
    draw.text((px + 14, y_ee + 18), f"{grip_st}   |   Sorted: {sorted_count}/5   |   {sim_time:4.1f}s",
              font=FONT_SMALL, fill=(115, 235, 165, 255) if holding else (160, 180, 205, 255))

    # 2. Top-Right Live Galaxy A03s Overhead Camera PiP with projected CV detections
    pip_w, pip_h = 384, 216
    pip_x, pip_y = W - pip_w - 18, 18
    pip_cv = a03s_rgb.copy()
    ah, aw = pip_cv.shape[:2]

    for pname, pxyz, rgb_col in pockets:
        uv = project_world_to_cam(model, data, "a03s_cam", pxyz, aw, ah)
        if uv is not None:
            cv2.drawMarker(pip_cv, uv, rgb_col, markerType=cv2.MARKER_CROSS, markerSize=8, thickness=1)
            cv2.circle(pip_cv, uv, 6, rgb_col, 1, cv2.LINE_AA)

    for bname, bxyz in block_positions.items():
        uv = project_world_to_cam(model, data, "a03s_cam", bxyz, aw, ah)
        if uv is not None:
            lbl, col = OBJ_STYLE[bname]
            r = 16 if bname == "block_egg" else 13
            cv2.rectangle(pip_cv, (uv[0] - r, uv[1] - r), (uv[0] + r, uv[1] + r), col, 2)
            cv2.circle(pip_cv, uv, 2, col, -1)
            cv2.putText(pip_cv, lbl, (uv[0] - 12, uv[1] - r - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.34, col, 1, cv2.LINE_AA)

    draw.rounded_rectangle([pip_x - 3, pip_y - 3, pip_x + pip_w + 3, pip_y + pip_h + 29],
                           radius=10, fill=(15, 20, 30, 220), outline=(72, 130, 210, 200), width=2)
    draw.ellipse([pip_x + 10, pip_y + 7, pip_x + 19, pip_y + 16], fill=(235, 65, 65, 255))
    draw.text((pip_x + 25, pip_y + 4), "LIVE Â· GALAXY A03s OVERHEAD CAM (54.6Â° FOV)",
              font=FONT_SMALL, fill=(235, 242, 255, 255))

    img = Image.alpha_composite(img, overlay)
    pip_pil = Image.fromarray(cv2.resize(pip_cv, (pip_w, pip_h)))
    img.paste(pip_pil, (pip_x, pip_y + 24))

    # Bottom caption strip
    strip = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(strip)
    sd.rounded_rectangle([W // 2 - 285, H - 40, W // 2 + 285, H - 12], radius=8,
                         fill=(15, 20, 30, 195), outline=(72, 130, 210, 150), width=1)
    sd.text((W // 2 - 270, H - 33),
            "open_arm_5dof Â· Full 5-Object Shape Sorter Simulation (A03s Vision + Web Control)",
            font=FONT_SUB, fill=(225, 236, 252, 255))
    img = Image.alpha_composite(img, strip)

    return np.array(img.convert("RGB"))


def main():
    model = mujoco.MjModel.from_xml_path(str(XML_PATH))
    data = mujoco.MjData(model)

    mujoco.mj_resetData(model, data)
    q_home = np.array([0.0, 0.25, 0.75, 0.70, 0.0])
    data.qpos[0:5] = q_home
    data.qpos[5:7] = [GRIP_OPEN, GRIP_OPEN]
    data.ctrl[0:5] = q_home
    data.ctrl[5:7] = [GRIP_OPEN, GRIP_OPEN]
    mujoco.mj_forward(model, data)

    # Settle physics 0.2s
    for _ in range(100):
        mujoco.mj_step(model, data)

    # 5 tasks matching all 5 pockets of shape_sorter_tray at (0.175, 0.000, 0.0) rotated +90 deg
    tasks = [
        ("block_blue",   "1/5: Blue Cylinder -> Slot #1",   np.array([0.175, -0.082, 0.020]), 0.030, 0.044, GRIP_CLOSE_BLK),
        ("block_purple", "2/5: Purple Square -> Slot #2",   np.array([0.175, -0.041, 0.020]), 0.030, 0.044, GRIP_CLOSE_BLK),
        ("block_green",  "3/5: Green Hexagon -> Slot #3",   np.array([0.175,  0.000, 0.020]), 0.030, 0.044, GRIP_CLOSE_BLK),
        ("block_orange", "4/5: Orange Triangle -> Slot #4", np.array([0.175,  0.041, 0.020]), 0.030, 0.044, GRIP_CLOSE_BLK),
        ("block_egg",    "5/5: Flat-Bottom Egg -> Slot #5", np.array([0.175,  0.082, 0.020]), 0.021, 0.034, GRIP_CLOSE_EGG),
    ]

    body_ids = {t[0]: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, t[0]) for t in tasks}
    pockets_vis = [(OBJ_STYLE[t[0]][0], t[2], OBJ_STYLE[t[0]][1]) for t in tasks]

    # Verify IK for all 5 pick & drop positions
    ee_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, "ee_tip")
    max_ik_err = 0.0
    for bname, _, slot, z_pick, z_drop, _ in tasks:
        p = data.xpos[body_ids[bname]].copy()
        for pt in [(p[0], p[1], z_pick), (slot[0], slot[1], z_drop)]:
            q = solve_ik(*pt)
            tmp = mujoco.MjData(model)
            tmp.qpos[0:5] = q
            mujoco.mj_forward(model, tmp)
            err = np.linalg.norm(tmp.site_xpos[ee_id] - np.array(pt)) * 1000.0
            max_ik_err = max(max_ik_err, err)
    print(f"All 10 IK waypoints verified! Max IK error: {max_ik_err:.2f} mm")

    def wp_xyz(x, y, z, grip, dur, state, task, hold, sorted_cnt):
        return (dur, solve_ik(x, y, z), grip, state, task, hold, sorted_cnt)

    # Build snappy, smooth 5-object pick-and-place trajectory (~32s total)
    waypoints = [
        (0.8, q_home, GRIP_OPEN, "VISION DETECT", "A03s Vision: 5 Objects Localized", False, 0),
    ]
    for idx, (bname, label, slot, z_pick, z_drop, g_close) in enumerate(tasks):
        p = data.xpos[body_ids[bname]].copy()
        waypoints.extend([
            wp_xyz(p[0],    p[1],    0.115,  GRIP_OPEN, 0.85, "APPROACH",    label, False, idx),
            wp_xyz(p[0],    p[1],    z_pick, GRIP_OPEN, 0.70, "APPROACH",    label, False, idx),
            wp_xyz(p[0],    p[1],    z_pick, g_close,   0.55, "GRASP",       label, True,  idx),
            wp_xyz(p[0],    p[1],    0.125,  g_close,   0.80, "LIFT",        label, True,  idx),
            wp_xyz(slot[0], slot[1], 0.125,  g_close,   0.85, "TRANSFER",    label, True,  idx),
            wp_xyz(slot[0], slot[1], z_drop, g_close,   0.75, "INSERT TRAY", label, True,  idx),
            wp_xyz(slot[0], slot[1], z_drop, GRIP_OPEN, 0.40, "RELEASE",     label, False, idx + 1),
            wp_xyz(slot[0], slot[1], 0.120,  GRIP_OPEN, 0.65, "LIFT",        label, False, idx + 1),
        ])
    waypoints.extend([
        (1.0, q_home, GRIP_OPEN, "HOME", "Complete: 5/5 Objects Sorted!", False, 5),
        (0.8, q_home, GRIP_OPEN, "HOME", "Complete: 5/5 Objects Sorted!", False, 5),
    ])

    fps = 30
    dt = model.opt.timestep
    steps_per_frame = int(round((1.0 / fps) / dt))
    W, H = 1280, 720

    ffmpeg_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(fps),
        "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(OUT_MP4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)

    max_z = {t[0]: 0.0 for t in tasks}
    captured_keyframes = []
    total_frames = sum(int(round(w[0] * fps)) for w in waypoints)
    keyframe_indices = set(np.linspace(20, total_frames - 15, 6, dtype=int).tolist())

    prev_q = q_home.copy()
    prev_grip = GRIP_OPEN
    frame_idx = 0
    sim_time = 0.0

    with mujoco.Renderer(model, height=H, width=W) as r_main, \
         mujoco.Renderer(model, height=360, width=640) as r_a03s:
        for dur, tgt_q, tgt_grip, state_lbl, task_lbl, is_hold, sorted_cnt in waypoints:
            n_frames = int(round(dur * fps))
            for k in range(n_frames):
                u = quintic((k + 1) / max(n_frames, 1))
                cmd_q = prev_q + u * (tgt_q - prev_q)
                cmd_g = prev_grip + u * (tgt_grip - prev_grip)
                data.ctrl[0:5] = cmd_q
                data.ctrl[5] = cmd_g
                data.ctrl[6] = cmd_g

                for _ in range(steps_per_frame):
                    mujoco.mj_step(model, data)
                    sim_time += dt

                bpos = {}
                for bname, bid in body_ids.items():
                    pos = data.xpos[bid].copy()
                    bpos[bname] = pos
                    max_z[bname] = max(max_z[bname], float(pos[2]))

                r_main.update_scene(data, camera="main_cam")
                main_rgb = r_main.render()
                r_a03s.update_scene(data, camera="a03s_cam")
                a03s_rgb = r_a03s.render()

                comp = draw_hud_and_pip(main_rgb, a03s_rgb, model, data,
                                        state_lbl, task_lbl, bpos, pockets_vis,
                                        sim_time, is_hold, sorted_cnt)
                proc.stdin.write(comp.tobytes())

                if frame_idx in keyframe_indices:
                    captured_keyframes.append(comp.copy())
                frame_idx += 1

            prev_q = tgt_q.copy()
            prev_grip = tgt_grip

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg exited with code {ret}")

    if captured_keyframes:
        thumbs = [Image.fromarray(f).resize((480, 270), Image.Resampling.LANCZOS) for f in captured_keyframes[:6]]
        grid = Image.new("RGB", (480 * 3, 270 * 2))
        for i, th in enumerate(thumbs):
            grid.paste(th, ((i % 3) * 480, (i // 3) * 270))
        grid.save(OUT_GRID)

    print(f"DONE! Video saved: {OUT_MP4} ({OUT_MP4.stat().st_size / 1e6:.2f} MB, {frame_idx} frames, {sim_time:.1f}s)")
    for bname, _, slot, _, _, _ in tasks:
        fp = data.xpos[body_ids[bname]]
        err = np.linalg.norm(fp[:2] - slot[:2]) * 1000.0
        print(f"  {bname:14s}: max_z={max_z[bname]*1000:5.1f}mm | final=({fp[0]*1000:5.1f}, {fp[1]*1000:+5.1f}, {fp[2]*1000:4.1f})mm | slot_err={err:4.1f}mm")


if __name__ == "__main__":
    main()

