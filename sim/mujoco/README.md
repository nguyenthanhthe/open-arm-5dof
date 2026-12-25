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

## Thả vào khuôn đích với lỗ đúng kích thước
`sim_khuon_dich.py` dùng `cad/stl/khuon_2_dich.stl` (khe 1,0 mm, miệng vát 45°). Thành lỗ dựng đúng kích thước, vật va chạm bằng hình thật, nằm xoay ngẫu nhiên, ma sát 0,2, mỗi ngón ép tối đa 4,2 N.

```bash
python sim/mujoco/sim_khuon_dich.py --hinh     # một lượt có hình: khuon_dich_5vat.png, khuon_dich_5vat.mp4
python sim/mujoco/sim_khuon_dich.py --thu 30   # thử nhiều mức sai số, so với khay gốc: ket_qua_khuon_dich.json
```

Giá đỡ A03s theo thiết kế ban đầu được bỏ khỏi cảnh này; điện thoại đặt ở vị trí ước lượng từ hình camera ngày 25/12/2026.

Mô phỏng chưa có độ rơ servo, độ võng khâu và sai số nhận dạng của camera; các sai số này được thay bằng sai số ngẫu nhiên lúc gắp và lúc thả.
