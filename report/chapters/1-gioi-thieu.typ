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

@tab:yeu-cau là các mốc cần đạt. Phần Kết luận đối chiếu lại từng mốc này.

#figure(
  table(
    columns: (1fr, 1.7fr),
    align: left,
    table.header[*Yêu cầu*][*Mục tiêu*],
    [Nhiệm vụ], [Gắp năm loại vật và thả vào đúng ô],
    [Số khớp], [Ít nhất 4 khớp quay, cộng tay kẹp],
    [Tầm với], [Từ 200 mm trở lên, tính từ trục quay của đế],
    [Tải trọng], [Giữ được vật từ 50 g trở lên khi vươn xa nhất],
    [Độ chính xác], [Đi lại cùng một điểm, lệch không quá 3 mm],
    [Thời gian], [Không quá 15 giây cho một lần gắp – thả],
    [Ngân sách], [Khoảng 1 500 000 VNĐ],
  ),
  caption: [Yêu cầu kỹ thuật của đề bài],
) <tab:yeu-cau>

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

Mỗi chương mở đầu bằng khung *Ý chính*. Người đọc nhanh chỉ cần xem các khung này, các hình và phần Kết luận. Chi tiết dành cho người muốn làm lại sản phẩm, như danh sách tệp in, lịch vít và tập lệnh, nằm ở Phụ lục.
