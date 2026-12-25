#import "../uet.typ": *
#import "../data/thuc-nghiem.typ": photo-config

= Thiết kế hệ thống

#y-chinh[
  Cánh tay có năm khớp quay và một tay kẹp, dùng sáu servo. Toàn bộ thân in 3D bằng nhựa PETG. Tính toán cho thấy khớp vai chịu nặng nhất, dùng 77 % sức của servo khi vươn ngang với vật 50 g. Tay kẹp giữ được khoảng 170 g, gấp 3.4 lần yêu cầu.
]

== Tổng quan

@fig:cac-khop chỉ ra tên và nhiệm vụ của từng khớp. Các ký hiệu J1 đến J6 trong hình được dùng thống nhất trong cả báo cáo.

#figure(
  image("../assets/cac-khop.svg", width: 80%),
  caption: [Cánh tay ở tư thế đứng thẳng và giá đỡ camera đặt đối diện],
) <fig:cac-khop>

@fig:kien-truc là đường đi của một lệnh gắp. Camera chụp mặt bàn và gửi hình về máy tính. Máy tính tìm vật, tính góc các khớp rồi gửi xuống Arduino. Arduino cùng mạch PCA9685 đổi góc thành xung để quay servo.

#figure(
  image("../assets/kien-truc-he-thong.svg", width: 100%),
  caption: [Đường đi của tín hiệu và nguồn điện trong hệ thống],
) <fig:kien-truc>

@tab:lua-chon tóm tắt ba lựa chọn lớn của thiết kế. Mỗi lựa chọn đều có mặt được và mặt mất.

#figure(
  table(
    columns: (1fr, 1fr, 1.7fr, 1.6fr),
    align: left,
    table.header[*Nhóm chọn*][*Thay vì*][*Vì sao*][*Đổi lại*],
    [Tay kẹp hai ngón], [Giác hút], [Không cần bơm, van và ống khí; giữ được cả quả trứng cong], [Cần chỗ trống hai bên vật; phải mở ngón khi thả],
    [Servo], [Động cơ bước], [Có sẵn hộp số và mạch giữ góc, nhẹ, đấu dây đơn giản], [Có độ rơ; không báo góc thật],
    [Camera nhìn từ trên], [Đặt vật ở chỗ định sẵn], [Vật và khuôn đặt đâu cũng được], [Phải hiệu chỉnh; phụ thuộc ánh sáng],
  ),
  caption: [Ba lựa chọn chính của thiết kế],
) <tab:lua-chon>

== Chọn động cơ

@tab:chon-servo so sánh các loại servo phổ biến. Khớp vai cần khoảng 8.5 kgf·cm (Mục 3.4), nên servo vai phải khoẻ hơn mức này. Khớp J5 và J6 chỉ xoay và kẹp vật nhẹ, nên dùng loại nhỏ để đầu tay nhẹ. @fig:hai-servo là hai loại được chọn.

#figure(
  table(
    columns: (1.1fr, 0.9fr, 0.7fr, 0.9fr, 1.7fr),
    align: (left, center, center, center, left),
    table.header[*Servo*][*Sức tối đa*][*Nặng*][*Giá tham khảo*][*Kết luận*],
    [*MG996R*], [11 kgf·cm], [55 g], [75 000 VNĐ], [*Chọn cho J1–J4:* đủ khoẻ, rẻ],
    [*MG90S*], [2.2 kgf·cm], [13.4 g], [45 000 VNĐ], [*Chọn cho J5, J6:* nhẹ, nên đầu tay không bị nặng],
    [SG90], [1.8 kgf·cm], [9 g], [25 000 VNĐ], [Loại: bánh răng nhựa dễ vỡ khi kẹp],
    [DS3218], [20 kgf·cm], [60 g], [280 000 VNĐ], [Loại: bốn cái đã tốn 1.12 triệu đồng],
    [STS3215], [30 kgf·cm], [55 g], [450 000 VNĐ], [Loại: có báo góc thật nhưng quá ngân sách],
  ),
  caption: [So sánh các loại servo ở điện áp 6 V [3, 4]],
) <tab:chon-servo>

#figure(
  grid(columns: (auto, auto), column-gutter: 40pt, align: center + bottom,
    [#image("../assets/linh-kien/servo-mg996r.png", height: 3.6cm) #text(10pt)[MG996R: J1, J2, J3, J4]],
    [#image("../assets/linh-kien/servo-mg90s.png", height: 2.4cm) #v(0.4cm) #text(10pt)[MG90S: J5, J6]]),
  caption: [Servo lớn MG996R và servo nhỏ MG90S. Nguồn ảnh: The Pi Hut và Nshop],
) <fig:hai-servo>

== Thiết kế cơ khí

Toàn bộ các phần của cánh tay được tách rời ở @fig:hinh-bung, xếp theo thứ tự từ đế lên đầu ngón. Các mục sau đi vào từng phần.

#figure(
  {
    image("../assets/hinh-bung.png", width: 100%)
    set text(9.5pt); set par(first-line-indent: 0pt, justify: false, leading: 0.5em)
    v(2pt)
    let ten = ("Đế", "Arduino, PCA9685", "Nắp đế", "Servo J1", "Đĩa nhôm J1", "Bàn xoay", "Servo J2", "Đĩa nhôm J2", "Cánh tay trên", "Servo J3", "Đĩa nhôm J3", "Cẳng tay", "Servo J4", "Đĩa nhôm J4", "Cổ tay", "Servo J5", "Cần servo J5", "Đế gắn tay kẹp", "Thân tay kẹp", "Servo J6", "Bánh răng", "Ray trượt", "Hai ngón kẹp")
    align(left, grid(columns: (1fr,) * 4, column-gutter: 8pt,
      ..ten.enumerate().chunks(6).map(c => stack(spacing: 5pt, ..c.map(((k, t)) => [*#(k + 1)* #h(2pt) #t])))))
  },
  caption: [Cánh tay tách rời theo thứ tự lắp (hình dựng từ mô hình 3D, không vẽ vít)],
  kind: image,
) <fig:hinh-bung>

=== Kích thước các khâu

@tab:kich-thuoc là các kích thước chính. Cộng cánh tay trên, cẳng tay và phần từ cổ tay tới đầu ngón, tay vươn ngang được khoảng *335 mm*, xa hơn mức yêu cầu 200 mm.

#figure(
  table(
    columns: (2.2fr, 0.8fr),
    align: (left, center),
    table.header[*Đoạn*][*Chiều dài*],
    [Mặt bàn tới trục vai J2], [128 mm],
    [Cánh tay trên: J2 tới J3], [120 mm],
    [Cẳng tay: J3 tới J4], [87 mm],
    [Bàn tay: J4 tới tâm vùng kẹp ở đầu ngón], [127.55 mm],
  ),
  caption: [Kích thước chính của cánh tay],
) <tab:kich-thuoc>

@tab:gioi-han-khop là góc quay cho phép của từng khớp, đo trên cánh tay đã lắp. Chương trình trên Arduino không cho servo quay quá các mức này để tránh va đập.

#figure(
  table(
    columns: (1.1fr, 0.8fr, 1.1fr, 2fr),
    align: (left, center, center, left),
    table.header[*Khớp*][*Servo*][*Góc cho phép*][*Vì sao dừng ở đó*],
    [J1 – Đế], [MG996R], [−90° đến 90°], [Hết tầm quay của servo],
    [J2 – Vai], [MG996R], [−30° đến 90°], [Ngả thêm về sau sẽ chạm đế],
    [J3 – Khuỷu], [MG996R], [−80° đến 90°], [Hết tầm quay của servo],
    [J4 – Cổ tay], [MG996R], [−85° đến 90°], [Hết tầm quay của servo],
    [J5 – Xoay], [MG90S], [−28° đến 115°], [Chạm cữ chặn; khi chạy tự động chỉ dùng tới 95°],
    [J6 – Kẹp], [MG90S], [0 đến 45 mm], [Hết hành trình của thanh trượt],
  ),
  caption: [Giới hạn của từng khớp. Góc 0° ứng với tư thế đứng thẳng ở @fig:cac-khop],
) <tab:gioi-han-khop>

=== Đế

Đế là một hộp tròn rỗng, đường kính 108 mm, cao 83 mm. Theo thiết kế, lòng đế chia hai tầng: tầng dưới đặt Arduino và mạch PCA9685, tầng trên đỡ servo J1. Cách này giấu được mạch điện và rút ngắn dây servo. Thành đế có cửa cho cáp USB và lỗ cho giắc nguồn (@fig:de).

#figure(
  image("../assets/de-ben-trong.png", width: 76%),
  caption: [Đế nhìn từ phía cửa cáp USB (trái) và nhìn xuyên qua thành đế (phải), thấy Arduino và mạch PCA9685 ở tầng dưới. Hình dựng từ mô hình thiết kế],
) <fig:de>

=== Các khớp

Ở mỗi khớp J1–J4, trục servo gắn với một đĩa nhôm, đĩa nhôm bắt vít vào khâu tiếp theo. Khâu nhựa có hốc tròn ôm khít đĩa nhôm, nên hai trục tự thẳng hàng khi lắp. @fig:khop-vai lấy khớp vai làm ví dụ. Các khớp J2, J3, J4 còn có thêm một trục đỡ ở phía đối diện servo để khâu không bị vặn.

#figure(
  image("../assets/khop-vai.png", width: 62%),
  caption: [Khớp vai J2. Trái: servo màu đen nằm trong bàn xoay, đĩa nhôm và bốn vít gắn ở trục servo. Phải: cánh tay trên (vẽ trong suốt) ôm lấy đĩa và quay cùng đĩa],
) <fig:khop-vai>

Khớp J5 xoay cả bàn tay. Một vòng trượt đường kính 32 mm đỡ bàn tay, giúp trục nhỏ của servo không phải chịu hết lực đè.

=== Tay kẹp

Servo J6 quay một bánh răng, bánh răng đẩy hai ngón trượt ngược chiều nhau (@fig:cum-kep). Hai ngón mở tối đa 45 mm, rộng hơn vật lớn nhất là quả trứng 32 mm, nên cả năm vật dùng chung một cặp ngón.

#figure(
  image("../assets/cum-kep-stl.png", width: 20%),
  caption: [Cụm cổ tay và tay kẹp. Phần màu xanh là hai ngón kẹp],
) <fig:cum-kep>

#photo-figure(
  photo-box(
    img-content: if photo-config.wrist-gripper.enabled { image("../assets/photos/" + photo-config.wrist-gripper.filename, width: 88%) },
    enabled: photo-config.wrist-gripper.enabled,
    filename: photo-config.wrist-gripper.filename,
    hint: photo-config.wrist-gripper.hint,
    height: 3.6cm,
  ),
  caption: [Ảnh thật của cụm cổ tay và tay kẹp],
) <fig:photo-wrist>

=== In 3D và lắp ráp

Các chi tiết được vẽ bằng OpenCASCADE [10] và SolidWorks [11], in bằng nhựa PETG vì nhựa này dai, ít giòn hơn PLA. Khi thiết kế, nhóm tuân theo ba quy tắc:

- *Không cần vật liệu đỡ:* các mặt nghiêng đủ dốc để máy in tự đắp lên được, nên in nhanh và không phải gỡ nhựa thừa.
- *In rỗng 30–40 %:* in đặc sẽ nặng tới mức servo vai không nâng nổi (Mục 3.4).
- *Vít tự ren:* vít bắt thẳng vào lỗ nhựa, không cần đai ốc.

Dây servo chạy trong rãnh ở mặt sau cánh tay. Nhóm đã cho mô hình chạy thử 52 tư thế trên máy tính và không thấy dây cắt qua chi tiết nào. Danh sách tệp in và vị trí từng loại vít nằm ở Phụ lục A.

== Tính toán kiểm tra

=== Servo có đủ khoẻ không?

Trường hợp nặng nhất là tay duỗi thẳng ngang và cầm vật 50 g. Lấy khớp vai làm ví dụ, @eq:static-torque chỉ còn hai phần:

- Phần tay phía ngoài vai nặng 390 g, trọng tâm cách trục vai 17.4 cm: $0.390 times 17.4 approx 6.8$ kgf·cm.
- Vật 50 g ở đầu ngón, cách trục vai 33.7 cm: $0.050 times 33.7 approx 1.7$ kgf·cm.

Cộng lại là *8.5 kgf·cm*. Khối lượng và trọng tâm lấy từ mô hình 3D, tính nhựa in rỗng nặng bằng một nửa in đặc. @fig:momen là kết quả cho cả ba khớp phải nâng.

#figure(
  image("../assets/bieu-do-momen.svg", width: 80%),
  caption: [Mô-men mỗi khớp phải chịu khi tay duỗi ngang và cầm vật 50 g. Số trong ngoặc là phần trăm so với sức tối đa của servo],
) <fig:momen>

- Khớp vai J2 nặng nhất: 8.5 kgf·cm, bằng *77 %* sức tối đa của servo. Mức này đạt mốc dưới 80 % nhưng không dư nhiều.
- Nếu in đặc, khớp vai cần tới 105 %, tức servo không nâng nổi. Đây là lý do phải in rỗng.
- Khi tay bắt đầu di chuyển, khớp vai cần thêm khoảng 1 kgf·cm. Lúc gắp vật, tay không duỗi hết nên tổng cộng vẫn chỉ khoảng 76 %.
- J1 và J5 gần như không phải nâng trọng lượng nên không đáng lo.

=== Tay kẹp giữ được vật nặng bao nhiêu?

Servo MG90S có sức tối đa 1.8 kgf·cm ở 4.8 V. Nhóm chỉ tính một nửa mức này để servo không bị nóng. Bánh răng có bán kính vòng chia 0.84 cm, hệ số ma sát giữa nhựa và nhựa lấy bằng 0.2. Theo @eq:grip-mass (mô-men tính bằng kgf·cm thì $g$ được giản ước):

$ m_"max" = (0.2 times 0.5 times 1.8) / 0.84 approx 0.214 "kg" = 214 "g" $

Thanh trượt làm mất khoảng 20 % lực, nên còn giữ được khoảng *171 g*, gấp 3.4 lần yêu cầu 50 g.

=== Chi tiết in có bị gãy không?

Nhóm dùng SolidWorks [11] để tính ứng suất trong bốn chi tiết ở phần cổ tay và giá camera (@fig:fea-links). Hệ số an toàn cho biết chi tiết chịu được gấp bao nhiêu lần tải đặt vào.

#figure(
  {
    let a(ten, tep) = align(center)[#image("../../cad/img/" + tep, width: 100%) #text(9.5pt, ten)]
    grid(columns: (1fr, 1fr, 1fr, 1fr), column-gutter: 5pt,
      a([Cẳng tay], "fea_04_forearm.png"),
      a([Cổ tay], "fea_05_wrist_pitch.png"),
      a([Đế gắn tay kẹp], "fea_06_wrist_roll.png"),
      a([Tay đỡ điện thoại], "fea_a03s_cradle_boom.png"))
  },
  caption: [Ứng suất trong các chi tiết khi chịu tải. Màu đỏ là chỗ chịu lực nhiều nhất, màu xanh dương là ít nhất],
) <fig:fea-links>

#figure(
  table(
    columns: (1.3fr, 1.5fr, 1.1fr, 1fr),
    align: (left, left, center, center),
    table.header[*Chi tiết*][*Tải đặt vào*][*Ứng suất lớn nhất*][*Hệ số an toàn*],
    [Cẳng tay], [10 N (khoảng 1 kg)], [4.9 MPa], [10],
    [Cổ tay], [10 N], [2.7 MPa], [18],
    [Đế gắn tay kẹp], [10 N], [0.03 MPa], [trên 1000],
    [Tay đỡ điện thoại], [2.5 N (điện thoại nặng 196 g)], [7.8 MPa], [6.4],
  ),
  caption: [Kết quả kiểm bền, so với giới hạn 50 MPa của nhựa PETG đặc],
) <tab:fea>

Phép tính coi nhựa là khối đặc, còn chi tiết in thật chỉ bền bằng khoảng 40–60 %. Tính cả điều đó thì hệ số an toàn vẫn trên 2.5 ở mọi chi tiết đã xét. Cánh tay trên chưa được tính bền.

== Mạch điện

@fig:so-do-mach là sơ đồ nối dây. Mạch PCA9685 cắm chồng lên Arduino Uno R3 [6] và cấp tín hiệu cho sáu servo. Mỗi servo có ba dây, cắm vào một cổng riêng: J1 vào cổng 0, lần lượt đến J6 vào cổng 5.

Mạch dùng *hai nguồn riêng*:

- *Nguồn 6 V, từ 5 A trở lên, chỉ nuôi servo.* Ước tính khi hai servo lớn cùng nâng nặng (1.8 A mỗi cái), hai servo lớn giữ yên (0.4 A mỗi cái) và hai servo nhỏ (tổng 0.6 A) thì cần $2 times 1.8 + 2 times 0.4 + 0.6 = 5$ A. Nên dùng nguồn 8–10 A để còn dư khi nhiều servo khởi động cùng lúc.
- *Nguồn 5 V từ cổng USB nuôi Arduino.* Nhờ tách riêng, khi servo kéo dòng lớn làm sụt áp thì Arduino không bị khởi động lại.

#figure(
  image("../assets/so-do-noi-day.jpg", width: 100%),
  caption: [Sơ đồ nối dây của cả hệ thống. Ảnh bộ nguồn chỉ để minh hoạ. Nguồn ảnh linh kiện: Adafruit, The Pi Hut và Nshop],
) <fig:so-do-mach>

#photo-figure(
  grid(
    columns: (1fr, 1fr),
    column-gutter: 10pt,
    photo-box(
      img-content: if photo-config.full-arm.enabled { image("../assets/photos/" + photo-config.full-arm.filename, width: 100%) },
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
  caption: [Ảnh thật: (trái) toàn cảnh cánh tay; (phải) mạch điện],
) <fig:photo-arm-elec>

== Camera và cách điều khiển

*Camera* là điện thoại Samsung Galaxy A03s đặt trên giá in 3D, nhìn từ trên cao xuống mặt bàn. Giá đứng đối diện cánh tay để không vướng đường di chuyển.

*Trang web điều khiển* là nơi người dùng thao tác chính (@fig:photo-ext). Trang nối với Arduino qua cáp USB, có nút dừng khẩn cấp, điều khiển từng khớp và chế độ tự gắp bằng camera (Mục 4.7).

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
  caption: [Trang web điều khiển. Trái: thẻ điều khiển từng khớp và nút dừng. Phải: hình camera khi chạy thật; chương trình đã tìm ra năm ô của khuôn và biết ô trứng đã có vật. Các dấu cộng là điểm dùng để hiệu chỉnh camera],
) <fig:photo-ext>

Ngoài ra, nhóm thiết kế thêm hai cách điều khiển bằng tay: dùng tay cầm Xbox, hoặc dùng một mô hình thu nhỏ gắn sáu biến trở, xoay mô hình thì cánh tay thật quay theo (@fig:mini-hinh).

#figure(
  image("../assets/mo-hinh-thu-nho.png", height: 6.5cm),
  caption: [Mô hình điều khiển thu nhỏ, dựng từ bản thiết kế 3D. Mỗi khớp có một biến trở để đo góc],
) <fig:mini-hinh>
