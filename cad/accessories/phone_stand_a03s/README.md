# Giá Đỡ Điện Thoại Samsung Galaxy A03s Cố Định Chân Tháp Robot
## Thiết Kế Tối Ưu Cho Thị Giác Máy Tính & Ghi Hình Tác Vụ (open_arm_5dof / v2rad)

> **Mục đích:** Cố định cứng vững điện thoại Samsung Galaxy A03s (`SM-A037F`) trực tiếp vào chân tháp robot số 4 (`01_base_leg #4`), thiết lập đường ngắm quang học cố định (Fixed Optical Line of Sight) hướng từ trên cao chúc 82° xuống tâm vùng làm việc của tay kẹp, loại bỏ hoàn toàn rung lắc và sai lệch hiệu chuẩn khi robot vận hành.  
> **Phần mềm thiết kế:** SolidWorks 2026 Parametric CAD & OpenCASCADE (OCP) song sinh số (Digital Twin).  
> **Phương pháp gia công:** In 3D FDM thuần nhựa PETG (100% Không cần support).

---

## 1. Thông Số Hình Học & Vị Trí Quang Học

| Thông số | Giá trị thiết kế | Mục đích kỹ thuật |
|---|---|---|
| **Vị trí neo ngàm (Base Anchor)** | Neo trực tiếp lên chân tháp số 4 tại toạ độ $(X, Y) = (154, 146)\text{ mm}$ | Ngàm chụp vừa khít gân gia cường của chân tháp robot, khoá bằng vít M4 |
| **Vị trí cụm Camera A03s** | $(X, Y, Z) = (165.0, 385.0, 55.0)\text{ mm}$ | Đặt camera trên cao nhìn bao quát từ cổ tay robot đến bàn thao tác |
| **Tâm điểm hội tụ thị giác** | $(X, Y, Z) = (165.0, 0.0, 0.0)\text{ mm}$ | Tâm vùng gắp phôi chính của tay kẹp Techniccontroller trên mặt bàn |
| **Góc chúc camera (Depression Angle)** | **$82.0^\circ$ chúc xuống** | Góc ngắm gần như thẳng đứng ($82^\circ$) giúp triệt tiêu góc khuất và méo phối cảnh |
| **Kích thước điện thoại tương thích** | $164.2 \times 75.9 \times 9.1\text{ mm}$ | Samsung Galaxy A03s máy trần, khe trượt $10.0\text{ mm}$ ôm khít thân máy |
| **Cửa sổ camera & tản nhiệt** | $40.0 \times 55.0\text{ mm}$ khoét thông | Tránh cấn cụm 3 camera lồi $1.2\text{ mm}$ và đối lưu tản nhiệt khi stream ADB Wi-Fi liên tục |

---

## 2. Kết Cấu Module Ghép Nối (4-Part Modular Assembly)

Toàn bộ giá đỡ cao gần $400\text{ mm}$, vượt quá giới hạn chiều cao bàn in chuẩn ($250\text{ mm}$), do đó được phân rã thành **4 module lắp ghép** bằng ngàm mang cá (dovetail joint) và chốt vít tự khóa:

1. **`a03s_stand_base.stl` (116.2 cm³):** Khối đế ngàm chụp chân tháp số 4, có vấu tựa mặt bàn và khe trượt mang cá đứng. In đứng, rãnh ngàm úp bàn (vát $45^\circ$, không cần support).
2. **`a03s_stand_mast_low.stl` (77.9 cm³):** Đoạn thân cột dưới, tiết diện dầm hộp $30 \times 26\text{ mm}$ rỗng tối ưu độ cứng uốn, dài $209\text{ mm}$. In đứng phẳng trên bàn.
3. **`a03s_stand_mast_high.stl` (77.9 cm³):** Đoạn thân cột trên, mang rãnh trượt dovetail nối với cột dưới và chốt ngàm gá tay vươn. In đứng phẳng trên bàn.
4. **`a03s_stand_cradle_boom.stl` (122.3 cm³):** Tay vươn nghiêng $82^\circ$ ôm trọn điện thoại A03s, có khe luồn cáp sạc Type-C và cửa sổ camera xuyên suốt. In nằm nghiêng $45^\circ$ không support.

---

## 3. Độ Bền Cơ Kỹ Thuật (SolidWorks Simulation Static FEA)

Kiểm tra ứng suất tĩnh và biến dạng trong SolidWorks 2026 Simulation cho cụm tay vươn (`a03s_stand_cradle_boom`) dưới tải trọng tĩnh $2.5\text{ N}$ (trọng lượng điện thoại Samsung Galaxy A03s $196\text{ g}$ + lực bấm ngón tay thao tác):

- **Ứng suất von Mises lớn nhất:** $\sigma_{\max} = 7.766\text{ MPa}$ tại góc lượn cổ tay vươn (rất nhỏ so với giới hạn chảy của PETG $\sigma_y = 50.0\text{ MPa}$).
- **Hệ số an toàn nhỏ nhất (Min FoS):** **$\text{FoS} = 6.44 \gg 2.0$** (đáp ứng tiêu chuẩn an toàn kết cấu cứng vững).
- **Độ võng lớn nhất (Max Displacement):** $< 0.12\text{ mm}$ tại đầu ngọn điện thoại, đảm bảo độ ổn định pixel thị giác cực cao khi robot di chuyển.

---

## 4. Tệp STL Xuất Xưởng

Mọi tệp STL nhị phân đã được kiểm tra $100\%$ watertight và nằm trong thư mục [`stl/`](stl):

| Tệp STL | Số lượng | Kích thước in $X \times Y \times Z$ (mm) | Hướng in | Support |
|---|---|---|---|---|
| [`a03s_stand_base.stl`](stl/a03s_stand_base.stl) | 1 | $148.0 \times 38.0 \times 130.5$ | Đứng, ngàm úp bàn | Không |
| [`a03s_stand_mast_low.stl`](stl/a03s_stand_mast_low.stl) | 1 | $30.0 \times 209.0 \times 26.0$ | Đứng dọc theo bàn | Không |
| [`a03s_stand_mast_high.stl`](stl/a03s_stand_mast_high.stl) | 1 | $30.0 \times 209.0 \times 26.0$ | Đứng dọc theo bàn | Không |
| [`a03s_stand_cradle_boom.stl`](stl/a03s_stand_cradle_boom.stl) | 1 | $171.8 \times 210.9 \times 46.9$ | Nằm nghiêng $45^\circ$ | Không |
