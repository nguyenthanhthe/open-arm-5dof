# Nối dây từng khớp: tay thật và tay mini

Số cổng dưới đây lấy từ `CONG[]` trong `firmware/open_arm_5dof/open_arm_5dof.ino`, là firmware đang chạy trên tay thật.

## 1. Tay thật: PCA9685 → servo

![Sơ đồ tay thật](mach-dien/so_do_nguyen_ly.png)

| Khớp | Servo | Cổng PCA9685 | Xung lúc tay đứng thẳng |
|---|---|:---:|:---:|
| J1 đế | MG996R | **0** | 1500 µs |
| J2 vai | MG996R | **1** | 1560 µs |
| J3 khuỷu | MG996R | **2** | 1550 µs |
| J4 gập cổ tay | MG996R | **3** | 1520 µs |
| J5 xoay bàn tay | MG90S | **4** | 1180 µs |
| J6 kẹp | MG90S | **5** | khép 2144 µs, mở hết 600 µs |

- Mỗi đầu cắm servo: cam = tín hiệu, đỏ = V+, nâu = GND.
- Shield cắm chồng lên Uno, dùng I2C ở A4 (SDA) và A5 (SCL).
- Nguồn servo 6,0 V cấp vào cầu đấu V+ / GND của shield. Không cấp 6 V vào giắc DC của Uno.
- Công tắc, cầu chì, tụ và đèn trong hình là phần nên có. Kiểm tra trên mạch thật xem đã lắp chưa.

## 2. Tay mini: 6 biến trở → CD74HC4067 → Uno

![Sơ đồ tay mini](mach-dien/so_do_mini_arm.png)

| Biến trở WH148 | Chân giữa | Chân ngoài 1 | Chân ngoài 3 |
|---|:---:|:---:|:---:|
| J1 đế | **C0** | GND | 5V |
| J2 vai | **C1** | GND | 5V |
| J3 khuỷu | **C2** | GND | 5V |
| J4 gập cổ tay | **C3** | GND | 5V |
| J5 xoay | **C4** | GND | 5V |
| J6 kẹp | **C5** | GND | 5V |

| CD74HC4067 | Uno |
|---|---|
| VCC | 5V |
| GND, EN | GND |
| SIG | A0 |
| S0, S1, S2, S3 | D2, D3, D4, D5 |

## 3. Kiểm tra sau khi hàn

1. Rút mọi nguồn. Đo giữa đường 5V chung và GND chung: 6 biến trở 10 kΩ song song cho khoảng 1,7 kΩ khi chưa nối module và Uno. Gần 0 Ω là chập.
2. Đo từ chân giữa tới một chân ngoài: điện trở phải đổi đều khi xoay.
3. Chỉ cắm USB, **chưa cấp nguồn 6 V cho servo**, đọc A0 lần lượt 6 kênh.
4. Khớp nào tăng ngược chiều thì ghi lại để đảo trong code, không cần hàn lại.

Code mẫu trong `mini_model_guide.md` chưa dùng góc hiệu chỉnh và giới hạn khớp của firmware chính. Chưa nạp nó khi servo đang có nguồn.
