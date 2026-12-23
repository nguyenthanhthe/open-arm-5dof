# Open Arm 5-DOF (`open_arm_5dof`)

Cánh tay robot 5 bậc tự do (5-DOF) + tay kẹp song song dẫn động bánh răng – thanh răng (kế thừa phần cơ khí kẹp từ Techniccontroller theo giấy phép MIT), giá đỡ camera Samsung Galaxy A03s gắn chân đế, điều khiển bằng Arduino Uno R3 + shield PCA9685, mô phỏng vật lý MuJoCo, mô hình mini-model teleoperation 6× WH148 và ứng dụng web WebSerial/MediaPipe.

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| [`cad/`](cad/README.md) | Thiết kế tham số OCP & SolidWorks 2026 (`parts/`, `step/`, `twin/`, `graphs/`), bộ STL in 3D không support (`stl/`), bản vẽ 2D (`drawings/`), mô hình hướng dẫn lắp 3D (`manual/`), giá đỡ A03s (`accessories/phone_stand_a03s/`), phụ tùng COTS (`cots/`), mã sinh CAD (`tools/`), bản quyền MIT kẹp Techniccontroller (`vendor/techniccontroller/`) |
| [`firmware/`](firmware/open_arm_5dof/README.md) | Firmware Arduino Uno + PCA9685 (`open_arm_5dof`), hiệu chuẩn góc giữa (`open_arm_calibrate_90`), kiểm tra servo và demo khớp |
| [`web/`](web/) | Hai trang tĩnh triển khai trên Vercel: `web/control/` (điều khiển WebSerial, gắp từ khuôn đầu sang khuôn đích (chỉ chỗ quả cầu và khối trụ, web suy ra 5 chỗ theo kích thước khuôn); camera A03s tự hiệu chỉnh với tay và nhận 5 lỗ khuôn đích (khuôn màu trên giấy trắng); chế độ **tờ mã**: in [`tools/to_ma/to_ma_a4.pdf`](tools/to_ma/to_ma_a4.pdf), kẹp thử 4 ô là web biết 5 lỗ và 5 vật, khuôn và vật màu gì cũng được; dự phòng: gắp theo tư thế đã lưu, dạy bằng tay qua webcam) và `web/manual/` (hướng dẫn lắp ráp 3D từng bước) |
| [`sim/mujoco/`](sim/mujoco/README.md) | Mô phỏng vật lý 3D MuJoCo (5 vật thể + khay phân loại + góc nhìn camera A03s) |
| [`matlab/`](matlab/README.md) | Động học thuận / nghịch giải tích, ma trận Jacobian và tự kiểm thử trên MATLAB |
| [`tools/`](tools/) | Script điều khiển tay cầm Xbox (`open_arm_gamepad.py`), gắp thả tự động (`open_arm_gap_vat.py`), kiểm tra mượt Stage 1 và pipeline camera USB `a03s_pipeline/` (đúp `start_a03s.bat` để mở camera cho trang điều khiển) |
| [`docs/`](docs/) | [Nối dây từng khớp](docs/NOI_DAY_TUNG_KHOP.md), Hướng dẫn lắp mini-model 6× WH148, sơ đồ nguyên lý mạch điện (`mach-dien/`), danh mục việc cần làm (`TODO.md`) |

## Chạy nhanh

### 1. Build trang web điều khiển & hướng dẫn 3D
```bash
node web/control/build.mjs
node web/manual/build.mjs
```
Mở thử cục bộ bằng Python HTTP server:
```bash
python -m http.server 8792 --directory web/control/public
python -m http.server 8793 --directory web/manual/public
```

### 2. Kiểm tra bộ STL in 3D & CAD
```bash
python cad/tools/oa_verify_print_batch.py
python cad/tools/make_manual_5dof.py --check-poses
```
*(Nếu dùng SolidWorks MCP, cài đặt server ngoài repo tại `D:\Tools\solidworks-mcp` theo `.mcp.json` hoặc đặt biến môi trường `SOLIDWORKS_MCP_DIR`.)*

### 3. Mô phỏng vật lý MuJoCo
```bash
python sim/mujoco/build_mujoco_scene.py
python sim/mujoco/run_mujoco_demo.py
```

### 4. Firmware & điều khiển qua máy tính
- Nạp `firmware/open_arm_5dof/open_arm_5dof.ino` lên Arduino Uno R3 (115200 bps, thư viện `Adafruit PWM Servo Driver`).
- Chạy test mượt: `python tools/stage_1_smooth_test.py` hoặc chạy tay cầm Xbox qua `run_gamepad_open_arm.cmd`.

## Giấy phép & Nguồn tham khảo
- Thiết kế cánh tay `open_arm_5dof`, firmware, mô phỏng và web do nhóm tác giả phát triển.
- Cụm kẹp song song cơ sở trong `cad/vendor/techniccontroller/` sử dụng theo [MIT License](cad/vendor/techniccontroller/license.txt).
