# `open_arm_5dof` · MuJoCo 3D Physics Simulation (Galaxy A03s Overhead + Web Control)

Mô phỏng vật lý 3D đầy đủ trên **MuJoCo** cho cánh tay robot `open_arm_5dof` kèm **giá đỡ camera Samsung Galaxy A03s** (ngàm chân đế #4 theo `cad/params.json`), **khay phân loại 5 ô (`shape_sorter_tray.stl`)** và HUD telemetry `web/control`.

![Keyframes Preview](demo_5objects_keyframes_grid.png)

## Video đầu ra
- [`open_arm_5dof_mujoco_a03s_5objects.mp4`](open_arm_5dof_mujoco_a03s_5objects.mp4) — 1280×720 @ 30fps (31.0s), gắp vật lý 5/5 vật (Trụ xanh, Vuông tím, Lục giác xanh lá, Tam giác cam, Trứng đế phẳng) vào đúng 5 ô khay kèm PiP camera overhead Galaxy A03s (`54.6° FOV`).

## Chạy lại mô phỏng
Yêu cầu: Python 3.10+, `mujoco`, `numpy`, `trimesh`, `opencv-python`, `pillow`, và `ffmpeg` trong `PATH`.

```bash
python sim/mujoco/build_mujoco_scene.py
python sim/mujoco/run_mujoco_demo.py
```
