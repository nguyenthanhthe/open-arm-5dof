#import "../uet.typ": *

= Thuật toán và chương trình điều khiển

#y-chinh[
  Chương này trả lời ba câu hỏi. Muốn đầu kẹp tới một điểm thì mỗi khớp quay bao nhiêu độ (Mục 4.1–4.4)? Làm sao để tay đi êm, không giật (Mục 4.5–4.6)? Làm sao để robot tự tìm vật và bỏ vào đúng ô (Mục 4.7)?
]

== Từ góc khớp tính ra vị trí đầu kẹp

@fig:so-do-dong-hoc vẽ cánh tay thành các đoạn thẳng. Gốc toạ độ nằm trên mặt bàn, ngay dưới trục đế; $Y$ là độ cao; $X$ và $Z$ là hai phương trên mặt bàn, tay hướng về phía $-X$ khi đế ở 0°.

#figure(
  image("../assets/so-do-dong-hoc.svg", width: 94%),
  caption: [Cánh tay vẽ thành các đoạn thẳng: (a) nhìn từ bên hông, dùng để tính độ vươn và độ cao; (b) nhìn từ trên xuống, dùng để tính góc quay của đế],
) <fig:so-do-dong-hoc>

Có một chi tiết phải để ý ở hình (b): trục bàn tay không nằm giữa cánh tay mà *lệch sang bên 17.9 mm*. Nếu bỏ qua, đầu kẹp sẽ luôn lệch chừng đó. Trong các công thức, độ lệch này là $e = -17.9$ mm.

@tab:dh-params là bốn thông số D-H của từng khớp (Mục 2.2).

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

Khi nhân các ma trận và rút gọn, ta được công thức ngắn hơn. Gọi $phi = q_2 + q_3 + q_4$ là góc nghiêng của bàn tay; $phi = 180°$ nghĩa là bàn tay chúc thẳng xuống. Độ vươn $r$ và độ cao $Y$ của đầu kẹp là tổng của ba đoạn tay:

$ r &= 120 sin q_2 + 87 sin(q_2 + q_3) + 127.55 sin phi \
  Y &= 128 + 120 cos q_2 + 87 cos(q_2 + q_3) + 127.55 cos phi $ <eq:fk-ry>

Sau đó xoay theo góc đế $q_1$ để ra vị trí trên mặt bàn:

$ X = -r cos q_1 + e sin q_1, quad Z = r sin q_1 + e cos q_1 $ <eq:fk-world>

== Từ vị trí vật tính ra góc khớp

Đây là phép tính robot dùng mỗi khi đi gắp. Đầu vào là vị trí cần tới $(X, Y, Z)$, góc nghiêng bàn tay $phi$ và góc xoay bàn tay. Kết quả được tính bằng công thức, qua ba bước.

*Bước 1. Quay đế về phía vật.* Khoảng cách từ trục đế tới vật là $rho = sqrt(X^2 + Z^2)$. Góc đế có thêm phần bù cho độ lệch $e$:

$ q_1 = "atan2"(Z, -X) - arcsin(e / rho), quad r = sqrt(rho^2 - e^2) $ <eq:ik-q1>

*Bước 2. Tính vai và khuỷu.* Biết đầu kẹp và góc nghiêng bàn tay thì suy ra được cổ tay J4 cách vai J2 bao nhiêu theo phương ngang ($u$) và phương đứng ($v$):

$ u = r - 127.55 sin phi, quad v = Y - 127.55 cos phi - 128 $ <eq:ik-uv>

Vai, khuỷu và cổ tay tạo thành một tam giác đã biết ba cạnh. Định lý cosin cho góc khuỷu, từ đó ra góc vai:

$ cos q_3 &= (u^2 + v^2 - 120^2 - 87^2) / (2 dot 120 dot 87) \
  q_2 &= "atan2"(u, v) - "atan2"(87 sin q_3, 120 + 87 cos q_3) $ <eq:ik-q23>

*Bước 3. Tính cổ tay.* Phần góc còn thiếu để bàn tay nghiêng đúng $phi$ là của J4:

$ q_4 = phi - q_2 - q_3 $ <eq:ik-q45>

Khuỷu có thể gập lên hoặc gập xuống mà đầu kẹp vẫn ở một chỗ, nên bài toán có thể có nhiều đáp án. Chương trình thử lần lượt và lấy đáp án đầu tiên nằm trong giới hạn khớp ở @tab:gioi-han-khop. Nếu không có đáp án nào, chương trình báo ngoài tầm với và không cho tay chạy.

*Ví dụ bằng số.* Vật đứng ở $X = -160$, $Z = 60$ mm; điểm kẹp cao $Y = 25$ mm; bàn tay chúc thẳng xuống ($phi = 180 degree$).

+ Khoảng cách tới trục đế là $rho = sqrt(160^2 + 60^2) = 170.9$ mm. Góc đế $q_1 = 20.6 degree + 6.0 degree = 26.6 degree$ và độ vươn $r = 169.9$ mm.
+ Cổ tay cách vai $u = 169.9$ mm theo phương ngang và $v = 25 + 127.55 - 128 = 24.6$ mm theo phương đứng. Từ đó $cos q_3 = 0.360$, nên $q_3 = 68.9 degree$ và $q_2 = 81.8 degree - 28.2 degree = 53.6 degree$.
+ Góc cổ tay $q_4 = 180 degree - 53.6 degree - 68.9 degree = 57.5 degree$.

Bốn góc đều nằm trong giới hạn khớp. Thay chúng vào @eq:fk-ry và @eq:fk-world thì ra lại đúng điểm $(-160; 25; 60)$, tức phép tính đúng.

== Tay với tới được những đâu?

#figure(
  grid(
    columns: (1.04fr, 0.86fr, 0.1fr),
    column-gutter: 6pt,
    image("../assets/vung-lam-viec.svg", width: 100%),
    image("../assets/tu-the-dac-trung.svg", width: 100%),
  ),
  caption: [Vùng làm việc nhìn từ bên hông: (trái) các điểm đầu kẹp tới được; (phải) ba tư thế tiêu biểu],
) <fig:workspace-pair>

Từ @fig:workspace-pair rút ra ba điều:

- Tay vươn ngang được 335 mm, nhưng để gắp vật trên bàn thì bàn tay phải chúc xuống nên không vươn xa như vậy.
- Khi bàn tay chúc *thẳng đứng*, tay gắp được vật cách trục đế từ *147 đến 204 mm*. Nếu cho phép nghiêng tới 10° thì gắp được tới 227 mm. Khuôn và vật phải đặt trong vùng này.
- Vùng màu đỏ là các tư thế gập sát, tay kẹp sẽ chạm vào đế. Giới hạn góc khuỷu ở @tab:gioi-han-khop đã loại hết các tư thế này.

== Một khớp lệch 1° thì đầu kẹp lệch bao nhiêu?

Servo không bao giờ quay đúng tuyệt đối, nên cần biết sai số ở khớp nào ảnh hưởng nhiều nhất. Nhóm lấy tư thế trong ví dụ ở Mục 4.2, tăng từng khớp thêm 1° rồi tính lại vị trí đầu kẹp (@tab:do-nhay).

#figure(
  table(
    columns: (1.6fr, 1fr, 1fr, 1fr, 1fr),
    align: (left, center, center, center, center),
    table.header[*Khớp lệch 1°*][*J1 – Đế*][*J2 – Vai*][*J3 – Khuỷu*][*J4 – Cổ tay*],
    [Lệch ngang (mm)], [3.0], [1.8], [3.1], [2.2],
    [Lệch lên xuống (mm)], [0], [3.0], [1.3], [0],
  ),
  caption: [Độ lệch của đầu kẹp khi một khớp lệch 1°, tính ở điểm cách trục đế 171 mm],
) <tab:do-nhay>

Chỉ một khớp lệch 1° đã làm đầu kẹp lệch ngang 2–3 mm, gấp nhiều lần khe hở 0.55 mm của khuôn cũ. Vì vậy robot không thể chỉ tính góc rồi thả, mà cần thêm hai cách hỗ trợ: *miệng vát* để vật tự trượt vào ô (Mục 1.3) và *camera kiểm tra lại* sau khi thả (Mục 4.7).

== Di chuyển êm

Mỗi đoạn đường dùng đa thức bậc năm ở Mục 2.6. @fig:quy-dao là một lượt gắp – thả hoàn chỉnh tính theo công thức: đồ thị trên là góc của từng khớp, đồ thị dưới là tốc độ quay.

#figure(
  image("../assets/quy-dao-bac5.svg", width: 80%),
  caption: [Góc và tốc độ của năm khớp trong một lượt gắp – thả],
) <fig:quy-dao>

Ở cuối mỗi đoạn, tốc độ đều về 0 nên tay không bị giật, và không khớp nào vượt tốc độ cho phép 67.5°/s. Cả lượt mất *8.8 giây*, ngắn hơn mức 15 giây của đề bài. Đây là thời gian tính toán; thời gian chạy thật bằng camera dài hơn nhiều (Mục 5.5).

== Chương trình trên Arduino

Máy tính gửi lệnh dạng chữ qua cáp USB, ví dụ `J 0 30 60 90 0` để đặt góc năm khớp hoặc `G 20` để mở kẹp 20 mm. Cứ 20 ms, Arduino tính góc kế tiếp và cập nhật sáu servo một lần, qua thư viện của Adafruit [7]. Chương trình có các tính năng bảo vệ:

- *Chặn góc:* lệnh vượt giới hạn khớp sẽ bị cắt về mức cho phép, kèm một dòng cảnh báo.
- *Dừng khẩn cấp:* lệnh `!` thả lỏng mọi servo ngay lập tức.
- *Nhớ vị trí:* góc cuối cùng được lưu lại, nên khi bật nguồn tay không giật về vị trí khác.
- *Chống nóng tay kẹp:* sau khi kẹp chặt, servo tự nới nhẹ nhưng vẫn giữ vật.
- *Báo trạng thái:* Arduino gửi về máy tính tay đang chạy, đang đứng yên hay đang thả lỏng.

Danh sách đầy đủ các lệnh nằm ở Phụ lục D.

== Tự gắp và thả bằng camera

Ở chế độ này, người dùng chỉ cần đặt vật và khuôn lên bàn rồi bấm chạy. @fig:luong-camera là các bước cho mỗi vật.

#figure(
  {
    set text(10pt)
    set par(first-line-indent: 0pt, justify: false, leading: 0.45em)
    let o(t, b) = box(width: 100%, height: 2.6cm, inset: 5pt, radius: 3pt, fill: rgb("#eff6ff"), stroke: 0.8pt + rgb("#1d4ed8"), align(center + horizon)[*#t* \ #b])
    let m = align(center + horizon, text(13pt, fill: rgb("#1d4ed8"))[→])
    grid(
      columns: (1fr, 10pt, 1fr, 10pt, 1fr, 10pt, 1fr, 10pt, 1fr),
      column-gutter: 2pt,
      o([Bước 1 \ Chụp], [camera nhìn mặt bàn]), m,
      o([Bước 2 \ Nhận dạng], [vật gì, ô nào, ở đâu]), m,
      o([Bước 3 \ Tính góc], [vị trí và hướng xoay]), m,
      o([Bước 4 \ Gắp và thả], [đưa vật vào ô]), m,
      o([Bước 5 \ Kiểm tra], [chụp lại, xem đã vào chưa]),
    )
  },
  caption: [Năm bước robot tự làm cho mỗi vật],
  kind: image,
) <fig:luong-camera>

*Hiệu chỉnh: dạy camera biết "điểm này trong hình là chỗ nào trên bàn".* Trước khi chạy, cánh tay tự đặt khối vuông ở nhiều chỗ. Mỗi chỗ cho một cặp số: vị trí trong hình $(u, v)$ và vị trí thật trên bàn $(x, y)$. Từ ít nhất bốn cặp, chương trình tìm ra bảng đổi $H$, gồm $3 times 3$ số [12]:

$ lambda mat(x; y; 1) = H mat(u; v; 1) $ <eq:homography>

Trong đó $lambda$ là hệ số tỉ lệ, chia cho nó thì ra $x$ và $y$ tính bằng mm.

Điểm nào lệch nhiều so với các điểm còn lại thì được tính nhẹ đi. Chương trình cũng bù thêm phần sai lệch do mặt khuôn và đỉnh vật cao hơn mặt bàn.

*Nhận dạng vật và ô.* Vật và khuôn có màu nên tách được khỏi nền giấy trắng. Chương trình nhìn đường viền để biết đó là hình gì và tâm nằm ở đâu (@fig:nhan-dang). Năm ô nằm thẳng hàng và cách đều 41 mm, nên chỉ cần thấy vài ô là suy ra được các ô còn lại.

#figure(
  image("../assets/photos/photo_07_nhan_dang.jpg", width: 100%),
  caption: [Ba bước nhận dạng, làm lại trên một khung hình của lượt chạy thật. Ở ảnh 3, viền cam là khuôn và vật, viền xanh là năm ô, dấu cộng đỏ là tâm],
) <fig:nhan-dang>

*Xoay vật cho khớp ô.* Hai ngón kẹp ép vào hai mặt song song của vật. Từ lúc gắp tới lúc thả, vật không xoay trong tay, nên chỉ cần xoay J5 để cạnh vật trùng với cạnh ô.

*Đưa vật vào ô.* Khuôn cũ chỉ rộng hơn vật 0.55 mm mỗi bên, trong khi tay có thể lệch vài mm. Nhóm dùng cách lắp nghiêng [13]: nghiêng vật 8–15° để một góc đáy vào ô trước, sau đó dựng thẳng cho cả vật tụt xuống. Khi tính thử với tay lệch cỡ 1 mm, thả thẳng chỉ lọt khoảng 20 % số lần, còn nghiêng 15° lọt 70–100 % tuỳ hình.

*Kiểm tra lại.* Sau khi thả, camera chụp lại để xem ô đã được lấp chưa. Nếu vật còn đứng lệch trên miệng ô, tay gắp lại và thả lần nữa. Nếu vật bị đổ, chương trình dừng và báo cho người dùng.
