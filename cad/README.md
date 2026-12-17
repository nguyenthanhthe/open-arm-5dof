# open_arm_5dof — Cánh tay robot 5 bậc tự do + Tay kẹp song song Techniccontroller & Giá đỡ A03s

Hệ thống cánh tay robot 5-DOF (5 bậc tự do) dạng chuỗi động học hở điều khiển bởi 6 kênh servo, được thiết kế tham số hoàn toàn (Parametric CAD Design) trong **SolidWorks 2026** và mô hình song sinh số OpenCASCADE (OCP):

- **4 động cơ servo chuẩn kim loại MG996R** cho các trục chịu tải uốn lớn:
  - **J1 (Đế Yaw):** Đặt đứng trong lòng tháp trụ.
  - **J2 (Vai Pitch):** Trục quay gập vai tại độ cao $Y = 128\text{ mm}$.
  - **J3 (Khuỷu Pitch):** Trục quay gập khuỷu ($L_1 = 120\text{ mm}$).
  - **J4 (Cổ tay Pitch):** Nâng cấp lên **MG996R** đặt **inline** trong dầm hộp khâu cẳng tay `04_forearm_joint3` ($L_2 = 87\text{ mm}$), tăng gấp 5 lần mô-men uốn tại cổ tay, triệt tiêu độ võng khi vươn dài.
- **2 động cơ micro servo bánh răng kim loại MG90S**:
  - **J5 (Cổ tay Roll):** Đặt dọc đồng trục trong khâu `05_wrist_pitch_joint4`, quay bích trượt qua **cổ bạc trượt in 3D $\varnothing 32.0\text{ mm}$** và 3 cỡ vòng dưỡng thử khe hở (`32.30/32.40/32.50 mm`).
  - **J6 (Kẹp song song):** Đặt trên đế kẹp `07_tc_base_plate`, dẫn động bánh răng chủ động $m=0.7, z=24$ ($R_{\text{pitch}} = 8.4\text{ mm}$) ăn khớp thanh răng đôi của cơ cấu kẹp song song Techniccontroller (hành trình $1.0 \dots 45.9\text{ mm}$).
- **Giá đỡ điện thoại Samsung Galaxy A03s 4 module**: Neo trực tiếp vào chân tháp số 4 tại toạ độ $(154, 146)\text{ mm}$, đưa camera lên vị trí $(165, 385, 55)\text{ mm}$ chúc $82^\circ$ xuống tâm bàn thao tác $(165, 0, 0)\text{ mm}$.
- **Triết lý cơ khí thuần in 3D PETG (0 VND linh kiện mua ngoài):**
  - Không dùng bracket nhôm CNC, không dùng vòng bi kim loại, không dùng dây đai/puly, không dùng cảm biến từ AS5600, không dùng ren cấy nhiệt đồng thau.
  - Mọi ốc vít (M4×12, M3×6, M2×6, M1.7×5) bắt trực tiếp vào lỗ mồi nhựa in 3D (chỉ mua thêm duy nhất 1 đĩa tròn kim loại 25T tại J4; **không cần mua bu-lông dài hay đai ốc**) với độ ăn ren an toàn $\ge 1.5\text{ d}$.
  - Bảo lưu nguyên trạng cụm đế và vai đã in thực tế: `01_base_tower`, `01_base_deck`, `01_base_leg` ($\times 4$), `02_turret_joint1`, `03_upper_arm_joint2` giữ nguyên $100\%$.

---

## 1. Cấu Trúc Khâu Khớp & Danh Mục Chi Tiết (Architecture v2)

| Khâu | Tên Part Native SolidWorks | Cấu trúc cơ khí & Đặc điểm hình học v2 |
|---|---|---|
| `01` | `01_base_tower`, `01_base_deck`, 4 × `01_base_leg` | Tháp trụ $\varnothing 108\text{ mm}$, chứa bo mạch Arduino Uno + shield PCA9685 ở tầng 1, servo J1 ở tầng 2 trên sàn đỡ. 4 chân đế chữ X bắt vít M4×12 |
| `02` | `02_turret_joint1` | Trụ xoay vai dạng cổ cong (Swan-Neck Turret), mâm $\varnothing 108\text{ mm}$, chứa hốc ôm servo J2 và ống luồn dây ngầm |
| `03` | `03_upper_arm_joint2` | Cánh tay chính $L_1 = 120\text{ mm}$, càng chữ U ôm vai J2, buồng servo J3 ở đầu khuỷu |
| `04` | `04_forearm_joint3` | Cẳng tay $L_2 = 87\text{ mm}$, **chứa trọn vẹn servo MG996R J4 đặt inline** bên trong lòng hộp dầm, hai má chạc J4 nở dốc $45^\circ$, rãnh luồn dây cáp phía sau |
| `05b` | `05b_j4_bushing` | Ống lót bạc trượt J4 tự bôi trơn in PETG, lắp giữa má B của khâu 04 và trục phụ M4 của khâu 05 |
| `05` | `05_wrist_pitch_joint4` | Khâu gập cổ tay $L_3 = 61.15\text{ mm}$, mang horn nhôm 25T bắt servo J4, hốc đặt dọc servo MG90S J5, cổ bạc trượt trụ ngoài $\varnothing 32.0\text{ mm}$ |
| `06` | `06_wrist_roll_adapter` | Bích xoay Roll J5, lỗ ôm cổ bạc $\varnothing 32.40\text{ mm}$, 4× lỗ mồi horn J5 blind $\varnothing 1.65\text{ mm}$, 4 lỗ thông $\varnothing 4.4\text{ mm}$ + hốc đầu vít $\varnothing 7.6\text{ mm}$ bắt 4× M4×12 lên đáy `07` |
| `06c` | `06_collar_ring_3230/3240/3250` | Vòng khóa cổ bạc trượt J5 với 3 kích cỡ khe hở danh định ($0.15 / 0.20 / 0.25\text{ mm}$ mỗi bên) để bù trừ sai số in 3D |
| `07` | `07_tc_base_plate` | Đế kẹp Techniccontroller, đáy bám bàn điền đầy đặc, cắt phẳng đỉnh `y_tc=-2.50`, khe dây `-X` mái vòm $43.7^\circ$, 4 lỗ mồi M4 $\varnothing 3.4\text{ mm}$ bắt từ trên (`08`) và dưới (`06`) |
| `08` | `08_tc_rail_base` | Thanh ray kẹp rãnh trượt chữ T vát tự đỡ $45^\circ$ (in 100% không support) + 4 lỗ hạ bậc M4 $\varnothing 7.4/\varnothing 4.4$ |
| `09` | `09_tc_spur_gear` (+ `spline0.10`, `broach480`) | Bánh răng chủ động $m=0.7, z=24$ ($R_{\text{pitch}}=8.4\text{ mm}$), cổ tăng cứng $\varnothing 6.2\text{ mm}$ + nón tự đỡ $41^\circ$ (vách vít $\ge 1.5\text{–}2.0\text{ mm}$), 3 biến thể then hoa/chuốt trục MG90S |
| `10a` | `10_tc_finger_a` | Ngón kẹp trái Techniccontroller mang thanh răng $m=0.7$, hàm răng cưa bước $2\text{ mm}$ |
| `10b` | `10_tc_finger_b` | Ngón kẹp phải Techniccontroller mang thanh răng đối xứng |
| `A03s` | `a03s_stand_*` (4 module) | Giá đỡ điện thoại Samsung A03s gồm Đế ngàm chân 4, 2 đoạn cột dầm hộp, và tay vươn ngàm ôm điện thoại chúc $82^\circ$ |

---

## 2. Mô Hình Lắp Ráp SolidWorks 2026 Native (`parts/open_arm_5dof.SLDASM`)

Lắp ráp hoàn chỉnh được sinh tự động và lưu trữ tại [`cad/parts/open_arm_5dof.SLDASM`](parts/open_arm_5dof.SLDASM):
- **155 nodes tổng thể:** Gồm **92 components** (chi tiết in, COTS servo, horn 25T, ốc vít M4/M3/M2) và **63 mates** (đồng trục concentric, khoảng cách distance, trùng mặt coincident, khoá lock).
- **Hệ thống liên kết khớp chuẩn xác:**
  - J1: Khớp quay Yaw quanh trục Y tại $(0, 0, 0)$.
  - J2: Khớp quay Pitch quanh trục Z tại $(0, 128, 0)$.
  - J3: Khớp quay Pitch quanh trục Z tại $(0, 248, 0)$.
  - J4: Khớp quay Pitch quanh trục Z tại $(0, 335, 0)$.
  - J5: Khớp quay Roll quanh trục Y tại toạ độ cổ tay.
  - J6: Khớp bánh răng thanh răng ăn khớp đối xứng dẫn động 2 ngón kẹp tịnh tiến song song.

---

## 3. Kết Quả Mô Phỏng Ứng Suất Tĩnh (SolidWorks Simulation Static FEA)

Thực hiện phân tích phần tử hữu hạn (FEA) trực tiếp trên SolidWorks Simulation với vật liệu PETG ($E = 2100\text{ MPa}, \nu = 0.38, \sigma_y = 50.0\text{ MPa}$):

| Chi tiết kiểm tra | Tải trọng đặt vào | Ứng suất von Mises lớn nhất ($\sigma_{\max}$) | Hệ số an toàn (Min FoS) | Đánh giá kỹ thuật |
|---|---|---|---|---|
| `06_wrist_roll_adapter` | Lực kẹp $10\text{ N}$ tại tai bắt | $0.029\text{ MPa}$ | **1726.24** | Ứng suất cực thấp, an toàn tuyệt đối |
| `05_wrist_pitch_joint4` | Lực uốn $10\text{ N}$ tại gối cổ bạc | $2.738\text{ MPa}$ | **18.26** | Vượt xa tiêu chuẩn an toàn $\text{FoS} > 3.0$ |
| `04_forearm_joint3` | Tải uốn $10\text{ N}$ tại chạc má J4 | $4.911\text{ MPa}$ | **10.18** | Dầm hộp gia cường chịu tải vững vàng |
| `a03s_stand_cradle_boom` | Tải trọng điện thoại $2.5\text{ N}$ tại ngàm | $7.766\text{ MPa}$ | **6.44** | Cứng vững cao, triệt tiêu rung camera |

*Hình ảnh biểu đồ ứng suất và biến dạng được lưu tại thư mục [`img/`](img/)*.

---

## 4. Kiểm Tra Va Chạm Động (SolidWorks Interference Detection)

Quét va chạm động trên mô hình SolidWorks 2026 tại 4 tư thế đại diện (Tư thế 0 vươn đứng và 3 tư thế gắp phôi trên mặt bàn $R = 150, 200, 250\text{ mm}$):
- **Kết quả:** **0 va chạm không mong muốn (0 unintended clashes)**.
- **Mối tiếp xúc thiết kế (23 intentional design fits):** Gồm 7 tiếp xúc then hoa (spline fits) giữa trục servo và horn, cùng 16 tiếp xúc ren ốc vít ăn vào lỗ mồi in 3D. Hoàn toàn không có xung đột giữa các khâu chuyển động.

---

## 5. Danh Mục Tệp STL & Thông Số In 3D FDM

Toàn bộ bộ tệp STL nhị phân chuẩn watertight nằm trong thư mục [`stl/`](stl/README.md):
- **Vật liệu khuyên dùng:** Nhựa PETG (độ bền kéo, đàn hồi và chịu nhiệt tốt hơn PLA).
- **Thông số máy in:** Đầu phun $0.4\text{ mm}$, chiều cao lớp $0.2\text{ mm}$, $4\text{ perimeters}$ (thành dày $\ge 1.6\text{ mm}$), độ điền đầy $35-40\%$ Infill (Gyroid pattern).
- **Hỗ trợ (Support):** **100% KHÔNG cần support** cho toàn bộ `01..10b` và `a03s_stand_*` khi đặt đúng hướng STL chuẩn (`Z_min = 0`).

```bash
# Kiểm tra bộ STL và tạo báo cáo in
python cad/tools/oa_export.py
```

---

## 6. Hướng Dẫn Đi Dây Ngoài Sống Lưng (External Spine Cable Routing)

Từ kinh nghiệm lắp ráp thực tế các khâu J1..J6:
- Đầu cắm chuẩn DuPont 3-pin servo có tiết diện $2.54 \times 7.62\text{ mm}$ (đường chéo $\approx 8.03\text{ mm}$). Khi in FDM bị co ngót nhựa, các lỗ ngầm danh định $\varnothing 8\text{ mm}$ chỉ còn $\sim 7.6\text{ mm}$, gây kẹt và không thể luồn đồng thời nhiều sợi dây qua lòng trong các khâu mà không tháo chân kim loại (de-pin).
- Do đó, cánh tay được chuẩn hoá phương án **đi dây ngoài dọc sống lưng (phía mặt sau $-Z$)**:
  1. **Khâu J5 & Cổ tay (`05_wrist_pitch_joint4`):** Khâu 05 mở rãnh luồn dây $+X$ $10 \times 8\text{ mm}$ tại $Y = 357.5\dots 365.5\text{ mm}$ (bảo toàn 100% tiết diện gốc Má B $87.5\text{ mm}^2$ tại cổ $Y=357\dots 358$, mở rộng tới $98.0\text{ mm}^2$ tại $Y=356$) cùng giếng $\varnothing 4.4\text{ mm}$ bắt vít M2×6 phía $+X$.
  2. **Dây servo J6 (Kẹp song song):** Dây từ đế kẹp `07_tc_base_plate` đi qua rãnh thoát $-X$ ($8.5 \times 8.0\text{ mm}$) mở thông ngoài của đế và khe $-X$ của bích `06_wrist_roll_adapter`, vòng ngoài khâu `05` rồi nhập vào sống lưng cùng dây J5.
  3. **Bó cáp sống lưng (Spine Bundle):** Toàn bộ dây cáp từ J6, J5, J4, J3, J2 được gom gọn dọc theo sống lưng ngoài (phía $-Z$) bằng ống bọc xoắn hoặc lưới luồn dây co giãn $\varnothing 8\dots 10\text{ mm}$, cố định bằng dây rút nhựa (zip ties) tại các điểm neo má B.
  4. **Vòng chùng cử động (Service Loops):** Tại mỗi khớp gập pitch (J4, J3, J2), chừa một đoạn vòng dây chùng $50\dots 80\text{ mm}$ theo bán kính uốn cong tự nhiên để đảm bảo tay quay hết dải góc $\pm 90^\circ$ mà hoàn toàn không bị căng dây hay cọ xát.
  5. **Cổng tháp đế:** Tại chân tháp, toàn bộ bó dây đi qua cổng vòm sau của `01_base_tower` đi thẳng vào khoang Uno + shield PCA9685.

