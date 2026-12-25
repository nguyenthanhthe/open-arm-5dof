#import "../uet.typ": *
#import "../data/thuc-nghiem.typ": photo-config, reach-payload-rows, repeatability-rows, cycle-4objects-rows, camera-runs-rows, bom-cost-rows

= Kiểm thử và đánh giá

== Kiểm chứng trên mô hình số

Trước khi đo đạc trên robot thật, toàn bộ các thành phần cơ khí, động học, định tuyến dây và firmware được kiểm chứng tự động qua các kịch bản độc lập (@tab:kiem-chung). Lưu ý: đối với dữ liệu kiểm toán CAD, báo cáo ưu tiên các tệp đầu ra mới nhất (`cad/params.json`, `cad/stl/README.md`, `VERIFY_PRINT_REPORT.json`, `summary.json`) so với một số con số nháp cũ trong `FULL_CAD_AUDIT_REPORT.md`.

#figure(
  table(
    columns: (1.2fr, 1.55fr, 1.3fr, 0.55fr),
    align: (left, left, left, center),
    table.header[*Hạng mục*][*Phương pháp & Tệp bằng chứng*][*Kết quả đo được*][*Trạng thái*],
    [Đồng nhất SolidWorks ↔ OCP], [Hiệu đối xứng `step/*.step` với `twin/*.step` (`cad/stl/README.md`); kiểm giao lắp (`zero.json`)], [`0.000 mm³` lệch; 11 cặp giao nhau trong `zero.json` đều là khớp then/horn chủ ý], [Đạt],
    [Quét va chạm toàn hành trình], [Quét OCP B-Rep (`oa_sweep.py`, `summary.json`) qua J1–J5, kẹp, gắp và giá đỡ A03s], [`106` tư thế (`52` cánh tay + `54` giá đỡ), `0` cặp va chạm ngoài ý muốn], [Đạt],
    [Định tuyến dây servo], [Kiểm tra giao cắt B-Rep đầy đủ không loại trừ `04` (`oa_cables.py`, `cables.txt`)], [`clashes: 0`; độ chùng `30.9 – 72.7 mm` ở cả 5 khớp], [Đạt],
    [Lưới STL in 3D PETG], [`VERIFY_PRINT_REPORT.json` (18 chi tiết đợt 2) + `cad/stl/README.md` (5 chi tiết đợt 1)], [23/23 STL cơ sở kín nước, `body = 1`, `0%` support], [Đạt],
    [Động học thuận MATLAB (T1–T4)], [Đối chiếu cộng đoạn tay với chuỗi ma trận 4×4 trên `2 000` tư thế], [Sai lớn nhất `1.2 × 10⁻¹³ mm`], [Đạt],
    [Vòng kín FK→IK→FK (T5–T7)], [`5 000` tư thế ngẫu nhiên; kiểm biên `200 mm` và từ chối `400 mm`], [Giải được `100.0%`, sai lớn nhất `6.9 × 10⁻¹³ mm`], [Đạt],
    [Quỹ đạo bậc 5 (T8)], [Mô phỏng chu kỳ gắp–thả với $omega_"max" = 67.5°\/"s"$], [`T = 8.76 s` (`≤ 15 s`), $v_"max" = 67.46°\/"s"$], [Đạt],
    [Kiểm thử đơn vị Firmware], [Biên dịch `open_arm_5dof.ino` với stub Serial/PCA9685/EEPROM (`g++ -std=c++17`)], [`60/60` phép thử đạt, `0` cảnh báo biên dịch], [Đạt],
  ),
  caption: [Tổng hợp kết quả kiểm chứng trên mô hình số trước khi thực nghiệm phần cứng],
) <tab:kiem-chung>

*Chi tiết 8 phép kiểm thử MATLAB (`matlab/ket_qua_open_arm/ket_qua.json`):*
- `T1` (Đứng thẳng $q = 0$): Đầu kẹp tại `(0; 462.55; −17.9) mm`, sai `0.0 mm`.
- `T2` (Duỗi ngang $q_2 = 90 degree$): Tầm với đạt `334.55 mm` (đạt chuẩn `≥ 200 mm`).
- `T3` (Tư thế gắp mẫu `60°/40°/80°`): Bàn tay chúc thẳng xuống, đầu kẹp cách trục đế `189.6 mm`, cao `45.3 mm`.
- `T4` (`2 000` tư thế ngẫu nhiên): Sai lệch tối đa giữa tính hình học và nhân ma trận 4×4 là `1.2e-13 mm`.
- `T5` (`5 000` tư thế): Tỷ lệ giải IK thành công `100.0%`, sai số khôi phục vị trí cực đại `6.9e-13 mm`.
- `T6` (Gắp chúc thẳng `ϕ = 180°`, cao `25 mm`): Khả thi trong dải `191 – 204 mm` (bao phủ điểm `200 mm`).
- `T7` (Điểm ngoài tầm với `400 mm`): Thuật toán từ chối đúng.
- `T8` (Một chu kỳ gắp – thả): Hoàn thành trong `8.76 s` với vận tốc đỉnh `67.46 °/s`.

*Kiểm thử đơn vị Firmware trên máy tính (`host_test.cpp`):* Biên dịch trực tiếp bằng `g++ -std=c++17 -Wall -Wextra` cho kết quả `60/60` kịch bản đạt — xác nhận xử lý chính xác các lệnh giao thức v3, kẹp giới hạn khớp an toàn, báo lỗi `ERR UNKNOWN` / `ERR LINE`, kiểm tra hoãn ghi EEPROM (`< 3.5 s` hoặc nhích `≤ 1.0°`) và khôi phục đúng tư thế khi khởi động lại không gây giật servo.

== Mô phỏng vật lý 3D trên MuJoCo

Để kiểm tra động lực học tiếp xúc giữa má kẹp và các hình dạng vật thể trước khi chạy thực tế, nhóm xây dựng cảnh mô phỏng vật lý 3D trên *MuJoCo* [9] (`sim/mujoco/build_mujoco_scene.py`, `run_mujoco_demo.py`) gồm lưới STL thật của `open_arm_5dof`, giá đỡ camera Samsung Galaxy A03s (khung hình phụ góc nhìn từ trên cao — *PiP*, FOV dọc `39.6°`, ước lượng từ hình thật), khay phân loại 5 ô và 5 vật thể mẫu. @fig:mujoco trình bày lưới khung hình trích từ video `open_arm_5dof_mujoco_a03s_5objects.mp4` (`1280 × 720 @ 30 fps`, `31.0 s`).

#figure(
  image("../../sim/mujoco/demo_5objects_keyframes_grid.png", width: 92%),
  caption: [Chuỗi khung hình mô phỏng vật lý 3D trên MuJoCo: gắp và thả thành công 5/5 vật vào đúng ô khay kèm góc nhìn camera overhead Galaxy A03s],
) <fig:mujoco>

*Giải thích phạm vi mô phỏng:* Cảnh được bố trí như bàn thử thật: đế không lắp chân vươn, giá đỡ camera đứng đối diện cánh tay. Cảnh MuJoCo hiển thị các tệp STL của năm vật thử và khay `shape_sorter_tray.stl`; quả trứng có *đáy phẳng* (`block_egg_flat_bottom.stl`) nên tự đứng trên bàn. Bốn khối đứng thẳng trong ô, riêng quả trứng nằm nghiêng vì ô mô phỏng rộng hơn trứng. Kết quả xác nhận cơ cấu tay kẹp giữ chắc 5/5 vật dưới trọng lực và va chạm cứng, di chuyển mượt không văng vật, đồng thời góc nhìn camera A03s bao quát trọn vùng thao tác. Phần va chạm được đơn giản hoá: mỗi ô khay là một hộp chữ nhật rộng hơn ô thật, khối lục giác, lăng trụ và trứng được thay bằng hình trụ. Vì vậy mô phỏng chỉ kiểm tra quỹ đạo và khả năng giữ vật, chưa kiểm tra việc lắp vừa vào ô. Mục 5.2.1 bổ sung phần này với lỗ khuôn đúng kích thước. Khả năng gắp trên robot thật được trình bày ở Mục 5.4 và 5.5.

=== Mô phỏng thả vật vào khuôn đích với lỗ đúng kích thước

Cảnh thứ hai (`sim/mujoco/sim_khuon_dich.py`) dùng khuôn đích `khuon_2_dich.stl`: khe hở `1.0 mm` mỗi bên ở bốn ô hình học, `2.5 mm` ở ô trứng, miệng vát `45°` sâu `2 mm`. So với cảnh trước, cảnh này sát bài toán thật hơn ở các điểm sau:
- Thành lỗ và miệng vát được dựng đúng kích thước STL; mỗi vật va chạm bằng đúng hình dạng của nó (trứng dùng bao lồi của tệp STL).
- Năm vật đứng tự do trên bàn với góc xoay ngẫu nhiên. Tay chọn mặt kẹp, giữ J5 trong giới hạn firmware `−28°…+115°` và xoay vật cho khớp ô.
- Hệ số ma sát là `0.2` và lực ép mỗi ngón tối đa `4.2 N`, theo phép tính ở Mục 3.3.

@fig:mujoco-khuon là một lượt không có sai số: cả năm vật nằm đúng ô và chạm đáy. Để biết khuôn chịu được sai số tới đâu, vị trí và góc lúc gắp và lúc thả được cộng thêm sai số ngẫu nhiên phân bố chuẩn. Mỗi mức chạy `30` lượt, lặp lại với khay gốc `shape_sorter_tray.stl` (khe `0.55 mm`, không vát). Một vật được tính là lọt khi đứng thẳng, nằm đúng ô và đáy vật chạm đáy ô.

#figure(
  image("../../sim/mujoco/khuon_dich_5vat.png", width: 92%),
  caption: [Mô phỏng MuJoCo một lượt gắp – thả năm vật vào khuôn đích `khuon_2_dich.stl`],
) <fig:mujoco-khuon>

#let kq-khuon = json("../../sim/mujoco/ket_qua_khuon_dich.json")
#figure(
  table(
    columns: (2.3fr, 1.4fr, 0.6fr, 0.8fr, 1fr, 1.05fr, 0.75fr, 1fr),
    align: center,
    table.header[*Khuôn*][*Độ lệch chuẩn*][*Trụ*][*Vuông*][*Lục giác*][*Tam giác*][*Trứng*][*Đủ 5 vật*],
    ..kq-khuon.pairs().map(((ten, b)) => {
      let t = ten.split(" ")
      (if t.at(0) == "moi" [Khuôn đích (1.0 mm)] else [Khay gốc (0.55 mm)], [#t.at(1) mm; #t.at(3)°],
       ..("tru", "vuong", "luc_giac", "tam_giac", "trung").map(k => [#b.at(k)]), [*#b.du_5/#b.luot*])
    }).flatten(),
  ),
  caption: [Số lượt vật lọt vào ô trong mô phỏng, trên `30` lượt mỗi mức sai số],
) <tab:mujoco-khuon>

*Nhận xét:*
- Khi không có sai số, cả hai khuôn đều nhận đủ năm vật trong `30/30` lượt. Quỹ đạo, góc J5 và cách kẹp vì vậy phù hợp với cả năm hình dạng.
- Với độ lệch chuẩn `1.0 mm` và `2°`, khuôn đích vẫn nhận đủ năm vật trong `28/30` lượt, còn khay gốc không có lượt nào đủ năm vật. Miệng vát và khe rộng hơn giúp vật lệch tự trượt vào ô.
- Ở mức `1.5 mm` và `3°`, khuôn đích chỉ còn `13/30` lượt đủ năm vật; tam giác khó nhất (`20/30`). Sai số hiệu chỉnh trên bàn thật là `3.3 mm` (Mục 5.5), lớn hơn mức này. Vì vậy riêng việc đổi khuôn chưa đủ, vẫn cần giảm sai số hoặc để camera kiểm tra và gắp lại.

*Giới hạn:* Đây là kết quả mô phỏng, khuôn đích chưa được thử trên robot thật. Mô phỏng coi servo bám đúng lệnh, chưa có độ rơ và độ võng, chưa có bước nhận dạng bằng camera và chưa xét va chạm giữa thân tay với vật. Các sai số đó được thay gần đúng bằng sai số ngẫu nhiên nói trên. Giá đỡ và điện thoại trong @fig:mujoco-khuon đặt theo vị trí ước lượng từ hình camera ngày `25/12/2026`, chỉ để minh hoạ.

== Thiết lập thử nghiệm trên robot thật

Quy trình chuẩn bị và đo đạc trên phần cứng `open_arm_5dof` gồm năm bước chuẩn hoá:
1. *Cố định đế và cấp nguồn:* Cố định tháp đế trên mặt bàn phẳng, kiểm tra nguồn DC `6.0 V / ≥ 5 A` cấp riêng vào cầu đấu `V+ / GND` của shield PCA9685, cáp USB nối Arduino Uno R3 với máy tính.
2. *Hiệu chuẩn góc giữa từng servo:* Nạp `firmware/open_arm_calibrate_90` (cấu hình dao động `27 MHz`) để giữ 6 servo tại `1500 µs`, gắn đĩa horn nhôm 25T thẳng đứng; sau đó nạp `open_arm_5dof.ino` và tinh chỉnh bằng lệnh `R a us` (@tab:pca-channels).
3. *Kiểm tra tay kẹp:* Lắp cặp ngón `10_tc_finger_a/b`, gửi `G 0` và `G 45` để kiểm tra hai ngón khép chạm giữa và mở đủ `45 mm`.
4. *Bố trí vùng cấp phôi và khay thả:* Đặt vùng cấp 5 vật (Trứng, Lăng trụ tam giác, Lục giác, Lập phương, Trụ) và khay đích trong vùng tối ưu `R = 147 – 227 mm` (`ϕ ∈ [170°, 180°]`); nếu xê dịch khay thì cho camera nhận lại ô trên `web/control/`.
5. *Thực hiện phép đo:* Đo tầm với thực tế, giữ tải `50 g` trong `30 s`, lặp `5–10` lần trên 5 điểm khả thi đã kiểm chứng IK (`P1–P5`) và thực hiện `10` chu trình gắp – thả cho từng vật thể.

#photo-figure(
  photo-box(
    img-content: if photo-config.testbed-4objects.enabled { image("../assets/photos/" + photo-config.testbed-4objects.filename, width: 92%) },
    enabled: photo-config.testbed-4objects.enabled,
    filename: photo-config.testbed-4objects.filename,
    hint: photo-config.testbed-4objects.hint,
    height: 4.5cm,
  ),
  caption: [Bố trí bàn thực nghiệm: cánh tay `open_arm_5dof`, 5 vật thể (trứng, lăng trụ tam giác, lục giác, lập phương, trụ) và khay định hình],
) <fig:photo-testbed>

== Kết quả thực nghiệm và phân tích sai số

@tab:kq-reach, @tab:kq-lap và @tab:kq-4vat trình bày biểu mẫu ghi nhận kết quả đo định lượng trên robot thật cho tầm với/tải trọng, độ chính xác lặp lại tại 5 điểm khả thi (đều đã kiểm chứng có nghiệm IK dưới cả giới hạn CAD lẫn firmware) và chu kỳ gắp – thả năm vật thể.

#figure(
  table(
    columns: (1.5fr, 0.8fr, 1.1fr, 0.78fr, 0.95fr),
    align: (left, center, center, center, left),
    table.header[*Thông số kiểm tra*][*Yêu cầu*][*Tính toán / CAD*][*Thực đo*][*Phương pháp đo*],
    ..reach-payload-rows.flatten(),
  ),
  caption: [Kết quả kiểm tra tầm với làm việc, khả năng giữ tải `50 g` và nhiệt độ servo vai J2],
) <tab:kq-reach>

#figure(
  table(
    columns: (1.05fr, 1.18fr, 0.55fr, 0.78fr, 0.78fr, 0.72fr),
    align: (left, center, center, center, center, center),
    table.header[*Điểm đo*][*(X, Y, Z) mm*][*ϕ*][*Lệch TB*][*Lệch max*][*Đạt ±3 mm?*],
    ..repeatability-rows.flatten(),
  ),
  caption: [Độ chính xác lặp lại của đầu kẹp tại 5 điểm khả thi cả CAD lẫn firmware (`q5 = 0°`, lặp 5–10 lần)],
) <tab:kq-lap>

#figure(
  table(
    columns: (1.25fr, 0.85fr, 0.85fr, 0.95fr, 1.05fr),
    align: (left, center, center, center, left),
    table.header[*Vật thể (thứ tự Demo)*][*Độ mở đóng*][*Chu kỳ TB*][*Tỷ lệ trúng ô*][*Nhận xét*],
    ..cycle-4objects-rows.flatten(),
  ),
  caption: [Chu kỳ gắp – thả và tỷ lệ thả trúng ô cho năm vật thể trên robot thật (mục tiêu `≤ 15 s`)],
) <tab:kq-4vat>

*Phân tích các nguồn sai số chính của hệ thống vòng hở:*
- *Sai số lượng tử PCA9685 (`~0.44°/bước`):* Gây bước nhảy rời rạc `~1.53 mm` tại bán kính `200 mm` và `~2.57 mm` ở biên duỗi ngang `335 mm`.
- *Khe hở hộp giảm tốc MG996R và độ rơ cổ bạc J5:* Khi đổi chiều quay khớp, độ rơ bánh răng và khớp nhựa tạo sai số trễ (*backlash*); cách tiếp cận một chiều từ trên xuống trong `web/control` giúp giảm đáng kể sai lệch này.
- *Sụt áp tức thời trên nguồn servo:* Nếu dây dẫn nguồn quá nhỏ hoặc tụ lọc yếu, điện áp đầu vào tụt dưới `5.5 V` khiến mô-men thực của J2 sụt giảm nhanh ở tầm vươn xa.

== Thử nghiệm gắp – thả tự động bằng camera

Phần này ghi lại kết quả chạy thuật toán ở Mục 4.6 trên robot thật ngày `25/12/2026`. Vật thử là bộ khối ở @tab:stl-vat-thu, cùng khay `shape_sorter_tray.stl` có khe hở `0.55 mm` mỗi bên ở bốn ô hình học và `2 mm` ở ô trứng. Hai lượt chạy dưới đây dùng trứng và khối trụ.

*Vị trí camera:* Giá đỡ đứng đối diện cánh tay, điện thoại nhìn ngược về phía đế. Ước lượng từ khung hình, ống kính cách trục đế khoảng `16 cm`, lệch ngang khoảng `6 cm`; chiều cao theo giá đỡ khoảng `44 cm`.

*Hiệu chỉnh:* Cánh tay đặt khối lập phương ở `10` điểm, cách trục đế từ `152` tới `231 mm` (ước lượng qua camera). Sai số trung bình bình phương của phép đổi từ ảnh sang mặt bàn là `3.3 mm`.

*Gắp – thả:* @fig:photo-pick là một lượt đưa trứng vào khay. @tab:kq-camera ghi hai lượt chạy liên tiếp, mỗi lượt gồm trứng và khối trụ đặt tự do trên bàn.

#photo-figure(
  photo-box(
    img-content: if photo-config.pick-egg-action.enabled { image("../assets/photos/" + photo-config.pick-egg-action.filename, width: 88%) },
    enabled: photo-config.pick-egg-action.enabled,
    filename: photo-config.pick-egg-action.filename,
    hint: photo-config.pick-egg-action.hint,
    height: 4.3cm,
  ),
  caption: [Hình từ camera A03s trong một lượt chạy thật: (trên trái) nhận dạng vật và khay; (trên phải) gắp trứng; (dưới trái) thả vào ô; (dưới phải) trứng đã nằm trong ô, tay chuyển sang khối trụ],
) <fig:photo-pick>

#figure(
  table(
    columns: (0.7fr, 0.6fr, 0.7fr, 2.4fr),
    align: (center, center, center, left),
    table.header[*Lượt*][*Vật*][*Thời gian*][*Kết quả*],
    ..camera-runs-rows.flatten(),
  ),
  caption: [Kết quả hai lượt gắp – thả tự động bằng camera ngày `25/12/2026` (thời gian tính cả bước camera kiểm tra)],
) <tab:kq-camera>

*Nhận xét:*
- Trứng vào ô ở lần thả đầu tiên trong cả hai lượt, vì ô trứng rộng hơn (khe hở `2 mm` mỗi bên) và thân trứng cong nên dễ trượt vào ô.
- Khối trụ được gắp và đưa tới đúng ô nhưng chưa lọt. Ở lượt 1, vật lệch nên tựa lên miệng ô. Ở lượt 2, so hình camera với mô hình 3D cho thấy J5 đứng yên quanh `105°` dù lệnh yêu cầu xoay; sau đó chương trình được sửa để tránh đưa J5 ra sát cuối hành trình.
- Thời gian mỗi vật từ `58` tới `99 s`, vượt xa mục tiêu `15 s`. Tay phải nhấc cao để tránh vật khác, hạ chậm khi vào ô và dừng để camera kiểm tra. Chu kỳ `8.76 s` ở Mục 4.4 là của quỹ đạo tính toán, chưa gồm các bước này.
- Mới có hai lượt nên bảng chỉ cho thấy quy trình đã chạy được từ đầu tới cuối, chưa đủ để kết luận tỷ lệ thành công.

== Tổng hợp chi phí thực hiện

@tab:chi-phi tổng hợp các hạng mục linh kiện điện tử, cơ cấu chấp hành và phụ kiện cơ khí chính (đơn giá tham khảo tháng `10–12/2026`) cùng các vật tư bổ sung để đối chiếu với ngân sách dự kiến `1 500 000 VNĐ`.

#figure(
  table(
    columns: (2.15fr, 0.6fr, 0.9fr, 1.0fr),
    align: (left, center, right, right),
    table.header[*Hạng mục vật tư*][*Số lượng*][*Đơn giá (VNĐ)*][*Thành tiền (VNĐ)*],
    ..bom-cost-rows.flatten(),
    [*Tổng tạm tính các mục đã có giá*], [], [], [*756 000*],
  ),
  caption: [Tổng hợp chi phí linh kiện điện tử, cơ cấu chấp hành, phụ kiện cơ khí chính và vật tư bổ sung],
) <tab:chi-phi>

Tổng chi phí tạm tính của bảy hạng mục đã có giá là `756 000 VNĐ`, chiếm `50.4%` ngân sách dự kiến `1 500 000 VNĐ`, để lại biên dự phòng `744 000 VNĐ` cho bộ nguồn `6 V / ≥ 5 A`, nhựa in PETG (`~731 g`), bộ vít tự taro và tuỳ chọn tay điều khiển mini-model.
