# Kiểm chứng bộ in open_arm_5dof · 15/12/2026

**Đạt kiểm tra hình học và mô phỏng.** [ZIP gửi xưởng](../open_arm_5dof_mini_and_shapes_print.zip) có 13 STL và [hướng dẫn in](../open_arm_5dof_mini_and_shapes_print/PRINT_README.txt). Dùng bệ 08 nếu cần phối hợp hết dải các khớp. In thử 07 với đúng trục trước khi in cả bộ. Chưa thử lắp vật lý.

[Home](assembly_mini_model_home.glb) · [Hoạt ảnh 13,5 giây](assembly_mini_model_motions.glb) · [10 pose tách riêng](poses/) · [Lắp bệ](assembly_riser_home.glb) · [Gập trên bệ](assembly_riser_folded.glb) · [Khay và tay chính thức](../assembly_open_arm_5dof_shape_sorter.glb)

## 1. Các lỗi trước sửa

Đọc lại STL từ ZIP cũ bằng Trimesh sau khi đồng nhất các đỉnh trùng tọa độ. Cạnh lỗi là cạnh có số mặt kề khác 2.

| Chi tiết | Kín và có thể tích | Euler | Cạnh lỗi | Phát hiện |
|---|---|---:|---:|---|
| Khay | Không | −6 | 4 | Sàn và vách ghép chạm mặt |
| 4 khối | Có | 2 | 0 | Hình học từng khối đạt, khe tam giác chỉ 0,40 mm mỗi cạnh |
| 01 | Không | −7 | 168 | Hai thành phần, sàn và nắp chặn đường lắp. Rãnh dây bắt đầu ngoài lòng tháp |
| 02 | Có | 0 | 0 | Hai thành phần. Trục tọa độ lắp J2 lệch so với tấm thực |
| 03 và 04 | Không | −2 | 144 mỗi file | Bệ ép đắp chạm mặt. Dịch khâu 6 mm thiếu chỗ cho ren, đai ốc và thân |
| 05 | Có | 0 | 0 | Hai thành phần. Tay chạy ngang đường lắp thân J5 |
| 06 và 07 | Có | −2 và 0 | 0 | Lỗ xuyên làm giảm Euler, thiếu chiều sâu định vị. Tấm 06 dày 7 mm vượt phần ren lộ |

- Euler khác 2 có thể hợp lệ với vật có lỗ xuyên. Để đạt đúng yêu cầu, dùng lỗ ép mù, mở vành lỗ M7 bằng khe rộng 1,6 mm và mở rãnh vít chân đế ra biên.
- Tại Home cũ, FCL báo cặp 01–02, 02–03, 03–04 và 05–06 chạm hoặc giao nhau. Kết quả này không đo độ xuyên. Bản cũ bỏ qua WH148, chỉ so Z với −0,5 mm, dùng sai dải góc, không nội suy, ghép bốn tư thế trong một cảnh. ZIP cũ không chặn khi STL hỏng.
- Cảnh khay cũ đặt các STL đã căn theo bàn in vào cùng gốc. Bản mới đọc cụm đã lắp từ `manual/open_arm_5dof_manual.glb`, hệ Y hướng lên, đơn vị mét. Không dùng chi tiết thử gắp trứng. Dữ liệu gốc và [params.json](../../params.json) được giữ nguyên.

## 2. Kích thước và lắp WH148

Đọc 8 solid của `D:\Users\Admin\Downloads\wh148.STEP` bằng build123d/OCP. SHA-256 nguồn `1BE5ADB9CDE64276776BF1A49F60A0C6DEEB4FBE9C9F519F97AF5F821A4450D1`.

| Hạng mục | Đo từ STEP, mm | Thiết kế và giả định, mm |
|---|---|---|
| Thân | Vỏ Ø16,6, bo rộng 17. Đáy Z = −6, mặt tựa Z = 3,2 | Bao Ø17,02 × 10, nới nhẹ để bù đa giác hóa |
| Chân | X = −5,12 / 0 / +5,12. Mép Y = −16,55. Z từ −0,8 đến 1,6 | Bao riêng cả ba chân và phần bo nhô, chưa cộng dây |
| Gờ chống xoay | X âm, nhô tới Z = 4,9 | Hốc rộng 3,2, dài 2,2, sâu 2,1 bên mặt thân |
| Ống ren | Kết thúc ở Z = 9,8. Từ mặt tựa còn 6,6 | Theo yêu cầu M7×0,75. Lỗ Ø7,4, tấm 2,8. Long đen Ø13 × 0,5 và đai ốc hai mặt đối diện cách 11, dày 2,5. Dư danh nghĩa 0,8 |
| Trục | Ø6, đầu Z = 23, nhô 13,2 so với đầu ống ren | Lỗ Ø5,85 sâu 9,8, vát miệng. Ép vào 9,2, dư đáy 0,6. Từ mặt ngoài tấm tới miệng lỗ 7,8 |

STEP không có đai ốc và long đen riêng. Kích thước hai món này là giả định kiểm tra. Mỗi P1…P6 gồm thân, bo, ba chân, gờ, ống ren, đai ốc và long đen. S1…S6 là bao trục quay. L0…L6 là các chi tiết in 01…07. Thân cố định trên khâu trước, trục quay theo khâu sau.

Dùng chiều dài tâm khớp theo tỷ lệ 0,5 từ mô hình chính thức. H2 = 64, L1 = 60, L2 = 43,5, L3 = 30,575 và L4 = 34,65 mm. Tấm đỡ dịch ngang để chứa linh kiện thật. J6 là cần ra lệnh độ mở. Quy đổi tuyến tính 0…180° thành 0…45,85 mm, cần hiệu chuẩn khi lắp.

## 3. Kiểm tra lưới và khay

Manifold3D thực hiện phép hợp và trừ khối. Đọc lại byte từng STL từ ZIP, không tự vá. Kiểm tra cạnh, số vỏ, hướng mặt, thể tích, Euler, mặt trùng và suy biến. MeshLib kiểm tra giao tam giác với `touchIsIntersection=True` và đối chiếu số đỉnh, số mặt sau nhập.

**13/13** kín, thể tích dương hợp lệ, một vỏ, Euler = 2. Không cạnh lỗi, mặt trùng, mặt suy biến hay cặp tam giác tự giao. [Chi tiết và SHA-256 từng file](print_verification.json). Windows 3D Builder 20.0.4.0 nhập theo mm, 12 bản sao tên ngắn đối chiếu byte với ZIP và 08 mở riêng. Đủ 13 đối tượng qua hai lần nhập, không xuất hiện cảnh báo “invalidly defined”, không dùng Repair. Khi nhập hàng loạt, tọa độ cục bộ có thể trùng nhau. Xếp riêng các chi tiết trong slicer.

Khay 220 × 52 × 22, đáy 6, sâu 16. Khi đặt đúng hướng, nhấc đáy khối 1 mm để loại tiếp xúc sàn, FCL đo khe nhỏ nhất 0,55 mm ở cả bốn hốc. Hốc thứ năm Ø36 để trống. Khối cao 50, nhô khỏi miệng 34 mm. Bề rộng lớn nhất khi xoay trong mặt phẳng lần lượt là 21,50 (tròn), 30,406 (đường chéo vuông cạnh 21,50), 23,30 (lục giác) và 21,997 (tam giác). Tất cả dưới 45,85. Cần canh hướng trước khi thả. Độ mở không xác nhận lực kẹp hay độ ổn định gắp tam giác.

## 4. Va chạm và khoảng hở

Home = [0, 0, 0, 0, 0, 90]°, tay dựng đứng. Mỗi lần quét giữ năm góc còn lại ở Home, gồm cả hai đầu dải. Bảng là số đo nhỏ nhất tại mẫu, đơn vị mm. Cột WH gồm các cặp có thân cố định P. Cột tự do tính cả trục. Cột bàn loại các bộ phận đứng yên cùng đế, đo khi chưa lắp 08.

| Phép thử | Dải ° | Mẫu | Khâu in | Khâu không kề | WH | Tự do | Bàn | Va chạm ngoài ý muốn |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| J1 | −90…90 | 181 | 7,80 | 28,563 | 4,00 | 3,863 | 26,00 | 0 |
| J2 | −90…90 | 181 | 7,80 | 28,563 | 4,00 | 3,863 | 26,00 | 0 |
| J3 | −135…45 | 181 | 7,80 | 28,563 | 4,00 | 3,863 | 26,00 | 0 |
| J4 | −90…90 | 181 | 7,80 | 28,563 | 4,00 | 3,863 | 26,00 | 0 |
| J5 | −90…90 | 181 | 7,80 | 28,563 | 4,00 | 3,863 | 26,00 | 0 |
| J6 | 0…180 | 181 | 7,80 | 28,563 | 4,00 | 3,863 | 26,00 | 0 |
| Gắp–thả | 10 pose | 963 | 7,80 | 28,563 | 4,00 | 3,863 | 4,248 | 0 |

- 19 lưới tạo 171 cặp. Kiểm tra 153 cặp tự do bằng FCL và kiểm tra bao chứa khi biên rời. Có 165.136 phép tính cặp theo cấu hình tương đối khác nhau. Bỏ biến đổi cứng chung khi lưu lại kết quả. Tất cả 21 cặp giữa các khâu in đều nằm trong nhóm này.
- Xét riêng 18 mối lắp. Boolean đo thể tích xuyên 0 ở sáu mặt kẹp và sáu giao diện trục với ống. Sáu mối ép có dôi danh nghĩa 0,075 mm theo bán kính, giao thể tích khoảng 12,05 mm³ mỗi mối khi coi trục đặc. Kiểm tra lõi Ø5,82 tới đầu trục để phát hiện tắc lỗ. Không coi ép dôi theo thiết kế là lỗi va chạm.
- Nội suy tuyến tính với tổng biến thiên góc mỗi bước ≤1°. Trong hệ quy chiếu bỏ chuyển động chung, một phía của cặp đứng yên. Tổng chiều dài chuỗi tới đỉnh xa nhất cho cận bán kính 273,197 mm. Từ mẫu gần nhất, dịch chuyển tối đa ≤ bán kính × nửa bước tính theo radian. Khoảng hở tự do kể cả bàn giữa các mẫu còn ít nhất 1,479 mm.
- Chuỗi điều khiển mở, tiếp cận, kẹp tương ứng 21,5 mm, nâng, chuyển ngang, hạ, nhả và trở về. Cần J6 gần bàn nhất ở khoảng 170,04° trong lúc nhả. Đây là mô phỏng động học của tay điều khiển, chưa mô phỏng lực giữ vật, động lực học servo hay gắp thực tế trên tay chính.

[Khoảng hở từng cặp và góc tới hạn](clearances.csv) · [Từng mẫu và tọa độ cần](trajectory.csv) · [Tổng hợp và phần ép dôi](simulation.json)

## 5. Phối hợp toàn dải và mặt bàn

[Kiểm tra toàn miền góc](range_bounds.json) dùng hộp bao từng lưới trong hệ khâu, truyền qua chuỗi khớp với cực trị sin và cos của từng góc, kể cả điểm cực trị nằm trong khoảng. Đổi hệ quy chiếu nếu cần và dùng khoảng cách hướng kính cho đế khi J1 quay. Đế và tháp được tách theo nhóm tam giác nguyên vẹn. Cận dưới tính bảo thủ cho 153 cặp tự do là 0,815 mm. Đây là cận hình học, không phải giá trị đo tại một pose.

**Đặt trực tiếp lên bàn có giới hạn.** Góc [0, −90, −90, 0, 0, 90]° cho Z thấp nhất −41,675 mm. Dùng 08 cao 110 mm và neo cố định khi cần xoay phối hợp toàn dải. Xét trụ bao bán kính 45 mm từ Z = −110 tới +8, gồm cả đầu vít và long đen cao tối đa 3 mm trên chân đế. Tách phần chuyển động khỏi vùng này với cận dưới 0,400 mm. Từ J2 và J3 luôn cao ít nhất 64 mm so với chân đế, trừ tổng chiều dài tới đỉnh xa nhất cho khe bàn còn ít nhất 9,069 mm khi có bệ. [FCL đo trực tiếp bệ tại Home và tư thế gập](riser_clearances.json).

Chưa tính biến dạng vật liệu, khe hở trục thực, tải ngang lên WH148, độ bền ren nhựa, dây mềm, giọt hàn và sai số máy in. Căn gờ đúng hốc và thử hành trình chậm sau lắp. Bộ in cho tay điều khiển, không treo tải lên trục biến trở.

## 6. Chạy lại

Trong thư mục `cad/`, dùng Python 3.12 x64 trong môi trường riêng.

```powershell
python -m pip install -r tools/mini_requirements.txt
python tools/simulate_mini_model.py
python tools/check_mini_delivery.py
```

Lệnh mô phỏng sinh lại cả hai bộ STL, cảnh tham chiếu, báo cáo số và thay ZIP sau khi kiểm tra. Lệnh cuối đối chiếu ZIP với thư mục giải nén, kiểm tra 10 pose cùng 9 điểm giữa của hoạt ảnh và hai ca lỗi cố ý. Báo cáo Markdown và nhận xét Windows 3D Builder ghi nhận lần kiểm tra này, cần kiểm tra lại khi thay đổi thiết kế.
