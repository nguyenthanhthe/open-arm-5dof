#import "../uet.typ": *

= Thuật toán và chương trình điều khiển

== Mô hình động học thuận và bảng tham số D-H

Mô hình động học của cánh tay `open_arm_5dof` được xây dựng trong tệp `matlab/open_arm_5dof_kinematics.m` theo cùng hệ toạ độ thế giới với CAD và OpenCASCADE: gốc đặt tại giao điểm tâm trục xoay đế J1 với mặt bàn, trục $Y$ hướng thẳng đứng lên trên, trục quay J1 trùng $Y$; các trục J2, J3, J4 song song trục $Z$; phía làm việc chính khi $q_1 = 0$ hướng về `−X`. Khi $q = [0, 0, 0, 0, 0]^top$, cánh tay đứng thẳng lên trên.

Do bố trí cơ cấu truyền động trực tiếp của khớp J5 lệch ngang so với mặt phẳng đứng chứa các khâu J2–J4, trục xoay bàn tay có độ lệch ngang $e = -17.9" mm"$ dọc theo trục $Z$ cục bộ (@fig:so-do-dong-hoc).

#figure(
  image("../assets/so-do-dong-hoc.svg", width: 91%),
  caption: [Sơ đồ động học 5 bậc tự do của `open_arm_5dof`: (a) hình chiếu trong mặt phẳng tay $(r, Y)$; (b) hình chiếu mặt bằng $(X, Z)$ thể hiện độ lệch trục xoay J5 ($e = -17.9" mm"$)],
) <fig:so-do-dong-hoc>

#note-box(title: "Phân tách sai khác tham chiếu giữa MATLAB và CAD")[
  Hai tệp nguồn tồn tại hai sai khác tham chiếu nhỏ cần tách bạch rõ: (1) *theo chiều dọc khâu* (gây chênh tầm với `2.90 mm`): MATLAB lấy tổng $L_3 + L_G = 35.5 + 92.05 = 127.55" mm"$ (tính tới tâm vùng kẹp đầu ngón) nên cho tầm với `334.55 mm`; còn báo cáo CAD lấy $L_"3,flange" + L_"4,gripper" = 61.15 + 69.3 = 130.45" mm"$ (đo tới mép ngoài ngón `10_tc_finger_a`) nên cho `337.45 mm` (`130.45 − 127.55 = 2.90 mm`). (2) *theo phương ngang Z*: `cad/params.json` ghi `Z5 = −16.9 mm`, trong khi `open_arm_5dof_kinematics.m` dùng `e = −17.9 mm` (lệch `1.0 mm` độc lập với tầm với dọc khâu).
]

@tab:dh-params tóm tắt bảng tham số Denavit–Hartenberg tương đương cho chuỗi năm khớp (đối chiếu với chuỗi ma trận cơ sở dùng trực tiếp trong MATLAB @eq:fkt).

#figure(
  table(
    columns: (0.65fr, 0.85fr, 0.9fr, 0.95fr, 0.9fr, 1.25fr),
    align: (center, center, center, center, center, left),
    table.header[*Khớp*][*$theta_i$ (biến)*][*$d_i$ (mm)*][*$a_i$ (mm)*][*$alpha_i$ (độ)*][*Ghi chú quy ước*],
    [J1 (Đế)], [$q_1$], [$H_2 = 128.0$], [0], [−90°], [Đưa trục z về trục J2],
    [J2 (Vai)], [$q_2 + 90°$], [0], [$L_1 = 120.0$], [0°], [Đứng thẳng ứng với $q_2 = 0$],
    [J3 (Khuỷu)], [$q_3$], [0], [$L_2 = 87.0$], [0°], [Song song J2],
    [J4 (Pitch)], [$q_4 - 90°$], [$e = -17.9$], [$L_3 = 35.5$], [−90°], [Chuyển sang trục J5 lệch $e$],
    [J5 (Roll)], [$q_5$], [$L_G = 92.05$], [0], [0°], [Dọc trục tới tâm đầu kẹp],
  ),
  caption: [Bảng thông số Denavit–Hartenberg hiệu chỉnh tương đương cho tay máy `open_arm_5dof` (mốc MATLAB)],
) <tab:dh-params>

Đặt các góc tuyệt đối trong mặt phẳng đứng và tổng đoạn cổ tay – tay kẹp là $L_(34) = L_3 + L_G = 127.55" mm"$:

$ alpha_2 = q_2, quad alpha_3 = q_2 + q_3, quad alpha_4 = phi = q_2 + q_3 + q_4 $ <eq:abs-angles>

Khoảng cách hướng tâm $r$ và độ cao $Y$ của đầu kẹp trong mặt phẳng tay là:

$ r &= L_1 sin alpha_2 + L_2 sin alpha_3 + L_(34) sin phi \
  Y &= H_2 + L_1 cos alpha_2 + L_2 cos alpha_3 + L_(34) cos phi $ <eq:fk-ry>

Chuyển sang toạ độ thế giới bằng phép quay $R_y(q_1)$ quanh trục thẳng đứng có bù độ lệch $e$:

$ p = mat(X; Y; Z) = R_y(q_1) mat(-r; Y; e) = mat(-r cos q_1 + e sin q_1; Y; r sin q_1 + e cos q_1) $ <eq:fk-world>

Dạng ma trận biến đổi thuần nhất $4 times 4$ kiểm chứng độc lập trong hàm `fkT(q)` được viết trực tiếp từ chuỗi khâu nối tiếp:

#{
  set text(size: 11.2pt)
  [$ T(q) = R_y(q_1) T_y(H_2) R_z(q_2) T_y(L_1) R_z(q_3) T_y(L_2) R_z(q_4) T_y(L_3) T_z(e) R_y(q_5) T_y(L_G) $ <eq:fkt>]
}

Trong phép thử ngẫu nhiên `2 000` tư thế (Mục 5.1), sai lệch lớn nhất giữa @eq:fk-world và @eq:fkt chỉ ở mức làm tròn dấu phẩy động IEEE 754 (`1.2 × 10⁻¹³ mm`).

== Lời giải giải tích động học nghịch và phân tích kỳ dị

Cho trước toạ độ đích đầu kẹp $p = (X, Y, Z)$, góc nghiêng bàn tay $phi$ (chúc thẳng xuống ứng với $phi = pi = 180 degree$) và góc xoay cổ tay cục bộ $"roll" = q_5$, bài toán động học nghịch được giải đóng qua ba bước:

*Bước 1 — Giải góc xoay đế $q_1$ có bù độ lệch $e$:* Tính bán kính chiếu mặt bằng $rho = sqrt(X^2 + Z^2)$ và góc phương vị $psi = "atan2"(Z, -X)$. Hệ không có nghiệm khi $rho < |e| = 17.9" mm"$ (điểm đích lọt vào hình trụ mù quanh tâm đế). Với $rho >= |e|$, có hai nhánh hình học:

$ (q_1, r) = cases(
  (psi - arcsin(e / rho), thin +sqrt(rho^2 - e^2)) & "nhánh trước",
  (psi - pi + arcsin(e / rho), thin -sqrt(rho^2 - e^2)) & "nhánh sau"
) $ <eq:ik-q1>

*Bước 2 — Đưa về tâm cổ tay J4 và giải tam giác phẳng hai khâu:* Đặt $(r_w, y_w)$ là toạ độ tâm khớp J4 quy về gốc J2:

$ r_w = r - L_(34) sin phi, quad y_w = Y - L_(34) cos phi - H_2 $ <eq:ik-uv>

Áp dụng định lý cosin cho tam giác (J2, J3, J4):

$ c_3 = cos q_3 = (r_w^2 + y_w^2 - L_1^2 - L_2^2) / (2 L_1 L_2) $ <eq:ik-c3>

Điểm đích nằm trong tầm với phẳng khi $|c_3| <= 1$. Hai nghiệm khuỷu tương ứng $s = plus.minus 1$:

$ q_3 &= s arccos(c_3) \
  q_2 &= "atan2"(r_w, y_w) - "atan2"(L_2 sin q_3, thin L_1 + L_2 cos q_3) $ <eq:ik-q23>

*Bước 3 — Tính góc cổ tay và lọc giới hạn khớp:*

$ q_4 = "wrapToPi"(phi - q_2 - q_3), quad q_5 = "roll" $ <eq:ik-q45>

*Phân tích điểm kỳ dị và quy đổi góc hướng khay:* Tay máy xuất hiện ba trạng thái kỳ dị cần lưu ý: (i) $rho = |e|$ (mặt tiếp tuyến hình trụ mù tại đế); (ii) $c_3 = plus.minus 1$ (tay duỗi thẳng hoàn toàn hoặc gập sát hoàn toàn, mất bậc tự do hướng tâm); và (iii) khi bàn tay chúc thẳng đứng ($phi = 180 degree$) hoặc hướng thẳng lên ($phi = 0 degree$), *trục quay J5 song song với trục J1*. Lúc này, để giữ nguyên góc hướng tuyệt đối $"yaw"_"world"$ của vật trên mặt bàn khi xoay đế $q_1$, cần bù góc cổ tay theo quy luật $q_5 = q_1 - "yaw"_"world"$ (tại $phi = 180 degree$ do chiều quay đảo dấu).

Thuật toán duyệt tối đa `4` tổ hợp nghiệm (2 nhánh đế × 2 nhánh khuỷu) và trả về nghiệm hợp lệ đầu tiên trong `[q_min, q_max]`, hoặc báo `ok = false` kèm mã lý do để chặn lệnh nguy hiểm.

== Không gian làm việc và phân tích vùng tự va chạm

@fig:workspace-pair trình bày song song mặt cắt không gian làm việc $(r, Y)$ và ba tư thế đặc trưng kiểm chứng trên MATLAB (vẽ lại đồng bộ nền trắng).

#figure(
  grid(
    columns: (1.06fr, 0.94fr),
    column-gutter: 6pt,
    image("../assets/vung-lam-viec.svg", width: 100%),
    image("../assets/tu-the-dac-trung.svg", width: 100%),
  ),
  caption: [(a) Mặt cắt không gian làm việc $(r, Y)$, dải gắp $phi = 180 degree$ (CAD: `191–204 mm`; firmware: `147–204 mm`) và vùng tự va chạm cần tránh; (b) ba tư thế đặc trưng kiểm chứng trên MATLAB],
) <fig:workspace-pair>

Kết quả quét tự động chỉ ra hai đặc điểm vận hành quan trọng:
- Khi giữ bàn tay chúc thẳng ($phi = 180 degree$, cao đầu ngón `25 mm`) với *giới hạn vai hiệu dụng trong MATLAB/firmware* $q_2 in [-30 degree, +90 degree]$: theo biên CAD ($q_3 in [-135 degree, +45 degree]$), dải khả thi là *`191 – 204 mm`*; theo biên firmware thực tế ($q_3 in [-80 degree, +90 degree]$, $q_4 in [-85 degree, +90 degree]$), dải mở rộng thành *`147 – 204 mm`*. Khi nghiêng nhẹ bàn tay trong dải $phi in [170 degree, 180 degree]$, bán kính gắp firmware đạt *`147 – 227 mm`* (và đạt `239 mm` ở $phi = 165 degree$).
- Ở biên gập cực đại đồng thời `J2 ≥ +75°, J3 ≤ −120°, J4 ≤ −60°`, đế tay kẹp `07_tc_base_plate` chạm ngược vào mâm xoay `02_turret_joint1` (`6 358 mm³` chồng lấn trên mô hình B-Rep). Giới hạn bảo vệ `J3 ≥ −80°` trên firmware loại bỏ hoàn toàn nguy cơ tự va chạm này.

== Quy hoạch quỹ đạo đa thức bậc năm

Trong bài kiểm thử chu kỳ gắp – thả (`cycle_poses` của MATLAB), tay máy đi qua 8 tư thế: *Home → Trên vật → Hạ gắp → Nâng → Trên lỗ thả (xoay J5 = 45°) → Hạ thả → Nâng → Home*, kèm hai khoảng dừng `0.5 s` đóng/mở kẹp. Với vận tốc tối đa đồng bộ $omega_"max" = 67.5°\/"s"$ (bằng bước xung mặc định `15 µs / 20 ms` của firmware), tổng chu kỳ đạt *`T = 8.76 s`* và vận tốc đỉnh *`67.46 °/s`* (@fig:quy-dao), thấp hơn nhiều so với giới hạn `15 s` của đề bài.

#figure(
  image("../assets/quy-dao-bac5.svg", width: 83%),
  caption: [Góc khớp $q_1 dots.h q_5(t)$ và vận tốc góc $dot(q)(t)$ theo quỹ đạo đa thức bậc năm trong một chu kỳ gắp – thả (`T = 8.76 s`, không vượt ngưỡng `±67.5 °/s`)],
) <fig:quy-dao>

== Kiến trúc Firmware Arduino Uno R3 – Giao thức phiên bản 3

Firmware `firmware/open_arm_5dof/open_arm_5dof.ino` (`742` dòng C++ chia 9 mô-đun) điều khiển 6 servo qua `Adafruit_PWMServoDriver` [7] với các tối ưu chính:
- *Bus I2C tốc độ cao & chuẩn hoá dao động:* Gọi `Wire.setClock(400000)` (Fast Mode `400 kHz`) rút thời gian gửi 6 kênh xuống dưới `0.6 ms`; hiệu chỉnh dao động PCA9685 ở `27 MHz` (khắc phục sai lệch `~8%` của cấu hình mặc định).
- *Vòng lặp `50 Hz` không trôi pha:* Nhịp cập nhật cộng dồn `lucNhipTruoc += NHIP_MS` (`20 ms`), chỉ đồng bộ lại khi quá hạn `> 2 × NHIP_MS`.
- *Loại bỏ khựng `46 ms` do ghi EEPROM:* Chỉ thực hiện `EEPROM.put()` khi cả 6 trục đứng yên tối thiểu `3500 ms` *và* lệch góc `> 1.0°` so với bản ghi cũ.
- *Tốc độ kẹp êm và chống kẹt MG90S:* Khi chạy mượt (`M`, `G`), mỗi khớp áp dụng giới hạn tốc độ riêng (`J1..J5: 35 / 30 / 45 / 65 / 80 °/s`, kẹp `J6: 125 °/s`). Nếu lệnh mở `< 40 mm` duy trì quá `400 ms`, firmware tự nới nhẹ `2.0°` servo (`~0.65 mm`) để giảm dòng ngâm nhiệt nhưng vẫn giữ lực ép dương `~7.0°` quá điểm chạm khi gửi `G 0`.
- *Phản hồi trạng thái đồng bộ 6 trục:* Gửi định kỳ mỗi `50 ms` khi đang chạy và chốt `1` lần khi vừa dừng theo mẫu `S <H|M|L> q1 q2 q3 q4 q5 w` (`H` = giữ/đứng yên cả 6 trục, `M` = có trục đang chạy, `L` = thả lỏng). @tab:proto-v3 liệt kê 11 lệnh ASCII của giao thức v3.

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
  caption: [Tập lệnh giao tiếp USB Serial (`115 200 bps`, kết thúc bằng `\n`) của firmware phiên bản 3],
) <tab:proto-v3>

== Gắp – thả tự động bằng camera

Để vật và khay có thể nằm ở vị trí bất kỳ trong vùng làm việc, `web/control/` dùng camera sau của Samsung Galaxy A03s nhìn từ trên xuống. Hình được truyền qua cáp USB vào máy tính (`tools/a03s_pipeline`, khung `960 × 540`), toàn bộ phần xử lý chạy trong trình duyệt và lệnh khớp được gửi xuống Arduino qua WebSerial. Một lượt chạy gồm năm bước (@fig:luong-camera).

#figure(
  {
    set text(9.5pt)
    set par(first-line-indent: 0pt, justify: false, leading: 0.45em)
    let o(t, b) = box(width: 100%, height: 2.5cm, inset: 5pt, radius: 3pt, fill: rgb("#eff6ff"), stroke: 0.8pt + rgb("#1d4ed8"), align(center + horizon)[*#t* \ #b])
    let m = align(center + horizon, text(13pt, fill: rgb("#1d4ed8"))[→])
    grid(
      columns: (1fr, 10pt, 1fr, 10pt, 1fr, 10pt, 1fr, 10pt, 1fr),
      column-gutter: 2pt,
      o([(1) Chụp], [hình từ camera A03s]), m,
      o([(2) Nhận dạng], [năm ô khay, các vật trên bàn]), m,
      o([(3) Tính], [đổi sang mm, chọn góc J5, giải IK]), m,
      o([(4) Gắp – thả], [nghiêng vật vào ô rồi dựng thẳng]), m,
      o([(5) Kiểm tra], [so hình trước và sau khi thả]),
    )
  },
  caption: [Các bước của một lượt gắp – thả tự động bằng camera],
  kind: image,
) <fig:luong-camera>

*Hiệu chỉnh camera với cánh tay.* Cánh tay tự đặt khối lập phương ở nhiều chỗ trong vùng làm việc. Mỗi chỗ cho một cặp gồm điểm ảnh $(u, v)$ và toạ độ mặt bàn $(x, y)$ tính từ góc khớp bằng động học thuận. Với ít nhất bốn cặp, ma trận homography $H$ ($3 times 3$) được giải theo bình phương tối thiểu có chuẩn hoá toạ độ [12]:

$ lambda mat(x; y; 1) = H mat(u; v; 1) $ <eq:homography>

Điểm nào lệch nhiều so với số đông thì được giảm trọng số, vì khối có thể đã bị xê trong kẹp. Do $H$ chỉ đúng trên mặt bàn, vị trí camera cũng được ước lượng từ các điểm này để bù thị sai cho mặt khay và mặt trên của vật. Các điểm hiệu chỉnh lấy từ chính tư thế gắp nên một phần độ võng và sai lệch servo của tay thật được bù luôn.

*Nhận dạng ô khay và vật.* Vật và khay được tách khỏi nền giấy trắng theo màu. Các vật chạm nhau được tách bằng phép watershed. Hình dạng của vật được phân loại theo đường viền; khối lục giác và khối trụ dễ nhầm nên được so thêm với đường viền dựng từ kích thước thật. Khay có năm ô thẳng hàng cách đều `41 mm`, nên chỉ cần thấy một số ô trống là suy ra được vị trí các ô còn lại, kể cả ô đã có vật.

*Chọn góc kẹp và góc thả.* Hai má kẹp ép vào hai mặt song song của khối lập phương hoặc lục giác. Góc giữa mặt vật và má kẹp giữ nguyên từ lúc gắp tới lúc thả, nên góc J5 khi thả được chọn sao cho mặt vật trùng với mặt ô. Mỗi hình có nhiều nghiệm do tính đối xứng (chu kỳ `90°` với lập phương, `60°` với lục giác, `120°` với tam giác); chương trình chọn nghiệm nằm trong giới hạn J5 và tránh vùng sát cuối hành trình.

*Đưa vật vào ô.* Khay in có khe hở chỉ `0.55 mm` mỗi bên, nhỏ hơn sai số định vị của tay. Vì vậy vật được nghiêng `8–15°` để một góc đáy vào ô trước, sau đó mới dựng thẳng, theo ý tưởng lắp nghiêng (_tilt insertion_) trong [13]. Trong mô phỏng va chạm với sai số tay `1 mm` và `1.5°`, thả thẳng chỉ lọt khoảng `20 %`, còn nghiêng `15°` lọt `70–100 %` tuỳ hình.

*Kiểm tra sau khi thả.* Chương trình so hình trước và sau khi thả để biết phần đáy trắng của ô còn hở bao nhiêu. Nếu vật còn đứng lệch trên miệng ô, độ lệch đo được dùng để gắp lại và thả lần nữa. Nếu vật bị đổ, chương trình dừng với vật đó và báo cho người vận hành, vì hạ kẹp xuống một vật đang nằm dễ gây va chạm.
