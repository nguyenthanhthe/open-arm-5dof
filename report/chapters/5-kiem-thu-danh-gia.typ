#import "../uet.typ": *
#import "../data/thuc-nghiem.typ": photo-config, reach-payload-rows, repeatability-rows, cycle-4objects-rows, camera-runs-rows, bom-cost-rows

= Kiểm thử và đánh giá

#let kq-khuon = json("../../sim/mujoco/ket_qua_khuon_dich.json")

#y-chinh[
  Trên máy tính, mọi phép kiểm tra đều đạt và mô phỏng đưa được cả năm vật vào khuôn. Trên robot thật, chế độ camera đã đưa được *quả trứng* vào đúng ô trong cả hai lượt thử, còn *khối trụ* chưa lọt. Mỗi vật mất 58–99 giây, chậm hơn mục tiêu 15 giây.
]

== Kiểm tra trên máy tính

Trước khi chạy thật, nhóm kiểm tra từng phần trên máy tính để tránh làm hỏng servo (@tab:kiem-chung).

#figure(
  table(
    columns: (1.25fr, 1.75fr, 1.3fr),
    align: left,
    table.header[*Câu hỏi*][*Cách kiểm tra*][*Kết quả*],
    [Các khâu có va vào nhau không?], [Cho mô hình 3D chạy qua 106 tư thế và dò chỗ chồng lên nhau], [Không va chạm],
    [Dây servo có bị kẹt không?], [Cho dây chạy theo tay qua 52 tư thế], [Không cắt qua chi tiết nào],
    [Công thức tính góc có đúng không?], [Lấy 5 000 tư thế ngẫu nhiên, tính ra vị trí rồi tính ngược lại góc], [Về đúng điểm ban đầu ở cả 5 000 tư thế],
    [Một lượt gắp – thả mất bao lâu?], [Tính theo tốc độ cho phép của servo], [8.8 giây],
    [Chương trình Arduino có lỗi không?], [Chạy 60 tình huống giả lập, gồm cả lệnh sai và khởi động lại], [Đúng cả 60 tình huống],
  ),
  caption: [Các phép kiểm tra trên máy tính],
) <tab:kiem-chung>

Các phép kiểm tra này xác nhận thiết kế và công thức đúng. Chúng chưa tính tới độ rơ của servo và độ võng của tay, nên không thay được thử nghiệm thật.

== Mô phỏng gắp – thả

Nhóm dùng MuJoCo [9], phần mềm mô phỏng có trọng lực, ma sát và va chạm, để xem tay có giữ được vật và vật có lọt vào ô hay không.

=== Hai loại khuôn

Khuôn đầu tiên (gọi là *khuôn cũ*) có khe hở 0.55 mm mỗi bên và miệng thẳng, nên rất khó thả. Nhóm thiết kế *khuôn mới* có khe hở 1 mm mỗi bên và *miệng vát* như miệng phễu, để vật hơi lệch vẫn tự trượt vào (Mục 1.3). @fig:hai-khuon so sánh hai khuôn.

#figure(
  image("../assets/hai-khuon.png", width: 96%),
  caption: [Khuôn cũ có miệng ô thẳng (trái) và khuôn mới có miệng ô vát (phải)],
) <fig:hai-khuon>

=== Kết quả với khuôn mới

@fig:mujoco-khuon là một lượt chạy: cả năm vật đứng tự do trên bàn, tay nhặt từng vật và thả vào đúng ô. Mô phỏng dùng đúng kích thước vật và ô, đúng giới hạn khớp và lực kẹp đã tính ở Mục 3.4.

#figure(
  image("../../sim/mujoco/khuon_dich_5vat.png", width: 84%),
  caption: [Mô phỏng một lượt gắp – thả năm vật vào khuôn mới],
) <fig:mujoco-khuon>

=== Nếu tay bị lệch thì sao?

Tay thật không bao giờ tới đúng tuyệt đối. Vì vậy nhóm cố ý thêm sai lệch ngẫu nhiên vào mô phỏng rồi đếm số lượt mà *cả năm vật* đều vào ô. Mỗi trường hợp chạy 30 lượt.

#figure(
  table(
    columns: (1.6fr, 1fr, 1fr),
    align: center,
    table.header[*Tay lệch cỡ bao nhiêu*][*Khuôn mới*][*Khuôn cũ*],
    ..kq-khuon.keys().filter(k => k.starts-with("moi")).map(k => {
      let t = k.split(" ")
      let cu = kq-khuon.pairs().find(p => not p.at(0).starts-with("moi") and p.at(0).split(" ").at(1) == t.at(1)).at(1)
      let moi = kq-khuon.at(k)
      (if float(t.at(1)) == 0 [Không lệch] else [#t.at(1) mm và #t.at(3)°],
       [*#moi.du_5/#moi.luot*], [#cu.du_5/#cu.luot])
    }).flatten(),
  ),
  caption: [Số lượt mô phỏng mà cả năm vật đều vào đúng ô],
) <tab:mujoco-khuon>

- *Khuôn mới dễ hơn hẳn.* Khi tay lệch cỡ 1 mm và 2°, khuôn mới vẫn được 28/30 lượt, khuôn cũ không được lượt nào.
- *Lệch từ 1.5 mm và 3° thì khuôn mới cũng khó.* Khối tam giác hay hỏng nhất, đúng như dự đoán ở @tab:goc-lech.
- *Đổi khuôn là chưa đủ.* Sai số hiệu chỉnh camera trên bàn thật là 3.3 mm (Mục 5.5), lớn hơn mức 3 mm mà miệng vát bắt được. Vì vậy cần giảm thêm sai số này.

Đây mới là kết quả mô phỏng. Khuôn mới *chưa được thử trên robot thật*.

== Chuẩn bị thử nghiệm thật

+ Đặt cánh tay trên bàn phẳng, cố định đế. Nối nguồn 6 V cho servo và cáp USB cho Arduino.
+ Đưa sáu servo về góc giữa rồi mới gắn đĩa nhôm, sau đó chỉnh nhỏ để tay đứng thật thẳng.
+ Mở và khép thử tay kẹp, kiểm tra hai ngón chạm nhau ở giữa.
+ Đặt vật và khuôn trong vùng cách trục đế 147–227 mm.
+ Đo tầm với, thử giữ vật 50 g trong 30 giây, đo độ lặp lại ở năm điểm và chạy 10 lượt cho mỗi vật.

#photo-figure(
  photo-box(
    img-content: if photo-config.testbed-4objects.enabled { image("../assets/photos/" + photo-config.testbed-4objects.filename, width: 92%) },
    enabled: photo-config.testbed-4objects.enabled,
    filename: photo-config.testbed-4objects.filename,
    hint: photo-config.testbed-4objects.hint,
    height: 3.6cm,
  ),
  caption: [Bàn thử nghiệm: cánh tay, năm vật và khuôn],
) <fig:photo-testbed>

== Kết quả đo trên robot thật

Phần này gồm ba phép đo: khả năng vươn và giữ vật (@tab:kq-reach), độ lặp lại (@tab:kq-lap) và tỷ lệ thả đúng ô (@tab:kq-4vat).

#figure(
  table(
    columns: (1.5fr, 0.9fr, 1fr, 0.9fr, 1.2fr),
    align: (left, center, center, center, left),
    table.header[*Nội dung đo*][*Yêu cầu*][*Theo tính toán*][*Đo thật*][*Cách đo*],
    ..reach-payload-rows.flatten(),
  ),
  caption: [Tầm với, khả năng giữ tải và độ nóng của servo vai],
) <tab:kq-reach>

Để đo độ lặp lại, tay đi tới cùng một điểm 5–10 lần và ghi lại mỗi lần lệch bao nhiêu. Năm điểm được chọn ở gần, ở xa và ở hai bên; đầu kẹp cách mặt bàn 25 mm.

#figure(
  table(
    columns: (1.1fr, 0.9fr, 1.3fr, 0.95fr, 0.95fr, 0.95fr),
    align: (left, center, center, center, center, center),
    table.header[*Điểm*][*Cách trục đế*][*Toạ độ X; Z (mm)*][*Lệch trung bình*][*Lệch nhiều nhất*][*Trong 3 mm?*],
    ..repeatability-rows.flatten(),
  ),
  caption: [Độ lặp lại của đầu kẹp ở năm điểm],
) <tab:kq-lap>

#figure(
  table(
    columns: (1.2fr, 0.95fr, 1fr, 1fr, 1.1fr),
    align: (left, center, center, center, left),
    table.header[*Vật*][*Bề rộng kẹp*][*Thời gian một lượt*][*Số lần vào ô*][*Nhận xét*],
    ..cycle-4objects-rows.flatten(),
  ),
  caption: [Kết quả gắp – thả 10 lượt cho mỗi vật],
) <tab:kq-4vat>

== Thử tự gắp bằng camera

Nhóm chạy chế độ tự gắp (Mục 4.7) trên robot thật ngày 25/12/2026, dùng *khuôn cũ*. Camera đứng đối diện cánh tay, cao khoảng 44 cm so với mặt bàn.

*Hiệu chỉnh.* Tay đặt khối vuông ở 10 chỗ trên bàn. Sau hiệu chỉnh, vị trí camera tính ra lệch trung bình *3.3 mm* so với vị trí thật.

*Chạy thử.* Nhóm chạy hai lượt, mỗi lượt gồm trứng và khối trụ đặt tự do trên bàn. @fig:photo-pick là hình camera chụp trong lượt 1.

#photo-figure(
  photo-box(
    img-content: if photo-config.pick-egg-action.enabled { image("../assets/photos/" + photo-config.pick-egg-action.filename, width: 100%) },
    enabled: photo-config.pick-egg-action.enabled,
    filename: photo-config.pick-egg-action.filename,
    hint: photo-config.pick-egg-action.hint,
    height: 4.3cm,
  ),
  caption: [Lượt 1 chạy thật, nhìn từ camera. Hàng trên: gắp trứng và đưa vào ô. Hàng dưới: gắp khối trụ và đưa tới ô. Thời gian tính từ khung hình đầu tiên],
) <fig:photo-pick>

#figure(
  table(
    columns: (0.5fr, 0.8fr, 0.8fr, 2.5fr),
    align: (center, center, center, left),
    table.header[*Lượt*][*Vật*][*Thời gian*][*Kết quả*],
    ..camera-runs-rows.flatten(),
  ),
  caption: [Kết quả hai lượt tự gắp bằng camera, ngày 25/12/2026],
) <tab:kq-camera>

- *Trứng vào ô ngay lần thả đầu trong cả hai lượt.*
- *Khối trụ tới đúng ô nhưng chưa lọt.* Lượt 1, khối bị lệch và tựa trên miệng ô (@fig:khoi-tru). Lượt 2, khớp J5 bị kẹt gần cuối hành trình nên khối đổ. Chương trình đã được sửa để không đưa J5 tới vùng đó nữa.
- *Thời gian còn dài*, 58–99 giây mỗi vật. Tay phải nhấc cao để tránh vật khác, hạ chậm khi vào ô và dừng cho camera kiểm tra.

#figure(
  image("../assets/photos/photo_09_khoi_tru.jpg", width: 92%),
  caption: [Khối trụ ở cuối mỗi lượt. Trứng đã nằm trong ô lớn bên trái ở cả hai lượt],
) <fig:khoi-tru>

Hai lượt thử cho thấy cả quy trình đã chạy được từ đầu tới cuối, nhưng chưa đủ để kết luận tỷ lệ thành công.

*Vì sao trứng vào được mà khối trụ thì không?* Camera lệch trung bình 3.3 mm, trong khi khuôn cũ chỉ cho khối trụ lệch 0.55 mm. Khối trụ hỏng là điều dự đoán được. Ô trứng có khe hở 2 mm và đáy trứng thuôn nhỏ lại, nên trứng chịu được độ lệch lớn hơn nhiều.

Độ lệch của tay thật có thể đến từ bốn nguồn ở @tab:nguyen-nhan. Nhóm chưa đo riêng từng nguồn.

#figure(
  table(
    columns: (1fr, 1.6fr, 1.6fr),
    align: left,
    table.header[*Nguồn sai số*][*Ảnh hưởng*][*Cách giảm*],
    [Hiệu chỉnh camera], [Lệch trung bình 3.3 mm, đo trên bàn thật], [Lấy nhiều điểm hơn, cố định chắc camera và đế],
    [Servo quay theo nấc], [Một nấc 0.44° làm lệch khoảng 1.5 mm ở tầm 200 mm], [Dùng miệng vát để bù],
    [Bánh răng servo có độ rơ], [Mỗi 1° làm lệch ngang 2–3 mm (Mục 4.4)], [Luôn hạ tay từ trên xuống để trục tì về một phía],
    [Nguồn bị sụt áp], [Khớp vai yếu đi, tay võng xuống], [Dùng nguồn 6 V loại 8–10 A],
  ),
  caption: [Các nguồn sai số và cách giảm],
) <tab:nguyen-nhan>

== Chi phí

#figure(
  table(
    columns: (2.2fr, 0.7fr, 0.9fr, 1fr),
    align: (left, center, right, right),
    table.header[*Vật tư*][*Số lượng*][*Đơn giá (VNĐ)*][*Thành tiền (VNĐ)*],
    ..bom-cost-rows.flatten(),
    [*Tổng các mục đã có giá*], [], [], [*756 000*],
  ),
  caption: [Chi phí vật tư, theo giá tham khảo tháng 10–12/2026],
) <tab:chi-phi>

Các mục đã có giá cộng lại là 756 000 VNĐ, bằng một nửa ngân sách 1 500 000 VNĐ. Phần còn lại dành cho nguồn 6 V, nhựa in và ốc vít.
