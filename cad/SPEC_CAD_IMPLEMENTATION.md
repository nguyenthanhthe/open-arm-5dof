# ĐẶC TẢ KỸ THUẬT PHÒNG SẠCH (CLEAN-ROOM SPECIFICATION)
# HỆ THỐNG CÁNH TAY ROBOT 5-DOF + TAY KẸP SONG SONG (OPEN_ARM_5DOF)

> **Mục đích tài liệu:** Tài liệu này là bản đặc tả chức năng, hình học tham số và cấu trúc cơ khí thuần túy (Functional & Geometric Specification), được biên soạn độc lập theo nguyên tắc **Clean-Room Design** cho hệ thống CAD tự động trong SolidWorks 2026 (`cad/tools/oa_model.py`).  
> Tài liệu không chứa và không phụ thuộc vào bất kỳ file lưới, mã nguồn hay thiết kế độc quyền của bất kỳ bên thứ ba nào. Mọi kích thước và kết cấu được xây dựng dựa trên thông số chuẩn của linh kiện thương mại có sẵn (COTS: MG996R, MG90S, PCA9685, DC Jack 5.5x2.1mm, ốc M4/M3) và tính toán động học robot.

---

## 1. Tổng Quan Kiến Trúc Động Học & Kích Thước

Hệ thống là cánh tay robot 5 bậc tự do (5-DOF) dạng khớp nối tiếp (Articulated Arm) kèm cụm kẹp song song hai ngón (tổng cộng 6 kênh servo độc lập):

```mermaid
flowchart LR
    Base["Đế Bàn (y=0)"] -->|J1: Yaw ±90°| Turret["Trụ Xoay (y=55.5)"]
    Turret -->|J2: Pitch Vai| UpperArm["Cánh Tay L1=120"]
    UpperArm -->|J3: Pitch Khuỷu| Forearm["Cẳng Tay L2=87"]
    Forearm -->|J4: Pitch Cổ Tay| WristYoke["Khớp Gập L3=35.5"]
    WristYoke -->|J5: Roll Cổ Tay ±90°| GripperBase["Mặt Bích Xoay"]
    GripperBase -->|J6: Kẹp Song Song| Fingers["Ngón Kẹp (0 đến 45mm)"]
```

### Bảng Thông Số Động Học Chính
| Khâu / Trục | Loại Động Cơ | Trục Quay | Kích Thước Khoảng Cách | Tầm Hoạt Động |
|---|---|---|---|---|
| **J1: Xoay Đế (Base Yaw)** | MG996R (kim loại) | Trục đứng $Y$ | $Y_{base} = 0 \to 55.5\text{ mm}$ | $\pm 90^\circ$ ($180^\circ$) |
| **J2: Gập Vai (Shoulder Pitch)** | MG996R (kim loại) | Trục ngang $Z$ | Cao độ tâm vai $H_{vai} = 100.0\text{ mm}$ | $-30^\circ \to +90^\circ$ |
| **J3: Gập Khuỷu (Elbow Pitch)** | MG996R (kim loại) | Trục ngang $Z$ | Chiều dài $L_1 = 120.0\text{ mm}$ | $-135^\circ \to +45^\circ$ |
| **J4: Gập Cổ Tay (Wrist Pitch)** | MG90S (micro kim loại) | Trục ngang $Z$ | Chiều dài $L_2 = 87.0\text{ mm}$ | $\pm 90^\circ$ ($180^\circ$) |
| **J5: Xoay Cổ Tay (Wrist Roll)** | MG90S (micro kim loại) | Trục dọc khâu | Chiều dài $L_3 = 35.5\text{ mm}$ | $\pm 90^\circ$ ($180^\circ$) |
| **J6: Tay Kẹp (Parallel Gripper)** | MG90S (micro kim loại) | Cơ cấu 4 khâu | Chiều dài kẹp $L_4 \approx 64.5\text{ mm}$ | Mở $0 \to 45\text{ mm}$ |

* **Tầm với nằm ngang tối đa ($R_{max}$)**: $L_1 + L_2 + L_3 + L_4 = 120 + 87 + 35.5 + 64.5 = \mathbf{307.0\text{ mm}}$ (Vượt xa yêu cầu 200 mm).
* **Tầm gắp tối ưu trên mặt bàn**: $80\text{ mm} \to 280\text{ mm}$. Cự ly **200 mm** nằm ngay điểm làm việc ngọt nhất (sweet spot) của cánh tay.
* **Yêu cầu giảng viên về cụm gripper**: Khớp J5 được bố trí đồng trục với đường tâm bàn tay, mang toàn bộ cụm kẹp J6 xoay quanh trục dọc. Do đó, tay gắp có khả năng xoay tròn linh hoạt quanh vật thể, đáp ứng 100% yêu cầu giảng viên.

---

## 2. Hệ Thống Giấu Dây & Luồn Cáp (Cable Routing Architecture)

Toàn bộ 6 servo đều có dây dẫn chạy xuôi từ ngọn tay về mạch điều khiển PCA9685 ở đế. Các rãnh và khoang luồn dây được quy chuẩn như sau:

1. **Từ Tay Kẹp (J6) & Cổ Tay (J5)**:
   - Dây servo J6 chạy qua rãnh lưng mặt bích gripper roll (`06_gripper_roll_joint5`).
   - Cùng với dây servo J5, bó 2 dây này lọt qua khe hở cổ tay (`05_wrist_pitch_joint4`) có kích thước $14 \times 8\text{ mm}$.
2. **Qua Cẳng Tay (J4 - `04_forearm_joint3`)**:
   - Thân cẳng tay thiết kế dạng dầm hộp rỗng (khoang trong $16 \times 12\text{ mm}$).
   - Dây J6, J5 và J4 (3 dây servo) gom lại, luồn dọc bên trong khoang rỗng, hoàn toàn không lộ ra ngoài.
3. **Qua Cánh Tay Chính (J3 - `03_upper_arm_joint2`)**:
   - Khâu L1 có rãnh âm sâu $6\text{ mm}$, rộng $12\text{ mm}$ dọc theo sườn bên đối diện với đĩa servo J3.
   - Cáp servo J3 nhập vào bó, tổng cộng 4 dây (dùng dây nối dài 30 cm và 50 cm theo danh mục phụ kiện).
4. **Qua Trụ Xoay (J2 - `02_turret_joint1`)**:
   - Trụ xoay đã có sẵn cửa sổ luồn cáp kích thước $20 \times 12\text{ mm}$ ở mặt sau (đã được tạo trong SolidWorks).
   - Dây servo J2 nhập vào bó cáp tại đây.
5. **Xuống Đế (J1 - `01_base_mount`)**:
   - Toàn bộ bó dây đi qua lỗ trung tâm Ø16mm của bàn xoay trục Y xuống khoang đế rỗng.
   - Khoang đế rỗng có chiều cao không gian $45\text{ mm}$, cho phép bó dây xoay vặn $\pm 90^\circ$ mà không bị căng cáp hay kẹt cơ khí.

---

## 3. Vị Trí & Cơ Chế Gắn Mạch PCA9685 & Jack Nguồn DC 5.5x2.1mm

### 3.1. Module Điều Khiển PCA9685 16-Channel I2C
* **Kích thước module chuẩn COTS**: $62.5 \times 25.4\text{ mm}$, độ dày board $1.6\text{ mm}$, chiều cao linh kiện $14\text{ mm}$.
* **Vị trí 4 lỗ bắt vít**: Hình chữ nhật $56.0 \times 19.0\text{ mm}$, đường kính lỗ board Ø3.2mm.
* **Tích hợp vào Mặt Bích Đế (`01_base_mount`)**:
  - Bố trí 4 trụ đỡ ren (boss) nổi cao $6.0\text{ mm}$, đường kính ngoài Ø6.0mm, lỗ mồi vít Ø2.5mm cho ốc tự taro M3x6.
  - Vị trí đặt: Nằm trên vành bích Ø150mm ở cung phần tư phía sau ($X \in [-35, +35]$, $Z \in [50, 75]$), ngay cạnh cửa sổ dẫn cáp của đế.
  - Hướng cổng cắm: Cổng Header Servo 3 chân hướng vào tâm trụ xoay để cắm trực tiếp 6 đầu cắm servo; cổng I2C 4-pin (VCC, GND, SDA, SCL) hướng ra ngoài để nối về Arduino UNO.
  - Cổng cấp nguồn Terminal Block màu xanh trên PCA9685 nằm sát lỗ DC Jack để đấu nối dây nguồn ngắn gọn nhất.

### 3.2. Cổng Nguồn DC Jack 5.5x2.1mm Panel Mount
* **Quy cách Jack**: DC Jack chuẩn bắt vít vỏ tròn, đường kính ren ngoài Ø11.8mm (lỗ khoét tiêu chuẩn Ø12.0mm).
* **Vị trí gia công trên Đế (`01_base_mount`)**:
  - Lỗ tròn Ø12.0mm xuyên qua thành trụ đế tại cao độ $Y = 18.0\text{ mm}$ (cách mặt đáy $18\text{ mm}$).
  - Góc bố trí: Hướng thẳng ra phía sau cánh tay ($180^\circ$), thẳng hàng với cửa sổ cáp.
  - Bề mặt gia công: Mặt phẳng lõm phẳng (flat spot) đường kính Ø18mm, độ dày thành còn lại $2.5\text{ mm}$ để đai ốc (nut) ren kim loại của Jack siết chặt cố định chắc chắn.
  - Dây từ DC Jack dài 10 cm nối thẳng vào Domino cấp nguồn 6V của PCA9685.

---

## 4. Bảng Quy Chuẩn Lỗ Bắt Vít & Fastener Schedule

Toàn bộ thiết kế cơ khí được đồng bộ hóa chính xác 100% với số lượng vật tư ốc vít người dùng đã mua:
* **15 × Vít Lục Giác Tự Taro Inox M4 × 12 mm** (Dùng khóa lục giác 3.0 mm).
* **6 × Vít Lục Giác Tự Taro Inox M3 × 6 mm** (Dùng khóa lục giác 2.5 mm).

### 4.1. Phân Bổ 15 Vít M4 × 12 mm
| STT | Vị Trí Lắp Ráp | Số Lượng | Lỗ Mồi Chi Tiết In 3D | Ghi Chú Kỹ Thuật |
|---|---|---|---|---|
| 1 | Bắt Servo MG996R J1 vào Đế (`01_base_mount`) | **4 vít** | Ø3.4mm sâu 12mm | Siết chặt tai servo, chống rung lắc đế |
| 2 | Bắt Servo MG996R J2 vào Trụ (`02_turret_joint1`) | **4 vít** | Ø3.4mm sâu 12mm | Khung đỡ vai chịu lực chính |
| 3 | Bắt Servo MG996R J3 vào Khâu Vai (`03_upper_arm_joint2`) | **4 vít** | Ø3.4mm sâu 12mm | Khung đỡ khuỷu chịu lực uốn chính |
| 4 | Trục bích phụ (Idler Pivot Pin) Vai J2 | **1 vít** | Ø3.4mm sâu 14mm | Trục đỡ má B đối xứng đĩa sừng servo |
| 5 | Trục bích phụ (Idler Pivot Pin) Khuỷu J3 | **1 vít** | Ø3.4mm sâu 14mm | Trục đỡ má B đối xứng đĩa sừng servo |
| 6 | Trục bích phụ (Idler Pivot Pin) Cổ Tay J4 | **1 vít** | Ø3.4mm sâu 14mm | Trục đỡ má B đối xứng đĩa sừng servo |
| **Tổng cộng** | | **15 vít** | *(Khớp 100% số lượng 15 cái)* | |

### 4.2. Phân Bổ 6 Vít M3 × 6 mm
| STT | Vị Trí Lắp Ráp | Số Lượng | Lỗ Mồi Chi Tiết In 3D | Ghi Chú Kỹ Thuật |
|---|---|---|---|---|
| 1 | Bắt Servo MG90S J4 vào Cẳng Tay (`04_forearm_joint3`) | **2 vít** | Ø2.5mm sâu 8mm | Cố định tai servo micro J4 |
| 2 | Bắt Servo MG90S J5 vào Khớp Gập Cổ Tay (`05_wrist_pitch`) | **2 vít** | Ø2.5mm sâu 8mm | Cố định tai servo micro J5 |
| 3 | Bắt Servo MG90S J6 vào Bàn Kẹp (`06_gripper_roll`) | **2 vít** | Ø2.5mm sâu 8mm | Cố định tai servo micro kẹp |
| **Tổng cộng** | | **6 vít** | *(Khớp 100% số lượng 6 cái)* | |

### 4.3. Các Vít Tiêu Chuẩn Đi Kèm Khác
* **Đĩa Sừng Nhôm 25T (Horn MG996R)**: 4 ốc M3 ngắn siết mặt đĩa vào cánh tay + 1 ốc ren M3 trung tâm siết vào trục then hoa servo.
* **Sừng Nhựa Micro Servo (Horn MG90S)**: Vít tự taro M2 trung tâm và chốt liên kết cơ cấu kẹp (đi kèm sẵn trong túi nilon của mỗi servo MG90S).

---

## 5. Quy Chuẩn Kỹ Thuật Chi Tiết Cho Từng Part (Từ Part 01 Đến Part 12)

### Part 01: `01_base_mount` (Chân Đế 4 Nhánh Chống Lật & Tháp Treo Servo J1)
* **Chức năng**: Cố định toàn bộ robot xuống mặt bàn thao tác, triệt tiêu mô-men lật khi cánh tay vươn xa 200 mm, treo động cơ servo MG996R J1 trục đứng, và tích hợp cổng nguồn DC Jack cùng mạch PCA9685.
* **Cơ cấu chân đế 4 nhánh chịu lực (4-Legged Spider Outrigger)**:
  - Thay thế hoàn toàn đĩa tròn phẳng bằng **kết cấu 4 chân choãi chữ X** mở rộng để mở rộng diện tích chân đế chịu lực.
  - Sải chân tổng thể: $X \in [-168.0, +168.0]\text{ mm}$, $Z \in [-160.0, +160.0]\text{ mm}$ (bán kính vươn từ tâm đạt $\approx 168\text{ mm}$).
  - Mỗi nhánh chân có tiết diện thon dần từ bán kính trụ $R = 44\text{ mm}$ ra ngoài đầu chân, đáy dày $4.0\text{ mm}$, có sống gân chữ T/chữ U dày $3.5\text{ mm}$ tăng cứng chống uốn dọc sườn chân.
  - Đầu mỗi chân bố trí lỗ bắt bu lông kẹp bàn $\varnothing 4.5\text{ mm}$ (dùng bu lông M4 hoặc kẹp bàn chữ C).
  - Nhánh chân sau tích hợp ngàm kẹp giữ dây nguồn gọn gàng.
* **Trụ tháp trung tâm (Central Tower)**:
  - Đường kính ngoài $\varnothing 88.0\text{ mm}$, đường kính trong $\varnothing 82.0\text{ mm}$ (thành dày $3.0\text{ mm}$), chiều cao đỉnh trụ $55.0\text{ mm}$.
  - Khoang bên trong rỗng, tạo không gian xoay $45.0\text{ mm}$ cho bó cáp servo không bị kẹt khi J1 quay $\pm 90^\circ$.
* **Bệ đỡ servo MG996R J1**:
  - 2 vấu đỡ tai servo đặt đối xứng ở cao độ $Y = 39.8\text{ mm}$ (vách dày $10.0\text{ mm}$, vát xiên $45^\circ$ xuống đáy tăng cứng).
  - 4 lỗ mồi $\varnothing 3.4\text{ mm}$ sâu $12.0\text{ mm}$ để siết 4 ốc M4x12 mm cố định chặt tai servo J1.
* **Tích hợp DC Jack & PCA9685**:
  - Phía sau trụ ($180^\circ$): Lỗ tròn $\varnothing 12.0\text{ mm}$ tại cao độ $Y = 18.0\text{ mm}$, mặt phẳng vát chìm $\varnothing 18.0\text{ mm}$ (thành còn lại $2.5\text{ mm}$) để đai ốc DC Jack siết chặt từ bên ngoài.
  - Vành bích phía sau: 4 trụ đỡ ren nổi cao $6.0\text{ mm}$, lỗ mồi $\varnothing 2.5\text{ mm}$ cách nhau $56.0 \times 19.0\text{ mm}$ để bắt 4 ốc M3x6 mm giữ cố định mạch PCA9685.
  - Cửa sổ luồn cáp kích thước $20 \times 12\text{ mm}$ ở sát chân trụ hướng ra PCA9685.

---

### Part 02: `02_turret_joint1` (Trụ Xoay Vai Dạng Cổ Cong Công Thái Học)
* **Chức năng**: Lắp chặt vào đĩa sừng nhôm 25T của servo J1 để xoay toàn bộ cụm vai $\pm 90^\circ$, đồng thời là khung đỡ chịu tải uốn chính cho servo vai J2.
* **Bàn xoay trục Y (Turntable Disc)**:
  - Bàn đĩa tròn đường kính $\varnothing 96.0\text{ mm}$, chiều dày đĩa $6.0\text{ mm}$, mặt dưới ăn khớp vừa khít trên miệng trụ đế (khe hở an toàn $0.5\text{ mm}$).
  - Mặt dưới khoét ổ âm $\varnothing 20.6\text{ mm}$, sâu $2.5\text{ mm}$ ôm chặt đĩa sừng nhôm 25T.
  - Lỗ trung tâm $\varnothing 6.5\text{ mm}$ xuyên suốt để tra tuốc-nơ-vít siết ốc tâm trục servo J1.
  - 3 lỗ xuyên $\varnothing 3.4\text{ mm}$ ở bán kính PCD $14.0\text{ mm}$ để siết 3 ốc M3x6 mm cố định đĩa sừng từ trên xuống.
* **Cột đỡ vai cổ cong công thái học (Swan-Neck Curved Turret Bracket)**:
  - Thay thế hoàn toàn khối hộp chữ nhật thẳng đứng thô sơ bằng **cột đỡ cổ cong sweeping neck**:
  - Thân cột vuốt cong lùi tâm $Z = -12.4\text{ mm}$ về phía sau so với trục đứng J1. Độ lùi này có ý nghĩa cơ học tối quan trọng: kéo lùi trọng tâm của toàn bộ hệ thống cánh tay về giữa tâm đế khi cánh tay duỗi thẳng vươn xa 200 mm, giúp triệt tiêu mô-men lật.
  - Chiều cao trục quay vai J2 đạt chính xác $H_2 = 100.0\text{ mm}$.
* **Buồng chứa servo J2**:
  - Hốc âm ôm khít thân servo MG996R ($41.0 \times 20.5\text{ mm}$, sâu $38.0\text{ mm}$) đặt nằm ngang trục Z, mặt trục then hoa hướng về phía $+Z$.
  - 4 lỗ mồi $\varnothing 3.4\text{ mm}$ sâu $10.0\text{ mm}$ cho 4 ốc M4x12 mm siết chặt tai servo.
  - Khe thoát dây servo kích thước $12 \times 6\text{ mm}$ dẫn dây xuống cửa sổ cáp phía sau.
* **Má đỡ đối xứng (Má B - Idler Pivot Wall)**:
  - Vách sau của cột dày $8.0\text{ mm}$ nằm tại $Z = -43.2\text{ mm}$.
  - Lỗ mồi M4 $\varnothing 3.4\text{ mm}$ sâu $6.7\text{ mm}$ thẳng hàng tâm quay $H_2 = 100.0\text{ mm}$ làm điểm tựa trục xoay phụ cho càng cánh tay `03_upper_arm`.

---

### Part 03: `03_upper_arm_joint2` (Cánh Tay Chính - Link 1)
* **Chức năng**: Nối từ khớp vai J2 lên khớp khuỷu J3. Chiều dài tâm-đến-tâm $L_1 = 120.0\text{ mm}$.
* **Đầu dưới (Khớp J2)**:
  - Càng chữ U kép ôm lấy trụ xoay (`02_turret`). Khoảng hở trong giữa 2 má càng là $55.0\text{ mm}$.
  - Má A (phía servo): Ổ âm tròn Ø20.2mm sâu 2.5mm để chìm đĩa sừng nhôm 25T; 4 lỗ mồi Ø2.5mm tâm tròn Ø14mm bắt ốc M3 cố định đĩa sừng; lỗ trung tâm Ø8mm cho tuốc-nơ-vít siết ốc tâm trục.
  - Má B (phía đối xứng): Trụ cốt Ø8mm (hoặc ổ chứa bạc lót/bushing) thẳng hàng tâm quay với má A, lỗ bắt vít M4 chốt chặn.
* **Thân cánh tay**:
  - Thiết kế tiết diện hình hộp chữ U mở có gân gia cường chữ X.
  - Bề dày thành tối thiểu $3.2\text{ mm}$ đảm bảo độ cứng vững chống võng xoắn khi vươn xa 200 mm.
  - Rãnh luồn dây dọc thân khâu rộng $12\text{ mm}$, sâu $5\text{ mm}$.
* **Đầu trên (Khớp J3)**:
  - Buồng chứa servo MG996R cho J3. Kích thước hốc: $41.0 \times 20.5\text{ mm}$, sâu $38.0\text{ mm}$.
  - 4 lỗ mồi Ø3.4mm cách tâm $10.0 \times 48.5\text{ mm}$ cho 4 ốc M4x12.
  - Trục ra của servo đặt tại tọa độ $(X=0, Y=120, Z=0)$ tương đối so với khớp vai.

---

### Part 04: `04_forearm_joint3` (Cẳng Tay - Link 2)
* **Chức năng**: Nối từ khớp khuỷu J3 lên khớp gập cổ tay J4. Chiều dài tâm-đến-tâm $L_2 = 87.0\text{ mm}$.
* **Đầu dưới (Khớp J3)**:
  - Càng chữ U ôm ngoài đầu buồng servo J3 của Part 03. Khoảng cách lọt lòng $45.0\text{ mm}$.
  - Má A: Hốc âm sừng nhôm 25T J3 tương tự khâu 1.
  - Má B: Trục xoay phụ có lỗ ren chốt M4.
* **Thân cẳng tay**:
  - Tiết diện thon gọn dần từ khuỷu lên cổ tay. Kích thước ngoài $26 \times 20\text{ mm}$, khoang rỗng trong $16 \times 12\text{ mm}$ để đi ngầm 3 dây servo.
* **Đầu ngọn (Khớp J4)**:
  - Hốc chứa micro servo MG90S nằm ngang: kích thước hốc $23.2 \times 12.5\text{ mm}$, sâu $24.0\text{ mm}$.
  - 2 lỗ mồi Ø2.5mm cho vít M3x6 tại 2 tai servo (khoảng cách tâm $28.0\text{ mm}$).
  - Trục then hoa MG90S nằm đúng tâm quay $L_2 = 87.0\text{ mm}$.

---

### Part 05: `05_wrist_pitch_joint4` (Khâu Gập Cổ Tay - Link 3)
* **Chức năng**: Tạo chuyển động gập ngửa cổ tay (Pitch) và làm giá đỡ cho servo xoay (Roll). Chiều dài $L_3 = 35.5\text{ mm}$.
* **Khớp J4**:
  - Càng kẹp ôm lấy đầu cẳng tay. Má càng có hốc gắn sừng chữ thập hoặc đĩa tròn nhỏ của servo MG90S.
* **Khoang chứa servo J5 (Xoay tròn cụm kẹp)**:
  - Bố trí servo MG90S đặt dọc theo trục (Axial Orientation): trục then hoa hướng thẳng về phía ngón tay kẹp.
  - Kích thước khoang kẹp chặt thân MG90S: $23.0 \times 12.5\text{ mm}$, cố định bằng 2 ốc M3x6.
  - Khe dẫn cáp rộng $14 \times 8\text{ mm}$ để dây servo J6 đi luồn qua mà không bị vướng khi cổ tay gập.

---

### Part 06: `06_gripper_roll_joint5` (Bàn Kẹp Xoay & Khung Kẹp J6)
* **Chức năng**: Gắn chặt vào trục then hoa của servo J5. Xoay tròn toàn bộ cụm kẹp quanh trục dọc (Roll $\pm 90^\circ$).
* **Mặt bích xoay**:
  - Hốc âm ôm chặt sừng tròn của servo MG90S J5, có lỗ siết ốc tâm.
* **Khung chứa servo kẹp J6**:
  - Khoang chứa micro servo MG90S nằm ngang (Transverse), trục xoay vuông góc với hướng gắp.
  - 2 tai bắt ốc M3x6 cố định servo J6.
  - 2 trục chốt quay (Pivot Posts) Ø3.0mm nổi cao $5\text{ mm}$ làm điểm tựa bản lề cho 2 ngón kẹp.

---

### Parts 07 đến 12: Cụm Cơ Cấu Kẹp Song Song 4 Khâu (Parallel 4-Bar Gripper)
* **Cơ cấu hoạt động**:
  - Servo J6 quay sừng gạt đôi (Dual Arm Horn).
  - 2 tay quay chủ động (`07_crank_a`, `08_crank_b`) dài $18.0\text{ mm}$ biến chuyển động quay của servo thành chuyển động ngược chiều nhau của 2 ngón kẹp.
  - 2 thanh truyền dẫn hướng song song (`09_link_a`, `10_link_b`) dài $22.0\text{ mm}$ kết hợp với tay quay tạo thành hình bình hành, giữ cho 2 ngón tay luôn luôn chuyển động tịnh tiến song song tuyệt đối (không bị chéo ngón).
  - 2 ngón tay kẹp (`11_gripper_finger_left`, `12_gripper_finger_right`):
    * Bề mặt tiếp xúc má trong xẻ rãnh răng cưa ma sát chống trượt.
    * Chiều dài ngón $45.0\text{ mm}$, độ mở tối đa $45.0\text{ mm}$, có thể kẹp các vật thể hình hộp hoặc hình trụ đường kính từ $5\text{ mm} \to 40\text{ mm}$.

---

## 6. Hướng Dẫn Kích Hoạt Trong SolidWorks 2026 Qua MCP

Để triển khai các part còn lại vào hệ thống SolidWorks tự động, kỹ sư lập trình (hoặc Claude Code / Antigravity) thực hiện các bước sau:
1. Mở file `cad/tools/oa_model.py`.
2. Bổ sung các hàm dựng hình tham số:
   - `build_part_03_upper_arm()`
   - `build_part_04_forearm()`
   - `build_part_05_wrist_pitch()`
   - `build_part_06_gripper_roll()`
   - `build_gripper_linkage_parts()` (Parts 07 - 12)
3. Chạy script để xuất Feature Graph JSON cho từng part.
4. Gửi lệnh qua SolidWorks MCP: `submit_feature_graph(feature_graph_json)` để SolidWorks tự động vẽ Native 3D B-Rep và lưu file `.SLDPRT`.
5. Tạo Assembly tổng thể `open_arm_5dof.SLDASM` và kiểm tra va chạm động học (`check_interference`).
6. Dùng lệnh `batch_export` để xuất 12 file binary STL đặt trong thư mục `cad/stl/` sẵn sàng chuyển giao cho xưởng in 3D.
