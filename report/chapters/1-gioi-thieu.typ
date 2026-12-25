#import "../uet.typ": *

= Giới thiệu

== Bài toán

Đề tài làm một cánh tay robot để bàn, nhiệm vụ là *nhặt năm vật có hình dạng khác nhau và đặt mỗi vật vào đúng ô của nó trên khuôn*, giống trò chơi xếp hình của trẻ em (@fig:vat-thu).

#figure(
  image("../assets/vat-thu-va-khay-stl.png", width: 74%),
  caption: [Năm vật thử và khuôn năm ô. Từ trái sang phải: khối trụ, khối vuông, khối lục giác, khối tam giác và quả trứng],
) <fig:vat-thu>

Bốn khối đều cao 50 mm và rộng khoảng 20–23 mm; quả trứng rộng 32 mm, cao gần 37 mm. Việc này khó ở hai chỗ:

- *Phải xoay vật cho đúng hướng.* Khối vuông, lục giác và tam giác chỉ lọt vào ô khi các cạnh trùng với cạnh của ô. Vì vậy bàn tay cần thêm một khớp xoay riêng.
- *Phải giữ được nhiều loại bề mặt.* Cùng một cặp ngón kẹp phải giữ chắc cả mặt phẳng, mặt trụ và mặt cong của quả trứng.

== Yêu cầu của đề bài

@tab:yeu-cau ghi các mốc của đề bài, cách nhóm đáp ứng và mục giải thích chi tiết. Phần Kết luận đối chiếu lại từng mốc này với kết quả.

#figure(
  table(
    columns: (0.75fr, 1.35fr, 1.8fr, 0.55fr),
    align: (left, left, left, center),
    table.header[*Yêu cầu*][*Mục tiêu*][*Cách nhóm đáp ứng*][*Mục*],
    [Nhiệm vụ], [Gắp năm loại vật và thả vào đúng ô], [Camera tìm vật và ô; một cặp ngón kẹp dùng cho cả năm vật], [3.3, 4.7],
    [Số khớp], [Ít nhất 4 khớp quay, cộng tay kẹp], [5 khớp; khớp thứ năm xoay vật cho trùng cạnh ô], [3.1],
    [Tầm với], [Từ 200 mm, tính từ trục quay của đế], [Ba đoạn tay dài 120, 87 và 127.55 mm], [3.3, 4.3],
    [Tải trọng], [Giữ vật từ 50 g khi vươn xa nhất], [Servo khoẻ ở vai, khuỷu, cổ tay; in rỗng cho nhẹ], [3.4],
    [Độ chính xác], [Đi lại cùng một điểm, lệch không quá 3 mm], [Hai đầu trục đều có chỗ đỡ; luôn hạ tay từ trên xuống], [3.3, 5.4],
    [Thời gian], [Không quá 15 giây cho một lần gắp – thả], [Cả năm khớp chạy và dừng cùng lúc], [4.5],
    [Ngân sách], [Khoảng 1 500 000 VNĐ], [Servo phổ thông, thân tự in 3D], [3.2, 5.6],
  ),
  caption: [Yêu cầu của đề bài và cách đáp ứng],
) <tab:yeu-cau>

== Vật được lệch bao nhiêu thì còn lọt vào ô?

Đây là câu hỏi quyết định độ khó của bài toán, vì ô chỉ rộng hơn vật một chút. Khoảng rộng hơn ở mỗi bên gọi là *khe hở*, ký hiệu $c$. Vật có thể lệch theo hai kiểu: lệch góc và lệch vị trí (@fig:khe-ho).

#figure(
  image("../assets/khe-ho.svg", width: 100%),
  caption: [Mức lệch lớn nhất mà vật còn lọt vào ô: (a) khối tam giác trong khuôn cũ, lệch góc tới khi ba đỉnh chạm thành ô; (b) và (c) khối vuông lệch sang bên, nhìn cắt ngang qua khuôn],
) <fig:khe-ho>

*Lệch góc.* Khi vật xoay lệch, các đỉnh của nó tiến gần thành ô. Gọi $n$ là số cạnh, $r$ là khoảng cách từ tâm tới cạnh và $R$ là khoảng cách từ tâm tới đỉnh của vật. Đỉnh chạm thành ô khi góc lệch bằng:

$ theta_"max" = (180 degree) / n - arccos((r + c) / R) $ <eq:goc-lech>

Ví dụ khối tam giác có $n = 3$, $r = 6.35$ mm, $R = 12.70$ mm. Với khuôn cũ, $c = 0.55$ mm nên $theta_"max" = 60 degree - arccos(6.90 \/ 12.70) = 2.9 degree$. @tab:goc-lech là kết quả cho cả năm vật.

#figure(
  table(
    columns: (1.2fr, 1fr, 1fr, 1.5fr),
    align: (left, center, center, left),
    table.header[*Vật*][*Khuôn cũ*][*Khuôn mới*][*Nhận xét*],
    [Khối tam giác], [2.9°], [5.4°], [Khó nhất],
    [Khối vuông], [3.0°], [5.6°], [Khó gần bằng khối tam giác],
    [Khối lục giác], [6.0°], [12.1°], [Dễ hơn vì gần tròn],
    [Khối trụ, quả trứng], [Tuỳ ý], [Tuỳ ý], [Tròn nên không cần xoay],
  ),
  caption: [Góc lệch lớn nhất mà vật còn lọt vào ô, khi tâm vật trùng tâm ô],
) <tab:goc-lech>

*Lệch vị trí.* Ở khuôn cũ (khe hở 0.55 mm, miệng thẳng), vật chỉ được lệch sang bên 0.55 mm. Khuôn mới có khe hở 1 mm và miệng vát rộng thêm 2 mm mỗi bên, nên vật lệch tới *3 mm* vẫn rơi vào miệng rồi trượt xuống. Riêng ô trứng rộng hơn: khe hở 2 mm ở khuôn cũ và 2.5 mm ở khuôn mới.

Hai mức này giải thích vì sao cần khớp xoay J5 và vì sao nhóm làm thêm khuôn mới. Chúng cũng được dùng để đánh giá kết quả ở Chương 5.

== Cải tiến so với phiên bản trước

Nhóm đã có một cánh tay 4 khớp. Phiên bản trong báo cáo này có 5 khớp, sửa các điểm yếu của bản cũ như @tab:so-sanh-4-5.

#figure(
  table(
    columns: (0.8fr, 1.15fr, 1.25fr, 1.35fr),
    align: left,
    table.header[*Bộ phận*][*Bản cũ*][*Bản mới*][*Lợi ích*],
    [Số khớp quay], [4], [5, thêm khớp xoay bàn tay], [Xoay được vật cho khớp với ô],
    [Truyền động cổ tay], [Đai răng cao su], [Servo nối thẳng vào khớp], [Không phải căng đai, không lo dão],
    [Tay kẹp], [Ngón phẳng cơ bản], [Hai ngón song song, mở 45 mm], [Một cặp ngón dùng cho cả năm vật],
    [Lắp ghép], [Ống ren cấy nhiệt], [Vít tự ren bắt thẳng vào nhựa], [Lắp nhanh, ít chi tiết],
    [Điều khiển], [Người ra lệnh từng góc], [Thêm camera tự tìm vật và ô], [Vật và khuôn đặt ở đâu cũng được],
  ),
  caption: [Khác biệt giữa bản 4 khớp cũ và bản 5 khớp trong báo cáo],
) <tab:so-sanh-4-5>

== Phần kế thừa và phần tự làm

Tay kẹp dựa trên thiết kế mã nguồn mở của Techniccontroller (giấy phép MIT) [8]. Nhóm sửa lại đế kẹp, thanh trượt và bánh răng để in được không cần vật liệu đỡ và bắt được vít tự ren.

Các phần còn lại do nhóm tự làm: thân cánh tay, giá đỡ camera, chương trình tính góc khớp, chương trình trên Arduino, mô phỏng và trang web điều khiển.

== Cách đọc báo cáo

Các chương 2 đến 5 mở đầu bằng khung *Ý chính*. Người đọc nhanh chỉ cần xem các khung này, các hình và phần Kết luận. Chi tiết dành cho người muốn làm lại sản phẩm, như danh sách tệp in và vị trí từng loại vít, nằm ở Phụ lục. Toàn bộ tệp của đề tài có tại #link("https://github.com/nguyenthanhthe/open-arm-5dof").
