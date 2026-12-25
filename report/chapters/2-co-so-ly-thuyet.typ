#import "../uet.typ": *

= Cơ sở lý thuyết

#y-chinh[
  Chương này trình bày năm cơ sở lý thuyết của đề tài: động học cánh tay, điều khiển servo, cơ cấu kẹp bánh răng – thanh răng, mô-men tĩnh tại các khớp và quỹ đạo chuyển động bậc năm. Mỗi mục nêu rõ mục đích áp dụng trong đề tài.
]

== Cấu trúc cánh tay nối tiếp năm khớp

Cánh tay nối tiếp gồm các khâu liên kết với nhau qua các khớp quay. Khi một khớp quay, toàn bộ các khâu phía sau quay theo. Năm khớp của cánh tay được chia thành ba nhóm chức năng:

- *J1 (đế)* quay cả cánh tay sang trái hoặc phải.
- *J2 (vai), J3 (khuỷu), J4 (cổ tay)* có trục song song với nhau. Ba khớp này quyết định độ vươn, độ cao và góc nghiêng của đầu kẹp.
- *J5 (xoay bàn tay)* xoay vật quanh trục của bàn tay để cạnh vật song song với cạnh ô.

== Động học thuận và động học nghịch

*Mục đích:* camera cung cấp vị trí của vật, trong khi servo được điều khiển theo góc quay. Động học cho phép chuyển đổi giữa hai đại lượng này.

- *Động học thuận:* tính vị trí đầu kẹp từ góc các khớp.
- *Động học nghịch:* tính góc các khớp từ vị trí mong muốn của đầu kẹp. Robot giải bài toán này trong mỗi lần gắp vật.

Phương pháp tiêu chuẩn là gắn một hệ toạ độ vào mỗi khâu và dùng quy ước Denavit–Hartenberg (D-H) [1, 2] để mô tả vị trí của khâu sau so với khâu trước. Mỗi khâu được đặc trưng bởi bốn thông số: góc quay $theta_i$, khoảng dời dọc trục $d_i$, chiều dài khâu $a_i$ và góc giữa hai trục $alpha_i$. Bốn thông số này tạo thành ma trận biến đổi:

$ A_i = mat(
  cos theta_i, -sin theta_i cos alpha_i, sin theta_i sin alpha_i, a_i cos theta_i;
  sin theta_i, cos theta_i cos alpha_i, -cos theta_i sin alpha_i, a_i sin theta_i;
  0, sin alpha_i, cos alpha_i, d_i;
  0, 0, 0, 1
) $ <eq:dh>

Ba cột đầu cho biết hướng của khâu, cột cuối cho biết vị trí. Tích của các ma trận từ đế đến bàn tay cho vị trí và hướng của đầu kẹp (áp dụng ở Chương 4):

$ T = A_1 A_2 A_3 A_4 A_5 $ <eq:chain>

== Điều khiển góc quay của servo

*Mục đích:* chuyển góc quay mong muốn thành tín hiệu điện điều khiển servo. Servo là động cơ tích hợp hộp số và mạch giữ góc. Servo nhận một xung điện theo chu kỳ 20~ms, trong đó độ rộng xung quyết định góc quay:

$ t_"xung" = 500 + theta / 180 degree dot 2000 quad (mu"s") $ <eq:pwm>

Trong đó $theta$ là góc quay mong muốn. @fig:xung minh hoạ ba mức xung và vị trí tương ứng của cần servo.

#figure(
  image("../assets/xung-servo.svg", width: 82%),
  caption: [Quan hệ giữa độ rộng xung và góc quay của servo. Độ rộng xung được vẽ đúng tỉ lệ với chu kỳ 20~ms],
) <fig:xung>

Mạch PCA9685 [5] tạo xung cho cả sáu servo. Mạch chia chu kỳ 20~ms thành 4096 mức, tương ứng với bước quay nhỏ nhất khoảng 0.44°. Khi đầu kẹp cách trục đế 200~mm, một bước quay làm đầu kẹp dịch chuyển khoảng *1.5~mm*. Đây là giới hạn độ phân giải vị trí của robot khi chỉ dựa vào servo.

Loại servo này không phản hồi góc thực tế về Arduino. Chương trình chỉ biết góc đã ra lệnh mà không xác nhận được servo đã đạt góc đó hay chưa. Vì vậy, nhóm dùng camera để kiểm tra kết quả sau khi thả vật.

== Cơ cấu kẹp bánh răng – thanh răng

*Mục đích:* xác định khối lượng lớn nhất mà tay kẹp giữ được. Servo dẫn động một bánh răng đặt giữa hai thanh răng. Khi bánh răng quay, hai thanh răng trượt ngược chiều nhau, nhờ đó hai ngón kẹp luôn khép đều về giữa (@fig:rang). Với bánh răng có $z$ răng và mô-đun $m$, bán kính vòng chia là $R = m z \/ 2$.

#figure(
  image("../assets/tay-kep-rang.png", width: 56%),
  caption: [Cơ cấu kẹp khi mở hoàn toàn (trái) và khi khép còn khoảng 12~mm (phải). Bánh răng (màu vàng) dẫn động hai ngón kẹp (màu xanh) trượt ngược chiều nhau. Vỏ tay kẹp được ẩn để thể hiện bộ truyền],
) <fig:rang>

Mô-men $tau$ của servo được chia đều cho hai thanh răng, do đó lực ép của mỗi ngón là:

$ F = tau / (2 R) $ <eq:rack-f>

Vật được giữ nhờ lực ma sát tại hai mặt tiếp xúc. Với hệ số ma sát $mu$ và gia tốc trọng trường $g$, khối lượng lớn nhất giữ được là:

$ m_"max" = (2 mu F) / g = (mu tau) / (g R) $ <eq:grip-mass>

== Mô-men tĩnh tại các khớp

*Mục đích:* lựa chọn servo có mô-men phù hợp. Trọng lượng của các phần phía ngoài mỗi khớp tạo ra mô-men tải lên khớp đó. Mô-men này bằng tổng các tích giữa trọng lượng và khoảng cách theo phương ngang tới khớp:

$ tau_i = sum_k m_k g (r_k - r_i) $ <eq:static-torque>

Trong đó $m_k$ là khối lượng của phần thứ $k$, $r_k - r_i$ là khoảng cách theo phương ngang. Mô-men đạt giá trị lớn nhất khi cánh tay duỗi thẳng theo phương ngang. Nhóm đặt điều kiện mô-men tải nhỏ hơn 80~% mô-men kẹt của servo để có dự trữ khi tăng tốc.

== Quỹ đạo chuyển động bậc năm

*Mục đích:* tránh giật khi cánh tay bắt đầu chuyển động và khi dừng. Nếu servo chuyển ngay tới góc mới, cánh tay bị rung và vật dễ tuột. Vì vậy, mỗi đoạn chuyển động kéo dài $T$ giây tuân theo đa thức bậc năm [1, 2]:

$ q(t) = q_"đầu" + (q_"cuối" - q_"đầu") (10 xi^3 - 15 xi^4 + 6 xi^5), quad xi = t / T $ <eq:quintic-q>

Biến $xi$ tăng từ 0 đến 1. Tại hai đầu quỹ đạo, tốc độ và gia tốc đều bằng 0 nên chuyển động không bị giật. Tốc độ lớn nhất bằng 1.875 lần tốc độ trung bình. Để không vượt tốc độ cho phép $omega_"max"$, năm khớp dùng chung thời gian $T$, xác định theo khớp có góc quay lớn nhất:

$ T = 1.875 (max |Delta q|) / omega_"max" $ <eq:quintic-T>
