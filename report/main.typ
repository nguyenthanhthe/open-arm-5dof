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
  Báo cáo trình bày quá trình thiết kế, chế tạo mô hình, mô phỏng và xây dựng quy trình kiểm thử cánh tay robot để bàn năm bậc tự do (`open_arm_5dof`) tích hợp tay kẹp song song bánh răng – thanh răng, phục vụ bài toán gắp – thả phân loại năm loại vật thể gồm: trứng, khối lăng trụ tam giác, khối lục giác, khối lập phương và khối trụ. Hệ thống gồm năm khớp quay nối tiếp (đế J1, vai J2, khuỷu J3, cổ tay pitch J4, xoay bàn tay roll J5) cùng cơ cấu kẹp J6; dẫn động bằng bốn servo MG996R (J1–J4) và hai servo MG90S (J5–J6), điều khiển bởi Arduino Uno R3 thông qua shield PCA9685 16 kênh đặt gọn trong khoang đế tháp hai tầng.

  Bộ 23 tệp STL cơ sở (kèm bộ vật thử, khay năm ô và cặp áo má kẹp tuỳ chọn) được thiết kế tham số bằng OpenCASCADE (OCP) [10] và SolidWorks 2026 [11], tối ưu in 3D bằng nhựa PETG *100% không cần vật liệu đỡ (support)*, liên kết bằng vít tự taro. Thay thế cơ cấu đai răng cao su ở cổ tay của phiên bản 4 bậc tự do trước đó, các khớp J4 và J5 được truyền động trực tiếp với ổ định vị horn nhôm 25 răng đồng trục (`Ø20.6 × 2.5 mm`), bạc lót `05b` và cổ bạc trượt `Ø32.0 / Ø32.30 mm`. Mô hình đạt tầm với duỗi ngang `334.55 mm` theo tâm đầu ngón động học (`337.45 mm` theo mép ngoài CAD), vượt yêu cầu `200 mm`; mô-men tĩnh cực đại tại khớp vai J2 khi vươn ngang mang vật `50 g` là `8.46 kgf·cm` (tương ứng `76.9%` mô-men kẹt của MG996R ở `6 V` khi in `30–40%` mật độ lấp đầy — infill); lực kẹp của J6 đủ giữ tối thiểu `686 g` (hệ số an toàn `≥ 13.7×`).

  Báo cáo xây dựng đầy đủ bảng thông số Denavit–Hartenberg, mô hình động học thuận/nghịch giải tích xét đến độ lệch trục xoay J5 (`e = −17.9 mm`), quy hoạch quỹ đạo đa thức bậc năm đồng bộ năm trục (`T = 8.76 s`, vận tốc đỉnh `67.46 °/s`), cùng chương trình điều khiển giao thức phiên bản 3 (I2C `400 kHz`, vòng lặp `50 Hz` không trôi, hoãn ghi EEPROM chống khựng và phản hồi trạng thái đồng bộ `S H/M/L`). Các phép kiểm chứng trên mô hình số đều đạt: sai số vòng kín động học nghịch `6.9 × 10⁻¹³ mm`, `106` tư thế quét va chạm trên mô hình B-Rep không có chồng lấn ngoài dự kiến, `60/60` phép thử đơn vị firmware đạt và mô phỏng vật lý MuJoCo gắp thả thành công `5/5` vật thể. Hệ thống còn tích hợp các tiện ích mở rộng gồm tay điều khiển mini-model 6× biến trở WH148, giá đỡ camera Samsung Galaxy A03s gắn chân đế và giao diện Web Control có chế độ gắp – thả tự động bằng camera. Trên robot thật, chế độ này đã đưa được trứng vào đúng ô trong cả hai lượt thử ngày `25/12/2026`; khối trụ chưa lọt ô và thời gian mỗi vật còn `58–99 s`. Các bảng số liệu đo định lượng và ảnh thực nghiệm trên phần cứng được bố trí sẵn tại Chương 5 để hoàn thiện khi chốt báo cáo cuối.

  #v(0.3em)
  *Quy ước trình bày:* Để đồng nhất với mã nguồn CAD, MATLAB và firmware, báo cáo sử dụng dấu chấm (`.`) làm dấu thập phân và khoảng trắng hẹp phân cách hàng nghìn (ví dụ `1 500 000 VNĐ`).

  *Từ khoá:* cánh tay robot 5 bậc tự do, động cơ servo, động học nghịch, tay kẹp bánh răng – thanh răng, in 3D PETG không support, quỹ đạo bậc năm, MuJoCo.
]

#front-page("Lời cảm ơn và phân công công việc")[
  Nhóm xin bày tỏ lòng biết ơn chân thành tới TS. Nguyễn Quang Định và KS. Mai Hoàng Tùng đã tận tình hướng dẫn, góp ý về kết cấu cơ khí, lựa chọn cơ cấu chấp hành và phương pháp kiểm thử trong suốt quá trình thực hiện học phần *Các cơ cấu chấp hành Robot*.

  Phần cơ cấu kẹp song song cơ sở (đế ray trượt chữ T, bánh răng dẫn động và hai ngón kẹp gốc) được kế thừa từ thiết kế mã nguồn mở của *Techniccontroller* theo giấy phép MIT [8]. Toàn bộ phần thân cánh tay 5 bậc tự do, đế tháp hai tầng, cụm cổ tay J4–J5, áo má kẹp tuỳ chọn, giá đỡ camera Galaxy A03s, mô hình động học MATLAB, firmware điều khiển, mô phỏng vật lý MuJoCo và ứng dụng web đều do nhóm tự thiết kế và phát triển.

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
      – Thiết kế CAD tham số OCP và lắp ráp SolidWorks 2026 (`01..10b`, áo má kẹp trứng, giá đỡ A03s). \
      – Kiểm tra va chạm B-Rep, định tuyến dây và phân tích bền FEA. \
      – Xây dựng động học thuận/nghịch, quỹ đạo bậc năm trên MATLAB. \
      – Lập trình firmware Arduino Uno/PCA9685 v3, bộ unit test 60 phép thử, mô phỏng MuJoCo và giao diện Web Control.
    ],
    [50%],
    [Phạm Quốc Hưng \ (MSSV: 24022877)],
    [
      – Vận hành in 3D PETG không support toàn bộ bộ chi tiết, áo kẹp trứng và dưỡng thử khe hở J5. \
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

#front-page("Danh mục ký hiệu và từ viết tắt")[
  #abbreviations(
    ("ADC", "Analog-to-Digital Converter", "Bộ chuyển đổi tín hiệu tương tự sang số."),
    ("BOM", "Bill of Materials", "Bảng định mức vật tư và linh kiện chế tạo."),
    ("CAD", "Computer-Aided Design", "Thiết kế có sự trợ giúp của máy tính (OCP, SolidWorks 2026)."),
    ("D-H", "Denavit–Hartenberg", "Quy ước mô tả quan hệ hình học giữa hai khâu liên tiếp."),
    ("DFM", "Design for Manufacturing", "Thiết kế tối ưu cho khả năng gia công (in 3D không support)."),
    ("DOF", "Degree of Freedom", "Bậc tự do của cơ cấu robot."),
    ("EEPROM", "Electrically Erasable Programmable ROM", "Bộ nhớ không bay hơi lưu góc khớp khi mất nguồn."),
    ("EVA", "Ethylene-Vinyl Acetate", "Vật liệu đệm mút đàn hồi lót trong má kẹp."),
    ("FEA", "Finite Element Analysis", "Phân tích phần tử hữu hạn kiểm bền chi tiết cơ khí."),
    ("FoS", "Factor of Safety", "Hệ số an toàn chịu tải của kết cấu hoặc lực kẹp."),
    ("I2C", "Inter-Integrated Circuit", "Chuẩn truyền thông nối tiếp hai dây giữa Uno và PCA9685."),
    ("IK / FK", "Inverse / Forward Kinematics", "Động học nghịch và động học thuận của tay máy."),
    ("OCP", "OpenCASCADE Python", "Thư viện nhân hình học B-Rep dùng sinh CAD tham số."),
    ("PETG", "Polyethylene Terephthalate Glycol", "Nhựa nhiệt dẻo in 3D bền dai hơn PLA."),
    ("PWM", "Pulse Width Modulation", "Điều chế độ rộng xung điều khiển vị trí servo RC."),
    ("STEP / STL", "Standard for Exchange / Stereolithography", "Định dạng trao đổi mô hình khối rắn và lưới in 3D."),
    ("USB", "Universal Serial Bus", "Chuẩn giao tiếp nối tiếp giữa máy tính và Arduino Uno R3."),
    ($theta_i, d_i, a_i, alpha_i$, "", "Bốn tham số Denavit–Hartenberg của khớp thứ i."),
    ($A_i, T$, "", "Ma trận biến đổi thuần nhất 4×4 giữa hai khâu và từ đế tới đầu kẹp."),
    ($H_2, L_1, L_2$, "", "Cao trục vai J2 (128.0 mm), cánh tay trên (120.0 mm), cẳng tay (87.0 mm)."),
    ($L_3, L_G, e$, "", "Đoạn J4 → mặt horn J5 (35.5 mm), tay kẹp (92.05 mm), độ lệch Z (−17.9 mm)."),
    ($q_1 dots.h q_5$, "", "Các góc khớp năm bậc tự do (q = 0 khi tay đứng thẳng)."),
    ($phi$, "", [Góc nghiêng bàn tay so với phương đứng hướng lên ($phi = q_2 + q_3 + q_4$; $180 degree$ khi chúc xuống).]),
    ($r, Y, rho$, "", "Khoảng cách hướng tâm trong mặt phẳng tay, độ cao so với bàn và bán kính chiếu (X, Z)."),
    ($m, z, d_p, R_"pitch"$, "", "Mô-đun, số răng, đường kính và bán kính vòng chia bánh răng kẹp."),
    ($tau_"stall", F_n, F_"giữ"$, "", "Mô-men kẹt servo, lực đẩy thanh răng và lực ma sát giữ vật."),
    ($mu, eta, k, lambda_i$, "", "Hệ số ma sát, hệ số an toàn mô-men, hệ số khối lượng in FDM và tỷ lệ tải tĩnh khớp i."),
    ($sigma_y, sigma_"max"$, "", "Giới hạn chảy vật liệu và ứng suất von Mises cực đại trong FEA."),
    ($omega_"max", T_"min"$, "", "Vận tốc góc cực đại (67.5 °/s) và thời gian tối thiểu mỗi đoạn quỹ đạo (0.3 s)."),
  )
]

#show: main-matter

#include "chapters/1-gioi-thieu.typ"
#include "chapters/2-co-so-ly-thuyet.typ"
#include "chapters/3-thiet-ke-he-thong.typ"
#include "chapters/4-thuat-toan-dieu-khien.typ"
#include "chapters/5-kiem-thu-danh-gia.typ"

= Kết luận

== Tổng kết kết quả đạt được

Đề tài đã hoàn thiện thiết kế cơ khí, mô hình động học – quỹ đạo, phân tích bền FEA, chương trình vi điều khiển, mô phỏng vật lý MuJoCo và quy trình kiểm thử cho cánh tay robot để bàn năm bậc tự do `open_arm_5dof` tích hợp tay kẹp song song. @tab:doi-chieu-ket-luan tổng hợp mức độ đáp ứng các yêu cầu kỹ thuật của học phần.

#figure(
  table(
    columns: (1.25fr, 1.0fr, 1.5fr, 0.75fr),
    align: (left, center, left, center),
    table.header[*Yêu cầu*][*Mục tiêu*][*Kết quả thiết kế / kiểm chứng*][*Đánh giá*],
    [Cấu hình bậc tự do], [≥ 4 khớp + kẹp], [5 khớp quay (J1–J5) + kẹp song song J6], [Vượt yêu cầu],
    [Tầm với làm việc], [≥ 200 mm], [334.55 mm (MATLAB) / 337.45 mm (CAD)], [Vượt yêu cầu],
    [Tải trọng giữ ổn định], [≥ 50 g], [J2: 76.9% stall (6 V, k = 0.5); J6: FoS ≥ 13.7×], [Đạt (mô hình)],
    [Độ chính xác lặp lại], [≤ ±3 mm], [CAD B-Rep 0.000 mm³; IK sai 6.9×10⁻¹³ mm], [Chờ đo thật],
    [Chu kỳ gắp – thả], [≤ 15 s], [8.76 s (quỹ đạo tính toán); `58–99 s` khi chạy thật bằng camera], [Chưa đạt trên robot thật],
    [Chế tạo in 3D], [Tối ưu DFM], [23 STL cơ sở kín nước, 0% support], [Đạt],
    [Ngân sách], [~1 500 000 VNĐ], [7 mục chính: 756 000 VNĐ (50.4% ngân sách)], [Tạm tính],
  ),
  caption: [Đối chiếu yêu cầu của đề bài với kết quả đạt được của `open_arm_5dof`],
) <tab:doi-chieu-ket-luan>

Những điểm nâng cấp kỹ thuật nổi bật của phiên bản mới so với mẫu 4 bậc tự do trước đó bao gồm: (i) bổ sung khớp xoay cổ tay J5 độc lập giúp định hướng vật thể theo góc tự do trên khay thả; (ii) thay thế truyền động đai răng cao su GT2 bằng liên kết trực tiếp dùng ổ định vị horn 25T đồng trục `Ø20.6 × 2.5 mm`, bạc lót `05b` và cổ bạc trượt `Ø32.0 / Ø32.30 mm`, triệt tiêu hiện tượng dão dây; (iii) tay kẹp song song mở `45 mm` gắp được cả năm vật thử bằng một cặp ngón, kèm cặp áo má kẹp tuỳ chọn mở `76.62 mm` cho trứng lớn; và (iv) hoàn thiện chuỗi công cụ khép kín từ CAD tham số, MATLAB, firmware giao thức v3 (`60/60` phép thử đạt) đến mô phỏng vật lý MuJoCo và Web Control.

== Hạn chế còn tồn tại

- *Chế độ camera còn chậm và chưa ổn định:* Mỗi vật mất `58–99 s`, khối trụ chưa lọt ô trong hai lượt thử. Khe hở ô chỉ `0.55 mm` mỗi bên trong khi sai số hiệu chỉnh khoảng `3.3 mm`, nên kết quả còn phụ thuộc vào bước nghiêng vật và gắp lại.
- *Điều khiển vòng hở:* Động cơ servo RC không đưa tín hiệu phản hồi vị trí thực về Arduino Uno, nên sai số định vị vẫn chịu ảnh hưởng bởi độ rơ hộp giảm tốc và độ võng khâu khi chịu tải nặng.
- *Giới hạn góc khớp trên phần cứng thực:* Do hành trình `180°` quanh xung chuẩn của servo và cữ cơ khí, biên âm của J3 và J5 bị giới hạn lần lượt ở `−80°` và `−28°` (làm hẹp góc gập về sau của J3 và biên xoay âm của J5). Ngược lại, việc mở biên dương của J3 từ `+45°` (CAD) lên `+90°` (firmware) thực tế đã *mở rộng* dải bán kính gắp thẳng đứng `ϕ = 180°` từ `191–204 mm` lên `147–204 mm`.
- *Nhạy cảm với sụt áp nguồn và mật độ in:* Khi nhiều khớp MG996R khởi động đồng thời hoặc in quá đặc (`100%` infill), mô-men J2 (`11.58 kgf·cm`) vượt ngưỡng kẹt trục danh định ở `6 V` (`11.0 kgf·cm`).
- *Giới hạn tính toán của Arduino Uno R3:* Dù đã tối ưu hoãn ghi EEPROM `3.5 s` và nâng xung I2C lên `400 kHz`, vi điều khiển 8-bit vẫn cần máy tính trung gian để xử lý thị giác máy tính và giao diện web.

== Hướng phát triển

- *Bổ sung phản hồi vòng kín:* Chuyển sang servo thông minh nối tiếp (như STS3215 hoặc AX-12A) hoặc gắn cảm biến góc từ tính AS5600 tại J2–J4 để bù sai số trọng lực và phát hiện va chạm trực tiếp.
- *Hoàn thiện chế độ camera:* Tăng tốc các đoạn di chuyển an toàn, dùng khay có miệng vát và khe hở rộng hơn, bổ sung hiệu chuẩn ống kính (*camera calibration*) và thử đủ số lượt cho từng loại vật để có tỷ lệ thành công tin cậy.
- *Mở rộng điều khiển thông minh:* Sử dụng mô hình MuJoCo đã xây dựng để huấn luyện chính sách điều khiển tối ưu năng lượng hoặc học bắt chước (*imitation learning*) từ tay điều khiển mini-model 6× WH148.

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

#appendix-section("A", "Danh mục chi tiết STL in 3D PETG và lịch vít tự taro")[
  Tất cả chi tiết trong @tab:phu-luc-stl được xuất tệp STEP AP203 từ SolidWorks [11] sang lưới STL kín nước (*watertight*), đặt sẵn hướng in tại `z = 0`, vừa bàn `220 × 220 × 250 mm`, khuyến nghị in nhựa PETG, vòi `0.4 mm`, lớp `0.2 mm` (riêng bánh răng `09_tc_spur_gear*` in `0.12–0.16 mm`), 4 vỏ, `30–40%` gyroid infill, *100% không support*. Cột *Úp >45°* ghi tổng diện tích mặt nghiêng cục bộ lớn hơn `45°` (chủ yếu là cầu ngang ngắn `≤ 20.5 mm`, mép rãnh vát và lỗ giọt nước mà PETG tự bắc cầu không cần vật liệu đỡ). Tổng thể tích đặc 23 tệp cơ sở là `1152 cm³` (ứng với `~731 g` PETG theo hệ số khối lượng hiệu dụng `k = 0.5`), chưa tính cặp áo má kẹp tuỳ chọn (`18.19 cm³`). Vật thử và khay được liệt kê ở @tab:stl-vat-thu.

  #show figure.where(kind: table): set block(breakable: true)
  #figure(
    table(
      columns: (2.0fr, 0.35fr, 0.7fr, 1.35fr, 0.65fr),
      align: (left, center, right, center, right),
      table.header[*Tên tệp STL*][*SL*][*V (cm³)*][*Kích thước X×Y×Z (mm)*][*Úp >45°*],
      [`01_base_tower.stl`], [1], [141.76], [135.7 × 130.1 × 83.0], [72 mm²],
      [`01_base_deck.stl`], [1], [28.31], [101.0 × 101.0 × 8.0], [0 mm²],
      [`01_base_leg.stl`], [4], [32.47], [171.9 × 36.0 × 30.0], [577 mm²],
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
      [`10_tc_sleeve_egg_a.stl` *(tuỳ chọn)*], [1], [9.09], [20.0 × 55.0 × 22.5], [0 mm²],
      [`10_tc_sleeve_egg_b.stl` *(tuỳ chọn)*], [1], [9.10], [20.0 × 55.0 × 22.5], [0 mm²],
    ),
    caption: [Danh mục 23 tệp STL cơ sở và 2 tệp áo má kẹp tuỳ chọn (`cad/stl/README.md`, `oa_gripper_egg_sleeves.py`)],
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
      [`shape_sorter_tray.stl`], [210.59], [220.0 × 52.0 × 22.0], [Khay năm ô dùng khi thử; khe hở `0.55 mm` mỗi bên],
      [`khuon_1_dau.stl`], [223.18], [220.0 × 52.0 × 22.0], [Khuôn cấp vật (thiết kế bổ sung)],
      [`khuon_2_dich.stl`], [206.44], [220.0 × 52.0 × 22.0], [Khuôn đích ô rộng hơn, miệng vát (thiết kế bổ sung)],
    ),
    caption: [Vật thử và khay trong `cad/stl/` (thể tích và kích thước đo trên lưới STL)],
  ) <tab:stl-vat-thu>

  #show figure.where(kind: table): set block(breakable: false)
  #figure(
    table(
      columns: (1.2fr, 0.45fr, 2.35fr, 0.9fr),
      align: (left, center, left, center),
      table.header[*Loại vít*][*SL*][*Vị trí lắp đặt*][*Ăn ren (mm)*],
      [`M4 × 12` tự taro], [16], [Tai 4 servo MG996R (J1, J2, J3, J4 — 4 vít mỗi servo)], [8.00 – 9.60],
      [`M4 × 12` tự taro], [3], [Trục phụ má B đối xứng của J2, J3 và J4 (qua bạc `05b`)], [5.90 – 6.70],
      [`M4 × 12` tự taro], [8], [4 chân `01_base_leg` bắt vào lưỡi ngàm tháp], [6.00],
      [`M4 × 12` tự taro], [4], [Sàn đỡ `01_base_deck` bắt lên 4 cột trong tháp], [8.00],
      [`M4 × 12` tự taro], [8], [4 vít bích `06` → đáy `07` + 4 vít ray `08` → đỉnh `07`], [7.50 – 10.60],
      [`M4 × 12` tự taro], [6], [3 khớp nối bậc giá đỡ A03s v2 (lỗ mồi mù `Ø3.40`, 0 đai ốc)\*], [7.40],
      [`M3 × 6`], [15], [Đĩa horn nhôm 25T: 3 (J1) + 4 (J2) + 4 (J3) + 4 (J4)], [1.89 (nhôm)],
      [`M3 × 6` tự taro], [2], [Cố định bo Arduino Uno R3 lên 2 trụ xa cổng USB], [4.35],
      [`M2 × 6` tự taro], [4], [2 tai MG90S J5 (`05`) + 2 tai MG90S J6 (`07`)], [3.30],
      [`M1.7 × 5` horn], [4], [4 cánh horn nhựa J5 (doa `Ø1.8`) vào lỗ mồi `Ø1.40` trên `06`], [2.70],
    ),
    caption: [Lịch 45 vít M4×12, 17 vít M3×6, 4 vít M2×6 và 4 vít horn MG90S (kèm 4 vít tâm M3 và 2 vít tâm M2.5×6 theo servo)],
  ) <tab:phu-luc-vit>
  #text(9.5pt, style: "italic")[(\*) Theo bản cập nhật cuối `cad/stl/README.md` (v2 tự taro toàn phần); một bản ghi kiểm toán cũ (`FULL_CAD_AUDIT_REPORT.md`) trước đó từng mô tả phương án `6× M4×16` kèm đai ốc. Khi lắp thực tế cần kiểm tra lỗ trên chi tiết in là lỗ mồi mù `Ø3.4 mm` hay lỗ xuyên.]
  #text(9.5pt, style: "italic")[ Ghi chú áo má kẹp (tuỳ chọn, cho trứng `Ø52–60 mm`): cặp `10_tc_sleeve_egg_a/b` được thiết kế chụp trượt kèm lỗ vít khoá `M3` (`Ø2.6 mm`) và rãnh dây rút `4.2 × 1.4 mm` dự phòng trên mặt lưng; dùng dây rút để tháo lắp nhanh hoặc thêm `2× M3×6` khi cố định lâu dài.]
]

#appendix-section("B", "Bản vẽ lắp tổng thể 2D (OA-00)")[
  #figure(
    image("../cad/drawings/OA-00.png", width: 97%),
    caption: [Bản vẽ lắp ráp tổng thể 2D `OA-00` của cánh tay `open_arm_5dof` xuất từ SolidWorks 2026],
  ) <fig:phu-luc-oa00>
  #text(9.5pt, style: "italic")[Ghi chú: Khung tên trên bản vẽ 2D gốc xuất ngày 11/11/2026 mang mã học phần nội bộ cũ của nhóm (`RBE3012`) và chỉ ghi tên một giảng viên hướng dẫn; thông tin học phần chính thức của bản nộp là `2627I_ELT3240_1` theo trang bìa.]
]

#appendix-section("C", "Trích đoạn hàm động học thuận và nghịch trên MATLAB")[
  Trích từ tệp `matlab/open_arm_5dof_kinematics.m` (đã vượt qua `8/8` phép kiểm thử tự động). Lưu ý mảng `P.qmin` / `P.qmax` kết hợp giới hạn vai hiệu dụng (`−30°..+90°`) với biên rộng CAD của J3 (`−135°..+45°`) và J5 (`±90°`) để khảo sát hình học; trên phần cứng thực tế, firmware `open_arm_5dof.ino` siết biên bảo vệ servo ở `J3 ∈ [−80°, +90°]`, `J4 ∈ [−85°, +90°]` và `J5 ∈ [−28°, +90°]`.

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
