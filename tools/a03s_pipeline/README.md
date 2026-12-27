# Pipeline camera A03s → máy tính (USB)

Camera **Samsung Galaxy A03s (SM-A037F, Android 13)** gắn trên giá đỡ `a03s_stand_*`
của cánh tay `open_arm_5dof`, camera sau chúc 82° xuống tâm bàn thao tác (165, 0, 0).
Pipeline này đưa khung hình camera về Python/OpenCV trên máy tính qua **đúng sợi cáp
USB**, phục vụ nhận diện phôi hình học (tròn / vuông / ngôi sao) cho bài gắp–thả.

## Kiến trúc

```
A03s (camera2, qua shell của scrcpy)                PC (Windows)
┌─────────────────────────────┐    USB    ┌────────────────────────────────────────┐
│  scrcpy-server              │ ────────► │ scrcpy.exe --video-source=camera       │
│  (được scrcpy push tự động) │           │   --record=\\.\pipe\a03s_camera_<pid>  │
└─────────────────────────────┘           └───────────────┬────────────────────────┘
                                                          │ MKV H.264 (named pipe)
                              ┌───────────────────────────▼──────────────────┐
                              │ Python: win32pipe đọc luồng                  │
                              │   → ffmpeg stdin → rawvideo bgr24 → stdout   │
                              │   → thread tách frame, giữ frame mới nhất    │
                              └──────────────────────────────────────────────┘
```

- **Không cài app nào trên điện thoại** — chỉ cần *USB debugging* (đã bật, máy đã authorize).
- scrcpy 5.x trên Windows đã bỏ chế độ `--record=-` (stdout), nên module dùng
  **Windows named pipe** làm đích ghi; Python đọc pipe rồi đẩy qua ffmpeg.
- Đã kiểm chứng thực tế: **~30 fps ổn định, ~520 KB/s**, trễ tổng thể < 0,5 s.

## Yêu cầu trên máy tính

| Thành phần | Cài đặt | Kiểm tra |
|---|---|---|
| scrcpy ≥ 2 | `winget install Genymobile.scrcpy` | `scrcpy --version` |
| ffmpeg | `winget install Gyan.FFmpeg` | `ffmpeg -version` |
| Python ≥ 3.10 + `opencv-python`, `numpy`, `pywin32` | `pip install opencv-python numpy pywin32` | `python -c "import cv2, win32pipe"` |
| adb (đi kèm Android SDK platform-tools) | có sẵn trên máy | dùng qua scrcpy, không cần gọi trực tiếp |

## Dùng nhanh

```bash
cd tools/a03s_pipeline

python a03s_camera.py --snapshot snap.png     # chụp 1 ảnh thử (camera sau)
python a03s_camera.py --fps-test 5            # đo fps thực tế
python a03s_camera.py --viewer                # cửa sổ xem trực tiếp (ESC thoát)

# Tùy chọn:
python a03s_camera.py --camera-id 1 --snapshot front.png   # camera trước
A03S_CAMERA_SIZE=3264x2448 python a03s_camera.py --snapshot hires.png
```

## Dùng làm thư viện trong bộ nhận diện phôi

```python
from a03s_camera import A03sCamera

cam = A03sCamera()                      # camera sau, 1920x1080@30
with cam:
    ok, frame, ts = cam.read()          # frame numpy (1080, 1920, 3) BGR
    if ok:
        # choppable region: bàn thao tác nhìn từ trên — hiệu chỉnh
        # homography 4 điểm sau khi lắp giá đỡ, rồi warp về top-down
        ...
```

Gợi ý hiệu chỉnh: đặt 4 điểm chuẩn in 3D ở 4 góc vùng gắp (bán kính 200 mm quanh
tâm bàn), `cv2.getPerspectiveTransform` → ảnh top-down chuẩn tỷ lệ mm/px; từ đó
segment màu/khối lượng hình học tìm tròn–vuông–ngôi sao, tính toạ độ (x, y) gửi
cho động học nghịch (`matlab/open_arm_5dof_kinematics.m`) rồi phát lệnh `J`/`G` qua Serial
115200 xuống Uno + PCA9685.

## Kiểm tra độ bền luồng (soak test)

```bash
python a03s_stream_test.py --minutes 5          # mặc định 1280x720 cho nhẹ RAM
python a03s_stream_test.py --minutes 5 --size 1920x1080
```

Đo mỗi 0.5 s: fps theo cửa sổ 10 s, độ sáng, tương phản, độ nét (var Laplacian);
phát hiện: luồng đứt (tự nối lại, tối đa 5 lần), stall > 1 s, frame đóng băng
(watchdog trong `A03sCamera.read`), brightness/sharpness tụt sâu so với median
trượt 60 s. Xuất `soak_log.csv`, `soak_events.json`, `soak_chart.png` (vẽ bằng
tiến trình con riêng — máy hết RAM thì biểu đồ chết chứ kết quả đo không mất).

Kết quả đo thực tế 2026-11-20 (1280×720, 5 phút, 600 mẫu): **0 lần đứt, 0 stall,
FPS TB 30.0 (min 29.5 / max 30.3), 0 sự kiện tụt chất lượng.**

Lưu ý đã gặp trên máy này: khi RAM commit cạn (SolidWorks + MATLAB đang mở),
ffmpeg có thể chết bằng `Cannot allocate memory` — bản mới của `a03s_camera.py`
đã truyền lỗi ra `read()` (watchdog frame đóng băng 3 s) nên caller nối lại được;
chạy ở 1280×720 để giảm một nửa bộ nhớ mỗi frame (6.2 MB → 2.7 MB).

## Xem live NGAY TRÊN MÀN HÌNH ĐIỆN THOẠI

scrcpy lấy camera ở tầng hệ thống nên **màn hình điện thoại không tự hiển thị
hình camera** (và app Camera mặc định không mở được khi pipeline đang chạy).
Muốn nhìn qua màn hình điện thoại trong lúc pipeline chạy, bật relay trên máy
tính — nó phát lại khung hình lên mạng nội bộ dạng MJPEG:

```bash
python a03s_relay.py --enhance          # phòng tối thì tự làm sáng, đủ sáng thì giữ nguyên
```

Rồi trên **điện thoại** (cùng Wi-Fi với máy tính) mở trình duyệt vào địa chỉ
mà chương trình in ra, ví dụ `http://192.168.1.45:8123/`. Trang có ảnh live
~12 fps kèm `--enhance`. Endpoint: `/` trang xem · `/stream` luồng MJPEG ·
`/snap.jpg` chụp nhanh. Nếu Windows Firewall hỏi lần đầu, chọn **Allow** cho
mạng riêng. Không cùng Wi-Fi thì dùng USB tethering + `adb reverse tcp:8123
tcp:8123` rồi mở `http://localhost:8123/` trên điện thoại.

### Dùng với trang điều khiển web (gắp tự động)

1. Cắm A03s vào máy tính bằng cáp USB có dữ liệu (máy đã cho phép gỡ lỗi USB).
2. **Đúp chuột `start_a03s.bat`** (thư mục này). File tự kiểm tra Python, cài
   `opencv-python numpy pywin32` nếu thiếu, kiểm tra scrcpy / ffmpeg rồi chạy
   `a03s_relay.py --enhance`. Giữ cửa sổ mở suốt lúc dùng camera.
3. Trên **cùng máy tính**, mở https://open-arm-control.vercel.app bằng Chrome/Edge →
   mục *Camera gắp tự động* → **Bật camera**. Chrome hỏi quyền truy cập mạng cục bộ
   thì bấm **Cho phép**. Từ lần sau trang tự bật camera khi relay chạy.

Relay tự nối lại khi điện thoại chưa cắm, bị rút cáp hay camera đang bị app khác
giữ; trước mỗi lần mở nó tắt DroidCam / Iriun / app Camera Samsung trên điện thoại qua adb (bỏ bằng
`--keep-apps`). Lý do lỗi hiện ở `http://localhost:8123/status` và trên trang web.

**Cáp USB chập chờn** (Windows kêu "tinh tinh", relay báo `Device disconnected`): `start_a03s.bat`
chạy relay với `--wifi`. Nếu điện thoại đang bật Wi-Fi, cùng mạng với máy tính, relay chuyển adb
sang Wi-Fi (`adb tcpip 5555` + `adb connect <ip>:5555`) ngay lần đầu cắm cáp; từ đó hình đi qua
Wi-Fi, cáp chỉ để sạc. Không nối được (khác mạng, mạng trường chặn) thì relay tự quay về cáp USB.
Muốn chỉ dùng cáp, không đụng tới Wi-Fi: đúp `start_a03s_usb.bat`.

**Nhật ký tự lưu:** khi relay đang chạy, trang điều khiển tự gửi nhật ký, góc lệnh 6 khớp và số hiệu chỉnh
về `POST /nhatky`; relay ghi vào `nhat_ky/<ngày>.jsonl` trên chính máy đó (không đưa lên git). Chỉ nhận từ
trang điều khiển mở trên cùng máy.

Endpoint: `/` trang xem · `/stream?fps=N` MJPEG (5…30) · `/snap.jpg` ·
`/status` JSON `{ok, error, w, h, fps, age_ms, restarts}`. Mọi phản hồi có CORS +
`Access-Control-Allow-Private-Network`, nên trang HTTPS công khai đọc được điểm ảnh.
Trang web giải từng JPEG lên canvas rồi biến thành MediaStream, nên hiệu chỉnh,
mặt bàn và gắp tự động chạy như với webcam. Địa chỉ relay đổi được bằng nút ⚙.

Muốn xem nhanh không cần pipeline: tắt pipeline, mở app Camera mặc định của
điện thoại là thấy trực tiếp (nhưng lúc đó không chạy nhận diện được).

## Tiền xử lý ảnh cho bộ nhận diện

```bash
python a03s_preprocess.py vao.png truoc_sau.png   # so sánh trước|sau
```

`enhance(frame)`: ảnh đủ sáng (median ≥ 115) thì giữ nguyên; ảnh tối thì gamma tự động (nhân đều ba kênh nên không nhạt màu) đưa độ sáng median về ~115 (ảnh tối trong phòng
đo thực tế mean 49 → 124) + CLAHE kênh L (LAB) kéo chi tiết vùng tối; độ nét
varLap tăng ~9× trên ảnh rất tối. Áp trước khi segment màu/hình dạng phôi;
trên bàn đủ đèn thì ảnh giữ nguyên.

## Khắc phục sự cố

| Hiện tượng | Nguyên nhân & cách xử lý |
|---|---|
| `KHÔNG nhận được khung hình nào` | Điện thoại chưa authorize: mở khoá A03s, bấm **Allow** trên hộp thoại USB debugging. Rút–cắm cáp nếu hộp thoại không hiện. |
| Ảnh toàn đen (camera sau) | Điện thoại đang nằm úp, camera sau chạm bàn. Đây là hành vi đúng của pipeline — lắp lên giá đỡ là thấy bàn. Test nhanh: `--camera-id 1` xem camera trước. |
| `scrcpy không nối vào pipe` | Một tiến trình scrcpy cũ còn treo: đóng hết `scrcpy.exe` trong Task Manager rồi chạy lại. |
| `Thiếu pywin32` | `pip install pywin32` |
| FPS thấp, giật | Bỏ cửa sổ khác đang dùng camera; giảm `--size 1280x720` (vẫn 16:9) hoặc `A03S_BITRATE=4M`. |
| Máy in log `1 file pushed` mỗi lần | Bình thường: scrcpy luôn đẩy `scrcpy-server` (0,7 MB) vào `/data/local/tmp` trước khi chạy. |

## Giới hạn đã biết

- scrcpy chiếm camera: khi pipeline chạy, app camera mặc định của điện thoại không mở được (và ngược lại).
- Camera sau của A03s lấy nét cố định (fixed focus, vùng sắc từ ~0,3 m) — khoảng cách camera đến bàn ~430 mm
  theo thiết kế giá đỡ nằm trong vùng nét; kiểm chứng thực tế sau khi lắp giá đỡ, nếu mờ thì cân nhắc zoom.
