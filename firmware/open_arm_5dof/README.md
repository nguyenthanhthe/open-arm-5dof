# Firmware open_arm_5dof (Arduino Uno + shield PCA9685)

Điều khiển 6 servo của cánh tay 5 bậc tự do: J1 đế, J2 vai, J3 khuỷu, J4 gập cổ tay (MG996R),
J5 xoay bàn tay, J6 tay kẹp (MG90S). Máy tính gửi lệnh qua USB Serial, 115200 bps.

| Khớp | J1 | J2 | J3 | J4 | J5 | Kẹp |
|---|---|---|---|---|---|---|
| Kênh PCA9685 | 0 | 1 | 2 | 3 | 4 | 5 |
| Giới hạn | ±90° | −30…+90° | −80…+90° | −85…+90° | −28…+115° | 0…45 mm |

Servo chỉ quay được 180° nên J3 dừng ở −80°, J4 ở −85°, J5 ở +115°. J5 chạm cơ khí ở −34° nên dừng ở −28°.

## Lệnh (giao thức 3)

| Lệnh | Tác dụng | Trả lời |
|---|---|---|
| `J q1 q2 q3 q4 q5` | góc 5 khớp (độ), đúng quy ước của `matlab/open_arm_5dof_kinematics.m` | im lặng; `WARN CLAMPED` nếu bị kẹp |
| `G w` | độ mở tay kẹp ngón trượt, mm (0 khép = 2144 µs … 45 mở = 600 µs, tỉ lệ thuận) | như trên |
| `M t q1 … q5` | đi mượt tới 5 góc trong `t` giây (quỹ đạo bậc 5, mọi khớp tới cùng lúc) | `OK M <t thật>` |
| `F v` | tốc độ tối đa `v` °/s (22,5…180) cho J, M, G; trang web dùng khi tay chạy theo bàn tay qua camera. `E`, `H`, `!` đưa về 67,5 | `OK F <v thật>` |
| `H` | về tư thế nghỉ: tay đứng thẳng | `OK H` |
| `Z` | cả 6 servo về giữa (1500 µs) để gắn đĩa servo | `OK Z` |
| `R a us` | xung thô cho trục `a` = 0…5 (chỉ để căn chỉnh) | `OK R` |
| `!` | thả lỏng mọi servo | `OK LIMP` |
| `E` | giữ tại chỗ, cấp lực lại sau `!` | `OK HOLD` |
| `?` | `S <H\|M\|L> q1 q2 q3 q4 q5 w`: H đứng yên, M đang chạy, L thả lỏng; góc ×10, mm ×10 | |
| `V` | `V 3 67.5`: giao thức, tốc độ tối đa đang dùng °/s | |

Khi đang chạy, Uno tự báo dòng `S` mỗi 50 ms (và một lần khi vừa dừng) để trang web vẽ mô hình theo góc thật.

## Lắp và căn chỉnh

1. Nạp `firmware/open_arm_calibrate_90` để giữ cả 6 servo ở 1500 µs, rồi gắn đĩa servo sao cho cánh tay đứng thẳng.
   Sketch này dùng cùng cài đặt bộ dao động 27 MHz với firmware chính. Sketch cũ `v2rad_calibrate_90` không đặt giá trị này
   (lệch khoảng 8 %) và thiếu kênh 13.
2. Nạp `firmware/open_arm_5dof`, mở Serial Monitor (115200, xuống dòng "Newline").
3. Gửi `J 0 0 0 0 0`. Khớp nào chưa thẳng thì sửa `GOC_GIUA` của khớp đó. Dùng `R a us` để dò xung đúng.
4. Gửi `J 0 20 0 0 0`. Nếu vai nghiêng ra phía sau thì đổi `CHIEU` của J2 thành `-1`. Làm lần lượt cho từng khớp.

## Đọc code theo thứ tự

Tên hàm, tên biến là tiếng Việt không dấu (trình biên dịch Arduino không nhận tên có dấu); chú thích có dấu.
File chia 9 phần đánh số: thông số phần cứng → trạng thái → đổi đơn vị (`gocSangXung`, `khopSangServo`,
`mmSangTayQuay`) → xuất xung (`guiXung`, `bamTheoKhop`) → đọc số, báo trạng thái → nhớ góc vào EEPROM
(`layGocDaLuu`, `luuGocHienTai`) → các lệnh (`lenhDatKhop`, `lenhTayKep`, `xuLyLenh`) → việc mỗi nhịp
20 ms (`chongKetTayKep`, `diMotBuoc`, `baoVaLuu`) → `setup()`, `loop()`.

## Kiểm thử trên máy tính (không cần mạch)

```
cd firmware/open_arm_5dof
python -m ziglang c++ -std=c++17 -I test/stubs test/host_test.cpp -o host_test.exe
host_test.exe
```

Chương trình biên dịch chính file `.ino` với Serial, PCA9685, EEPROM giả lập: 60/60 phép thử đạt.
`pip install ziglang` nếu chưa có. Thư mục `test/` không được Arduino biên dịch.
