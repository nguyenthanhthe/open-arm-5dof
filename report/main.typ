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
  *Bài toán.* Đề tài làm một cánh tay robot để bàn, tự nhặt năm vật có hình khác nhau (quả trứng, khối tam giác, lục giác, vuông và trụ) rồi đặt mỗi vật vào đúng ô của nó trên khuôn.

  *Cách làm.* Cánh tay có năm khớp quay và một tay kẹp, chạy bằng sáu servo, thân in 3D bằng nhựa PETG. Một điện thoại đặt trên cao làm camera. Máy tính nhìn hình để tìm vật và ô, tính góc các khớp rồi gửi lệnh cho Arduino quay servo.

  *Kết quả.* @tab:tom-tat ghi các kết quả chính, tách rõ phần đã chạy thật với phần mới tính toán hoặc mô phỏng.

  #figure(
    table(
      columns: (1.35fr, 0.95fr, 1.75fr, 0.95fr),
      align: (left, center, left, center),
      table.header[*Nội dung*][*Yêu cầu*][*Kết quả*][*Dựa trên*],
      [Số khớp], [≥ 4 và tay kẹp], [5 khớp và tay kẹp], [Robot thật],
      [Tầm với khi duỗi ngang], [≥ 200 mm], [335 mm], [Tính toán],
      [Vật nặng nhất giữ được], [≥ 50 g], [Khoảng 170 g], [Tính toán],
      [Đưa cả năm vật vào khuôn mới], [Đúng ô], [30/30 lượt khi tay không lệch; 28/30 lượt khi lệch cỡ 1 mm và 2°], [Mô phỏng],
      [Tự gắp bằng camera, khuôn cũ], [Đúng ô], [Trứng vào ô 2/2 lượt; khối trụ 0/2 lượt], [Robot thật],
      [Thời gian mỗi vật], [≤ 15 giây], [58–99 giây], [Robot thật],
    ),
    caption: [Kết quả chính của đề tài],
  ) <tab:tom-tat>

  *Việc còn lại.* Khuôn mới có ô rộng hơn và miệng vát chưa được thử trên robot thật. Nhóm cũng cần giảm sai số của camera (đang là 3.3 mm) và rút ngắn thời gian cho mỗi vật.

  #v(0.3em)
  *Từ khoá:* cánh tay robot, servo, động học nghịch, tay kẹp, in 3D, camera, mô phỏng.
]

#front-page("Lời cảm ơn và phân công công việc")[
  Nhóm xin bày tỏ lòng biết ơn chân thành tới TS. Nguyễn Quang Định và KS. Mai Hoàng Tùng đã tận tình hướng dẫn, góp ý về kết cấu cơ khí, lựa chọn cơ cấu chấp hành và phương pháp kiểm thử trong suốt quá trình thực hiện học phần *Các cơ cấu chấp hành Robot*.

  Tay kẹp dựa trên thiết kế mã nguồn mở của *Techniccontroller* (giấy phép MIT) [8]. Các phần còn lại do nhóm tự làm.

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
      – Lập trình firmware Arduino Uno/PCA9685 v3, bộ unit test 60 phép thử, mô phỏng MuJoCo và giao diện Web Control.
    ],
    [50%],
    [Phạm Quốc Hưng \ (MSSV: 24022877)],
    [
      – Vận hành in 3D PETG không support toàn bộ bộ chi tiết và dưỡng thử khe hở J5. \
      – Lắp ráp cơ khí, doa lỗ horn J5 và đi dây gọn mặt sau cánh tay. \
      – Thi công mạch điện, đấu nguồn 6 V độc lập và lắp tay điều khiển mini-model 6× biến trở WH148 + CD74HC4067. \
      – Phát triển chế độ gắp – thả tự động bằng camera trên Web Control (hiệu chỉnh, nhận dạng vật và ô khay, kiểm tra sau khi thả). \
      – Hiệu chỉnh xung chuẩn từng servo, bố trí bàn thực nghiệm và đo đạc số liệu kiểm thử 5 vật thể.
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
    ("Khe hở", "", "Khoảng ô rộng hơn vật ở mỗi bên."),
    ("Khuôn cũ", "", "Khuôn năm ô, khe hở 0.55 mm (ô trứng 2 mm), miệng thẳng."),
    ("Khuôn mới", "", "Khuôn năm ô, khe hở 1 mm (ô trứng 2.5 mm), có miệng vát."),
    ("Mô-men kẹt", "", "Mô-men lớn nhất servo sinh ra được trước khi đứng lại."),
    ("Động học thuận", "", "Biết góc các khớp, tính vị trí đầu kẹp."),
    ("Động học nghịch", "", "Biết vị trí cần tới, tính góc các khớp."),
    ("D-H", "Denavit–Hartenberg", "Quy ước mô tả vị trí giữa hai khâu liền nhau bằng bốn số."),
    ("PCA9685", "", "Mạch tạo xung điều khiển cho nhiều servo."),
    ("PETG", "", "Loại nhựa in 3D dùng cho thân cánh tay."),
    ("STL", "", "Định dạng tệp dùng cho máy in 3D."),
    ("MuJoCo", "", "Phần mềm mô phỏng có trọng lực, ma sát và va chạm."),
    ("kgf·cm", "", "Đơn vị mô-men: lực 1 kg đặt cách trục 1 cm, bằng 0.098 N·m."),
    ($q_1 dots.h q_5$, "", "Góc của năm khớp quay; bằng 0 khi tay đứng thẳng."),
    ($phi$, "", [Góc nghiêng của bàn tay; $180 degree$ là chúc thẳng xuống.]),
    ($r, Y$, "", "Độ vươn và độ cao của đầu kẹp."),
    ($e$, "", "Độ lệch sang bên của bàn tay so với cánh tay (−17.9 mm)."),
    ($tau, mu$, "", "Mô-men; hệ số ma sát."),
  )
  #v(0.4em)
  #text(10.5pt)[Báo cáo dùng dấu chấm cho phần thập phân, ví dụ 1.5 mm.]
]

#show: main-matter

#include "chapters/1-gioi-thieu.typ"
#include "chapters/2-co-so-ly-thuyet.typ"
#include "chapters/3-thiet-ke-he-thong.typ"
#include "chapters/4-thuat-toan-dieu-khien.typ"
#include "chapters/5-kiem-thu-danh-gia.typ"

= Kết luận

== Đã làm được gì?

Nhóm đã làm xong một cánh tay robot năm khớp có tay kẹp, từ thiết kế, in 3D, mạch điện tới chương trình điều khiển. Robot đã tự tìm vật bằng camera, tự gắp và đưa được quả trứng vào đúng ô. @tab:doi-chieu-ket-luan đối chiếu với từng yêu cầu của đề bài.

#figure(
  table(
    columns: (1fr, 0.95fr, 1.75fr, 1.15fr),
    align: (left, center, left, center),
    table.header[*Yêu cầu*][*Mục tiêu*][*Kết quả*][*Đánh giá*],
    [Số khớp], [≥ 4 và tay kẹp], [5 khớp và tay kẹp], [*Đạt*],
    [Tầm với], [≥ 200 mm], [335 mm khi duỗi ngang; 204 mm khi bàn tay chúc thẳng xuống], [Đạt theo tính toán],
    [Tải trọng], [≥ 50 g], [Tay kẹp giữ được khoảng 170 g; khớp vai dùng 77 % sức khi nâng 50 g], [Đạt theo tính toán],
    [Độ lặp lại], [≤ 3 mm], [Chưa có số đo], [Chờ đo],
    [Gắp và thả đúng ô], [Năm vật], [Trứng 2/2 lượt, khối trụ 0/2 lượt; ba vật còn lại mới đạt trong mô phỏng], [*Đạt một phần*],
    [Thời gian mỗi vật], [≤ 15 giây], [8.8 giây theo tính toán; 58–99 giây khi chạy thật bằng camera], [*Chưa đạt*],
    [Ngân sách], [1 500 000 VNĐ], [756 000 VNĐ, chưa gồm nguồn, nhựa và ốc vít], [Tạm tính],
  ),
  caption: [Đối chiếu kết quả với yêu cầu của đề bài],
) <tab:doi-chieu-ket-luan>

== Còn hạn chế gì và sửa thế nào?

#figure(
  table(
    columns: (1.1fr, 1.7fr, 1.7fr),
    align: left,
    table.header[*Hạn chế*][*Nguyên nhân*][*Hướng khắc phục*],
    [Vật hình khối khó vào ô], [Khuôn cũ chỉ cho lệch 0.55 mm, còn camera lệch trung bình 3.3 mm], [Dùng khuôn mới có miệng vát; hiệu chỉnh camera kỹ hơn],
    [Chạy chậm, 58–99 giây mỗi vật], [Tay đi vòng cao, hạ chậm và dừng cho camera kiểm tra], [Rút ngắn đường đi, bớt số lần dừng],
    [Không biết khi khớp bị kẹt hoặc võng], [Servo không báo góc thật], [Thay servo ở vai, khuỷu và cổ tay bằng loại có báo góc],
    [Khớp vai không dư sức nhiều], [Đã dùng 77 % sức khi duỗi ngang với vật 50 g], [Giữ in rỗng; muốn nâng nặng hơn thì đổi servo vai],
    [Thiếu số đo trên robot thật], [Mới chạy hai lượt tự gắp, với hai trong năm vật], [Chạy đủ 10 lượt cho mỗi vật và đo độ lặp lại],
  ),
  caption: [Hạn chế, nguyên nhân và hướng khắc phục],
) <tab:han-che>

== Bài học rút ra

+ *Tính sai số trước rồi mới vẽ khuôn.* Khuôn cũ có khe hở nhỏ hơn sai số của tay nhiều lần, nên phải làm lại.
+ *Mô phỏng đạt chưa có nghĩa là chạy thật đạt.* Mô phỏng không có độ rơ, độ võng và sai số camera. Khi thêm sai lệch vào mô phỏng, kết quả mới gần với thực tế.
+ *Không chạy khớp sát cuối hành trình.* Khớp J5 bị kẹt khi quay gần cữ chặn và làm đổ khối trụ, nên chương trình giờ chừa lại một khoảng an toàn.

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
  ]
}

#appendix-section("A", "Danh sách tệp in và vít")[
  Phụ lục này dành cho người muốn in và lắp lại cánh tay. Các tệp nằm trong thư mục `cad/stl/`, đã xoay sẵn đúng chiều in.

  *Cài đặt máy in:* nhựa PETG, đầu phun 0.4 mm, lớp 0.2 mm (riêng bánh răng 0.12–0.16 mm), 4 lớp vỏ, in rỗng 30–40 %, không dùng vật liệu đỡ, bàn in từ 220 × 220 mm. Cả bộ cần khoảng 731 g nhựa. Cột cuối của @tab:phu-luc-stl là diện tích mặt úp nghiêng quá 45°; phần này nhỏ nên máy in vẫn tự đắp được.

  #show figure.where(kind: table): set block(breakable: true)
  #figure(
    table(
      columns: (2.0fr, 0.35fr, 0.7fr, 1.35fr, 0.65fr),
      align: (left, center, right, center, right),
      table.header[*Tên tệp STL*][*SL*][*V (cm³)*][*Kích thước X×Y×Z (mm)*][*Úp >45°*],
      [`01_base_tower.stl`], [1], [141.76], [135.7 × 130.1 × 83.0], [72 mm²],
      [`01_base_deck.stl`], [1], [28.31], [101.0 × 101.0 × 8.0], [0 mm²],
      [`01_base_leg.stl` (chưa lắp)], [4], [32.47], [171.9 × 36.0 × 30.0], [577 mm²],
      [`02_turret_joint1.stl`], [1], [117.49], [108.0 × 108.0 × 85.0], [1023 mm²],
      [`03_upper_arm_joint2.stl`], [1], [132.27], [64.0 × 177.5 × 34.0], [282 mm²],
      [`04_forearm_joint3.stl`], [1], [59.70], [64.0 × 124.5 × 34.0], [244 mm²],
      [`05b_j4_bushing.stl`], [1], [0.44], [13.0 × 13.0 × 6.1], [0 mm²],
      [`05_wrist_pitch_joint4.stl`], [1], [37.20], [41.7 × 64.9 × 72.6], [247 mm²],
      [`06_wrist_roll_adapter.stl`], [1], [13.19], [56.0 × 38.0 × 18.0], [0 mm²],
      [`06_collar_ring_3230.stl` *(dưỡng)*], [1], [1.89], [38.0 × 38.0 × 6.0], [0 mm²],
      [`06_collar_ring_3240.stl` *(dưỡng)*], [1], [1.86], [38.0 × 38.0 × 6.0], [0 mm²],
      [`06_collar_ring_3250.stl` *(dưỡng)*], [1], [1.83], [38.0 × 38.0 × 6.0], [0 mm²],
      [`07_tc_base_plate.stl`], [1], [31.70], [55.0 × 34.0 × 24.3], [41 mm²],
      [`08_tc_rail_base.stl`], [1], [15.64], [60.0 × 40.0 × 13.5], [201 mm²],
      [`09_tc_spur_gear.stl` *(chính)*], [1], [0.82], [18.2 × 18.2 × 5.2], [0 mm²],
      [`09_tc_spur_gear_spline0.10.stl`], [1], [0.82], [18.2 × 18.2 × 5.2], [0 mm²],
      [`09_tc_spur_gear_broach480.stl`], [1], [0.82], [18.2 × 18.2 × 5.2], [0 mm²],
      [`10_tc_finger_a.stl`], [1], [3.71], [36.7 × 25.8 × 39.2], [139 mm²],
      [`10_tc_finger_b.stl`], [1], [3.71], [36.7 × 25.8 × 39.2], [139 mm²],
      [`a03s_stand_base.stl`], [1], [130.11], [158.5 × 194.5 × 68.0], [303 mm²],
      [`a03s_stand_mast_low.stl`], [1], [91.13], [32.0 × 209.0 × 28.0], [0 mm²],
      [`a03s_stand_mast_high.stl`], [1], [91.13], [32.0 × 209.0 × 28.0], [0 mm²],
      [`a03s_stand_cradle_boom.stl`], [1], [116.56], [171.4 × 190.8 × 44.1], [6 mm²],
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
      [`shape_sorter_tray.stl`], [210.59], [220.0 × 52.0 × 22.0], [*Khuôn cũ*, ô rộng hơn vật 0.55 mm mỗi bên],
      [`khuon_1_dau.stl`], [223.18], [220.0 × 52.0 × 22.0], [Khuôn để sẵn vật trước khi gắp],
      [`khuon_2_dich.stl`], [206.44], [220.0 × 52.0 × 22.0], [*Khuôn mới*, ô rộng hơn vật 1 mm mỗi bên, miệng vát],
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
    caption: [Loại vít và chỗ bắt (chưa kể vít giữa trục đi kèm servo)],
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
  #text(9.5pt, style: "italic")[Ghi chú: khung tên ghi mã học phần cũ; mã đúng là 2627I_ELT3240_1 như trên trang bìa.]
]

#appendix-section("C", "Đoạn mã MATLAB tính góc khớp")[
  Đoạn mã dưới đây thực hiện các công thức ở Mục 4.1 và 4.2, trích từ tệp `matlab/open_arm_5dof_kinematics.m`. Hàm `fk` tính vị trí từ góc, hàm `ik` tính góc từ vị trí. Giới hạn khớp trong đoạn mã này là của mô hình 3D; giới hạn dùng trên robot thật nằm ở @tab:gioi-han-khop.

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

#appendix-section("D", "Chi tiết kỹ thuật")[
  Phần này ghi các chi tiết cho người muốn kiểm tra lại hoặc làm lại sản phẩm.

  #show figure.where(kind: table): set block(breakable: false)

  *D.1. Tìm gì ở đâu.* Toàn bộ tệp của đề tài nằm tại https://github.com/nguyenthanhthe/open-arm-5dof.

  #figure(
    table(
      columns: (1.5fr, 1.6fr),
      align: left,
      table.header[*Nội dung*][*Thư mục hoặc tệp*],
      [Bản vẽ 3D và tệp in], [`cad/`, `cad/stl/`],
      [Công thức tính góc khớp], [`matlab/open_arm_5dof_kinematics.m`],
      [Chương trình Arduino], [`firmware/open_arm_5dof/`],
      [Trang web điều khiển], [`web/control/`],
      [Lấy hình từ camera], [`tools/a03s_pipeline/`],
      [Mô phỏng], [`sim/mujoco/`],
      [Sơ đồ và hướng dẫn nối dây], [`docs/`],
    ),
    caption: [Vị trí các tệp của đề tài],
  )

  *D.2. Kiểm tra trên máy tính.* @tab:d-kiem-chung là bản đầy đủ của @tab:kiem-chung.

  #figure(
  table(
    columns: (1.2fr, 1.55fr, 1.3fr, 0.55fr),
    align: (left, left, left, center),
    table.header[*Hạng mục*][*Phương pháp & Tệp bằng chứng*][*Kết quả đo được*][*Trạng thái*],
    [Đồng nhất SolidWorks ↔ OCP], [Hiệu đối xứng `step/*.step` với `twin/*.step` (`cad/stl/README.md`); kiểm giao lắp (`zero.json`)], [`0.000 mm³` lệch; 11 cặp giao nhau trong `zero.json` đều là khớp then/horn chủ ý], [Đạt],
    [Quét va chạm toàn hành trình], [Quét OCP B-Rep (`oa_sweep.py`, `summary.json`) qua J1–J5, kẹp, gắp và giá đỡ A03s], [`106` tư thế (`52` cánh tay + `54` giá đỡ), `0` cặp va chạm ngoài ý muốn], [Đạt],
    [Định tuyến dây servo], [Kiểm tra giao cắt B-Rep đầy đủ không loại trừ `04` (`oa_cables.py`, `cables.txt`)], [`clashes: 0`; độ chùng `30.9 – 72.7 mm` ở cả 5 khớp], [Đạt],
    [Lưới STL in 3D PETG], [`VERIFY_PRINT_REPORT.json` (18 chi tiết đợt 2) + `cad/stl/README.md` (5 chi tiết đợt 1)], [23/23 STL cơ sở kín nước, `body = 1`, `0%` support], [Đạt],
    [Động học thuận MATLAB (T1–T4)], [Đối chiếu cộng đoạn tay với chuỗi ma trận 4×4 trên `2 000` tư thế], [Sai lớn nhất `1.2 × 10⁻¹³ mm`], [Đạt],
    [Vòng kín FK→IK→FK (T5–T7)], [`5 000` tư thế ngẫu nhiên; kiểm biên `200 mm` và từ chối `400 mm`], [Giải được `100.0%`, sai lớn nhất `6.9 × 10⁻¹³ mm`], [Đạt],
    [Quỹ đạo bậc 5 (T8)], [Mô phỏng chu kỳ gắp–thả với $omega_"max" = 67.5°\/"s"$], [`T = 8.76 s` (`≤ 15 s`), $v_"max" = 67.46°\/"s"$], [Đạt],
    [Kiểm thử đơn vị Firmware], [Biên dịch `open_arm_5dof.ino` với stub Serial/PCA9685/EEPROM (`g++ -std=c++17`)], [`60/60` phép thử đạt, `0` cảnh báo biên dịch], [Đạt],
  ),
  caption: [Chi tiết các phép kiểm tra trên máy tính và tệp bằng chứng],
) <tab:d-kiem-chung>

  Hai mô hình dùng mốc đo hơi khác nhau: tính tới tâm vùng kẹp thì tay vươn 334.55 mm, tính tới mép ngoài của ngón thì 337.45 mm. Báo cáo dùng số thứ nhất.

  *D.3. Lệnh điều khiển Arduino.* Mỗi lệnh là một dòng chữ gửi qua cáp USB (@tab:proto-v3).

  #figure(
  table(
    columns: (1.2fr, 2.35fr, 1.3fr),
    align: (left, left, left),
    table.header[*Lệnh Serial*][*Chức năng điều khiển*][*Phản hồi từ Uno*],
    [`J q1 q2 q3 q4 q5`], [Đặt góc 5 khớp (độ), giới hạn tốc độ và gia tốc bám đều], [Im lặng; `WARN CLAMPED`],
    [`G w`], [Độ mở kẹp `w` mm (`0..45`); bậc 5 khi lệch `> 2 mm` và `F ≤ 67.5 °/s`, ngược lại bám trực tiếp], [Như trên],
    [`M t q1..q5`], [Chuyển động mượt đồng bộ 5 trục bậc 5 trong `t` giây], [`OK M <t thật>` (+ `WARN`)],
    [`F v`], [Đặt giới hạn tốc độ `v` (`22.5..180 °/s`); mặc định `67.5 °/s`], [`OK F <v thật>`],
    [`H` / `Z`], [`H`: đứng thẳng (đưa `F` về `67.5`); `Z`: 6 servo về `1500 µs`], [`OK H` / `OK Z`],
    [`R a us`], [Xuất xung thô `us` (µs) cho trục `a = 0..5` để căn chỉnh], [`OK R`],
    [`!` / `E`], [`!`: thả lỏng khẩn cấp; `E`: giữ tại chỗ (đều đặt lại `F = 67.5`)], [`OK LIMP` / `OK HOLD`],
    [`?` / `V`], [`?`: hỏi trạng thái 6 trục; `V`: hỏi phiên bản giao thức], [`S <H|M|L> ...` / `V 3 <v>`],
  ),
  caption: [Các lệnh gửi từ máy tính xuống Arduino (`115 200 bps`, kết thúc bằng `\n`)],
) <tab:proto-v3>

  *D.4. Nối dây servo.* @tab:pca-channels cho biết servo nào cắm vào kênh nào, @tab:cable-slack là độ dài dây cần chừa.

  #figure(
  table(
    columns: (0.85fr, 0.85fr, 0.8fr, 1.0fr, 1.5fr),
    align: (center, center, center, center, left),
    table.header[*Khớp*][*Servo*][*Kênh PCA9685*][*Xung chuẩn thẳng*][*Thông số `GOC_GIUA` / `CHIEU`*],
    [J1 (Đế)], [MG996R], [0], [1500 µs], [`GOC_GIUA = 90.0°`, chiều `+1`],
    [J2 (Vai)], [MG996R], [1], [1560 µs], [`GOC_GIUA = 95.4°`, chiều `−1`],
    [J3 (Khuỷu)], [MG996R], [2], [1550 µs], [`GOC_GIUA = 94.5°`, chiều `−1`],
    [J4 (Cổ tay)], [MG996R], [3], [1520 µs], [`GOC_GIUA = 91.8°`, chiều `−1`],
    [J5 (Xoay)], [MG90S], [4], [1180 µs], [`GOC_GIUA = 61.2°`, chiều `+1`],
    [J6 (Kẹp)], [MG90S], [5], [600 – 2144 µs], [Khép `2144 µs` (0 mm), mở `600 µs` (45 mm)],
  ),
  caption: [Kênh nối dây và xung ứng với góc 0° của từng servo],
) <tab:pca-channels>

  #figure(
  table(
    columns: (1.05fr, 1.25fr, 1.05fr, 0.9fr, 0.95fr),
    align: (left, center, center, center, center),
    table.header[*Vị trí qua khớp*][*Các dây đi qua*][*Chiều dài căng (mm)*][*Độ co giãn*][*Vòng dư khuyến nghị*],
    [J1 (Mâm → Đế)], [J2, J3, J4, J5, J6], [15.0 … 55.1], [40.1 mm], [60 mm],
    [J2 (Tay trên → Mâm)], [J3, J4, J5, J6], [69.1 … 141.8], [72.7 mm], [93 mm],
    [J3 (Cẳng → Tay trên)], [J4, J5, J6], [48.1 … 115.9], [67.7 mm], [88 mm],
    [J4 (Cổ tay → Cẳng)], [J5, J6], [2.8 … 55.0], [52.2 mm], [72 mm],
    [J5 (Bàn tay → Cổ tay)], [J6], [16.6 … 47.5], [30.9 mm], [51 mm],
  ),
  caption: [Độ dài dây servo cần chừa ở mỗi khớp],
) <tab:cable-slack>

  @fig:nguyen-ly là sơ đồ nguyên lý ứng với sơ đồ nối dây ở @fig:so-do-mach.

  #figure(
    image("../docs/mach-dien/so_do_nguyen_ly.png", width: 86%),
    caption: [Sơ đồ nguyên lý: đường đỏ và đen là nguồn, đường cam là tín hiệu tới servo],
  ) <fig:nguyen-ly>

  #text(9.5pt)[_Nguồn ảnh linh kiện._ Mạch PCA9685 và Arduino Uno: Adafruit (#link("https://learn.adafruit.com/adafruit-16-channel-pwm-slash-servo-shield")[learn.adafruit.com], #link("https://www.flickr.com/photos/35434449@N08/8964038944")[Flickr], giấy phép CC BY-NC-SA 2.0). Servo MG996R và bộ nguồn minh hoạ: #link("https://thepihut.com/products/towerpro-servo-motor-mg996r-metal-gear-180")[The Pi Hut]. Servo MG90S: #link("https://nshopvn.com/product/servo-mg90s-banh-rang-kim-loai-360-do/")[Nshop]. Các ảnh đã được cắt nền.]

  *D.5. Mô phỏng: kết quả của từng vật.* @tab:d-mujoco là bản đầy đủ của @tab:mujoco-khuon. Sai lệch là độ lệch chuẩn của phân bố ngẫu nhiên, cộng vào vị trí và góc cả lúc gắp lẫn lúc thả. Vật được tính là vào ô khi đứng thẳng và chạm đáy ô. Hệ số ma sát 0.2, lực mỗi ngón tối đa 4.2 N.

  #let kq = json("../sim/mujoco/ket_qua_khuon_dich.json")
  #figure(
    table(
      columns: (1.2fr, 1.5fr, 0.6fr, 0.8fr, 1fr, 1.05fr, 0.8fr, 1fr),
      align: center,
      table.header[*Khuôn*][*Sai lệch*][*Trụ*][*Vuông*][*Lục giác*][*Tam giác*][*Trứng*][*Đủ 5 vật*],
      ..kq.pairs().map(((ten, b)) => {
        let t = ten.split(" ")
        (if t.at(0) == "moi" [Mới] else [Cũ], [#t.at(1) mm; #t.at(3)°],
         ..("tru", "vuong", "luc_giac", "tam_giac", "trung").map(k => [#b.at(k)]), [*#b.du_5/#b.luot*])
      }).flatten(),
    ),
    caption: [Số lượt mỗi vật vào đúng ô, trên 30 lượt],
  ) <tab:d-mujoco>

  Mô phỏng coi servo quay đúng như lệnh. Nó chưa có độ rơ, độ võng, bước nhận dạng bằng camera và va chạm giữa thân tay với vật.

  Nhóm còn một mô phỏng khác với khuôn cũ (@fig:mujoco). Mô phỏng này dùng ô đơn giản hoá, rộng hơn ô thật, nên chỉ để kiểm tra đường đi và khả năng giữ vật.

  #figure(
  image("../sim/mujoco/demo_5objects_keyframes_grid.png", width: 92%),
  caption: [Mô phỏng gắp năm vật với khuôn cũ, có hình nhìn từ camera ở góc],
) <fig:mujoco>

  *D.6. Mô hình điều khiển thu nhỏ.* Sáu biến trở nối vào Arduino qua mạch chọn kênh CD74HC4067. Người dùng xoay khớp nào của mô hình thì khớp đó của cánh tay thật quay theo (@fig:mini-hinh). Cách nối dây ở @fig:mini-arm.

  #figure(
    image("assets/mo-hinh-thu-nho.png", height: 7.5cm),
    caption: [Mô hình điều khiển thu nhỏ, dựng từ bản thiết kế 3D],
  ) <fig:mini-hinh>

  #figure(
    image("../docs/mach-dien/so_do_mini_arm.png", width: 88%),
    caption: [Sơ đồ nối dây của mô hình điều khiển thu nhỏ],
  ) <fig:mini-arm>
]
