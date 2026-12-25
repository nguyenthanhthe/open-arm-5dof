#import "../uet.typ": *
#import "../data/thuc-nghiem.typ": photo-config

= Thiết kế hệ thống

#y-chinh[
  Cánh tay gồm năm khớp quay và một tay kẹp, dẫn động bằng sáu servo; thân được in 3D bằng nhựa PETG. Theo tính toán, khớp vai chịu tải lớn nhất, bằng 77~% mô-men kẹt của servo khi cánh tay duỗi ngang với vật 50~g. Tay kẹp giữ được vật khoảng 170~g, gấp 3.4 lần yêu cầu.
]

== Tổng quan hệ thống

@fig:cac-khop thể hiện tên và chức năng của từng khớp. Các ký hiệu J1 đến J6 được dùng thống nhất trong toàn bộ báo cáo.

#figure(
  image("../assets/cac-khop.svg", width: 80%),
  caption: [Cánh tay ở tư thế đứng thẳng và giá đỡ camera đặt đối diện],
) <fig:cac-khop>

@fig:kien-truc mô tả luồng tín hiệu của hệ thống. Camera chụp mặt bàn và truyền hình ảnh về máy tính. Máy tính xác định vị trí vật, tính góc các khớp và gửi lệnh tới Arduino. Arduino và mạch PCA9685 chuyển góc thành xung điều khiển servo.

#figure(
  image("../assets/kien-truc-he-thong.svg", width: 100%),
  caption: [Luồng tín hiệu và nguồn điện trong hệ thống],
) <fig:kien-truc>

@tab:lua-chon tóm tắt ba lựa chọn thiết kế chính cùng ưu điểm và hạn chế của từng phương án.

#figure(
  table(
    columns: (1fr, 1fr, 1.7fr, 1.6fr),
    align: left,
    table.header[*Phương án chọn*][*Phương án thay thế*][*Ưu điểm*][*Hạn chế*],
    [Tay kẹp hai ngón], [Giác hút], [Không cần bơm, van và ống khí; giữ được cả bề mặt cong của quả trứng], [Cần khoảng trống ở hai bên vật; phải mở ngón khi thả],
    [Servo], [Động cơ bước], [Tích hợp hộp số và mạch giữ góc; nhẹ; nối dây đơn giản], [Có độ rơ; không phản hồi góc thực tế],
    [Camera nhìn từ trên], [Đặt vật ở vị trí cố định], [Không yêu cầu vị trí cố định cho vật và khuôn], [Cần hiệu chỉnh; phụ thuộc điều kiện ánh sáng],
  ),
  caption: [Các lựa chọn thiết kế chính],
) <tab:lua-chon>

== Lựa chọn động cơ

@tab:chon-servo so sánh các loại servo phổ biến. Khớp vai cần khoảng 8.5~kgf·cm (Mục 3.4), nên servo vai phải có mô-men kẹt lớn hơn giá trị này. Khớp J5 và J6 chỉ xoay và kẹp vật nhẹ, do đó dùng servo nhỏ để giảm khối lượng phần đầu tay. Hai loại servo được chọn thể hiện ở @fig:hai-servo.

#figure(
  table(
    columns: (1.1fr, 0.9fr, 0.7fr, 0.9fr, 1.7fr),
    align: (left, center, center, center, left),
    table.header[*Servo*][*Mô-men kẹt*][*Khối lượng*][*Giá tham khảo*][*Kết luận*],
    [*MG996R*], [11~kgf·cm], [55~g], [75~000~VNĐ], [*Chọn cho J1–J4:* đủ mô-men, chi phí thấp],
    [*MG90S*], [2.2~kgf·cm], [13.4~g], [45~000~VNĐ], [*Chọn cho J5, J6:* khối lượng nhỏ, giảm tải cho các khớp trước],
    [SG90], [1.8~kgf·cm], [9~g], [25~000~VNĐ], [Không chọn: bánh răng nhựa dễ hỏng khi kẹp],
    [DS3218], [20~kgf·cm], [60~g], [280~000~VNĐ], [Không chọn: chi phí cao, 1.12 triệu đồng cho bốn servo],
    [STS3215], [30~kgf·cm], [55~g], [450~000~VNĐ], [Không chọn: có phản hồi góc nhưng vượt ngân sách],
  ),
  caption: [So sánh các loại servo ở điện áp 6~V [3, 4]],
) <tab:chon-servo>

#figure(
  grid(columns: (auto, auto), column-gutter: 40pt, align: center + bottom,
    [#image("../assets/linh-kien/servo-mg996r.png", height: 3.6cm) #text(10pt)[MG996R: J1, J2, J3, J4]],
    [#image("../assets/linh-kien/servo-mg90s.png", height: 2.4cm) #v(0.4cm) #text(10pt)[MG90S: J5, J6]]),
  caption: [Servo lớn MG996R và servo nhỏ MG90S. Nguồn ảnh: The Pi Hut và Nshop],
) <fig:hai-servo>

== Thiết kế cơ khí

@fig:hinh-bung thể hiện các bộ phận của cánh tay ở dạng tách rời, theo thứ tự lắp từ đế đến ngón kẹp. Các mục tiếp theo trình bày chi tiết từng bộ phận.

#figure(
  {
    image("../assets/hinh-bung.png", width: 100%)
    set text(9.5pt); set par(first-line-indent: 0pt, justify: false, leading: 0.5em)
    v(2pt)
    let ten = ("Đế", "Arduino, PCA9685", "Nắp đế", "Servo J1", "Đĩa nhôm J1", "Bàn xoay", "Servo J2", "Đĩa nhôm J2", "Cánh tay trên", "Servo J3", "Đĩa nhôm J3", "Cẳng tay", "Servo J4", "Đĩa nhôm J4", "Cổ tay", "Servo J5", "Cần servo J5", "Đế gắn tay kẹp", "Thân tay kẹp", "Servo J6", "Bánh răng", "Ray trượt", "Hai ngón kẹp")
    align(left, grid(columns: (1fr,) * 4, column-gutter: 8pt,
      ..ten.enumerate().chunks(6).map(c => stack(spacing: 5pt, ..c.map(((k, t)) => [*#(k + 1)* #h(2pt) #t])))))
  },
  caption: [Hình tách rời các bộ phận của cánh tay theo thứ tự lắp (dựng từ mô hình 3D, không thể hiện vít)],
  kind: image,
) <fig:hinh-bung>

=== Kích thước các khâu

@tab:kich-thuoc trình bày các kích thước chính. Tổng chiều dài cánh tay trên, cẳng tay và bàn tay cho tầm với theo phương ngang khoảng *335~mm*, lớn hơn yêu cầu 200~mm.

#figure(
  table(
    columns: (2.2fr, 0.8fr),
    align: (left, center),
    table.header[*Đoạn*][*Chiều dài*],
    [Mặt bàn tới trục vai J2], [128~mm],
    [Cánh tay trên: J2 tới J3], [120~mm],
    [Cẳng tay: J3 tới J4], [87~mm],
    [Bàn tay: J4 tới tâm vùng kẹp ở đầu ngón], [127.55~mm],
  ),
  caption: [Kích thước chính của cánh tay],
) <tab:kich-thuoc>

@tab:gioi-han-khop trình bày góc quay cho phép của từng khớp, đo trên cánh tay đã lắp. Chương trình trên Arduino giới hạn servo trong các khoảng này để tránh va chạm cơ khí.

#figure(
  table(
    columns: (1.1fr, 0.8fr, 1.1fr, 2fr),
    align: (left, center, center, left),
    table.header[*Khớp*][*Servo*][*Góc cho phép*][*Yếu tố giới hạn*],
    [J1 – Đế], [MG996R], [−90° đến 90°], [Hết tầm quay của servo],
    [J2 – Vai], [MG996R], [−30° đến 90°], [Chạm đế khi ngả thêm về phía sau],
    [J3 – Khuỷu], [MG996R], [−80° đến 90°], [Hết tầm quay của servo],
    [J4 – Cổ tay], [MG996R], [−85° đến 90°], [Hết tầm quay của servo],
    [J5 – Xoay], [MG90S], [−28° đến 115°], [Chạm cữ chặn; chế độ tự động chỉ dùng đến 95°],
    [J6 – Kẹp], [MG90S], [0 đến 45~mm], [Hết hành trình của thanh trượt],
  ),
  caption: [Giới hạn góc quay của các khớp. Góc 0° ứng với tư thế đứng thẳng ở @fig:cac-khop],
) <tab:gioi-han-khop>

=== Cụm đế

Đế là một hộp tròn rỗng, đường kính 108~mm, cao 83~mm. Theo thiết kế, lòng đế được chia thành hai tầng: tầng dưới chứa Arduino và mạch PCA9685, tầng trên đỡ servo J1. Bố trí này bảo vệ mạch điện và rút ngắn dây servo. Thành đế có cửa cho cáp USB và lỗ lắp giắc nguồn (@fig:de).

#figure(
  image("../assets/de-ben-trong.png", width: 76%),
  caption: [Đế nhìn từ phía cửa cáp USB (trái) và nhìn xuyên qua thành đế (phải), thấy Arduino và mạch PCA9685 ở tầng dưới. Hình dựng từ mô hình thiết kế],
) <fig:de>

=== Kết cấu khớp

Ở mỗi khớp J1–J4, trục servo được nối với một đĩa nhôm, đĩa nhôm được bắt vít vào khâu tiếp theo. Khâu nhựa có hốc tròn ôm khít đĩa nhôm, nhờ đó hai trục tự định tâm khi lắp. @fig:khop-vai minh hoạ kết cấu này ở khớp vai. Các khớp J2, J3 và J4 có thêm một trục đỡ ở phía đối diện servo để hạn chế biến dạng xoắn của khâu.

#figure(
  image("../assets/khop-vai.png", width: 62%),
  caption: [Khớp vai J2. Trái: servo màu đen nằm trong bàn xoay, đĩa nhôm và bốn vít gắn ở trục servo. Phải: cánh tay trên (thể hiện trong suốt) lắp với đĩa nhôm và quay cùng đĩa],
) <fig:khop-vai>

Khớp J5 xoay toàn bộ bàn tay. Một vòng trượt đường kính 32~mm đỡ bàn tay và giảm lực tác dụng trực tiếp lên trục servo.

=== Cơ cấu kẹp

Servo J6 dẫn động một bánh răng, làm hai ngón kẹp trượt ngược chiều nhau (@fig:cum-kep). Độ mở tối đa của hai ngón là 45~mm, lớn hơn bề rộng của vật lớn nhất (quả trứng, 32~mm), do đó một cặp ngón dùng được cho cả năm vật.

#figure(
  image("../assets/cum-kep-stl.png", width: 20%),
  caption: [Cụm cổ tay và tay kẹp. Phần màu xanh là hai ngón kẹp],
) <fig:cum-kep>

#photo-figure(
  photo-box(
    img-content: if photo-config.wrist-gripper.enabled { image("../assets/photos/" + photo-config.wrist-gripper.filename, height: 5.6cm) },
    enabled: photo-config.wrist-gripper.enabled,
    filename: photo-config.wrist-gripper.filename,
    hint: photo-config.wrist-gripper.hint,
    height: 3.6cm,
  ),
  caption: [Ảnh thật của cụm cổ tay và tay kẹp],
) <fig:photo-wrist>

=== Chế tạo và lắp ráp

Các chi tiết được thiết kế bằng OpenCASCADE [10] và SolidWorks [11], sau đó in bằng nhựa PETG do vật liệu này dai và ít giòn hơn PLA. Quá trình thiết kế tuân theo ba nguyên tắc:

- *Không dùng vật liệu đỡ:* các mặt nghiêng có độ dốc đủ lớn để in trực tiếp, giúp giảm thời gian in và công đoạn xử lý sau in.
- *Mật độ in 30–40~%:* nếu in đặc, mô-men tải vượt khả năng của servo vai (Mục 3.4).
- *Dùng vít tự ren:* vít được bắt trực tiếp vào lỗ nhựa, không cần đai ốc.

Dây servo được đi trong rãnh ở mặt sau cánh tay. Kết quả kiểm tra trên mô hình ở 52 tư thế cho thấy dây không cắt qua chi tiết nào. Danh mục tệp in và vị trí từng loại vít được trình bày ở Phụ lục A.

== Tính toán kiểm nghiệm

=== Mô-men tải của servo

Trường hợp tải lớn nhất xảy ra khi cánh tay duỗi thẳng theo phương ngang và giữ vật 50~g. Với khớp vai, @eq:static-torque gồm hai thành phần:

- Phần cánh tay phía ngoài khớp vai có khối lượng 390~g, trọng tâm cách trục vai 17.4~cm: $0.390 times 17.4 approx 6.8$ kgf·cm.
- Vật 50~g tại đầu ngón kẹp, cách trục vai 33.7~cm: $0.050 times 33.7 approx 1.7$ kgf·cm.

Tổng mô-men tải là *8.5~kgf·cm*. Khối lượng và trọng tâm được lấy từ mô hình 3D, với giả thiết khối lượng nhựa in rỗng bằng một nửa khối lượng in đặc. @fig:momen trình bày kết quả cho ba khớp chịu tải trọng lực.

#figure(
  image("../assets/bieu-do-momen.svg", width: 80%),
  caption: [Mô-men tải tại các khớp khi cánh tay duỗi ngang và giữ vật 50~g. Số trong ngoặc là tỉ lệ so với mô-men kẹt của servo],
) <fig:momen>

- Khớp vai J2 chịu tải lớn nhất, 8.5~kgf·cm, bằng *77~%* mô-men kẹt của servo. Giá trị này thoả mãn điều kiện nhỏ hơn 80~% nhưng dự trữ không lớn.
- Nếu in đặc, mô-men tải tại khớp vai lên tới 105~% mô-men kẹt, vượt khả năng của servo. Vì vậy, các chi tiết phải được in rỗng.
- Khi cánh tay tăng tốc, khớp vai cần thêm khoảng 1~kgf·cm. Trong quá trình gắp, cánh tay không duỗi hết nên tổng mô-men chỉ khoảng 76~%.
- Khớp J1 và J5 hầu như không chịu mô-men do trọng lực.

=== Khả năng giữ vật của tay kẹp

Servo MG90S có mô-men kẹt 1.8~kgf·cm ở điện áp 4.8~V. Tính toán chỉ sử dụng một nửa giá trị này để tránh servo quá nhiệt. Bánh răng có bán kính vòng chia 0.84~cm; hệ số ma sát nhựa – nhựa được lấy bằng 0.2. Theo @eq:grip-mass (khi mô-men tính bằng kgf·cm, $g$ được giản ước):

$ m_"max" = (0.2 times 0.5 times 1.8) / 0.84 approx 0.214 "kg" = 214 "g" $

Với tổn hao ma sát khoảng 20~% ở thanh trượt, khối lượng giữ được là khoảng *171~g*, gấp 3.4 lần yêu cầu 50~g.

=== Độ bền của chi tiết in

Ứng suất trong bốn chi tiết thuộc cẳng tay, cổ tay và giá camera được phân tích bằng SolidWorks [11] (@fig:fea-links). Hệ số an toàn là tỉ số giữa giới hạn bền của vật liệu và ứng suất lớn nhất.

#figure(
  {
    let a(ten, tep) = align(center)[#image("../../cad/img/" + tep, width: 100%) #text(9.5pt, ten)]
    grid(columns: (1fr, 1fr, 1fr, 1fr), column-gutter: 5pt,
      a([Cẳng tay], "fea_04_forearm.png"),
      a([Cổ tay], "fea_05_wrist_pitch.png"),
      a([Đế gắn tay kẹp], "fea_06_wrist_roll.png"),
      a([Tay đỡ điện thoại], "fea_a03s_cradle_boom.png"))
  },
  caption: [Phân bố ứng suất trong các chi tiết khi chịu tải. Màu đỏ ứng với ứng suất lớn nhất, màu xanh dương ứng với ứng suất nhỏ nhất],
) <fig:fea-links>

#figure(
  table(
    columns: (1.3fr, 1.5fr, 1.1fr, 1fr),
    align: (left, left, center, center),
    table.header[*Chi tiết*][*Tải đặt vào*][*Ứng suất lớn nhất*][*Hệ số an toàn*],
    [Cẳng tay], [10~N (khoảng 1~kg)], [4.9~MPa], [10],
    [Cổ tay], [10~N], [2.7~MPa], [18],
    [Đế gắn tay kẹp], [10~N], [0.03~MPa], [trên 1000],
    [Tay đỡ điện thoại], [2.5~N (điện thoại 196~g)], [7.8~MPa], [6.4],
  ),
  caption: [Kết quả kiểm nghiệm bền, so với giới hạn 50~MPa của nhựa PETG đặc],
) <tab:fea>

Phép phân tích giả thiết vật liệu đặc, trong khi độ bền của chi tiết in thực tế chỉ đạt khoảng 40–60~%. Khi xét đến yếu tố này, hệ số an toàn vẫn lớn hơn 2.5 ở mọi chi tiết đã phân tích. Cánh tay trên chưa được kiểm nghiệm bền.

== Thiết kế mạch điện

@fig:so-do-mach trình bày sơ đồ nối dây. Mạch PCA9685 được cắm chồng lên Arduino Uno R3 [6] và cấp tín hiệu cho sáu servo. Mỗi servo có ba dây và được nối với một cổng riêng, lần lượt từ cổng 0 (J1) đến cổng 5 (J6).

Hệ thống dùng *hai nguồn độc lập*:

- *Nguồn 6~V, từ 5~A trở lên, cấp riêng cho servo.* Trong trường hợp hai servo lớn cùng nâng tải (1.8~A mỗi servo), hai servo lớn giữ vị trí (0.4~A mỗi servo) và hai servo nhỏ hoạt động (tổng 0.6~A), dòng điện ước tính là $2 times 1.8 + 2 times 0.4 + 0.6 = 5$ A. Nguồn 8–10~A được khuyến nghị để có dự trữ khi nhiều servo khởi động đồng thời.
- *Nguồn 5~V từ cổng USB cấp cho Arduino.* Việc tách nguồn giúp Arduino không bị khởi động lại khi servo tiêu thụ dòng lớn gây sụt áp.

#figure(
  image("../assets/so-do-noi-day.jpg", width: 100%),
  caption: [Sơ đồ nối dây của cả hệ thống. Ảnh bộ nguồn chỉ để minh hoạ. Nguồn ảnh linh kiện: Adafruit, The Pi Hut và Nshop],
) <fig:so-do-mach>

#photo-figure(
  grid(
    columns: (1fr, 1fr),
    column-gutter: 10pt,
    align: horizon,
    photo-box(
      img-content: if photo-config.full-arm.enabled { image("../assets/photos/" + photo-config.full-arm.filename, height: 9cm) },
      enabled: photo-config.full-arm.enabled,
      filename: photo-config.full-arm.filename,
      hint: photo-config.full-arm.hint,
      height: 3.6cm,
      width: 100%,
    ),
    photo-box(
      img-content: if photo-config.electronics-base.enabled { image("../assets/photos/" + photo-config.electronics-base.filename, width: 100%) },
      enabled: photo-config.electronics-base.enabled,
      filename: photo-config.electronics-base.filename,
      hint: photo-config.electronics-base.hint,
      height: 3.6cm,
      width: 100%,
    ),
  ),
  caption: [Ảnh thật: (trái) toàn cảnh cánh tay; (phải) mạch PCA9685 cắm chồng lên Arduino Uno (đã tách nền)],
) <fig:photo-arm-elec>

== Camera và giao diện điều khiển

*Camera* là điện thoại Samsung Galaxy A03s được đặt trên giá in 3D và quan sát mặt bàn từ phía trên. Giá đỡ được bố trí đối diện cánh tay để không cản trở chuyển động.

*Trang web điều khiển* là giao diện thao tác chính của người dùng (@fig:photo-ext). Trang web kết nối với Arduino qua cáp USB và cung cấp nút dừng khẩn cấp, chế độ điều khiển từng khớp và chế độ gắp – thả tự động bằng camera (Mục 4.7).

#photo-figure(
  grid(columns: (auto, auto), column-gutter: 14pt, align: center + horizon,
    image("../assets/web-dieu-khien-khop.png", height: 8.6cm),
    photo-box(
      img-content: if photo-config.minimodel-or-web.enabled { image("../assets/photos/" + photo-config.minimodel-or-web.filename, width: 8.4cm) },
      enabled: photo-config.minimodel-or-web.enabled,
      filename: photo-config.minimodel-or-web.filename,
      hint: photo-config.minimodel-or-web.hint,
      height: 4.3cm,
    )),
  caption: [Trang web điều khiển. Trái: thẻ điều khiển từng khớp và nút dừng. Phải: hình ảnh camera khi vận hành; chương trình đã nhận dạng năm ô của khuôn và xác định ô trứng đã có vật. Các dấu cộng là điểm hiệu chỉnh camera],
) <fig:photo-ext>

Ngoài ra, nhóm thiết kế hai phương thức điều khiển thủ công: tay cầm Xbox và mô hình thu nhỏ gắn sáu biến trở. Khi người dùng xoay mô hình thu nhỏ, cánh tay robot chuyển động theo (@fig:mini-hinh).

#figure(
  image("../assets/mo-hinh-thu-nho.png", height: 6.5cm),
  caption: [Mô hình điều khiển thu nhỏ, dựng từ bản thiết kế 3D. Mỗi khớp có một biến trở để đo góc],
) <fig:mini-hinh>
