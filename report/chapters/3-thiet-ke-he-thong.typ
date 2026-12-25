#import "../uet.typ": *
#import "../data/thuc-nghiem.typ": photo-config

= Thiết kế hệ thống

== Kiến trúc tổng thể

Hệ thống `open_arm_5dof` được tổ chức theo kiến trúc phân lớp rõ ràng gồm ba tầng chức năng: (i) tầng giao diện điều khiển và nhận thức (ứng dụng Web Control qua WebSerial, script tay cầm Xbox hoặc tay điều khiển mini-model 6× biến trở WH148 tuỳ chọn, kết hợp camera Samsung Galaxy A03s gắn chân đế quan sát từ trên cao); (ii) tầng xử lý nhúng và điều chế xung (Arduino Uno R3 giao tiếp USB Serial `115 200 bps` nối với shield PCA9685 16 kênh qua bus I2C `400 kHz`); và (iii) tầng cơ cấu chấp hành cùng kết cấu cơ khí (bốn servo MG996R cho J1–J4, hai servo MG90S cho J5–J6, cấp nguồn công suất riêng `6.0 V / ≥ 5 A`).

@fig:kien-truc trình bày sơ đồ khối liên kết tín hiệu và nguồn điện giữa các tầng; @fig:cad-zero hiển thị mô hình lắp ráp hoàn chỉnh ở tư thế tham chiếu $q = 0$.

#figure(
  image("../assets/kien-truc-he-thong.svg", width: 97%),
  caption: [Kiến trúc phân lớp tổng thể của hệ thống cánh tay robot `open_arm_5dof`],
) <fig:kien-truc>

#figure(
  image("../assets/mo-hinh-lap-rap-stl.png", width: 74%),
  caption: [Mô hình lắp ráp 3D `open_arm_5dof` ở tư thế chuẩn đứng thẳng ($q = 0$) kèm giá đỡ camera Galaxy A03s, dựng từ các chi tiết của bộ STL hiện tại],
) <fig:cad-zero>

== Lựa chọn cơ cấu chấp hành và thiết kế cơ khí

=== Luận chứng lựa chọn động cơ servo

Để đáp ứng yêu cầu mô-men tải tĩnh ở tầm vươn xa, dễ lắp đặt không cần mạch cầu H ngoài và giữ chi phí dưới `1 500 000 VNĐ`, @tab:chon-servo so sánh các phương án cơ cấu chấp hành phổ biến cho tay máy để bàn.

#figure(
  table(
    columns: (1.05fr, 0.9fr, 0.85fr, 0.75fr, 1.35fr),
    align: (left, center, center, center, left),
    table.header[*Loại cơ cấu*][*Mô-men (6 V)*][*Khối lượng*][*Giá tham khảo*][*Đánh giá cho `open_arm_5dof`*],
    [*MG996R* (bánh răng kim loại)], [11.0 kgf·cm], [55 g], [~75 000 VNĐ], [*Chọn cho J1–J4:* đủ mô-men uốn, rẻ, sẵn hàng],
    [*MG90S* (micro kim loại)], [2.2 kgf·cm], [13.4 g\*], [~45 000 VNĐ], [*Chọn cho J5–J6:* nhẹ ở đầu cổ tay, đủ lực kẹp],
    [SG90 (nhựa)], [~1.8 kgf·cm], [9 g], [~25 000 VNĐ], [Loại: bánh răng nhựa dễ vỡ khi kẹp ép],
    [DS3218 (20 kgf·cm)], [20 kgf·cm], [60 g], [~280 000 VNĐ], [Dư tải, vượt ngân sách (4× = 1.12 triệu)],
    [STS3215 (servo nối tiếp)], [30 kgf·cm], [55 g], [~450 000 VNĐ], [Có phản hồi nhưng vượt xa ngân sách],
  ),
  caption: [So sánh lựa chọn cơ cấu chấp hành cho cánh tay `open_arm_5dof` (\*khối lượng theo bảng thông số datasheet MG90S [4])],
) <tab:chon-servo>

Việc dùng *MG996R* [3] tại cả J4 (nâng cấp từ MG90S ở thiết kế cũ) đặt âm trong dầm hộp cẳng tay `04_forearm_joint3` giúp tăng gấp `5` lần mô-men giữ cổ tay, triệt tiêu độ võng khi gắp vật nặng; trong khi *MG90S* [4] gọn nhẹ đặt ở J5 và J6 giúp giảm đáng kể cánh tay đòn quán tính tác dụng ngược lên J2.

=== Phân bổ kích thước khâu và giới hạn khớp

Toàn bộ kích thước tham số được quản lý thống nhất trong tệp cấu hình nguồn duy nhất (`cad/params.json`, phiên bản `2.0.0`) và dựng tự động bằng OpenCASCADE (OCP) [10] đồng bộ với SolidWorks 2026 [11]:
- Độ cao từ mặt bàn đến tâm trục vai J2: $H_2 = 128.0" mm"$ (tăng `28 mm` so với bố trí cũ để dành trọn khoang chứa bo Arduino Uno R3 và shield PCA9685 dưới đáy tháp).
- Chiều dài cánh tay trên (J2 → J3): $L_1 = 120.0" mm"$; cẳng tay (J3 → J4): $L_2 = 87.0" mm"$.
- Khoảng cách từ trục cổ tay J4 tới mặt bích gắn tay kẹp: $L_"3,flange" = 61.15" mm"$ (`Y_FLANGE = 396.15 mm`), và từ mặt bích tới mép ngoài đầu ngón kẹp: $L_"4,gripper" = 69.3" mm"$.
- Hành trình mở ngón trượt song song gốc: `0.0 – 45.85 mm` (firmware vận hành `0 – 45.0 mm`).

@tab:gioi-han-khop tổng hợp phân bổ động cơ và đối chiếu giới hạn góc khớp giữa mô hình CAD với firmware thực tế.

#figure(
  table(
    columns: (0.6fr, 1.15fr, 0.75fr, 0.9fr, 0.95fr, 1.15fr),
    align: (center, left, center, center, center, left),
    table.header[*Khớp*][*Chức năng*][*Servo*][*Giới hạn CAD*][*Giới hạn Firmware*][*Ghi chú kỹ thuật*],
    [J1], [Xoay đế (Yaw)], [MG996R], [−90° … +90°], [−90° … +90°], [Đĩa 25T, `Ø20.6`],
    [J2], [Gập vai (Pitch)], [MG996R], [−90° … +90°], [−30° … +90°], [Chặn sau tránh chạm tháp],
    [J3], [Gập khuỷu (Pitch)], [MG996R], [−135° … +45°], [−80° … +90°], [Giới hạn 180° quanh gốc servo],
    [J4], [Gập cổ tay (Pitch)], [MG996R], [−90° … +90°], [−85° … +90°], [Truyền động trực tiếp + bạc `05b`],
    [J5], [Xoay bàn tay (Roll)], [MG90S], [−90° … +90°], [−28° … +115°], [Cổ bạc `Ø32.0/32.30`, cữ cứng],
    [J6], [Kẹp song song], [MG90S], [0 … 45.85 mm], [0 … 45.0 mm], [Thanh răng `m=0.7, z=24`],
  ),
  caption: [Bảng phân bổ cơ cấu chấp hành và giới hạn góc khớp (CAD so với Firmware thực tế)],
) <tab:gioi-han-khop>

#note-box(title: "Phân biệt giới hạn CAD và Firmware")[
  Trên mô hình CAD, khớp J3 và J5 có khoảng không hình học rộng (`−135°..+45°` và `±90°`). Tuy nhiên, sau khi lắp ráp thực tế và đo xung bảo vệ cơ khí (ngày `09/12/2026`), biên âm của servo J3 chạm giới hạn hành trình `180°` quanh xung `1550 µs` nên được khoá an toàn ở `−80°`; khớp J5 chạm cữ cơ khí ở `800 µs` (`−34°`) nên dừng sớm ở `−28°`, đổi lại biên dương được mở tới `+115°` (servo `176°`). Riêng góc dương J3 được mở tới `+90°` trên phần cứng thực, giúp mở rộng dải gắp thẳng đứng.
]

=== Kết cấu đế tháp hai tầng tích hợp điện tử

Tháp đế `01_base_tower` có dạng trụ tròn đường kính ngoài `Ø108 mm`, lòng trong `Ø102 mm` (thành dày `3 mm`), cao `83 mm`, liên kết với bốn chân vươn `01_base_leg` bằng `8×` vít `M4×12` tự taro (ăn ren `6.00 mm`). Bố trí hai tầng trong lòng tháp giúp che kín mạch điều khiển và rút ngắn dây servo:
- *Tầng 1 (sàn tháp):* Bo Arduino Uno R3 gắn trên 4 trụ cao `4 mm` (tâm lỗ `Ø3.18 mm`), cố định bằng `2× M3×6` ở hai lỗ xa cổng và `2` chốt định vị in `Ø2.9 mm` tại hai lỗ sát cổng USB/jack nguồn. Cửa sổ USB-B kích thước `13 × 12 mm` mở sát sàn với hốc ngoài `17 × 15 mm`. Shield PCA9685 cắm chồng trực tiếp bên trên, cách vỏ USB-B `0.1 mm` (dán băng cách điện bảo vệ). Jack DC `Ø12 mm` trên thành `+Z` (`y = 45 mm`) cấp thẳng vào cầu đấu `V+ / GND`.
- *Tầng 2 (sàn đỡ servo J1):* Tấm `01_base_deck` (`Ø101 × 8 mm`) tháo rời được, tựa trên 4 cột `Ø10 mm` và khoá bằng `4× M4×12` (ăn ren `8.00 mm`, dùng lục giác `3 mm`). Mặt tựa tai servo ở `y = 67.8 mm`, đáy thân MG996R dừng ở `y = 39.5 mm`, giữ khe hở `1.6 mm` phía trên đỉnh shield.

=== Cụm khớp quay J1–J4 và cơ cấu cổ tay J5 truyền động trực tiếp

`open_arm_5dof` loại bỏ hoàn toàn bộ truyền đai răng cao su dễ dão và phải căng lại định kỳ, thay bằng liên kết đồng trục trực tiếp hai má:
- *Khớp J1–J4 (MG996R + horn nhôm 25T):* Cả bốn chi tiết nhận lực (`02`, `03`, `04`, `05`) đều có hốc định vị đồng trục `Ø20.6 × 2.5 mm` (khe hở hướng kính `0.30 mm`/bên) ôm đĩa horn nhôm 25 răng (`Ø20.0 × 2.0 mm`, `PCD 14 mm`). Bốn vít `M3×6` (J1 dùng `3×`) chịu cắt thuần tuý kèm `1×` vít tâm `M3`. Má B của J2, J3, J4 có trục phụ đối xứng bằng vít `M4×12` chống vặn xoắn. Riêng J4 bổ sung ống lót `05b_j4_bushing` (`OD 10.0 / ID 4.3 mm`, gờ `Ø13.0 × 1.0 mm`) lồng trong lỗ `Ø10.4 mm`, ăn ren `5.90 mm` vào `04_forearm_joint3`.
- *Khớp J5 xoay cổ tay (MG90S + cổ bạc trượt):* Theo `cad/params.json` và `cad/stl/README.md`, chi tiết `05_wrist_pitch_joint4` mang cổ trụ đực `Ø32.0 × 11.3 mm` (đoạn lồng ghép `11.0 mm`), trượt trong váy bích `06_wrist_roll_adapter` (lỗ danh định `Ø32.30 mm`, kèm 3 dưỡng thử khe hở `32.30 / 32.40 / 32.50 mm` có thể tích `1.89 / 1.86 / 1.83 cm³`) với cữ cứng cơ khí `±95.0°`. Sừng nhựa 4 cánh `MG90S-Horn-4` *bắt buộc doa từ `Ø1.0` lên `Ø1.8 mm`* trước khi bắt vít `M1.7×5` vào lỗ mồi mù `Ø1.40 mm` trên `06` (ăn ren `2.70 mm`, khuyên ưu tiên 2 cánh dài `±X`).

=== Cụm tay kẹp song song J6 và áo má kẹp tuỳ chọn cho trứng lớn

Cụm tay kẹp cơ sở (`07..10b`) dẫn động bằng MG90S qua bánh răng chủ động $m = 0.7$, $z = 24$ ($R_"pitch" = 8.4" mm"$, cổ `Ø6.2 mm`, mái côn trong `41°` tự đỡ không support), cung cấp 3 biến thể lỗ trục (`spline0.05`, `spline0.10`, `broach480`), khoá bằng vít tâm `M2.5×6`. Đế `07` bắt vào bích `06` bằng `4× M4×12` (mẫu `45 × 25 mm`, ăn ren `7.50 mm`, phải xoay `J5 = ±90°` trước khi siết để tránh vướng vai `05`) và bắt ray chữ T `08` bằng `4× M4×12` (`31 × 18.8 mm`, ăn ren `10.60 mm`).

Cặp ngón `10_tc_finger_a/b` mở tối đa `45 mm`, lớn hơn bề ngang của cả năm vật thử (lớn nhất là trứng `Ø32 mm`), nên cả bộ vật trong báo cáo dùng chung cặp ngón này.

Với trứng cỡ thật `Ø52–60 mm`, vượt quá độ mở của ngón, nhóm thiết kế thêm phụ kiện tuỳ chọn: cặp *áo má kẹp chụp trượt miệng phễu mở rộng* (`10_tc_sleeve_egg_a/b.stl`) bằng phép trừ Boolean B-Rep từ biên dạng `10_tc_finger_a/b.step` (khe hở `0.25 mm`). @fig:egg-sleeve trình bày kết quả kiểm chứng 4 cổng tự động:
- Thể tích `9.09 cm³`/chiếc, thành mỏng nhất `2.40 mm`, in nằm ngang `0%` support; mặt lưng có lỗ vít khoá `M3` (`Ø2.6 mm`) và rãnh dây rút `4.2 × 1.4 mm` dự phòng.
- Mở hết cỡ (`G 45`): độ rộng họng đạt `70.9 mm` (sau dán đệm `4 mm`/bên còn `62.9 mm`), *miệng phễu mở rộng `76.62 mm`* (`+16.6 mm` khe dẫn hướng tự định tâm trên trứng `Ø60 mm`).
- Khép ôm vật: lòng chữ C có rãnh V dọc sâu `2.5 mm` khoá đỉnh `60°` của lăng trụ tam giác, có chỗ dán đệm EVA/silicon mềm.
- Quét 8 vị trí toàn hành trình (`0..45.85 mm`): chồng lấn lớn nhất `0.000000 mm³`.

#figure(
  image("../../cad/img/egg_sleeve_verify.png", width: 92%),
  caption: [Kiểm chứng 4 cổng CAD của cặp áo má kẹp tuỳ chọn cho trứng `Ø52–60 mm` (`10_tc_sleeve_egg_a/b`): (1) mở rộng `76.6 mm` trên trứng `Ø60 mm`, (2) kẹp đóng `Ø60/Ø52 mm`, (3) mặt cắt rãnh V kẹp lăng trụ tam giác `25 mm`, (4) lưới in 3D kín nước],
) <fig:egg-sleeve>

#photo-figure(
  photo-box(
    img-content: if photo-config.wrist-gripper.enabled { image("../assets/photos/" + photo-config.wrist-gripper.filename, width: 88%) },
    enabled: photo-config.wrist-gripper.enabled,
    filename: photo-config.wrist-gripper.filename,
    hint: photo-config.wrist-gripper.hint,
    height: 4.5cm,
  ),
  caption: [Ảnh thực tế cụm cổ tay J4–J5 và tay kẹp song song J6],
) <fig:photo-wrist>

=== Định tuyến dây servo không va chạm và tối ưu DFM in PETG

Dây servo được đi hoàn toàn ở *mặt sau* cánh tay (phía `−Z`, tránh hoàn toàn mặt lắp horn): đi qua rãnh cáp của `02` và `03` (`x ±5 mm, z −22..−34 mm`), khe sau `04` (`x ±5 mm, z −14..−28 mm`) và lỗ giọt nước `Ø8 mm` tự đỡ. Dây J4 thoát rãnh chữ V `45°` (*chevron bypass*), dây J5 thoát rãnh `+X` (`10 × 8 mm`) của `05`, dây J6 thoát rãnh `−X` của `07` và `06`. Kiểm tra giao cắt khối rắn B-Rep đầy đủ bằng `oa_cables.py` (không loại trừ chi tiết `04_forearm_joint3`) qua 52 tư thế cho kết quả `clashes: 0` (@tab:cable-slack). Vì dây gốc MG996R dài `~300 mm` và MG90S dài `~250 mm`, các khớp *J3–J6 bắt buộc dùng dây nối dài `30 cm`*. (Lưu ý thực tế: đầu cắm DuPont 3-pin chéo `~8.03 mm` có thể kẹt lỗ in co ngót `Ø7.6 mm`, nên khi lắp bản thật có thể gom bó cáp ngoài sống lưng `−Z` bằng ống xoắn.)

#figure(
  table(
    columns: (1.05fr, 1.25fr, 1.05fr, 0.9fr, 0.95fr),
    align: (left, center, center, center, center),
    table.header[*Vị trí qua khớp*][*Các dây đi qua*][*Chiều dài căng (mm)*][*Độ co giãn*][*Vòng dư khuyến nghị*],
    [J1 (Mâm → Đế)], [J2, J3, J4, J5, J6], [15.0 … 55.1], [40.1 mm], [60 mm],
    [J2 (Tay trên → Mâm)], [J3, J4, J5, J6], [69.1 … 141.8], [72.7 mm], [93 mm],
    [J3 (Cẳng → Tay trên)], [J4, J5, J6], [48.1 … 115.9], [67.7 mm], [88 mm],
    [J4 (Cổ tay → Cẳng)], [J5, J6], [2.8 … 55.0], [52.2 mm], [72 mm],
    [J5 (Bàn tay → Cổ tay)], [J6], [16.6 … 47.5], [30.9 mm], [51 mm],
  ),
  caption: [Chiều dài và độ chùng dây servo qua từng khớp (`cad/interference/cables.txt`)],
) <tab:cable-slack>

*Quy tắc DFM in 3D:* Toàn bộ `23` tệp STL cơ sở kèm `2` tệp áo má kẹp tuỳ chọn (Phụ lục A, @tab:phu-luc-stl) đặt sẵn mặt in ở `z = 0`, vừa bàn `220 × 220 × 250 mm`, in PETG (vòi `0.4 mm`, lớp `0.2 mm`, riêng bánh răng `0.12–0.16 mm`), 4 vỏ, `30–40%` gyroid infill, *100% không support*. Tổng thể tích đặc 23 tệp cơ sở là `1152 cm³` (`~731 g` PETG với hệ số hiệu dụng `k = 0.5`).

== Tính toán mô-men, lực kẹp, nguồn điện và kiểm bền FEA

=== Mô-men tĩnh (J2–J5), mô-men động (J1/J2) và lực kẹp J6

Tại tư thế duỗi thẳng nằm ngang mang vật `50 g` ở đầu ngón (`337.45 mm` theo biên ngoài CAD), kết quả hàm tính tải chuẩn `oa_export.loads` (`cad/stl/README.md`) được tổng hợp trong @tab:momen-tinh và vẽ minh hoạ ở @fig:momen:
- Với cấu hình in khuyến nghị *`30–40%` infill (`k = 0.5`)*, mô-men tĩnh khớp vai J2 là *`8.46 kgf·cm`* (`0.830 N·m`), chiếm *`76.9%`* mô-men kẹt danh định ở `6.0 V` (`11.0 kgf·cm`, `1.079 N·m`). Nếu in đặc *`100%` (`k = 1.0`)*, mô-men vọt lên *`11.58 kgf·cm` (`105.2%`)* gây kẹt cứng servo.
- Ước tính thêm *mô-men động khi khởi động quỹ đạo bậc 5* cho bước nhảy vai $Delta q_2 = 30 degree$ trong `T = 0.83 s` ($dot.double(q)_"max" approx 5.774 times 0.524 / 0.83^2 approx 4.39" rad/s"^2$), với mô-men quán tính duỗi ngang ước lượng $I_"J2" approx 0.022" kg·m"^2$: thành phần động chỉ khoảng $tau_d = I_"J2" dot.double(q)_"max" approx 0.097" N·m" approx 0.98" kgf·cm"$ (chỉ xảy ra ở đỉnh gia tốc lúc tay chưa duỗi hoàn toàn). Khi cộng vào tư thế gắp mẫu ($q_2 = 60 degree$, tĩnh `7.33 kgf·cm`), tổng mô-men `~8.31 kgf·cm` (`75.5%` ở `6 V`) vẫn nằm trong vùng an toàn.
- Đối với *khớp đế J1* (quay quanh trục thẳng đứng), trọng lực không sinh mô-men cản; servo chỉ thắng ma sát ổ và mô-men quán tính ($I_"J1" approx 0.024" kg·m"^2$). Với $Delta q_1 = 85 degree$ trong `T = 2.36 s` ($dot.double(q)_"max" approx 1.54" rad/s"^2$), $tau_"J1" approx 0.037" N·m" approx 0.38" kgf·cm"$ (`3.5%` mô-men kẹt MG996R). Đối với *khớp xoay J5*, mô-men tĩnh lệch tâm rất nhỏ (`0.01 kgf·cm`, `0.3%` mô-men kẹt MG90S).

#figure(
  table(
    columns: (0.65fr, 0.8fr, 1.1fr, 1.05fr, 1.05fr, 1.1fr),
    align: (center, center, center, center, center, center),
    table.header[*Khớp*][*Servo*][*Khối lượng (đặc / k=0.5)*][*Mô-men đặc (kgf·cm)*][*Mô-men k=0.5 (kgf·cm)*][*Tỷ lệ kẹt (6 V)*],
    [J2], [MG996R], [580 g / 390 g], [11.58], [8.46], [105.2% / 76.9%],
    [J3], [MG996R], [339 g / 234 g], [4.76], [3.57], [43.3% / 32.4%],
    [J4], [MG996R], [191 g / 123 g], [1.76], [1.35], [16.0% / 12.3%],
    [J5], [MG90S], [122 g / 78 g], [0.01], [0.01], [0.3% / 0.3%],
  ),
  caption: [Mô-men tĩnh duỗi ngang mang vật `50 g` từ `oa_export.loads` (`cad/stl/README.md`)],
) <tab:momen-tinh>

#figure(
  image("../assets/bieu-do-momen.svg", width: 95%),
  caption: [Phân tích mô-men tĩnh duỗi ngang mang tải `50 g`: (a) so sánh J2–J5 với ngưỡng MG996R ở `6 V` và `4.8 V`; (b) đường cong mô-men J2 theo góc nghiêng $q_2$],
) <fig:momen>

Đối với tay kẹp J6 dùng MG90S ($tau_"stall" = 1.8" kgf·cm"$ ở `4.8 V`) dẫn động bánh răng $m = 0.7$, $z = 24$ ($R_"pitch" = 0.84" cm"$), áp dụng @eq:grip-mass với $eta = 0.5$ và hệ số ma sát đệm EVA/silicon tối thiểu $mu = 0.4$ (gia tốc trọng trường $g$ triệt tiêu giữa `kgf` và `kg`):

$ m_"max" = (2 times 0.5 times 0.4 times 1.8" kgf·cm" times 9.81" m/s"^2) / (9.81" m/s"^2 times 0.84" cm") approx 0.857" kg" = 857" g" $

Khi nhân thêm hiệu suất ray trượt chữ T (`~80%`), khối lượng giữ bảo toàn vẫn đạt tối thiểu *`686 g`* — hệ số an toàn *`FoS ≥ 13.7×`* so với tải yêu cầu `50 g`. Kết quả tỷ lệ thuận với hệ số ma sát: nếu dùng ngón trần không dán đệm và lấy $mu = 0.2$ thì còn khoảng `343 g` (`FoS ≈ 6.9×`).

=== Kiểm bền phần tử hữu hạn (SolidWorks Static FEA)

Kiểm bền tĩnh von Mises trên SolidWorks 2026 Simulation [11] sử dụng thông số nhựa PETG khối đặc đẳng hướng ($E = 2100" MPa"$, $nu = 0.38$, $sigma_y = 50.0" MPa"$). Điều kiện tải và kết quả được tổng hợp trong @tab:fea và @fig:fea-links.

#figure(
  table(
    columns: (1.45fr, 1.1fr, 0.9fr, 0.75fr, 0.85fr),
    align: (left, left, center, center, center),
    table.header[*Chi tiết kiểm bền*][*Tải & điều kiện biên*][*σ_max (MPa)*][*FoS (đặc)*][*Đánh giá*],
    [`04_forearm_joint3`], [10 N uốn tại chạc má J4], [4.911], [10.18], [An toàn cao],
    [`05_wrist_pitch_joint4`], [10 N uốn tại gối cổ bạc], [2.738], [18.26], [An toàn cao],
    [`06_wrist_roll_adapter`], [10 N kéo/cắt tại tai bắt], [0.029], [1726.2], [Rất cứng vững],
    [`a03s_stand_cradle_boom`], [2.5 N tải máy A03s (196 g)], [7.766], [6.44], [Đạt yêu cầu],
  ),
  caption: [Điều kiện tải và ứng suất von Mises cực đại từ SolidWorks Static FEA (`cad/README.md`)],
) <tab:fea>

#figure(
  grid(
    columns: (1fr, 1fr, 1fr),
    column-gutter: 6pt,
    image("../../cad/img/fea_04_forearm.png", width: 100%),
    image("../../cad/img/fea_05_wrist_pitch.png", width: 100%),
    image("../../cad/img/fea_06_wrist_roll.png", width: 100%),
  ),
  caption: [Phân bố ứng suất tĩnh von Mises: (trái) `04_forearm_joint3` ($sigma_"max" = 4.911" MPa"$); (giữa) `05_wrist_pitch_joint4` ($sigma_"max" = 2.738" MPa"$); (phải) `06_wrist_roll_adapter` ($sigma_"max" = 0.029" MPa"$)],
) <fig:fea-links>

*Lưu ý bất đẳng hướng FDM và phạm vi kiểm bền:* Vì chi tiết in FDM với `30–40%` infill có độ bền liên lớp (trục Z) thấp hơn nhựa đúc đặc (thực tế thường đạt `~40–60%` giới hạn chảy khối đặc, tức `~20–30 MPa`), hệ số an toàn hiệu dụng vẫn lớn hơn `4×` ở cẳng tay và `2.5×` ở tay vươn camera. Riêng khâu cánh tay trên `03_upper_arm_joint2` được in nằm nghiêng (`X_DOWN`) để thớ nhựa chạy dọc theo chiều chịu uốn chính và chưa chạy báo cáo ảnh FEA riêng; khi hoàn thiện bản mở rộng nên bổ sung thêm mô phỏng chuyển vị (mm) cho cả `03` và `04`.

== Thiết kế hệ thống điện – điện tử và ngân sách dòng điện

Mạch điều khiển chính gồm Arduino Uno R3 [6] cắm chồng shield PCA9685 16 kênh [5] (địa chỉ I2C `0x40`, `A4` = SDA, `A5` = SCL). Toàn bộ sáu servo nối liên tục vào kênh `0–5` (@fig:so-do-mach và @tab:pca-channels).

#figure(
  image("../../docs/mach-dien/so_do_nguyen_ly.png", width: 92%),
  caption: [Sơ đồ nguyên lý đấu nối mạch điều khiển chính Arduino Uno R3 – Shield PCA9685 – 6 servo (`docs/mach-dien/so_do_nguyen_ly.png`)],
) <fig:so-do-mach>

#figure(
  table(
    columns: (0.85fr, 0.85fr, 0.8fr, 1.0fr, 1.5fr),
    align: (center, center, center, center, left),
    table.header[*Khớp*][*Servo*][*Kênh PCA9685*][*Xung chuẩn thẳng*][*Thông số `GOC_GIUA` / `CHIEU`*],
    [J1 (Đế)], [MG996R], [0], [1500 µs], [`GOC_GIUA = 90.0°`, chiều `+1`],
    [J2 (Vai)], [MG996R], [1], [1560 µs], [`GOC_GIUA = 95.4°`, chiều `−1`],
    [J3 (Khuỷu)], [MG996R], [2], [1550 µs], [`GOC_GIUA = 94.5°`, chiều `−1`],
    [J4 (Cổ tay)], [MG996R], [3], [1520 µs], [`GOC_GIUA = 91.8°`, chiều `−1`],
    [J5 (Xoay)], [MG90S], [4], [1180 µs], [`GOC_GIUA = 61.2°`, chiều `+1`],
    [J6 (Kẹp)], [MG90S], [5], [600 – 2144 µs], [Khép `2144 µs` (0 mm), mở `600 µs` (45 mm)],
  ),
  caption: [Phân bổ kênh PCA9685 và bảng xung hiệu chuẩn (`docs/NOI_DAY_TUNG_KHOP.md`, `open_arm_5dof.ino`)],
) <tab:pca-channels>

*Ngân sách dòng điện và nguyên tắc cấp nguồn:* Theo thông số datasheet [3, 4], mỗi servo MG996R kéo dòng làm việc `0.5–0.9 A` (dòng kẹt đỉnh tới `~2.5 A` ở `6 V`), mỗi MG90S kéo `0.15–0.25 A` (dòng kẹt `~0.7 A`). Trường hợp thực tế khi `2` khớp MG996R chịu tải lớn đồng thời (`~2 × 1.8 A`) cộng `2` MG996R giữ vị trí (`~2 × 0.4 A`) và `2` MG90S (`~0.6 A`) tạo tổng dòng khoảng *`5.0 A`*; còn kịch bản cực đoan kẹt đồng thời cả `4` MG996R + `2` MG90S lên tới `~11.4 A`. Vì vậy hệ thống yêu cầu *tối thiểu nguồn DC `6.0 V / 5 A`* (khuyến nghị `8–10 A` để dự phòng khởi động đồng thời), đấu trực tiếp vào cầu đấu `V+ / GND` của shield PCA9685 qua giắc DC `5.5 × 2.1 mm`. *Tuyệt đối không* cấp `6 V` vào giắc DC của Arduino Uno; bo Uno dùng nguồn USB `5 V` riêng (chung mass GND với shield) để tránh reset khi sụt áp.

#photo-figure(
  grid(
    columns: (1fr, 1fr),
    column-gutter: 10pt,
    photo-box(
      img-content: if photo-config.full-arm.enabled { image("../assets/photos/" + photo-config.full-arm.filename, width: 100%) },
      enabled: photo-config.full-arm.enabled,
      filename: photo-config.full-arm.filename,
      hint: photo-config.full-arm.hint,
      height: 4.5cm,
      width: 100%,
    ),
    photo-box(
      img-content: if photo-config.electronics-base.enabled { image("../assets/photos/" + photo-config.electronics-base.filename, width: 100%) },
      enabled: photo-config.electronics-base.enabled,
      filename: photo-config.electronics-base.filename,
      hint: photo-config.electronics-base.hint,
      height: 4.5cm,
      width: 100%,
    ),
  ),
  caption: [Ảnh thực tế: (trái) toàn cảnh cánh tay `open_arm_5dof` hoàn chỉnh; (phải) bố trí Arduino Uno R3 và shield PCA9685 trong đế tháp],
) <fig:photo-arm-elec>

== Hệ thống mở rộng hỗ trợ vận hành và kiểm chứng

Bên cạnh phần cứng cốt lõi, nhóm phát triển kèm ba phân hệ mở rộng hỗ trợ thao tác, ghi hình và tạo nền tảng nâng cấp vòng kín:
1. *Tay điều khiển mini-model 6× biến trở WH148:* Đồng cấu hình khớp với cánh tay thật, đọc luân phiên `6` biến trở `10 kΩ` qua mạch dồn kênh tương tự `CD74HC4067` (chân `VCC → 5V`, `GND/EN → GND`, `SIG → A0`, `S0–S3 → D2–D5`, sáu chân giữa biến trở vào `C0–C5`).
2. *Giá đỡ camera Samsung Galaxy A03s 4-module:* Neo cứng vào chân tháp số 4 tại `(X, Z) = (154, 146) mm`, chia thành 4 khối in PETG không support (`base`, `mast_low`, `mast_high`, `cradle_boom`) ghép bằng `6× M4×12` tự taro (ăn ren `7.4 mm`). Theo `cad/params.json`, tâm ống kính đặt tại `(165.0, 440.0, 150.0) mm`, hướng xuống tâm vùng gắp `(165.0, 0.0, 0.0) mm` với góc chúc `71.18°` (FOV `69.6° × 54.6°`). Sai số thị sai ở cao độ vật `25 ± 1.5 mm` đạt `0.54 mm` tại tâm và `1.03 mm` tại góc xấu nhất vùng gắp. Kiểm bền tay vươn cho $sigma_"max" = 7.766" MPa"$ (`FoS = 6.44`).
3. *Ứng dụng Web Control và tay cầm Xbox:* Giao diện tĩnh `web/control/` kết nối Arduino Uno qua *WebSerial*, hỗ trợ giải IK thời gian thực, dạy góc qua MediaPipe, nút dừng khẩn cấp `E-STOP` (`!`) và chế độ *gắp – thả tự động bằng camera* A03s: tự nhận năm ô của khay, tự tìm vật đặt trên bàn rồi đưa từng vật vào đúng ô (Mục 4.6, @fig:photo-ext). Script `tools/open_arm_gamepad.py` điều khiển mượt bằng tay cầm Xbox (vùng chết `0.12`, đường cong nhạy bậc hai).

#figure(
  grid(
    rows: (auto, auto),
    row-gutter: 8pt,
    image("../../docs/mach-dien/so_do_mini_arm.png", width: 88%),
    grid(
      columns: (0.95fr, 1.05fr),
      column-gutter: 10pt,
      image("../../docs/mini_model_images/buoc_6.png", width: 92%),
      image("../../cad/img/fea_a03s_cradle_boom.png", width: 100%),
    ),
  ),
  caption: [Các phân hệ mở rộng: (trên) sơ đồ mạch tay mini-model 6× WH148 + CD74HC4067; (dưới trái) mô hình lắp ráp mini-model hoàn chỉnh; (dưới phải) phân bố ứng suất FEA tay vươn camera Galaxy A03s ($sigma_"max" = 7.766" MPa"$)],
) <fig:mini-arm>

#photo-figure(
  photo-box(
    img-content: if photo-config.minimodel-or-web.enabled { image("../assets/photos/" + photo-config.minimodel-or-web.filename, width: 60%) },
    enabled: photo-config.minimodel-or-web.enabled,
    filename: photo-config.minimodel-or-web.filename,
    hint: photo-config.minimodel-or-web.hint,
    height: 4.3cm,
  ),
  caption: [Ảnh chụp màn hình Web Control khi điều khiển robot thật: năm ô khay được nhận dạng từ camera A03s, ô trứng được đánh dấu "đã có vật"; dấu cộng là các điểm hiệu chỉnh camera],
) <fig:photo-ext>
