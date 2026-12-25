#import "../uet.typ": *
#import "../data/thuc-nghiem.typ": photo-config, camera-runs-rows, single-runs-rows, full-runs-rows

= Kiểm thử và đánh giá

#let kq-khuon = json("../../sim/mujoco/ket_qua_khuon_dich.json")

#y-chinh[
  Các phép kiểm chứng trên máy tính đều đạt yêu cầu; mô phỏng đặt được cả năm vật vào khuôn. Trên robot thực tế, tầm với đo được là *335~mm* và cánh tay giữ được vật *68~g* khi duỗi ngang. Với khuôn mới, *cả năm vật đều đã được đặt đúng ô ít nhất một lần* khi thử riêng từng vật. Khi chạy liên tục cả năm vật, lượt tốt nhất đạt *3/5 vật*; hai vật còn lại hỏng ở bước gắp. Thời gian xử lý trung bình khoảng 60~giây mỗi vật, chưa đạt mục tiêu 15~giây.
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

Các kết quả trên là kết quả mô phỏng; thử nghiệm khuôn mới trên robot thực tế được trình bày ở Mục 5.5.

== Quy trình thử nghiệm

Thử nghiệm trên robot được thực hiện theo các bước sau:

+ Đặt cánh tay trên bàn phẳng và cố định đế; nối nguồn 6~V cho servo và cáp USB cho Arduino.
+ Đưa sáu servo về góc giữa trước khi lắp đĩa nhôm, sau đó tinh chỉnh để cánh tay đứng thẳng.
+ Mở và khép tay kẹp, kiểm tra hai ngón tiếp xúc nhau ở giữa.
+ Đặt vật và khuôn trong vùng cách trục đế 147–227~mm.
+ Hiệu chỉnh camera, sau đó chạy chế độ gắp – thả tự động và ghi hình toàn bộ lượt thử để đánh giá.

#photo-figure(
  photo-box(
    img-content: if photo-config.testbed-4objects.enabled { image("../assets/photos/" + photo-config.testbed-4objects.filename, width: 54%) },
    enabled: photo-config.testbed-4objects.enabled,
    filename: photo-config.testbed-4objects.filename,
    hint: photo-config.testbed-4objects.hint,
    height: 3.6cm,
  ),
  caption: [Bố trí thử nghiệm gồm cánh tay, năm vật, khuôn và giá camera (đã tách nền)],
) <fig:photo-testbed>

== Đo tầm với và khả năng giữ vật

Hai yêu cầu về tầm với và tải trọng được kiểm tra trên robot thực tế ngày 26/12/2026.

*Tầm với.* Cánh tay được duỗi theo phương ngang. Khoảng cách đo bằng thước từ tâm đế đến đầu ngón kẹp là *33.5~cm*, trùng với giá trị tính toán 335~mm và lớn hơn yêu cầu 200~mm.

*Khả năng giữ vật.* Tay kẹp giữ một vật nặng *68~g*, nặng hơn mức 50~g của đề bài. Khi cánh tay duỗi ngang (J2~=~75°, @fig:giu-vat), khớp vai chịu tải lớn nhất, khoảng 83~% mô-men kẹt nếu tính theo cách ở Mục 3.4. Cánh tay giữ vật trong *10~giây*; đầu ngón kẹp vẫn cách mặt bàn 13~cm, không bị sụt và không rung. Ở tư thế J2~=~60°, cánh tay rung nhẹ nhưng vẫn giữ được vật; nguyên nhân rung chưa được xác định.

#figure(
  image("../assets/photos/photo_11_giu_vat_68g.jpg", width: 100%),
  caption: [Cánh tay duỗi ngang giữ vật 68~g (trái, đã xoá nền) và khối lượng vật trên cân (phải)],
) <fig:giu-vat>

== Thử nghiệm gắp – thả tự động

Chế độ gắp – thả tự động (Mục 4.7) được thử nghiệm trên robot thực tế qua ba đợt: khuôn cũ, khuôn mới với từng vật riêng, và khuôn mới với cả năm vật trong một lượt.

=== Thử nghiệm với khuôn cũ

Đợt đầu được thực hiện ngày 25/12/2026. Camera đặt đối diện cánh tay, cách mặt bàn khoảng 44~cm.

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
  caption: [Kết quả hai lượt gắp – thả tự động với khuôn cũ, ngày 25/12/2026],
) <tab:kq-camera>

- *Quả trứng* được đặt vào đúng ô ngay ở lần thả đầu tiên trong cả hai lượt.
- *Khối trụ* được đưa tới đúng ô nhưng chưa vào được ô. Ở lượt 1, khối bị lệch và tựa trên miệng ô (@fig:khoi-tru). Ở lượt 2, khớp J5 bị kẹt gần cuối hành trình làm khối trụ đổ. Sau đó, chương trình đã được điều chỉnh để giới hạn góc quay của J5 ngoài vùng này.
- *Thời gian xử lý* là 58–99~giây mỗi vật, chưa đạt yêu cầu. Nguyên nhân là cánh tay phải nâng cao để tránh các vật khác, hạ chậm khi đặt vật và dừng để camera kiểm tra.

#figure(
  image("../assets/photos/photo_09_khoi_tru.jpg", width: 92%),
  caption: [Vị trí khối trụ ở cuối mỗi lượt. Quả trứng đã nằm trong ô lớn bên trái ở cả hai lượt],
) <fig:khoi-tru>

*Nhận xét.* Sai số trung bình của camera là 3.3~mm, trong khi khuôn cũ chỉ cho phép khối trụ lệch 0.55~mm. Vì vậy, kết quả không đạt của khối trụ phù hợp với phân tích ở Mục 1.3. Ngược lại, ô trứng có khe hở 2~mm và đáy quả trứng thuôn nhỏ, nên sai lệch cho phép lớn hơn đáng kể. Đây là lý do nhóm chuyển sang khuôn mới.

=== Thử từng vật với khuôn mới

Sau khi nhận khuôn mới, nhóm hiệu chỉnh lại camera (sai số trung bình 3.3~mm) và thử riêng từng vật vào rạng sáng 26/12/2026. *Cả năm vật đều đã vào đúng ô* (@tab:tung-vat). Chương trình được sửa sau mỗi lần hỏng nên bảng này thể hiện quá trình hoàn thiện, không dùng để tính tỉ lệ thành công.

#figure(
  table(
    columns: (0.9fr, 0.9fr, 0.8fr, 2.6fr),
    align: (left, center, center, left),
    table.header[*Vật*][*Số lần hỏng trước khi đạt*][*Kết quả cuối*][*Diễn biến*],
    ..single-runs-rows.flatten(),
  ),
  caption: [Kết quả thử riêng từng vật với khuôn mới, ngày 26/12/2026],
) <tab:tung-vat>

=== Chạy liên tục cả năm vật

Trong đợt này, năm vật đứng thành hàng trước khuôn và chương trình tự gắp lần lượt theo thứ tự trứng, tam giác, lục giác, vuông, trụ (lượt 1 chạy theo thứ tự cũ: trứng, trụ, vuông). @fig:nam-vat trình bày diễn biến của lượt 2; @tab:nam-vat tổng hợp kết quả hai lượt.

#figure(
  image("../assets/photos/photo_10_luot_5_vat.jpg", width: 100%),
  caption: [Diễn biến lượt 2 với khuôn mới, ghi từ camera. Thời gian tính từ lúc cánh tay bắt đầu gắp vật đầu tiên],
) <fig:nam-vat>

#figure(
  table(
    columns: (0.55fr, 0.8fr, 1fr, 1fr, 1fr, 1fr, 0.8fr),
    align: center,
    table.header[*Lượt*][*Trứng*][*Tam giác*][*Lục giác*][*Vuông*][*Trụ*][*Tổng*],
    ..full-runs-rows.flatten(),
  ),
  caption: [Kết quả hai lượt chạy liên tục cả năm vật, ngày 26/12/2026],
) <tab:nam-vat>

- *Lượt 1 đạt 1/5 vật.* Khối trụ đổ khi đang gắp. Chương trình sau đó nhận nhầm khối vuông thành khối trụ, đưa tới ô tròn, và lượt chạy được dừng lại. Nhóm đã sửa chương trình để giữ nguyên tên của từng vật trong suốt lượt chạy.
- *Lượt 2 đạt 3/5 vật.* Trứng, khối tam giác và khối lục giác vào đúng ô ngay lần thả đầu tiên. Khối vuông đổ khi nhấc lên vì hai ngón chỉ kẹp được một phần khối. Khối trụ tuột khỏi kẹp.
- *Thời gian.* Ở lượt 2, ba vật đầu mất 180~giây, trung bình 60~giây mỗi vật, bao gồm thời gian camera nhận dạng lại giữa các lần gắp.

#y-chinh[
  Ở lượt 2, mọi vật được kẹp chắc đều vào đúng ô. *Khâu còn yếu là gắp vật, không phải thả vật vào khuôn mới.*
]

*Nguyên nhân gắp hỏng.* Trên hình ghi lại, tâm kẹp lệch khỏi tâm khối vuông khoảng 7~mm theo phương ngang. Nguyên nhân được cho là khi hiệu chỉnh camera, cổ tay đặt ở góc J5 gần 0°, còn khi gắp thật J5 ở khoảng 50–100°; tâm kẹp không nằm đúng trên trục xoay nên vị trí bị lệch. Chương trình đã được sửa để hiệu chỉnh ở đúng góc gắp, và dừng lại nếu vật bị đổ hoặc tuột ngay sau khi nhấc. Khi hiệu chỉnh lại, servo của tay kẹp có lúc đáp ứng trễ vài giây so với lệnh nên thay đổi này *chưa được kiểm chứng trên robot thực tế*.

=== Các nguồn sai số

Sai lệch của cánh tay có thể xuất phát từ các nguồn ở @tab:nguyen-nhan. Ảnh hưởng riêng của từng nguồn chưa được đo.

#figure(
  table(
    columns: (1fr, 1.6fr, 1.6fr),
    align: left,
    table.header[*Nguồn sai số*][*Ảnh hưởng*][*Biện pháp giảm*],
    [Hiệu chỉnh camera], [Sai số trung bình 3.3~mm theo thực nghiệm], [Tăng số điểm hiệu chỉnh; cố định chắc camera và đế],
    [Góc cổ tay khi hiệu chỉnh khác khi gắp], [Tâm kẹp lệch ngang khoảng 7~mm ở khối vuông], [Hiệu chỉnh ở đúng góc gắp],
    [Độ phân giải của servo], [Mỗi bước 0.44° gây sai lệch khoảng 1.5~mm ở tầm 200~mm], [Dùng khuôn có miệng vát],
    [Độ rơ bánh răng servo], [Mỗi 1° gây sai lệch ngang 2–3~mm (Mục 4.4)], [Luôn tiếp cận từ trên xuống để khử độ rơ theo một chiều],
    [Sụt áp nguồn], [Giảm mô-men khớp vai, cánh tay bị võng], [Dùng nguồn 6~V, 8–10~A],
  ),
  caption: [Các nguồn sai số và biện pháp giảm],
) <tab:nguyen-nhan>
