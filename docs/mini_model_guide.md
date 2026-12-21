# Hướng dẫn Mini-Model (6× WH148 10K) & Sơ đồ nối dây Teleoperation cho `open_arm_5dof`

## 1. File in 3D gửi xưởng in
Gửi trực tiếp file nén: [`open_arm_5dof_mini_and_shapes_print.zip`](../cad/stl/open_arm_5dof_mini_and_shapes_print.zip)
- **`shapes/`**: `shape_sorter_tray.stl` (1 cái, **Vàng**) + 4 khối `block_cylinder.stl`, `block_square.stl`, `block_hexagon.stl`, `block_triangle.stl` (mỗi loại 1 cái, **Xanh dương**).
- **Hai khuôn bài thi** (sinh bởi [`generate_two_trays.py`](../cad/tools/generate_two_trays.py), 220 × 52 × 22 mm, thứ tự ô và bước 41 mm như khuôn gốc, số 1 / 2 khắc ở mặt trước):
  - [`khuon_1_dau.stl`](../cad/stl/khuon_1_dau.stl): khuôn đầu, đựng vật. Khe 0,55 mm mỗi bên như khuôn gốc; ô cầu Ø30 sâu 5 mm để kẹp ôm được cầu. In **trắng**.
  - [`khuon_2_dich.stl`](../cad/stl/khuon_2_dich.stl): khuôn đích, thả vật. Khe 1,0 mm mỗi bên, ô cầu Ø37, miệng vát 45° sâu 2 mm. **Đáy ô phải trắng, thân xanh** (đổi nhựa trắng → xanh ở z = 6 mm, hoặc in trắng rồi sơn mặt trên): camera tìm ô nhờ đáy trắng.
- **`mini_model/`** gồm 01–07 cho tay điều khiển và 08 cho bệ nâng 110 mm. In mỗi file một lần. Thử lỗ ép của 07 trên trục thật trước (xem `PRINT_README.txt` trong file nén).
- **Lắp bệ 08 khi cần xoay phối hợp toàn dải.** Đặt trực tiếp 01 lên bàn có thể gây va chạm khi J2 và J3 cùng gập. Xem [báo cáo đo khoảng hở](../cad/stl/mini_model/VERIFICATION.md) và [hoạt ảnh điều khiển](../cad/stl/mini_model/assembly_mini_model_motions.glb).

---

## 2. Linh kiện điện tử cần mua
| Linh kiện | Số lượng | Ghi chú |
|---|---|---|
| Chiết áp đơn **WH148 10K (B10K)** | 6 (+2 dự phòng) | Loại tuyến tính `B10K`, trục `Ø6 mm`, ren `M7` |
| Mạch MUX Analog 16 kênh **CD74HC4067** | 1 | Bạn đã có sẵn (TENSTAR ROBOT) |
| Dây cắm testboard / dây bẹ 3–4 lõi mềm | 1 cuộn | Đi dây dọc theo thân mini-model |
| Nguồn 5V–6V (3A–5A) cho PCA9685 | 1 | Cấp riêng vào domino `V+ / GND` trên PCA9685 |

---

## 3. Sơ đồ nối dây (6× WH148 → CD74HC4067 → Arduino Uno → PCA9685)

```mermaid
flowchart LR
    subgraph POTS["6x Bien tro WH148 (B10K)"]
        P1["J1 De (Chan 2 -> C0)"]
        P2["J2 Vai (Chan 2 -> C1)"]
        P3["J3 Khuyu (Chan 2 -> C2)"]
        P4["J4 Co tay (Chan 2 -> C3)"]
        P5["J5 Xoay (Chan 2 -> C4)"]
        P6["J6 Kep (Chan 2 -> C5)"]
    end

    subgraph MUX["CD74HC4067 (16-Ch Analog MUX)"]
        MC["C0..C5: Tin hieu\nVCC -> 5V\nGND -> GND\nEN -> GND"]
        MS["S0 -> D2\nS1 -> D3\nS2 -> D4\nS3 -> D5\nSIG -> A0"]
    end

    subgraph UNO["Arduino Uno R3"]
        U1["D2..D5 (Chon kenh)\nA0 (Doc Analog)\nA4 SDA / A5 SCL (I2C)"]
    end

    subgraph PCA["PCA9685 16-Ch PWM (0x40)"]
        PC1["I2C: SDA/SCL\nV+: Nguon ngoai 5-6V\nCH0: J1 | CH1: J2\nCH2: J3 | CH3: J4\nCH4: J5 | CH5: J6"]
    end

    P1 & P2 & P3 & P4 & P5 & P6 -->|"Chan giua (Wiper)"| MC
    MS --> U1
    U1 -->|"I2C (A4, A5)"| PC1
```

### Quy ước 3 chân trên mỗi biến trở WH148 (nhìn từ mặt trước, chân hướng xuống):
- **Chân 1 (Trái):** nối chung tất cả về **`GND`** (dây đen).
- **Chân 2 (Giữa - Wiper):** nối về các kênh **`C0` → `C5`** của `CD74HC4067`.
- **Chân 3 (Phải):** nối chung tất cả về **`5V`** của Arduino Uno (dây đỏ).
*(Nếu khớp nào bị ngược chiều xoay với cánh tay thật, chỉ cần đảo 2 dây ngoài `5V` ↔ `GND` của biến trở đó hoặc đảo `map()` trong code).*

### Bảng đấu nối chi tiết:
| Từ | Chân | Nối tới Arduino Uno / Nguồn |
|---|---|---|
| **CD74HC4067** | `VCC` | `5V` (Uno) |
| **CD74HC4067** | `GND`, `EN` | `GND` (Uno) — *bắt buộc nối `EN` xuống `GND` để bật chip* |
| **CD74HC4067** | `S0, S1, S2, S3` | `D2, D3, D4, D5` (Uno) |
| **CD74HC4067** | `SIG` | `A0` (Uno) |
| **PCA9685** | `SDA, SCL` | `A4 (SDA), A5 (SCL)` (Uno) |
| **PCA9685** | `VCC, GND` | `5V, GND` (Uno) |
| **PCA9685** | `V+, GND` (Domino) | Nguồn ngoài `5V–6V` (chung `GND` với Uno) |

---

## 4. Thứ tự lắp ráp cơ khí Mini-Model
1. Đặt **WH148 (J1)** vào hốc `mini_01_base_pot_housing.stl`, luồn 3 dây qua rãnh hông, siết đai ốc M7 giữ chặt.
2. Ép trục khía `Ø6 mm` của J1 vào lỗ `Ø5.85 mm` trên `mini_02_turret_j1_j2.stl` *(nếu hơi chặt có thể hơ ấm nhẹ hoặc cạo ba-via mép lỗ)*.
3. Gắn **WH148 (J2)** lên tai đứng của `mini_02`, siết đai ốc M7, rồi ép `mini_03_upper_arm_j2_j3.stl` vào trục J2.
4. Lặp lại tương tự cho `mini_04` (J3), `mini_05` (J4), `mini_06` (J5 trục dọc), và cuối cùng lắp **WH148 (J6)** + cần gạt `mini_07_gripper_knob_j6.stl`.

---

## 5. Code mẫu Arduino Uno đọc MUX & điều khiển PCA9685

> **Chưa nạp code này khi servo đang có nguồn 6 V.** Code mẫu bỏ qua `GOC_GIUA`, `CHIEU` và giới hạn khớp trong `firmware/open_arm_5dof`, nên tay thật có thể giật mạnh sang tư thế sai. Trước mắt chỉ dùng phần `readMux()` để kiểm tra 6 biến trở. Xem [nối dây từng khớp](NOI_DAY_TUNG_KHOP.md).

```cpp
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

Adafruit_PWMServoDriver pwm(0x40);

// MUX CD74HC4067
const uint8_t S0 = 2, S1 = 3, S2 = 4, S3 = 5;
const uint8_t SIG_PIN = A0;

// Kênh PCA9685 theo đúng cad/params.json
// J1=0, J2=1, J3=2, J4=3, J5=4, J6(Kep)=5 (giong firmware/open_arm_5dof)
const uint8_t SERVO_CH[6] = {0, 1, 2, 3, 4, 5};
float ema[6] = {512, 512, 512, 512, 512, 512};
const float ALPHA = 0.2f; // Lọc nhiễu mượt

uint16_t readMux(uint8_t ch) {
  digitalWrite(S0, ch & 1);
  digitalWrite(S1, (ch >> 1) & 1);
  digitalWrite(S2, (ch >> 2) & 1);
  digitalWrite(S3, (ch >> 3) & 1);
  delayMicroseconds(50);
  return analogRead(SIG_PIN);
}

void setServoDeg(uint8_t ch, float deg) {
  deg = constrain(deg, 0.0f, 180.0f);
  uint16_t us = (uint16_t)(500.0f + (deg / 180.0f) * 2000.0f);
  uint16_t ticks = (uint16_t)(us * 4096.0f / 20000.0f); // 50 Hz
  pwm.setPWM(ch, 0, ticks);
}

void setup() {
  pinMode(S0, OUTPUT); pinMode(S1, OUTPUT);
  pinMode(S2, OUTPUT); pinMode(S3, OUTPUT);
  pwm.begin();
  pwm.setPWMFreq(50);
}

void loop() {
  for (uint8_t i = 0; i < 6; i++) {
    uint16_t raw = readMux(i);
    ema[i] = ALPHA * raw + (1.0f - ALPHA) * ema[i];
    float deg = (ema[i] / 1023.0f) * 180.0f;
    setServoDeg(SERVO_CH[i], deg);
  }
  delay(15);
}
```
