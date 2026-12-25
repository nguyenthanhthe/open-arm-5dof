#import "../uet.typ": *
#import "../data/thuc-nghiem.typ": photo-config, reach-payload-rows, repeatability-rows, cycle-4objects-rows, camera-runs-rows, bom-cost-rows

= Kiểm thử và đánh giá

#let kq-khuon = json("../../sim/mujoco/ket_qua_khuon_dich.json")

#y-chinh[
  Các phép kiểm chứng trên máy tính đều đạt yêu cầu; mô phỏng đặt được cả năm vật vào khuôn. Trên robot thực tế, chế độ tự động đã đặt được *quả trứng* vào đúng ô trong cả hai lượt thử, còn *khối trụ* chưa vào được ô. Thời gian xử lý mỗi vật là 58–99~giây, chưa đạt mục tiêu 15~giây.
]

== Kiểm chứng trên máy tính

Trước khi thử nghiệm trên robot, từng phần của hệ thống được kiểm chứng trên máy tính để tránh hư hỏng thiết bị (@tab:kiem-chung).

#figure(
  table(
    columns: (1.25fr, 1.75fr, 1.3fr),
    align: left,
    table.header[*Hạng mục*][*Phương pháp*][*Kết quả*],
    [Va chạm giữa các khâu], [Kiểm tra giao cắt của mô hình 3D ở 106 tư thế], [Không có va chạm],
    [Đường đi của dây servo], [Kiểm tra giao cắt giữa dây và chi tiết ở 52 tư thế], [Không có giao cắt],
    [Công thức động học], [Tính thuận rồi tính nghịch với 5~000 tư thế ngẫu nhiên], [Trùng khớp ở cả 5~000 tư thế],
    [Thời gian một lượt gắp – thả], [Tính theo tốc độ cho phép của servo], [8.8~giây],
    [Chương trình Arduino], [Chạy 60 trường hợp giả lập, gồm cả lệnh sai và khởi động lại], [Đạt cả 60 trường hợp],
  ),
  caption: [Kết quả kiểm chứng trên máy tính],
) <tab:kiem-chung>

Các kết quả trên xác nhận tính đúng đắn của thiết kế và công thức. Tuy nhiên, các phép kiểm chứng chưa xét đến độ rơ của servo và độ võng của cánh tay, vì vậy không thay thế được thử nghiệm thực tế.

== Mô phỏng gắp – thả

Quá trình gắp – thả được mô phỏng bằng MuJoCo [9], phần mềm mô phỏng vật lý có xét trọng lực, ma sát và va chạm, nhằm đánh giá khả năng giữ vật và đặt vật vào ô.

=== Các phương án khuôn

Khuôn đầu tiên (gọi là *khuôn cũ*) có khe hở 0.55~mm mỗi bên và miệng thẳng, đòi hỏi độ chính xác cao khi thả vật. Nhóm thiết kế *khuôn mới* với khe hở 1~mm mỗi bên và *miệng vát* có tác dụng dẫn hướng vật vào ô khi có sai lệch (Mục 1.3). @fig:hai-khuon so sánh hai phương án.

#figure(
  image("../assets/hai-khuon.png", width: 96%),
  caption: [Khuôn cũ có miệng ô thẳng (trái) và khuôn mới có miệng ô vát (phải)],
) <fig:hai-khuon>

=== Kết quả mô phỏng với khuôn mới

@fig:mujoco-khuon trình bày một lượt mô phỏng, trong đó năm vật đứng tự do trên bàn và cánh tay lần lượt gắp, thả từng vật vào đúng ô. Mô phỏng sử dụng kích thước thiết kế của vật và ô, giới hạn khớp và lực kẹp đã tính ở Mục 3.4.

#figure(
  image("../../sim/mujoco/khuon_dich_5vat.png", width: 84%),
  caption: [Mô phỏng một lượt gắp – thả năm vật vào khuôn mới],
) <fig:mujoco-khuon>

=== Ảnh hưởng của sai lệch vị trí và góc

Cánh tay thực tế luôn có sai số định vị. Để đánh giá ảnh hưởng này, sai lệch ngẫu nhiên được thêm vào mô phỏng và số lượt có *cả năm vật* vào đúng ô được ghi nhận (@tab:mujoco-khuon). Mỗi trường hợp gồm 30 lượt; mức sai lệch là độ lệch chuẩn của phân bố ngẫu nhiên.

#figure(
  table(
    columns: (1.6fr, 1fr, 1fr),
    align: center,
    table.header[*Mức sai lệch*][*Khuôn mới*][*Khuôn cũ*],
    ..kq-khuon.keys().filter(k => k.starts-with("moi")).map(k => {
      let t = k.split(" ")
      let cu = kq-khuon.pairs().find(p => not p.at(0).starts-with("moi") and p.at(0).split(" ").at(1) == t.at(1)).at(1)
      let moi = kq-khuon.at(k)
      (if float(t.at(1)) == 0 [Không có sai lệch] else [#t.at(1) mm và #t.at(3)°],
       [*#moi.du_5/#moi.luot*], [#cu.du_5/#cu.luot])
    }).flatten(),
  ),
  caption: [Số lượt mô phỏng có cả năm vật vào đúng ô],
) <tab:mujoco-khuon>

- *Khuôn mới cho kết quả tốt hơn rõ rệt.* Với sai lệch 1~mm và 2°, khuôn mới đạt 28/30 lượt, trong khi khuôn cũ không đạt lượt nào.
- *Hiệu quả của khuôn mới giảm khi sai lệch đạt 1.5~mm và 3°.* Khối tam giác có tỉ lệ thành công thấp nhất, phù hợp với phân tích ở @tab:goc-lech.
- *Chỉ thay khuôn là chưa đủ.* Sai số trung bình của camera trong thực nghiệm là 3.3~mm (Mục 5.5), lớn hơn giới hạn dẫn hướng 3~mm của miệng vát. Vì vậy, sai số này cần được tiếp tục giảm.

Các kết quả trên mới dừng ở mức mô phỏng; khuôn mới *chưa được thử nghiệm trên robot thực tế*.

== Quy trình thử nghiệm

Thử nghiệm trên robot được thực hiện theo các bước sau:

+ Đặt cánh tay trên bàn phẳng và cố định đế; nối nguồn 6~V cho servo và cáp USB cho Arduino.
+ Đưa sáu servo về góc giữa trước khi lắp đĩa nhôm, sau đó tinh chỉnh để cánh tay đứng thẳng.
+ Mở và khép tay kẹp, kiểm tra hai ngón tiếp xúc nhau ở giữa.
+ Đặt vật và khuôn trong vùng cách trục đế 147–227~mm.
+ Đo tầm với, kiểm tra khả năng giữ vật 50~g trong 30~giây, đo độ lặp lại tại năm điểm và thực hiện 10 lượt gắp – thả cho mỗi vật.

#photo-figure(
  photo-box(
    img-content: if photo-config.testbed-4objects.enabled { image("../assets/photos/" + photo-config.testbed-4objects.filename, width: 66%) },
    enabled: photo-config.testbed-4objects.enabled,
    filename: photo-config.testbed-4objects.filename,
    hint: photo-config.testbed-4objects.hint,
    height: 3.6cm,
  ),
  caption: [Bố trí thử nghiệm gồm cánh tay, năm vật, khuôn và giá camera (đã tách nền)],
) <fig:photo-testbed>

== Kết quả đo trên robot thực tế

Thử nghiệm gồm ba nội dung: tầm với và khả năng giữ tải (@tab:kq-reach), độ lặp lại (@tab:kq-lap) và tỉ lệ đặt vật vào đúng ô (@tab:kq-4vat).

#figure(
  table(
    columns: (1.5fr, 0.9fr, 1fr, 0.9fr, 1.2fr),
    align: (left, center, center, center, left),
    table.header[*Nội dung đo*][*Yêu cầu*][*Tính toán*][*Thực đo*][*Phương pháp đo*],
    ..reach-payload-rows.flatten(),
  ),
  caption: [Tầm với, khả năng giữ tải và nhiệt độ của servo vai],
) <tab:kq-reach>

Độ lặp lại được xác định bằng cách điều khiển cánh tay tới cùng một điểm 5–10 lần và ghi lại sai lệch của mỗi lần. Năm điểm đo được phân bố ở vị trí gần, xa và hai bên; đầu kẹp cách mặt bàn 25~mm.

#figure(
  table(
    columns: (1.1fr, 0.9fr, 1.3fr, 0.95fr, 0.95fr, 0.95fr),
    align: (left, center, center, center, center, center),
    table.header[*Điểm*][*Cách trục đế*][*Toạ độ X; Z (mm)*][*Sai lệch trung bình*][*Sai lệch lớn nhất*][*Đạt ≤ 3~mm*],
    ..repeatability-rows.flatten(),
  ),
  caption: [Độ lặp lại của đầu kẹp ở năm điểm],
) <tab:kq-lap>

#figure(
  table(
    columns: (1.2fr, 0.95fr, 1fr, 1fr, 1.1fr),
    align: (left, center, center, center, left),
    table.header[*Vật*][*Bề rộng kẹp*][*Thời gian một lượt*][*Số lần đạt*][*Nhận xét*],
    ..cycle-4objects-rows.flatten(),
  ),
  caption: [Kết quả gắp – thả 10 lượt cho mỗi vật],
) <tab:kq-4vat>

== Thử nghiệm gắp – thả tự động

Chế độ gắp – thả tự động (Mục 4.7) được thử nghiệm trên robot thực tế ngày 25/12/2026 với *khuôn cũ*. Camera đặt đối diện cánh tay, cách mặt bàn khoảng 44~cm.

*Hiệu chỉnh.* Cánh tay đặt khối vuông tại 10 vị trí trên bàn. Sau hiệu chỉnh, vị trí xác định từ camera có sai số trung bình *3.3~mm* so với vị trí thực.

*Kết quả.* Nhóm thực hiện hai lượt thử, mỗi lượt gồm quả trứng và khối trụ đặt tự do trên bàn. @fig:photo-pick thể hiện diễn biến của lượt 1; @tab:kq-camera tổng hợp kết quả hai lượt.

#photo-figure(
  photo-box(
    img-content: if photo-config.pick-egg-action.enabled { image("../assets/photos/" + photo-config.pick-egg-action.filename, width: 100%) },
    enabled: photo-config.pick-egg-action.enabled,
    filename: photo-config.pick-egg-action.filename,
    hint: photo-config.pick-egg-action.hint,
    height: 4.3cm,
  ),
  caption: [Diễn biến lượt thử 1, ghi từ camera. Hàng trên: gắp và đặt quả trứng vào ô. Hàng dưới: gắp khối trụ và đưa tới ô. Thời gian tính từ khung hình đầu tiên],
) <fig:photo-pick>

#figure(
  table(
    columns: (0.5fr, 0.8fr, 0.8fr, 2.5fr),
    align: (center, center, center, left),
    table.header[*Lượt*][*Vật*][*Thời gian*][*Kết quả*],
    ..camera-runs-rows.flatten(),
  ),
  caption: [Kết quả hai lượt gắp – thả tự động, ngày 25/12/2026],
) <tab:kq-camera>

- *Quả trứng* được đặt vào đúng ô ngay ở lần thả đầu tiên trong cả hai lượt.
- *Khối trụ* được đưa tới đúng ô nhưng chưa vào được ô. Ở lượt 1, khối bị lệch và tựa trên miệng ô (@fig:khoi-tru). Ở lượt 2, khớp J5 bị kẹt gần cuối hành trình làm khối trụ đổ. Sau đó, chương trình đã được điều chỉnh để giới hạn góc quay của J5 ngoài vùng này.
- *Thời gian xử lý* là 58–99~giây mỗi vật, chưa đạt yêu cầu. Nguyên nhân là cánh tay phải nâng cao để tránh các vật khác, hạ chậm khi đặt vật và dừng để camera kiểm tra.

#figure(
  image("../assets/photos/photo_09_khoi_tru.jpg", width: 92%),
  caption: [Vị trí khối trụ ở cuối mỗi lượt. Quả trứng đã nằm trong ô lớn bên trái ở cả hai lượt],
) <fig:khoi-tru>

Hai lượt thử cho thấy quy trình tự động đã vận hành được đầy đủ các bước, nhưng số lượt chưa đủ để kết luận về tỉ lệ thành công.

*Phân tích kết quả.* Sai số trung bình của camera là 3.3~mm, trong khi khuôn cũ chỉ cho phép khối trụ lệch 0.55~mm. Vì vậy, kết quả không đạt của khối trụ phù hợp với phân tích ở Mục 1.3. Ngược lại, ô trứng có khe hở 2~mm và đáy quả trứng thuôn nhỏ, nên sai lệch cho phép lớn hơn đáng kể.

Sai lệch của cánh tay có thể xuất phát từ bốn nguồn ở @tab:nguyen-nhan. Ảnh hưởng riêng của từng nguồn chưa được đo.

#figure(
  table(
    columns: (1fr, 1.6fr, 1.6fr),
    align: left,
    table.header[*Nguồn sai số*][*Ảnh hưởng*][*Biện pháp giảm*],
    [Hiệu chỉnh camera], [Sai số trung bình 3.3~mm theo thực nghiệm], [Tăng số điểm hiệu chỉnh; cố định chắc camera và đế],
    [Độ phân giải của servo], [Mỗi bước 0.44° gây sai lệch khoảng 1.5~mm ở tầm 200~mm], [Dùng khuôn có miệng vát],
    [Độ rơ bánh răng servo], [Mỗi 1° gây sai lệch ngang 2–3~mm (Mục 4.4)], [Luôn tiếp cận từ trên xuống để khử độ rơ theo một chiều],
    [Sụt áp nguồn], [Giảm mô-men khớp vai, cánh tay bị võng], [Dùng nguồn 6~V, 8–10~A],
  ),
  caption: [Các nguồn sai số và biện pháp giảm],
) <tab:nguyen-nhan>

== Chi phí vật tư

@tab:chi-phi tổng hợp chi phí vật tư của cánh tay.

#figure(
  table(
    columns: (2.2fr, 0.7fr, 0.9fr, 1fr),
    align: (left, center, right, right),
    table.header[*Vật tư*][*Số lượng*][*Đơn giá (VNĐ)*][*Thành tiền (VNĐ)*],
    ..bom-cost-rows.flatten(),
    [*Tổng các mục đã xác định*], [], [], [*756~000*],
  ),
  caption: [Chi phí vật tư, theo giá tham khảo tháng 10–12/2026],
) <tab:chi-phi>

Tổng chi phí của các mục đã xác định là 756~000~VNĐ, khoảng 50~% ngân sách 1 500~000~VNĐ. Phần còn lại dành cho nguồn 6~V, nhựa in và ốc vít.
