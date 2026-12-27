# Việc còn cần làm: cánh tay open_arm_5dof

Cập nhật 06/12/2026. Đánh dấu `[x]` khi xong.

> **Lưu ý kiến trúc (06/12/2026):** Kế hoạch gắp thả vật **bỏ hoàn toàn camera A03s**, tập trung 100% vào điều khiển mượt + lặp lại chính xác trên tấm ván cố định đế robot và vị trí vật.

## Bàn giao test nhanh cho thành viên giữ tay robot (06/12/2026)
- [ ] **1. Đảo lại dây J3 ↔ J4:** Trên shield PCA9685, đổi chỗ dây tín hiệu **cổng 2 (J3 Khuỷu)** và **cổng 3 (J4 Gập cổ tay)** (trong video test 05/12 hai dây này đang bị cắm ngược cho nhau).
- [ ] **2. Cố định đế 3 chân:** Bắt vít đế lên tấm ván gỗ/ván ép (hoặc chặn đối trọng 1–2 kg lên 3 chân) để tay không bị nhấp nhô trên nền gạch khi J2 đảo chiều.
- [ ] **3. Căn lại 2 ngón kẹp J6 cho hết cọc cạch:** Tháo nhẹ nắp ray, đưa servo về điểm khép (`2144 µs`), ép **2 ngón chạm khít vào chính giữa** rồi mới ấn bánh răng `09_tc_spur_gear` vào khớp; dán 1 lớp băng dính mỏng lên mặt trượt để khử khe rơ và dán mút EVA/cao su non 1–2 mm vào mặt trong ngón.
- [ ] **4. Ổn định nguồn & đi dây:** Gắn tụ `1000 µF ≥ 16 V` vào cầu đấu xanh 6 V, vặn đúng `6,0 V` rồi dán băng dính cố định núm; bó gọn dây dọc thân (chừa vòng chùng 3–4 cm ở các khớp). *(Khuyến nghị: xoay lại đĩa servo vai J2 lệch 2 răng rồi calib lại để cúi trước đủ 90°).*
- [ ] **5. Nạp code & chạy Stage 1 quay video kiểm tra:**
  1. `git pull origin open-arm-dieu-khien-va-gap-vat`
  2. Nạp [firmware/open_arm_5dof/open_arm_5dof.ino](firmware/open_arm_5dof/open_arm_5dof.ino) lên Arduino Uno R3 (đã thêm trần tốc độ riêng từng khớp cho `M` và quỹ đạo bậc 5 cho kẹp `G`).
  3. Chạy `python tools/stage_1_smooth_test.py` (~35–40 giây) và quay lại 1 video gửi nhóm kiểm tra độ mượt + đúng kênh khớp.

## Đã xong (05–06/12/2026)
- [x] Servo 1…6 cắm cổng 0…5 của shield; firmware chính, demo, chương trình căn giữa đã đổi theo.
- [x] Calib 5 khớp bằng lệnh `R`: xung khi đứng thẳng J1 1500, J2 1560 (sau khi lắp lại đĩa 09/12; trước là 1250), J3 1550, J4 1520, J5 1180 µs (đo lại 09/12, 1180 hết rè; trước là 1450) (`GOC_GIUA`).
- [x] Chiều quay: vai J2 ngược (05/12), khuỷu J3 và cổ tay J4 cũng ngược (phát hiện 09/12), đã đổi `CHIEU`. "Phía trước" = hướng chân đế chĩa về phía người đứng xem.
- [x] Kẹp ngón trượt (bánh răng – thanh răng): 2144 µs = khép 0 mm, 600 µs = mở hết 45 mm, công thức tỉ lệ thuận.
- [x] Lệnh `M` (đi mượt bậc 5) trong firmware; script gắp vật vào khuôn `tools/open_arm_gap_vat.py`.
- [x] Dạy bằng tay qua camera trên trang web (bàn tay → mô hình → tay thật), ghi bài dạy và chạy lại bằng lệnh M. Đã thử bằng bàn tay giả lập, chưa thử camera thật.
- [x] Theo tay thời gian thực: lệnh `F` (tốc độ tới 180 °/s) trong firmware, Uno báo góc mỗi 50 ms, mô hình web bám góc tay thật, quả cầu xanh / đỏ chỉ chỗ bàn tay đang chỉ tới. Thử với Uno giả lập: mô hình và tay lệch trung bình 0,1°, tay bám đích trong 1 khung hình.

## Việc của bạn (phần cứng, thử trên tay thật)
- [ ] **Nạp lại** `firmware/open_arm_5dof` bản mới nhất (có lệnh M, lệnh F tốc độ theo tay, giới hạn vai 65°). Bản cũ vẫn chạy được nhưng chỉ 67,5 °/s, trang web sẽ báo.
- [ ] Thử `G 0` / `G 20` / `G 45`: kẹp khép không kêu rè, 20 mm đo đúng. Nếu `G 0` kêu rè thì báo để lùi điểm khép.
- [ ] Thử `J 0 20 20 20 0`: tay cong đều về phía trước.
- [ ] **Dạy điểm và chạy gắp vật vào khuôn** bằng `run_gap_vat.cmd` (chưa chạy thử trên tay thật).
- [ ] **Thử dạy bằng camera** (mở https://open-arm-control.vercel.app bằng **Chrome**, cho phép camera):
  1. Chưa kết nối USB: bật camera, giơ tay, bấm **Lấy mốc (C)**, đưa tay thử xem mô hình chạy đúng hướng. Nếu trái / phải bị ngược thì tích **Đảo trái / phải**.
  2. Kết nối USB, **bỏ tích "Tay thật chạy theo mô hình"**, dạy và **Ghi (R)** một lần gắp – thả, bấm **Chạy lại** xem trên mô phỏng.
  3. Chọn **Tốc độ theo tay**: bắt đầu 90 °/s, quen rồi lên 135 hoặc 180 °/s (nhanh nhất thì sát tay nhất nhưng tay robot rung hơn, servo nóng hơn).
  4. Thấy ổn thì tích lại ô đó (tay thật đi mượt về tư thế mô hình) rồi **Chạy lại** trên tay thật ở tốc độ 30 %. Tay luôn sẵn Space để DỪNG.
  5. Bấm **Lưu file** để giữ bài dạy (`open_arm_bai_day.json`).
- [ ] Vai đang giới hạn 65° nên điểm gắp thấp nhất chỉ khoảng 45 mm trên mặt bàn (đầu ngón ≈ 30 mm): **kê vật lên khối cao ~3 cm** khi demo, hoặc lắp lại đĩa vai (mục dưới).
- [ ] **Lắp tụ 1000 µF** (≥ 16 V, đúng cực) vào cầu đấu xanh của shield: Uno từng tự khởi động lại giữa chừng (sụt nguồn).
- [ ] Nguồn là adapter chỉnh áp 3–12 V 10 A: **đặt đúng 6,0 V rồi dán băng dính cố định núm** (quá 6 V là cháy MG90S); xem màn hình trước mỗi lần cắm.
- [ ] Dây từ adapter tới cầu đấu xanh: ngắn, tiết diện ≥ 0,75 mm²; đo áp tại cầu đấu khi tay đang chạy (không được tụt dưới 5,5 V).
- [ ] (Nên có) công tắc + nút dừng khẩn cấp (thường đóng) trên dây 6 V.
- [x] **Lắp lại đĩa servo vai** (09/12/2026): vai đứng thẳng ở 1560 µs, cúi trước tới 90°. Còn: nạp lại firmware và thử `J 0 30/60/90 0 0 0`.
- [ ] Kiểm vai có còn rung khi đứng thẳng không; siết vít giữa các đĩa servo.
- [ ] Sắp xếp dây servo cho gọn, không để bị kẹp vào khớp khi gập (lần trước lỏng dây làm servo 4 không chạy và nóng).

## Bài thi gắp vật (ảnh 05/12/2026: trứng nhựa, lăng trụ tam giác, lập phương, trụ tròn… thả vào khuôn trắng)
- [ ] **Đo 5 vật** (mm): trứng dài × rộng; mỗi vật bề hẹp nhất, rộng nhất, cao. Đo cả miệng lỗ khuôn và chiều cao mặt khuôn.
- [ ] **Bắt buộc: lắp lại đĩa servo vai** để vai cúi đủ 90°. Vai 65° chỉ hạ được đầu ngón tới ~26 mm trên mặt bàn, trong vùng với 180–220 mm: không kẹp được khối cao ~25 mm đặt trên bàn. Vai 90°: hạ tới mặt bàn trong vùng với 160–260 mm.
- [ ] Má kẹp lệch ra ngoài mỗi bên ~10 mm (độ mở 20–65 mm thay vì 0–45 mm) để kẹp được trứng; mặt trong có rãnh chữ V đứng + dán cao su mỏng. Chốt số X sau khi đo vật; Claude sửa firmware/web/script cộng thêm 2X.
- [ ] Đặt khuôn và chỗ để vật **cố định**, cách trục đế 180–240 mm, dán băng dính đánh dấu.

## Việc cần xin từ Thế
- [ ] File 3D (STL/STEP, tốt nhất cả assembly SolidWorks) của **kẹp ngón trượt** đang lắp, để trang web hiện đúng kẹp.
- [x] Đẩy các file đợt in 2 (`06_wrist_roll_adapter`, `07_tc_base_plate`, `08_tc_rail_base`, `09_tc_spur_gear`, `10_tc_finger_a/b`, `05b_j4_bushing`) lên GitHub (Thế, 06/12/2026).

## Việc phần mềm còn lại (nhờ Claude)
- [x] Trang web https://open-arm-control.vercel.app (05/12/2026): kẹp ngón trượt vẽ tạm theo ảnh (0–45 mm), vai 65°, tư thế nhanh đi bằng lệnh M (bậc 5), đã đưa lên Vercel.
- [x] Web dùng STL đợt 2 của Thế (09/12/2026): khâu 04, 05, bạc 05b, 06, 07, 08, ngón 10a/10b (`cad/tools/make_web_parts_v2.py`). Vị trí lắp suy từ mặt ghép vì không có STEP/SolidWorks: có thể lệch vài mm; khi có STEP lắp ráp thì sinh lại cho đúng. Còn: đưa bản này lên Vercel.
- [x] Cảnh 3D của web giống ngoài đời (28/12/2026): tấm trắng, sàn, khuôn và 5 vật từ đúng STL đã in (`cad/tools/make_canh_that.py` → `cad/manual/open_arm_canh_that.glb`), giá A03s đứng đúng chỗ camera, màu cánh tay như tay thật; vật dính theo kẹp và rơi vào lỗ. Nút "Xem mô phỏng gắp 5 vật" chỉ chạy trên màn hình.
- [x] Cảnh 3D bám theo camera A03s (28/12/2026): 4 lần mỗi giây khuôn và 5 vật trên web đi theo hình camera, kể cả khi dời bằng tay, tay máy gắp, thả vào lỗ hoặc đẩy lệch khuôn. Chỉ để xem, không đổi chỗ gắp và chỗ thả. Đế tay và chân giá A03s đặt sát hai mép tấm trắng 644 × 415 mm như ảnh chụp. Đã thử bằng cách phát lại lượt 5/5 lúc 01:07.
- [x] Đã sửa `GOC_GIUA` vai = 95,4° (1560 µs) và nâng giới hạn vai lên 90° (firmware, demo, script tay cầm, web) — 09/12/2026.
- [x] Đã đẩy lên GitHub nhánh `open-arm-dieu-khien-va-gap-vat` (05/12/2026). Còn: tạo pull request / gộp vào `main`.
- [ ] Nối project Vercel `open-arm-control` với GitHub (hiện đưa lên bằng tay).
- [x] Dạy bằng camera (09/12/2026): xoay cổ tay theo bàn tay (3D), kẹp mở tỉ lệ độ xòe, khép tay = G 0 ép chặt (firmware quay quá điểm chạm 9°), hạ tay xuống nhạy hơn, lọc rung + vùng chết, ánh xạ tương đối (rút tay ra khỏi khung rồi đưa vào lại không giật), **Tinh chỉnh (T)** ×0,3.
- [x] Gắp / thả vào khuôn tự động (09/12/2026): **G** = gắp tại chỗ (hạ thẳng đứng, 25 mm cuối chậm, kẹp, nhấc lên); **S** = lưu ô khuôn; **1…9** = thả vào ô (nhấc lên → tới trên ô → hạ thẳng → mở kẹp → nhấc lên). Còn: thử trên tay thật, chỉnh `H_TREN`, `V_CHAM` nếu cần.
