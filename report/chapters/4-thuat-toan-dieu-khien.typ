#import "../uet.typ": *

= Thuật toán và chương trình điều khiển

#y-chinh[
  Chương này trình bày ba nội dung: bài toán động học và ảnh hưởng của sai số góc khớp (Mục 4.1–4.4); hoạch định quỹ đạo và chương trình trên Arduino (Mục 4.5–4.6); quy trình gắp – thả tự động bằng camera (Mục 4.7).
]

== Bài toán động học thuận

@fig:so-do-dong-hoc biểu diễn cánh tay dưới dạng sơ đồ động học. Gốc toạ độ nằm trên mặt bàn, tại chân trục đế; $Y$ là độ cao; $X$ và $Z$ là hai phương trên mặt bàn. Cánh tay hướng về phía $-X$ khi góc đế bằng 0°.

#figure(
  image("../assets/so-do-dong-hoc.svg", width: 94%),
  caption: [Sơ đồ động học của cánh tay: (a) hình chiếu bên, dùng để tính độ vươn và độ cao; (b) hình chiếu từ trên, dùng để tính góc quay của đế],
) <fig:so-do-dong-hoc>

Ở hình (b), trục bàn tay không nằm trong mặt phẳng giữa của cánh tay mà *lệch sang bên 17.9~mm*. Nếu bỏ qua, độ lệch này gây sai số hệ thống ở vị trí đầu kẹp. Trong các công thức, độ lệch được ký hiệu là $e = -17.9$ mm.

@tab:dh-params trình bày bốn thông số D-H của từng khớp (Mục 2.2).

#figure(
  table(
    columns: (1fr, 1fr, 1fr, 0.9fr, 0.8fr),
    align: center,
    table.header[*Khớp*][*$theta_i$*][*$d_i$ (mm)*][*$a_i$ (mm)*][*$alpha_i$*],
    [J1 – Đế], [$q_1$], [128], [0], [90°],
    [J2 – Vai], [$q_2 + 90°$], [0], [120], [0°],
    [J3 – Khuỷu], [$q_3$], [0], [87], [0°],
    [J4 – Cổ tay], [$q_4 + 90°$], [−17.9], [0], [90°],
    [J5 – Xoay], [$q_5$], [127.55], [0], [0°],
  ),
  caption: [Thông số Denavit–Hartenberg của cánh tay (trục $z$ của đế hướng lên trên)],
) <tab:dh-params>

Nhân các ma trận và rút gọn cho công thức dạng tường minh. Gọi $phi = q_2 + q_3 + q_4$ là góc nghiêng của bàn tay; $phi = 180°$ ứng với bàn tay hướng thẳng xuống. Độ vươn $r$ và độ cao $Y$ của đầu kẹp là tổng hình chiếu của ba khâu:

$ r &= 120 sin q_2 + 87 sin(q_2 + q_3) + 127.55 sin phi \
  Y &= 128 + 120 cos q_2 + 87 cos(q_2 + q_3) + 127.55 cos phi $ <eq:fk-ry>

Vị trí trên mặt bàn thu được sau khi xoay theo góc đế $q_1$:

$ X = -r cos q_1 + e sin q_1, quad Z = r sin q_1 + e cos q_1 $ <eq:fk-world>

== Bài toán động học nghịch

Bài toán động học nghịch được giải trong mỗi lần gắp – thả. Đầu vào gồm vị trí mong muốn $(X, Y, Z)$, góc nghiêng $phi$ và góc xoay của bàn tay. Nghiệm được tính trực tiếp bằng công thức theo ba bước.

*Bước 1. Xác định góc đế.* Khoảng cách từ trục đế tới vật là $rho = sqrt(X^2 + Z^2)$. Góc đế bao gồm thành phần bù cho độ lệch $e$:

$ q_1 = "atan2"(Z, -X) - arcsin(e / rho), quad r = sqrt(rho^2 - e^2) $ <eq:ik-q1>

*Bước 2. Xác định góc vai và góc khuỷu.* Từ vị trí đầu kẹp và góc nghiêng của bàn tay, khoảng cách từ vai J2 đến cổ tay J4 theo phương ngang ($u$) và phương đứng ($v$) là:

$ u = r - 127.55 sin phi, quad v = Y - 127.55 cos phi - 128 $ <eq:ik-uv>

Vai, khuỷu và cổ tay tạo thành một tam giác đã biết ba cạnh. Áp dụng định lý cosin, ta có góc khuỷu và góc vai:

$ cos q_3 &= (u^2 + v^2 - 120^2 - 87^2) / (2 dot 120 dot 87) \
  q_2 &= "atan2"(u, v) - "atan2"(87 sin q_3, 120 + 87 cos q_3) $ <eq:ik-q23>

*Bước 3. Xác định góc cổ tay.* Góc J4 được chọn để bàn tay đạt góc nghiêng $phi$:

$ q_4 = phi - q_2 - q_3 $ <eq:ik-q45>

Cùng một vị trí đầu kẹp có thể ứng với tư thế khuỷu gập lên hoặc gập xuống, do đó bài toán có thể có nhiều nghiệm. Chương trình xét lần lượt các nghiệm và chọn nghiệm đầu tiên nằm trong giới hạn khớp ở @tab:gioi-han-khop. Nếu không có nghiệm hợp lệ, chương trình báo vị trí nằm ngoài vùng làm việc và không thực hiện chuyển động.

*Ví dụ tính toán.* Vật đặt tại $X = -160$ mm, $Z = 60$ mm; điểm kẹp ở độ cao $Y = 25$ mm; bàn tay hướng thẳng xuống ($phi = 180 degree$).

+ Khoảng cách tới trục đế là $rho = sqrt(160^2 + 60^2) = 170.9$ mm. Góc đế $q_1 = 20.6 degree + 6.0 degree = 26.6 degree$ và độ vươn $r = 169.9$ mm.
+ Cổ tay cách vai $u = 169.9$ mm theo phương ngang và $v = 25 + 127.55 - 128 = 24.6$ mm theo phương đứng. Từ đó $cos q_3 = 0.360$, nên $q_3 = 68.9 degree$ và $q_2 = 81.8 degree - 28.2 degree = 53.6 degree$.
+ Góc cổ tay $q_4 = 180 degree - 53.6 degree - 68.9 degree = 57.5 degree$.

Cả bốn góc đều nằm trong giới hạn khớp. Thay các góc này vào @eq:fk-ry và @eq:fk-world cho lại điểm $(-160; 25; 60)$, xác nhận kết quả tính toán.

== Vùng làm việc

@fig:workspace-pair trình bày vùng làm việc của cánh tay và ba tư thế tiêu biểu.

#figure(
  grid(
    columns: (1.04fr, 0.86fr, 0.1fr),
    column-gutter: 6pt,
    image("../assets/vung-lam-viec.svg", width: 100%),
    image("../assets/tu-the-dac-trung.svg", width: 100%),
  ),
  caption: [Vùng làm việc theo hình chiếu bên: (trái) các điểm đầu kẹp đạt tới; (phải) ba tư thế tiêu biểu],
) <fig:workspace-pair>

Kết quả cho thấy:

- Tầm với theo phương ngang đạt 335~mm. Khi gắp vật trên bàn, bàn tay phải hướng xuống nên tầm với giảm.
- Khi bàn tay hướng *thẳng đứng*, cánh tay gắp được vật cách trục đế từ *147 đến 204~mm*. Nếu cho phép bàn tay nghiêng tối đa 10°, giới hạn này tăng lên 227~mm. Khuôn và vật cần được đặt trong vùng này.
- Vùng màu đỏ ứng với các tư thế gập sát, trong đó tay kẹp chạm vào đế. Giới hạn góc khuỷu ở @tab:gioi-han-khop đã loại bỏ các tư thế này.

== Ảnh hưởng của sai số góc khớp

Servo luôn có sai số góc, vì vậy cần xác định mức ảnh hưởng của từng khớp đến vị trí đầu kẹp. Xét tư thế trong ví dụ ở Mục 4.2, góc của từng khớp được tăng thêm 1° và vị trí đầu kẹp được tính lại (@tab:do-nhay).

#figure(
  table(
    columns: (1.6fr, 1fr, 1fr, 1fr, 1fr),
    align: (left, center, center, center, center),
    table.header[*Khớp có sai số 1°*][*J1 – Đế*][*J2 – Vai*][*J3 – Khuỷu*][*J4 – Cổ tay*],
    [Sai lệch ngang (mm)], [3.0], [1.8], [3.1], [2.2],
    [Sai lệch theo độ cao (mm)], [0], [3.0], [1.3], [0],
  ),
  caption: [Sai lệch vị trí đầu kẹp khi một khớp có sai số 1°, tính tại điểm cách trục đế 171~mm],
) <tab:do-nhay>

Sai số 1° ở một khớp gây sai lệch ngang 2–3~mm, lớn hơn nhiều lần khe hở 0.55~mm của khuôn cũ. Vì vậy, chỉ dựa vào tính toán động học là chưa đủ. Nhóm bổ sung hai giải pháp: *miệng vát* để dẫn hướng vật vào ô (Mục 1.3) và *kiểm tra bằng camera* sau khi thả (Mục 4.7).

== Hoạch định quỹ đạo

Mỗi đoạn chuyển động áp dụng đa thức bậc năm ở Mục 2.6. @fig:quy-dao trình bày kết quả tính cho một lượt gắp – thả hoàn chỉnh, gồm góc khớp (đồ thị trên) và tốc độ quay (đồ thị dưới).

#figure(
  image("../assets/quy-dao-bac5.svg", width: 80%),
  caption: [Góc và tốc độ của năm khớp trong một lượt gắp – thả],
) <fig:quy-dao>

Tại cuối mỗi đoạn, tốc độ các khớp đều bằng 0 nên chuyển động không bị giật; không khớp nào vượt tốc độ cho phép 67.5°/s. Tổng thời gian một lượt là *8.8~giây*, đáp ứng yêu cầu 15~giây. Đây là kết quả tính toán; thời gian thực nghiệm với camera dài hơn đáng kể (Mục 5.5).

== Chương trình điều khiển trên Arduino

Máy tính gửi lệnh dạng văn bản qua cáp USB, ví dụ `J 0 30 60 90 0` để đặt góc năm khớp hoặc `G 20` để đặt độ mở kẹp 20~mm. Theo chu kỳ 20~ms, Arduino tính góc kế tiếp và cập nhật sáu servo thông qua thư viện của Adafruit [7]. Chương trình có các chức năng bảo vệ và giám sát sau:

- *Giới hạn góc:* lệnh vượt giới hạn khớp được đưa về giá trị cho phép, kèm theo cảnh báo.
- *Dừng khẩn cấp:* lệnh `!` ngắt tín hiệu điều khiển của tất cả servo ngay lập tức.
- *Lưu vị trí:* góc cuối cùng được lưu lại để cánh tay không chuyển động đột ngột khi bật nguồn.
- *Chống quá nhiệt cho servo kẹp:* sau khi kẹp chặt, lực kẹp được giảm nhẹ nhưng vẫn đủ giữ vật.
- *Báo trạng thái:* Arduino gửi trạng thái của cánh tay (đang chuyển động, giữ vị trí hoặc đã ngắt servo) về máy tính.

== Gắp – thả tự động bằng camera

Trong chế độ này, người dùng đặt vật và khuôn lên bàn, sau đó khởi động chương trình. @fig:luong-camera trình bày quy trình xử lý cho mỗi vật.

#figure(
  {
    set text(10pt)
    set par(first-line-indent: 0pt, justify: false, leading: 0.45em)
    let o(t, b) = box(width: 100%, height: 2.6cm, inset: 5pt, radius: 3pt, fill: rgb("#eff6ff"), stroke: 0.8pt + rgb("#1d4ed8"), align(center + horizon)[*#t* \ #b])
    let m = align(center + horizon, text(13pt, fill: rgb("#1d4ed8"))[→])
    grid(
      columns: (1fr, 10pt, 1fr, 10pt, 1fr, 10pt, 1fr, 10pt, 1fr),
      column-gutter: 2pt,
      o([Bước 1 \ Thu ảnh], [camera chụp mặt bàn]), m,
      o([Bước 2 \ Nhận dạng], [loại và vị trí của vật, ô]), m,
      o([Bước 3 \ Tính góc], [giải động học nghịch]), m,
      o([Bước 4 \ Gắp – thả], [đặt vật vào ô]), m,
      o([Bước 5 \ Kiểm tra], [chụp lại và xác nhận kết quả]),
    )
  },
  caption: [Quy trình gắp – thả tự động cho mỗi vật],
  kind: image,
) <fig:luong-camera>

*Thu ảnh từ HTTP relay.* Ở Bước 1, trang `web/control` thăm dò `http://localhost:8123/status` mỗi 2~giây và đọc luồng MJPEG tại `/stream?fps=15` (xem Mục 3.6). Từng khung ảnh JPEG được vẽ lên phần tử `<canvas>` rồi chuyển thành `MediaStream`, giúp chuỗi xử lý ảnh dùng chung một đầu vào đồng nhất với webcam thông thường.

*Hiệu chỉnh camera.* Bước này xác định quan hệ giữa toạ độ trong ảnh và toạ độ trên mặt bàn. Cánh tay lần lượt đặt khối vuông tại nhiều vị trí; mỗi vị trí cho một cặp toạ độ, gồm toạ độ ảnh $(u, v)$ và toạ độ thực trên bàn $(x, y)$. Từ ít nhất bốn cặp, chương trình ước lượng ma trận chuyển đổi $H$ kích thước $3 times 3$ bằng bình phương tối thiểu kết hợp chuẩn hoá Hartley [12]:

$ lambda mat(x; y; 1) = H mat(u; v; 1) $ <eq:homography>

Trong đó $lambda$ là hệ số tỉ lệ; chia hai thành phần đầu cho $lambda$ cho giá trị $x$ và $y$ tính bằng mm.

Khối vuông được đặt với góc cổ tay J5 trong khoảng 58–82°, gần với góc khi gắp thật, để sai lệch của tâm kẹp khi hiệu chỉnh và khi gắp là như nhau. Các điểm có sai lệch lớn so với phần còn lại được gán trọng số nhỏ hơn. Chương trình đồng thời bù sai lệch thị sai do mặt khuôn và đỉnh vật cao hơn mặt bàn, và tự bù độ lệch nhỏ khi đế cánh tay hoặc camera bị xê dịch nhẹ giữa các lần vận hành.

*Nhận dạng vật và ô.* Vật và khuôn có màu khác biệt với nền giấy trắng nên được tách nền theo màu sắc. Từ đường viền, chương trình xác định hình dạng và tâm của từng đối tượng (@fig:nhan-dang). Riêng hai khối có bóng nhìn gần giống nhau là khối trụ và khối lục giác được phân biệt dựa trên đường viền thật (biên tròn so với đa giác có góc). Do năm ô thẳng hàng và cách đều 41~mm, vị trí các ô bị che khuất được suy ra từ các ô đã nhận dạng.

#figure(
  image("../assets/photos/photo_07_nhan_dang.jpg", width: 100%),
  caption: [Ba bước nhận dạng, minh hoạ trên một khung hình của lượt thử nghiệm. Ở ảnh 3, viền cam là khuôn và vật, viền xanh là năm ô, dấu cộng đỏ là tâm],
) <fig:nhan-dang>

*Định hướng vật.* Hai ngón kẹp ép vào hai mặt song song của vật. Vì vật không xoay tương đối so với tay kẹp trong quá trình di chuyển, chỉ cần điều khiển khớp J5 để cạnh vật song song với cạnh ô. Thuật toán chọn tư thế gắp – thả sao cho góc J5 tránh vùng cuối hành trình (105–112°), nơi servo dễ bị kẹt cơ khí.

*Đặt vật vào ô.* Sau khi gắp, cánh tay đưa vật thẳng tới ô tương ứng, không đặt thử ra bàn. Với khuôn cũ (khe hở 0.55~mm mỗi bên), nhóm áp dụng phương pháp lắp nghiêng [13]: vật được nghiêng 8–15° để một góc đáy vào ô trước, sau đó được dựng thẳng để toàn bộ đáy vật vào ô. Với khuôn mới, miệng vát tự dẫn vật vào ô nên vật được hạ và tay kẹp được nhấc lên theo phương thẳng đứng, tránh quệt vào khuôn và các vật bên cạnh. Theo tính toán cho khuôn cũ với sai lệch khoảng 1~mm, tỉ lệ thành công khi thả thẳng chỉ khoảng 20~%, còn khi nghiêng 15° đạt 70–100~% tuỳ hình dạng vật.

*Kiểm tra kết quả.* Sau khi thả, camera chụp lại để xác nhận vật đã nằm trong ô. Nếu khuôn bị đẩy xê dịch, vị trí các ô được cập nhật theo hình mới. Nếu vật còn tựa trên miệng ô, chương trình đo độ lệch, gắp lại và thả ở vị trí đã chỉnh, tối đa hai lần; độ lệch này được ghi nhớ để bù cho các lượt sau. Ngay sau khi nhấc vật, camera cũng kiểm tra chỗ gắp; nếu vật bị đổ hoặc tuột khỏi kẹp, chương trình dừng và thông báo để người dùng dựng lại vật.
