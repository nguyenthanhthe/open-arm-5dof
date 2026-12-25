#import "../uet.typ": *

= Giới thiệu

== Đặt vấn đề và bài toán

Gắp – thả và phân loại vật thể là bài toán kinh điển của tay máy robot, hội tụ đầy đủ các khía cạnh cốt lõi của học phần *Các cơ cấu chấp hành Robot*: lựa chọn cấu hình động học, xác định kích thước khâu để đảm bảo tầm với, tính toán mô-men tĩnh nhằm chọn động cơ phù hợp, thiết kế cơ cấu truyền động và tay kẹp, cũng như điều khiển đồng bộ nhiều trục theo quỹ đạo mượt.

Trong phạm vi đề tài, hệ thống cần thực hiện nhiệm vụ gắp năm loại vật thể in 3D có hình dạng và đặc tính tiếp xúc khác nhau từ vùng cấp phôi và thả vào đúng ô định hình trên khay phân loại:
- *Quả trứng* (`Ø32 mm`, cao `36.6 mm`, bề mặt cong trơn, dễ trượt nếu lực kẹp đặt lệch);
- *Khối lăng trụ tam giác* (cạnh `22 mm`, không có hai mặt bên song song nên dễ xoay trong kẹp);
- *Khối lục giác* (hai mặt đối diện cách nhau `20.2 mm`);
- *Khối lập phương* (tiết diện vuông `21.5 mm`, gọi theo mặt cắt, bề mặt phẳng song song);
- *Khối trụ tròn* (`Ø21.5 mm`, cần giữ thẳng đứng khi thả).

Bốn khối hình học đều cao `50 mm`. Kích thước lấy từ các tệp `block_*.stl` (@fig:vat-thu).

#figure(
  image("../assets/vat-thu-va-khay-stl.png", width: 72%),
  caption: [Năm vật thử và khay năm ô, dựng từ các tệp STL trong `cad/stl/`],
) <fig:vat-thu>

So với bài toán chỉ gắp các khối phẳng đơn giản trên cánh tay 4 bậc tự do, việc xử lý thêm khối lăng trụ có hướng đặt tự do và quả trứng bề mặt cong đặt ra hai thách thức mới: (1) đầu kẹp cần có bậc tự do xoay quanh trục thẳng đứng độc lập với góc đế để căn góc thả vật vào đúng lỗ định hình; và (2) một cặp ngón kẹp phải giữ chắc được cả mặt phẳng, mặt trụ và mặt cong mà không làm trượt vật.

@tab:yeu-cau tổng hợp các yêu cầu kỹ thuật của học phần làm căn cứ thiết kế và đánh giá hệ thống.

#figure(
  table(
    columns: (1.25fr, 1.85fr),
    align: left,
    table.header[*Yêu cầu*][*Giá trị mục tiêu*],
    [Nhiệm vụ], [Gắp – thả phân loại 5 loại vật thể (trứng, lăng trụ tam giác, lục giác, lập phương, trụ) từ vùng cấp phôi vào đúng ô trên khay],
    [Tầm với làm việc], [Từ `200 mm` trở lên tính từ tâm trục xoay đế J1],
    [Tải trọng thao tác], [Vật gắp từ `50 g` trở lên, giữ ổn định ở tư thế vươn xa nhất],
    [Độ chính xác định vị], [Sai số lặp lại không quá `±3 mm`],
    [Chu kỳ gắp – thả], [Không quá `15 s` cho một lượt gắp – di chuyển – thả],
    [Cấu hình bậc tự do], [Tối thiểu 4 khớp quay + tay kẹp; đề tài nâng cấp lên 5 khớp quay (J1–J5) + kẹp J6],
    [Ngân sách dự kiến], [Khoảng `1 500 000 VNĐ` cho cả nhóm],
  ),
  caption: [Yêu cầu kỹ thuật của đề bài học phần],
) <tab:yeu-cau>

== Mục tiêu, phạm vi và nâng cấp từ phiên bản 4-DOF lên 5-DOF

Mục tiêu của đề tài là thiết kế và chế tạo hoàn chỉnh một cánh tay robot để bàn năm bậc tự do mang tên `open_arm_5dof`, có khả năng chế tạo nhanh bằng in 3D FDM tại phòng thí nghiệm, lắp ráp tin cậy không cần ống ren cấy nhiệt hay đai ốc khó siết, và điều khiển dễ dàng từ máy tính qua USB Serial.

Các nâng cấp cốt lõi của phiên bản mới `open_arm_5dof` so với phiên bản 4 bậc tự do trước đó được đối chiếu trực tiếp trong @tab:so-sanh-4-5.

#figure(
  table(
    columns: (1.05fr, 1.35fr, 1.55fr),
    align: left,
    table.header[*Tiêu chí*][*Phiên bản cũ (4-DOF)*][*Phiên bản mới (`open_arm_5dof`)*],
    [Cấu hình khớp], [4 khớp quay (đế, vai, khuỷu, cổ tay pitch) + kẹp], [5 khớp quay (thêm *J5 xoay cổ tay roll* độc lập) + kẹp song song J6],
    [Truyền động cổ tay], [Đai răng GT2-180 và puly CNC có con lăn tăng đai], [*Truyền động trực tiếp* (J4: MG996R + bạc lót `05b`; J5: MG90S + cổ bạc `Ø32.0/32.30 mm`)],
    [Tầm với duỗi / làm việc], [~`219.7 mm` khi ngón kẹp chúc xuống], [Duỗi ngang `334.55 mm` (MATLAB) / `337.45 mm` (CAD)],
    [Tay kẹp và vật gắp], [Ngón phẳng cơ bản cho khối tròn/vuông/sao], [*Bánh răng – thanh răng*, ngón song song mở `45 mm` (5 vật gồm trứng)],
    [Vật liệu và DFM], [Nhựa PLA, vít M3 + ống ren cấy nhiệt], [Nhựa PETG *100% không support*, 45 vít `M4×12` tự taro (0 đai ốc)],
    [Firmware & kiểm thử], [Điều khiển Serial cơ bản], [Giao thức v3 (I2C 400 kHz, 50 Hz, EEPROM hoãn 3.5 s, *60/60 unit test*)],
    [Hệ sinh thái mở rộng], [Động học MATLAB và tay biến trở 4 trục], [Thêm *MuJoCo 3D*, *Web Control* (camera tự nhận vật và ô khay), *giá đỡ camera A03s*, *mini-model 6× WH148*],
  ),
  caption: [So sánh nâng cấp kiến trúc giữa phiên bản cũ 4-DOF và `open_arm_5dof`],
) <tab:so-sanh-4-5>

*Phạm vi đề tài:* Trọng tâm báo cáo đặt vào thiết kế cơ khí 5-DOF, tính toán mô-men và kiểm bền, cơ cấu kẹp đa năng, thiết kế mạch điện – nguồn, mô hình động học/quỹ đạo bậc năm, firmware nhúng và kết quả kiểm chứng/thực nghiệm trên năm vật thể. Các thành phần mở rộng gồm tay điều khiển mini-model 6× WH148, giá đỡ camera Samsung Galaxy A03s và giao diện Web Control được trình bày súc tích ở Mục 3.5; phần gắp – thả tự động bằng camera được trình bày ở Mục 4.6 (thuật toán) và Mục 5.5 (kết quả trên robot thật).

== Cơ sở tham khảo và bản quyền

Cơ cấu kẹp song song cơ sở (đế giữ servo kẹp, ray trượt chữ T và hai thanh răng – ngón kẹp ban đầu) kế thừa thiết kế mã nguồn mở của *Techniccontroller* phát hành theo giấy phép MIT [8]. Toàn bộ các tệp bản quyền gốc được lưu giữ nguyên vẹn trong thư mục `cad/vendor/techniccontroller/license.txt`. Nhóm đã chỉnh sửa trực tiếp trên mô hình B-Rep để lấp đặc đáy đế `07`, bổ sung mặt bích bắt vít `M4×12` tự taro, vát gân `45°` tự đỡ cho ray chữ T (loại bỏ hoàn toàn nhu cầu support), thiết kế lại bánh răng chủ động mô-đun `0.7` gồm `24` răng với ba biến thể lỗ trục và bổ sung cặp áo má kẹp chụp trượt tuỳ chọn cho trứng lớn.

Toàn bộ phần thân cánh tay 5 bậc tự do (`01_base_tower` tới `06_wrist_roll_adapter`), đế tháp tích hợp điện tử hai tầng, giá đỡ camera Galaxy A03s, mã tính toán động học MATLAB, firmware Arduino Uno R3, mô phỏng vật lý MuJoCo và ứng dụng điều khiển web đều do nhóm tự thiết kế và xây dựng.

== Bố cục báo cáo

Báo cáo được tổ chức thành sáu chương nội dung chính:
- *Chương 1 — Giới thiệu:* Trình bày bài toán, bảng yêu cầu kỹ thuật, mục tiêu nâng cấp từ 4-DOF lên 5-DOF và cơ sở bản quyền.
- *Chương 2 — Cơ sở lý thuyết:* Tóm tắt nền tảng về tay máy chuỗi hở 5 bậc tự do, phép biến đổi thuần nhất 4×4, động cơ servo RC và mạch PWM PCA9685, cơ cấu bánh răng – thanh răng, tĩnh học mô-men khớp và quỹ đạo đa thức bậc năm.
- *Chương 3 — Thiết kế hệ thống:* Trọng tâm kỹ thuật gồm kiến trúc tổng thể, thiết kế cơ khí chi tiết từng khớp và tay kẹp, định tuyến dây, DFM in PETG không support, tính toán mô-men – lực kẹp – kiểm bền FEA, thiết kế điện – nguồn và các phân hệ mở rộng.
- *Chương 4 — Thuật toán và chương trình điều khiển:* Trình bày mô hình động học thuận/nghịch giải tích có xét độ lệch trục J5, phân tích không gian làm việc, quy hoạch quỹ đạo bậc năm đồng bộ năm trục, kiến trúc firmware giao thức v3 và thuật toán gắp – thả tự động bằng camera.
- *Chương 5 — Kiểm thử và đánh giá:* Tổng hợp kết quả kiểm chứng mô hình số (CAD, FEA, MATLAB, kiểm thử đơn vị firmware), mô phỏng vật lý MuJoCo, thiết lập thử nghiệm thực tế, bảng số liệu đo và tổng hợp chi phí thực hiện.
- *Chương 6 — Kết luận:* Đối chiếu kết quả đạt được với mục tiêu đề bài, phân tích hạn chế còn tồn tại và đề xuất hướng phát triển tiếp theo.
