#import "../uet.typ": *

= Giới thiệu

== Đặt vấn đề

Đề tài thiết kế và chế tạo một cánh tay robot để bàn với nhiệm vụ *gắp năm vật có hình dạng khác nhau và đặt mỗi vật vào đúng ô tương ứng trên khuôn*, tương tự trò chơi xếp hình khối (@fig:vat-thu).

#figure(
  image("../assets/vat-thu-va-khay-stl.png", width: 74%),
  caption: [Năm vật thử và khuôn năm ô. Từ trái sang phải: khối trụ, khối vuông, khối lục giác, khối tam giác và quả trứng],
) <fig:vat-thu>

Bốn khối đều cao 50~mm và rộng khoảng 20–23~mm; quả trứng rộng 32~mm, cao gần 37~mm. Bài toán có hai khó khăn chính:

- *Vật phải được xoay đúng hướng.* Khối vuông, lục giác và tam giác chỉ vào được ô khi các cạnh của vật song song với cạnh của ô. Vì vậy, bàn tay cần thêm một khớp xoay riêng.
- *Tay kẹp phải thích ứng với nhiều loại bề mặt.* Cùng một cặp ngón kẹp phải giữ chắc được mặt phẳng, mặt trụ và mặt cong của quả trứng.

== Yêu cầu kỹ thuật

@tab:yeu-cau tổng hợp các yêu cầu của đề bài, giải pháp của nhóm và mục trình bày chi tiết. Kết quả đạt được so với từng yêu cầu được đối chiếu ở chương Kết luận.

#figure(
  table(
    columns: (0.75fr, 1.35fr, 1.8fr, 0.55fr),
    align: (left, left, left, center),
    table.header[*Yêu cầu*][*Mục tiêu*][*Giải pháp*][*Mục*],
    [Nhiệm vụ], [Gắp năm loại vật và thả vào đúng ô], [Camera xác định vị trí vật và ô; một cặp ngón kẹp dùng cho cả năm vật], [3.3, 4.7],
    [Số khớp], [Ít nhất 4 khớp quay, cộng tay kẹp], [5 khớp; khớp thứ năm xoay vật theo hướng của ô], [3.1],
    [Tầm với], [Từ 200~mm, tính từ trục quay của đế], [Ba khâu dài 120, 87 và 127.55~mm], [3.3, 4.3],
    [Tải trọng], [Giữ vật từ 50~g khi vươn xa nhất], [Servo mô-men lớn ở vai, khuỷu, cổ tay; in rỗng để giảm khối lượng], [3.4],
    [Độ chính xác], [Độ lặp lại không quá 3~mm], [Trục khớp được đỡ ở hai đầu; luôn tiếp cận vật từ trên xuống], [3.3, 5.4],
    [Thời gian], [Không quá 15~giây cho một lần gắp – thả], [Năm khớp chuyển động đồng bộ], [4.5],
    [Ngân sách], [Khoảng 1~500~000~VNĐ], [Servo phổ thông, thân in 3D], [3.2],
  ),
  caption: [Yêu cầu của đề bài và giải pháp],
) <tab:yeu-cau>

== Sai lệch cho phép khi đặt vật vào ô

Sai lệch cho phép quyết định độ khó của bài toán, vì kích thước ô chỉ lớn hơn vật một khoảng nhỏ. Khoảng cách giữa vật và thành ô ở mỗi bên gọi là *khe hở*, ký hiệu $c$. Sai lệch của vật gồm hai loại: sai lệch góc và sai lệch vị trí (@fig:khe-ho).

#figure(
  image("../assets/khe-ho.svg", width: 100%),
  caption: [Sai lệch lớn nhất mà vật vẫn vào được ô: (a) khối tam giác trong khuôn cũ, lệch góc đến khi ba đỉnh chạm thành ô; (b) và (c) khối vuông lệch sang bên, hình cắt ngang qua khuôn],
) <fig:khe-ho>

*Sai lệch góc.* Khi vật bị xoay lệch, các đỉnh của vật tiến gần thành ô. Gọi $n$ là số cạnh, $r$ là khoảng cách từ tâm tới cạnh và $R$ là khoảng cách từ tâm tới đỉnh của vật. Đỉnh của vật chạm thành ô khi góc lệch đạt giá trị:

$ theta_"max" = (180 degree) / n - arccos((r + c) / R) $ <eq:goc-lech>

Ví dụ, khối tam giác có $n = 3$, $r = 6.35$ mm, $R = 12.70$ mm. Với khuôn cũ, $c = 0.55$ mm nên $theta_"max" = 60 degree - arccos(6.90 \/ 12.70) = 2.9 degree$. @tab:goc-lech trình bày kết quả cho cả năm vật.

#figure(
  table(
    columns: (1.2fr, 1fr, 1fr, 1.5fr),
    align: (left, center, center, left),
    table.header[*Vật*][*Khuôn cũ*][*Khuôn mới*][*Nhận xét*],
    [Khối tam giác], [2.9°], [5.4°], [Yêu cầu chính xác cao nhất],
    [Khối vuông], [3.0°], [5.6°], [Gần tương đương khối tam giác],
    [Khối lục giác], [6.0°], [12.1°], [Sai lệch cho phép lớn hơn do gần tròn],
    [Khối trụ, quả trứng], [Bất kỳ], [Bất kỳ], [Tiết diện tròn, không cần xoay],
  ),
  caption: [Góc lệch lớn nhất cho phép khi tâm vật trùng tâm ô],
) <tab:goc-lech>

*Sai lệch vị trí.* Với khuôn cũ (khe hở 0.55~mm, miệng thẳng), sai lệch ngang cho phép chỉ là 0.55~mm. Khuôn mới có khe hở 1~mm và miệng vát rộng thêm 2~mm mỗi bên, nên vật lệch đến *3~mm* vẫn được miệng vát dẫn hướng vào ô. Riêng ô trứng có khe hở lớn hơn: 2~mm ở khuôn cũ và 2.5~mm ở khuôn mới.

Hai giới hạn trên là cơ sở để bổ sung khớp xoay J5 và thiết kế khuôn mới, đồng thời được dùng để đánh giá kết quả ở Chương 5.

== Cải tiến so với phiên bản trước

Trước đề tài này, nhóm đã chế tạo một cánh tay 4 khớp. Phiên bản trong báo cáo có 5 khớp và khắc phục các hạn chế của phiên bản trước, như trình bày ở @tab:so-sanh-4-5.

#figure(
  table(
    columns: (0.8fr, 1.15fr, 1.25fr, 1.35fr),
    align: left,
    table.header[*Bộ phận*][*Phiên bản cũ*][*Phiên bản mới*][*Lợi ích*],
    [Số khớp quay], [4], [5, thêm khớp xoay bàn tay], [Xoay được vật theo hướng của ô],
    [Truyền động cổ tay], [Đai răng cao su], [Servo dẫn động trực tiếp], [Không cần căng đai, không bị dão],
    [Tay kẹp], [Ngón phẳng cơ bản], [Hai ngón song song, mở 45~mm], [Một cặp ngón dùng cho cả năm vật],
    [Lắp ghép], [Ống ren cấy nhiệt], [Vít tự ren bắt trực tiếp vào nhựa], [Lắp nhanh, giảm số chi tiết],
    [Điều khiển], [Người dùng nhập từng góc khớp], [Bổ sung camera định vị vật và ô], [Không cần đặt vật và khuôn ở vị trí cố định],
  ),
  caption: [So sánh phiên bản 4 khớp và phiên bản 5 khớp],
) <tab:so-sanh-4-5>

== Nội dung kế thừa và đóng góp của nhóm

Tay kẹp dựa trên thiết kế mã nguồn mở của Techniccontroller (giấy phép MIT) [8]. Nhóm đã hiệu chỉnh đế kẹp, thanh trượt và bánh răng để các chi tiết in được mà không cần vật liệu đỡ và phù hợp với vít tự ren.

Các nội dung còn lại do nhóm tự thực hiện, gồm thân cánh tay, giá đỡ camera, đường dẫn truyền ảnh từ điện thoại qua ADB, chương trình tính động học, chương trình trên Arduino, mô phỏng, trang web điều khiển (`web/control`) và trang web hướng dẫn lắp ráp 3D (`web/manual`). Toàn bộ tài nguyên trực tuyến của đề tài gồm:

- *Mã nguồn, tệp CAD và mô phỏng:* #link("https://github.com/nguyenthanhthe/open-arm-5dof")[github.com/nguyenthanhthe/open-arm-5dof]
- *Trang web điều khiển (`web/control`):* #link("https://open-arm-5dof-control.vercel.app")[open-arm-5dof-control.vercel.app]
- *Trang web hướng dẫn lắp ráp 3D (`web/manual`):* #link("https://open-arm-manual.vercel.app")[open-arm-manual.vercel.app]
