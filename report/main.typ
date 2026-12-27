// Báo cáo môn học Các cơ cấu chấp hành Robot — lớp học phần 2627I_ELT3240_1.
// Biên dịch:  typst compile --root . report/main.typ report/main.pdf
// Sinh hình vector:  python report/figures.py
// Đặt draft: false để xuất bản nộp chính thức.

#import "uet.typ": *

#show: report.with(draft: false)

#cover(
  course: "Các cơ cấu chấp hành Robot",
  title: "Thiết kế và chế tạo cánh tay robot năm bậc tự do tích hợp tay kẹp đa năng cho bài toán gắp – thả phân loại vật thể",
  supervisors: ("TS. Nguyễn Quang Định", "KS. Mai Hoàng Tùng"),
  students: ("Nguyễn Thanh Thế – 24022911", "Phạm Quốc Hưng – 24022877"),
  class: "K69E-RE1",
  course-class: "2627I_ELT3240_1",
  place-year: "Hà Nội – 2026",
)

#front-page("Tóm tắt")[
  *Bài toán.* Đề tài thiết kế và chế tạo một cánh tay robot để bàn có khả năng tự gắp năm vật có hình dạng khác nhau (quả trứng, khối tam giác, lục giác, vuông và trụ) và đặt mỗi vật vào đúng ô tương ứng trên khuôn.

  *Phương pháp.* Cánh tay gồm năm khớp quay và một tay kẹp, dẫn động bằng sáu servo, thân in 3D bằng nhựa PETG. Một điện thoại đặt phía trên bàn làm camera. Máy tính xử lý hình ảnh để xác định vị trí vật và ô, tính góc các khớp rồi gửi lệnh tới Arduino để điều khiển servo.

  *Kết quả.* @tab:tom-tat trình bày các kết quả chính, phân biệt rõ kết quả thực nghiệm với kết quả tính toán và mô phỏng.

  #figure(
    table(
      columns: (1.35fr, 0.95fr, 1.75fr, 0.95fr),
      align: (left, center, left, center),
      table.header[*Nội dung*][*Yêu cầu*][*Kết quả*][*Cơ sở*],
      [Số khớp], [≥ 4 và tay kẹp], [5 khớp và tay kẹp], [Thực tế],
      [Tầm với khi duỗi ngang], [≥ 200~mm], [335~mm], [Thực nghiệm],
      [Khối lượng vật giữ được], [≥ 50~g], [Giữ được vật 68~g trong 10~giây khi duỗi ngang], [Thực nghiệm],
      [Đưa cả năm vật vào khuôn mới], [Đúng ô], [30/30 lượt khi không có sai lệch; 28/30 lượt khi sai lệch khoảng 1~mm và 2°], [Mô phỏng],
      [Gắp – thả từng vật, khuôn mới], [Đúng ô], [Cả năm vật đều đã vào đúng ô ít nhất một lần], [Thực nghiệm],
      [Gắp – thả liên tục năm vật, khuôn mới], [Năm vật], [Lượt tốt nhất đạt 3/5 vật (hai lượt: 1/5 và 3/5)], [Thực nghiệm],
      [Thời gian mỗi vật], [≤ 15~giây], [Trung bình khoảng 60~giây], [Thực nghiệm],
    ),
    caption: [Kết quả chính của đề tài],
  ) <tab:tom-tat>

  *Hướng phát triển.* Cần nâng độ tin cậy của bước gắp để đạt đủ năm vật trong một lượt, đồng thời giảm sai số định vị của camera (hiện là 3.3~mm) và thời gian xử lý mỗi vật.

  #v(0.3em)
  *Từ khoá:* cánh tay robot, servo, động học nghịch, tay kẹp, in 3D, camera, mô phỏng.

  #v(0.3em)
  #[
    #set par(first-line-indent: 0pt, justify: false)
    #table(
      columns: (1fr, 1.75fr),
      stroke: 0.5pt + black,
      align: (left, left),
      table.header[*Demo trực tuyến*][*Địa chỉ* (mở bằng Chrome hoặc Edge, không cần đăng nhập)],
      [Điều khiển và mô phỏng cánh tay], [#link("https://open-arm-control.vercel.app")[open-arm-control.vercel.app]],
      [Hướng dẫn lắp ráp 3D], [#link("https://open-arm-manual.vercel.app")[open-arm-manual.vercel.app]],
      [Mã nguồn và bản thiết kế], [#link("https://github.com/nguyenthanhthe/open-arm-5dof")[github.com/nguyenthanhthe/open-arm-5dof]],
    )
  ]
]

#front-page("Lời cảm ơn và phân công công việc")[
  Nhóm xin bày tỏ lòng biết ơn chân thành tới TS. Nguyễn Quang Định và KS. Mai Hoàng Tùng đã tận tình hướng dẫn, góp ý về kết cấu cơ khí, lựa chọn cơ cấu chấp hành và phương pháp kiểm thử trong suốt quá trình thực hiện học phần *Các cơ cấu chấp hành Robot*.

  Tay kẹp dựa trên thiết kế mã nguồn mở của *Techniccontroller* (giấy phép MIT) [8]. Các phần còn lại do nhóm tự thiết kế và thực hiện.

  #v(0.5cm)
  #align(center, text(weight: "bold")[BẢNG PHÂN CÔNG NHIỆM VỤ THÀNH VIÊN (TỶ LỆ 50/50)])
  #v(0.25cm)
  #set par(first-line-indent: 0pt, justify: false)
  #table(
    columns: (1.5fr, 2.8fr, 0.7fr),
    align: (left, left, center),
    table.header[*Thành viên*][*Nhiệm vụ phụ trách chính*][*Tỷ lệ*],
    [Nguyễn Thanh Thế \ (MSSV: 24022911)],
    [
      – Thiết kế CAD tham số OCP và lắp ráp SolidWorks 2026 (`01..10b`, giá đỡ A03s). \
      – Kiểm tra va chạm B-Rep, định tuyến dây và phân tích bền FEA. \
      – Xây dựng động học thuận/nghịch, quỹ đạo bậc năm trên MATLAB. \
      – Lập trình firmware Arduino Uno/PCA9685 v3, bộ kiểm thử 60 trường hợp, mô phỏng MuJoCo và giao diện trang web điều khiển.
    ],
    [50%],
    [Phạm Quốc Hưng \ (MSSV: 24022877)],
    [
      – In 3D toàn bộ chi tiết bằng nhựa PETG, không dùng vật liệu đỡ, và in dưỡng thử khe hở J5. \
      – Lắp ráp cơ khí, doa lỗ cần servo J5 và đi dây ở mặt sau cánh tay. \
      – Thi công mạch điện, đấu nguồn 6~V độc lập và lắp mô hình điều khiển thu nhỏ (sáu biến trở WH148 và mạch CD74HC4067; chưa chạy thử). \
      – Phát triển chế độ gắp – thả tự động bằng camera trên trang web điều khiển (hiệu chỉnh, nhận dạng vật và ô, kiểm tra sau khi thả). \
      – Hiệu chỉnh xung chuẩn từng servo, bố trí bàn thử nghiệm và đo số liệu kiểm thử với năm vật.
    ],
    [50%],
  )
]

#pagebreak(weak: true)
#outline(title: [Mục lục], depth: 3, indent: auto)

#front-page("Danh mục hình")[
  #outline(title: none, target: figure.where(kind: image))
]

#front-page("Danh mục bảng")[
  #outline(title: none, target: figure.where(kind: table))
]

#front-page("Ký hiệu và từ viết tắt")[
  #abbreviations(
    ("J1 … J6", "", "Sáu trục của robot: đế, vai, khuỷu, cổ tay, xoay bàn tay, kẹp (xem Hình 3.1)."),
    ("Servo", "", "Động cơ có sẵn hộp số và mạch tự giữ góc."),
    ("Khe hở", "", "Khoảng cách giữa vật và thành ô ở mỗi bên."),
    ("Khuôn cũ", "", "Khuôn năm ô, khe hở 0.55 mm (ô trứng 2 mm), miệng thẳng."),
    ("Khuôn mới", "", "Khuôn năm ô, khe hở 1 mm (ô trứng 2.5 mm), có miệng vát."),
    ("Mô-men kẹt", "", "Mô-men lớn nhất của servo, đạt được khi trục bị giữ đứng yên."),
    ("Động học thuận", "", "Tính vị trí đầu kẹp từ góc các khớp."),
    ("Động học nghịch", "", "Tính góc các khớp từ vị trí đầu kẹp mong muốn."),
    ("D-H", "Denavit–Hartenberg", "Quy ước mô tả vị trí giữa hai khâu liên tiếp bằng bốn thông số."),
    ("PCA9685", "", "Mạch tạo xung điều khiển cho nhiều servo."),
    ("PETG", "", "Loại nhựa in 3D dùng cho thân cánh tay."),
    ("STL", "", "Định dạng tệp dùng cho máy in 3D."),
    ("MuJoCo", "", "Phần mềm mô phỏng có trọng lực, ma sát và va chạm."),
    ("ADB", "Android Debug Bridge", "Công cụ giao tiếp với điện thoại Android qua USB hoặc Wi-Fi."),
    ("scrcpy", "", "Công cụ lấy luồng hình/camera từ thiết bị Android không cần cài app."),
    ("MJPEG", "Motion JPEG", "Luồng video gồm chuỗi ảnh JPEG liên tiếp truyền qua HTTP."),
    ("CLAHE", "", "Kỹ thuật cân bằng tương phản cục bộ trên vùng ảnh nhỏ."),
    ("Web Serial", "", "Giao diện lập trình giúp trình duyệt giao tiếp cổng nối tiếp USB."),
    ("kgf·cm", "", "Đơn vị mô-men: lực 1 kgf đặt cách trục 1 cm, bằng 0.098 N·m."),
    ($q_1 dots.h q_5$, "", "Góc của năm khớp quay; bằng 0 khi cánh tay đứng thẳng."),
    ($phi$, "", [Góc nghiêng của bàn tay; $180 degree$ là hướng thẳng xuống.]),
    ($r, Y$, "", "Độ vươn và độ cao của đầu kẹp."),
    ($e$, "", "Độ lệch sang bên của bàn tay so với cánh tay (−17.9 mm)."),
    ($tau, mu$, "", "Mô-men; hệ số ma sát."),
  )
  #v(0.4em)
  #text(10.5pt)[Báo cáo dùng dấu chấm cho phần thập phân, ví dụ 1.5~mm.]
]

#show: main-matter

#include "chapters/1-gioi-thieu.typ"
#include "chapters/2-co-so-ly-thuyet.typ"
#include "chapters/3-thiet-ke-he-thong.typ"
#include "chapters/4-thuat-toan-dieu-khien.typ"
#include "chapters/5-kiem-thu-danh-gia.typ"

= Kết luận

== Kết quả đạt được

Nhóm đã hoàn thành một cánh tay robot năm khớp có tay kẹp, bao gồm thiết kế cơ khí, chế tạo bằng in 3D, mạch điện và chương trình điều khiển. Robot đã tự định vị vật bằng camera; cả năm vật đều đã được đặt vào đúng ô khi thử riêng, và lượt chạy liên tục tốt nhất đạt 3/5 vật. @tab:doi-chieu-ket-luan đối chiếu với yêu cầu của đề bài.

#figure(
  table(
    columns: (0.95fr, 0.9fr, 2.5fr, 1.05fr),
    align: (left, center, left, center),
    table.header[*Yêu cầu*][*Mục tiêu*][*Kết quả*][*Đánh giá*],
    [Số khớp], [≥ 4 và tay kẹp], [5 khớp và tay kẹp], [*Đạt*],
    [Tầm với], [≥ 200~mm], [Đo được 335~mm khi duỗi ngang; tính toán 204~mm khi hướng xuống], [*Đạt*],
    [Tải trọng], [≥ 50~g], [Giữ được vật 68~g trong 10~giây khi duỗi ngang], [*Đạt*],
    [Độ lặp lại], [≤ 3~mm], [Chưa đo trên robot thực tế], [Chưa đánh giá],
    [Gắp và thả đúng ô], [Năm vật], [Thử riêng: cả năm vật đều đã vào đúng ô. Chạy liên tục: 1/5 và 3/5 vật], [*Đạt một phần*],
    [Thời gian mỗi vật], [≤ 15~giây], [Tính toán 8.8~giây; thực nghiệm trung bình khoảng 60~giây], [*Chưa đạt*],
  ),
  caption: [Đối chiếu kết quả với yêu cầu của đề bài],
) <tab:doi-chieu-ket-luan>

== Hạn chế và hướng khắc phục

@tab:han-che tổng hợp các hạn chế chính, nguyên nhân và hướng khắc phục.

#figure(
  table(
    columns: (1.1fr, 1.7fr, 1.7fr),
    align: left,
    table.header[*Hạn chế*][*Nguyên nhân*][*Hướng khắc phục*],
    [Chưa đặt đủ năm vật trong một lượt], [Khối vuông và khối trụ bị đổ hoặc tuột khi gắp; nhiều khả năng do tâm kẹp lệch], [Hiệu chỉnh camera ở đúng góc cổ tay khi gắp; đã sửa chương trình, chưa kiểm chứng],
    [Tay kẹp có lúc đáp ứng trễ], [Chưa xác định; có thể do dây nối, servo nóng hoặc ma sát ở phần trượt], [Kiểm tra dây và servo; làm trơn phần trượt],
    [Thời gian xử lý dài, khoảng 60~giây mỗi vật], [Cánh tay nâng cao, hạ chậm và dừng để camera kiểm tra], [Rút ngắn quỹ đạo, giảm số lần dừng],
    [Không phát hiện được khớp bị kẹt hoặc võng], [Servo không phản hồi góc thực tế], [Thay servo ở vai, khuỷu và cổ tay bằng loại có phản hồi góc],
    [Dự trữ mô-men ở khớp vai thấp], [Mô-men tải bằng 77~% mô-men kẹt khi duỗi ngang với vật 50~g], [Duy trì chế độ in rỗng; dùng servo có mô-men lớn hơn nếu cần tăng tải],
    [Mô hình điều khiển thu nhỏ chưa chạy thử], [Mới lắp xong phần cứng], [Kiểm tra mạch và từng biến trở, sau đó chạy thử với cánh tay thật],
    [Số liệu thực nghiệm còn ít], [Mới có hai lượt chạy liên tục cả năm vật; chưa đo độ lặp lại], [Thực hiện đủ 10 lượt cho mỗi vật và đo độ lặp lại],
  ),
  caption: [Hạn chế, nguyên nhân và hướng khắc phục],
) <tab:han-che>

== Bài học kinh nghiệm

+ *Cần phân tích sai số trước khi thiết kế khuôn.* Khe hở của khuôn cũ nhỏ hơn nhiều so với sai số của cánh tay nên khuôn phải được thiết kế lại; với khuôn mới, mọi vật được kẹp chắc ở lượt 2 đều vào đúng ô.
+ *Kết quả mô phỏng không thay thế được thực nghiệm.* Mô phỏng lý tưởng bỏ qua độ rơ, độ võng và sai số camera; cần bổ sung sai lệch để sát thực tế hơn.
+ *Cần hiệu chỉnh ở đúng tư thế làm việc.* Camera được hiệu chỉnh khi cổ tay ở góc khác với lúc gắp nên tâm kẹp bị lệch, dù sai số hiệu chỉnh tính ra vẫn nhỏ.
+ *Cần dành khoảng an toàn ở cuối hành trình khớp.* Khớp J5 bị kẹt gần cữ chặn và làm đổ khối trụ; chương trình hiện đã giới hạn góc quay để tránh vùng này.

#heading(numbering: none)[Tài liệu tham khảo]
#{
  set par(first-line-indent: 0pt, justify: false, leading: 0.52em)
  set enum(numbering: "[1]", indent: 0pt, body-indent: 0.6em)
  [
    + J. J. Craig, _Introduction to Robotics: Mechanics and Control_, 4th ed., Pearson, 2018.
    + M. W. Spong, S. Hutchinson, M. Vidyasagar, _Robot Modeling and Control_, 2nd ed., Wiley, 2020.
    + TowerPro, _MG996R High Torque Metal Gear Dual Ball Bearing Servo_, Bảng thông số kỹ thuật (truy cập 10/2026).
    + TowerPro, _MG90S Micro Servo_, Bảng thông số kỹ thuật (truy cập 10/2026).
    + NXP Semiconductors, _PCA9685: 16-channel, 12-bit PWM Fm+ I2C-bus LED controller_, Rev. 4, 2015.
    + Arduino, _Arduino UNO R3 Product Reference Manual_, 2023.
    + Adafruit Industries, _Adafruit PWM Servo Driver Library_, https://github.com/adafruit/Adafruit-PWM-Servo-Driver-Library (truy cập 10/2026).
    + Techniccontroller, _Parallel Gripper (Rack and Pinion) CAD Design_, 2024, giấy phép MIT (`cad/vendor/techniccontroller/license.txt`).
    + E. Todorov, T. Erez, Y. Tassa, "MuJoCo: A physics engine for model-based control," _IEEE/RSJ IROS_, 2012, pp. 5026–5033.
    + OpenCASCADE Technology (OCCT), _OCCT Documentation_, https://dev.opencascade.org/doc (truy cập 11/2026).
    + Dassault Systèmes, _SolidWorks 2026 Documentation & Simulation Static FEA Guide_, 2026.
    + R. Hartley, A. Zisserman, _Multiple View Geometry in Computer Vision_, 2nd ed., Cambridge University Press, 2004.
    + A. S. Morgan, B. Wen, J. Liang, A. Boularias, A. M. Dollar, K. Bekris, "Vision-driven Compliant Manipulation for Reliable, High-Precision Assembly Tasks," arXiv:2106.14070, 2021.
    + Genymobile, _scrcpy: Display and control your Android device (Camera source documentation)_, #link("https://github.com/Genymobile/scrcpy")[github.com/Genymobile/scrcpy] (truy cập 12/2026).
    + W3C WICG, _Web Serial API_, #link("https://wicg.github.io/serial/")[wicg.github.io/serial] (truy cập 12/2026).
    + Three.js Authors, _Three.js Documentation (GLTFLoader & OrbitControls)_, #link("https://threejs.org/docs/")[threejs.org/docs] (truy cập 12/2026).
    + Kelton Serra (Build Some Stuff), _Arduino Robot Arm and Controller v2 (R.A.D.)_, Printables, 2026, giấy phép CC BY-NC-ND 4.0.
  ]
  v(0.6em)
  text(11pt)[*Nguồn ảnh linh kiện* (@fig:hai-servo và @fig:so-do-mach, đã cắt nền). Mạch PCA9685 và Arduino Uno: Adafruit (#link("https://learn.adafruit.com/adafruit-16-channel-pwm-slash-servo-shield")[learn.adafruit.com], #link("https://www.flickr.com/photos/35434449@N08/8964038944")[Flickr], giấy phép CC BY-NC-SA 2.0). Servo MG996R và bộ nguồn minh hoạ: #link("https://thepihut.com/products/towerpro-servo-motor-mg996r-metal-gear-180")[The Pi Hut]. Servo MG90S: #link("https://nshopvn.com/product/servo-mg90s-banh-rang-kim-loai-360-do/")[Nshop].]
}

#appendix-section("A", "Danh mục tệp in và vít lắp ghép")[
  Phụ lục này liệt kê các tệp in 3D và loại vít dùng để chế tạo lại cánh tay. Các tệp nằm trong thư mục `cad/stl/` và đã được đặt đúng chiều in.

  *Cài đặt máy in:* nhựa PETG, đầu phun 0.4~mm, lớp 0.2~mm (riêng bánh răng 0.12–0.16~mm), 4 lớp vỏ, in rỗng 30–40~%, không dùng vật liệu đỡ, bàn in từ 220 × 220~mm. Cả bộ cần khoảng 731~g nhựa. Cột cuối của @tab:phu-luc-stl là diện tích mặt úp nghiêng quá 45°; phần này nhỏ nên máy in vẫn tự đắp được.

  #show figure.where(kind: table): set block(breakable: true)
  #figure(
    table(
      columns: (2.0fr, 0.35fr, 0.7fr, 1.35fr, 0.65fr),
      align: (left, center, right, center, right),
      table.header[*Tên tệp STL*][*SL*][*V (cm³)*][*Kích thước X×Y×Z (mm)*][*Úp >45°*],
      [`01_base_tower.stl`], [1], [141.76], [135.7 × 130.1 × 83.0], [72~mm²],
      [`01_base_deck.stl`], [1], [28.31], [101.0 × 101.0 × 8.0], [0~mm²],
      [`01_base_leg.stl` (chưa lắp)], [4], [32.47], [171.9 × 36.0 × 30.0], [577~mm²],
      [`02_turret_joint1.stl`], [1], [117.49], [108.0 × 108.0 × 85.0], [1023~mm²],
      [`03_upper_arm_joint2.stl`], [1], [132.27], [64.0 × 177.5 × 34.0], [282~mm²],
      [`04_forearm_joint3.stl`], [1], [59.70], [64.0 × 124.5 × 34.0], [244~mm²],
      [`05b_j4_bushing.stl`], [1], [0.44], [13.0 × 13.0 × 6.1], [0~mm²],
      [`05_wrist_pitch_joint4.stl`], [1], [37.20], [41.7 × 64.9 × 72.6], [247~mm²],
      [`06_wrist_roll_adapter.stl`], [1], [13.19], [56.0 × 38.0 × 18.0], [0~mm²],
      [`06_collar_ring_3230.stl` *(dưỡng)*], [1], [1.89], [38.0 × 38.0 × 6.0], [0~mm²],
      [`06_collar_ring_3240.stl` *(dưỡng)*], [1], [1.86], [38.0 × 38.0 × 6.0], [0~mm²],
      [`06_collar_ring_3250.stl` *(dưỡng)*], [1], [1.83], [38.0 × 38.0 × 6.0], [0~mm²],
      [`07_tc_base_plate.stl`], [1], [31.70], [55.0 × 34.0 × 24.3], [41~mm²],
      [`08_tc_rail_base.stl`], [1], [15.64], [60.0 × 40.0 × 13.5], [201~mm²],
      [`09_tc_spur_gear.stl` *(chính)*], [1], [0.82], [18.2 × 18.2 × 5.2], [0~mm²],
      [`09_tc_spur_gear_spline0.10.stl`], [1], [0.82], [18.2 × 18.2 × 5.2], [0~mm²],
      [`09_tc_spur_gear_broach480.stl`], [1], [0.82], [18.2 × 18.2 × 5.2], [0~mm²],
      [`10_tc_finger_a.stl`], [1], [3.71], [36.7 × 25.8 × 39.2], [139~mm²],
      [`10_tc_finger_b.stl`], [1], [3.71], [36.7 × 25.8 × 39.2], [139~mm²],
      [`a03s_stand_base.stl`], [1], [130.11], [158.5 × 194.5 × 68.0], [303~mm²],
      [`a03s_stand_mast_low.stl`], [1], [91.13], [32.0 × 209.0 × 28.0], [0~mm²],
      [`a03s_stand_mast_high.stl`], [1], [91.13], [32.0 × 209.0 × 28.0], [0~mm²],
      [`a03s_stand_cradle_boom.stl`], [1], [116.56], [171.4 × 190.8 × 44.1], [6~mm²],
    ),
    caption: [Các tệp in của cánh tay, tay kẹp và giá camera],
  ) <tab:phu-luc-stl>

  #figure(
    table(
      columns: (1.75fr, 0.7fr, 1.35fr, 1.9fr),
      align: (left, right, center, left),
      table.header[*Tên tệp STL*][*V (cm³)*][*Kích thước X×Y×Z (mm)*][*Công dụng*],
      [`block_egg_flat_bottom.stl`], [2.75], [32.0 × 32.0 × 36.6], [Trứng rỗng, đáy phẳng],
      [`block_triangle.stl`], [10.48], [22.0 × 19.0 × 50.0], [Lăng trụ tam giác đều],
      [`block_hexagon.stl`], [17.63], [23.3 × 20.2 × 50.0], [Khối lục giác đều],
      [`block_square.stl`], [23.11], [21.5 × 21.5 × 50.0], [Khối vuông],
      [`block_cylinder.stl`], [18.14], [21.5 × 21.5 × 50.0], [Khối trụ `Ø21.5 mm`],
      [`shape_sorter_tray.stl`], [210.59], [220.0 × 52.0 × 22.0], [*Khuôn cũ*, ô rộng hơn vật 0.55~mm mỗi bên],
      [`khuon_1_dau.stl`], [223.18], [220.0 × 52.0 × 22.0], [Khuôn để sẵn vật trước khi gắp],
      [`khuon_2_dich.stl`], [206.44], [220.0 × 52.0 × 22.0], [*Khuôn mới*, ô rộng hơn vật 1~mm mỗi bên, miệng vát],
    ),
    caption: [Các tệp in của vật thử và khuôn],
  ) <tab:stl-vat-thu>

  #show figure.where(kind: table): set block(breakable: false)
  #figure(
    table(
      columns: (1.2fr, 0.45fr, 2.35fr, 0.9fr),
      align: (left, center, left, center),
      table.header[*Loại vít*][*SL*][*Vị trí lắp đặt*][*Ăn ren (mm)*],
      [`M4 × 12` tự taro], [16], [Tai 4 servo MG996R (J1, J2, J3, J4 — 4 vít mỗi servo)], [8.00 – 9.60],
      [`M4 × 12` tự taro], [3], [Trục phụ má B đối xứng của J2, J3 và J4 (qua bạc `05b`)], [5.90 – 6.70],
      [`M4 × 12` tự taro], [8], [4 chân `01_base_leg` bắt vào lưỡi ngàm tháp (bản đang dùng không lắp)], [6.00],
      [`M4 × 12` tự taro], [4], [Sàn đỡ `01_base_deck` bắt lên 4 cột trong tháp], [8.00],
      [`M4 × 12` tự taro], [8], [4 vít bích `06` → đáy `07` + 4 vít ray `08` → đỉnh `07`], [7.50 – 10.60],
      [`M4 × 12` tự taro], [6], [3 khớp nối bậc giá đỡ A03s v2 (lỗ mồi mù `Ø3.40`, 0 đai ốc)\*], [7.40],
      [`M3 × 6`], [15], [Đĩa horn nhôm 25T: 3 (J1) + 4 (J2) + 4 (J3) + 4 (J4)], [1.89 (nhôm)],
      [`M3 × 6` tự taro], [2], [Cố định bo Arduino Uno R3 lên 2 trụ xa cổng USB], [4.35],
      [`M2 × 6` tự taro], [4], [2 tai MG90S J5 (`05`) + 2 tai MG90S J6 (`07`)], [3.30],
      [`M1.7 × 5` horn], [4], [4 cánh horn nhựa J5 (doa `Ø1.8`) vào lỗ mồi `Ø1.40` trên `06`], [2.70],
    ),
    caption: [Loại vít và vị trí lắp (chưa kể vít giữa trục đi kèm servo)],
  ) <tab:phu-luc-vit>
  #text(9.5pt, style: "italic")[(\*) Một bản thiết kế trước dùng vít M4×16 kèm đai ốc ở chỗ này. Khi lắp, xem lỗ trên chi tiết là lỗ kín (dùng vít tự ren) hay lỗ xuyên.]
]

#appendix-section("B", "Bản vẽ chi tiết")[
  Phụ lục này là bản vẽ của hai chi tiết chính nối với khớp vai. Hình tách rời của cả cánh tay nằm ở @fig:hinh-bung.

  #figure(
    image("../cad/drawings/OA-02.png", width: 82%),
    caption: [Bản vẽ bàn xoay (số 6 trong hình tách rời)],
  ) <fig:phu-luc-oa02>
  #figure(
    image("../cad/drawings/OA-03.png", width: 82%),
    caption: [Bản vẽ cánh tay trên (số 9 trong hình tách rời)],
  ) <fig:phu-luc-oa03>
]

#appendix-section("C", "Chương trình MATLAB tính động học")[
  Đoạn mã dưới đây thực hiện các công thức ở Mục 4.1 và 4.2, trích từ tệp `matlab/open_arm_5dof_kinematics.m`. Hàm `fk` giải bài toán động học thuận, hàm `ik` giải bài toán động học nghịch. Giới hạn khớp trong đoạn mã là của mô hình 3D; giới hạn áp dụng trên robot thực tế được cho ở @tab:gioi-han-khop.

```matlab
function P = params()
    P.H = 128.0; P.L1 = 120.0; P.L2 = 87.0; P.L3 = 35.5; P.LG = 92.05;
    P.L34 = P.L3 + P.LG;   % 127.55 mm (J4 -> tam dau ngon)
    P.e = -17.9;           % do lech truc xoay J5 theo Z
    P.qmin = deg2rad([-90 -30 -135 -90 -90]);
    P.qmax = deg2rad([ 90  90   45  90  90]);
    P.wmax = deg2rad(67.5);
end

function [p, pts] = fk(q)
    P = params();
    a2 = q(2); a3 = q(2) + q(3); a4 = q(2) + q(3) + q(4);
    J2 = [0, P.H];
    J3 = J2 + P.L1 * [sin(a2), cos(a2)];
    J4 = J3 + P.L2 * [sin(a3), cos(a3)];
    TP = J4 + P.L34 * [sin(a4), cos(a4)];
    rh = [0 0; J2; J3; J4; TP];
    pts = zeros(5, 3);
    for k = 1:5
        zt = P.e * (k == 5);
        pts(k, :) = rotY(q(1)) * [-rh(k, 1); rh(k, 2); zt];
    end
    p = pts(end, :);
end

function [q, ok, info] = ik(p, phi, roll)
    P = params();
    rho = hypot(p(1), p(3)); psi = atan2(p(3), -p(1));
    if rho < abs(P.e), q = nan(1,5); ok = false; info = 'qua gan truc de'; return; end
    br = [psi - asin(P.e / rho),       sqrt(rho^2 - P.e^2);
          psi - pi + asin(P.e / rho), -sqrt(rho^2 - P.e^2)];
    best = []; info = 'ngoai tam voi';
    for b = 1:2
        q1 = wrapToPiLocal(br(b, 1)); r = br(b, 2);
        u = r - P.L34 * sin(phi); v = p(2) - P.L34 * cos(phi) - P.H;
        c3 = (u^2 + v^2 - P.L1^2 - P.L2^2) / (2 * P.L1 * P.L2);
        if abs(c3) > 1, continue; end
        info = 'vuot gioi han khop';
        for s = [1, -1]
            q3 = s * acos(c3);
            q2 = atan2(u, v) - atan2(P.L2 * sin(q3), P.L1 + P.L2 * cos(q3));
            q4 = wrapToPiLocal(phi - q2 - q3);
            qc = [q1, q2, q3, q4, roll];
            if all(qc >= P.qmin - 1e-9) && all(qc <= P.qmax + 1e-9)
                best = qc; info = 'ok'; break;
            end
        end
        if ~isempty(best), break; end
    end
    ok = ~isempty(best);
    if ok, q = best; else, q = nan(1, 5); end
end
```
]
