#import "../uet.typ": *

= Cơ sở lý thuyết

#y-chinh[
  Chương này nêu năm kiến thức cần dùng: mô tả vị trí cánh tay, điều khiển servo, tay kẹp bánh răng, tính mô-men và tạo chuyển động êm. Mỗi mục đều nói rõ dùng vào việc gì.
]

== Cánh tay nối tiếp năm khớp

Cánh tay gồm các khâu nối đuôi nhau, mỗi khớp quay quanh một trục. Khớp trước quay thì mọi khâu phía sau quay theo. Năm khớp chia làm ba nhóm việc:

- *J1 (đế)* quay cả cánh tay sang trái hoặc phải.
- *J2 (vai), J3 (khuỷu), J4 (cổ tay)* có trục song song nhau. Ba khớp này cùng quyết định đầu kẹp vươn xa bao nhiêu, cao bao nhiêu và chúc xuống bao nhiêu độ.
- *J5 (xoay bàn tay)* xoay vật quanh trục của bàn tay để cạnh vật trùng với cạnh ô.

== Từ góc khớp ra vị trí và ngược lại

*Dùng để làm gì:* camera cho biết vật nằm ở đâu, còn servo chỉ hiểu góc quay. Cần một phép tính đổi qua lại giữa hai thứ này.

- *Động học thuận:* biết góc các khớp, tính vị trí đầu kẹp.
- *Động học nghịch:* biết vị trí cần tới, tính góc các khớp. Robot dùng chiều này mỗi khi đi gắp vật.

Cách làm chuẩn là gắn vào mỗi khâu một hệ toạ độ, rồi dùng quy ước Denavit–Hartenberg (D-H) [1, 2] để mô tả khâu sau nằm ở đâu so với khâu trước. Mỗi khâu cần bốn số: góc quay $theta_i$, khoảng dời dọc trục $d_i$, chiều dài khâu $a_i$ và góc giữa hai trục $alpha_i$. Bốn số đó tạo thành một ma trận:

$ A_i = mat(
  cos theta_i, -sin theta_i cos alpha_i, sin theta_i sin alpha_i, a_i cos theta_i;
  sin theta_i, cos theta_i cos alpha_i, -cos theta_i sin alpha_i, a_i sin theta_i;
  0, sin alpha_i, cos alpha_i, d_i;
  0, 0, 0, 1
) $ <eq:dh>

Ba cột đầu cho biết hướng của khâu, cột cuối cho biết vị trí. Nhân các ma trận từ đế ra tới bàn tay thì được vị trí và hướng của đầu kẹp (áp dụng ở Chương 4):

$ T = A_1 A_2 A_3 A_4 A_5 $ <eq:chain>

== Điều khiển góc của servo

*Dùng để làm gì:* đổi góc cần quay thành tín hiệu điện gửi cho servo. Servo là động cơ có sẵn hộp số và mạch tự giữ góc. Cứ 20 ms nó nhận một xung điện, độ rộng của xung quyết định góc quay:

$ t_"xung" = 500 + theta / 180 degree dot 2000 quad (mu"s") $ <eq:pwm>

Trong đó $theta$ là góc cần quay. @fig:xung cho thấy ba mức xung và vị trí cần servo tương ứng.

#figure(
  image("../assets/xung-servo.svg", width: 82%),
  caption: [Xung càng rộng thì servo quay càng nhiều. Bề rộng xung được vẽ đúng tỉ lệ với chu kỳ 20 ms],
) <fig:xung>

Mạch PCA9685 [5] tạo xung cho cả sáu servo. Nó chia 20 ms thành 4096 nấc, nên bước quay nhỏ nhất là khoảng 0.44°. Khi đầu kẹp cách đế 200 mm, một nấc làm đầu kẹp dịch khoảng *1.5 mm*. Chỉ dựa vào servo thì robot không thể đặt vật chính xác hơn mức này.

Servo loại này không báo góc thật về Arduino. Chương trình chỉ biết góc đã ra lệnh, không biết servo có tới nơi hay chưa. Vì vậy nhóm dùng thêm camera để kiểm tra.

== Tay kẹp bánh răng – thanh răng

*Dùng để làm gì:* tính tay kẹp giữ được vật nặng bao nhiêu. Servo quay một bánh răng nằm giữa hai thanh răng. Bánh răng quay thì hai thanh răng trượt ngược chiều nhau, nên hai ngón kẹp luôn khép vào giữa (@fig:rang). Bánh răng có $z$ răng và mô-đun $m$ thì bán kính vòng chia là $R = m z \/ 2$.

#figure(
  image("../assets/tay-kep-rang.png", width: 74%),
  caption: [Bộ phận kẹp khi mở hết (trái) và khi khép còn khoảng 12 mm (phải). Bánh răng màu vàng quay tại chỗ, hai ngón màu xanh trượt ngược chiều nhau. Vỏ tay kẹp được ẩn đi để thấy răng],
) <fig:rang>

Mô-men $tau$ của servo chia đều cho hai thanh răng, nên lực ép của mỗi ngón là:

$ F = tau / (2 R) $ <eq:rack-f>

Vật không rơi nhờ ma sát ở hai mặt tiếp xúc. Với hệ số ma sát $mu$, khối lượng lớn nhất giữ được là ($g$ là gia tốc trọng trường):

$ m_"max" = (2 mu F) / g = (mu tau) / (g R) $ <eq:grip-mass>

== Mô-men mà mỗi khớp phải chịu

*Dùng để làm gì:* chọn servo đủ khoẻ. Trọng lượng của phần tay phía ngoài luôn kéo khớp quay xuống. Mô-men do trọng lực bằng tổng của từng trọng lượng nhân với khoảng cách nằm ngang từ nó tới khớp:

$ tau_i = sum_k m_k g (r_k - r_i) $ <eq:static-torque>

Trong đó $m_k$ là khối lượng từng phần, $r_k - r_i$ là khoảng cách nằm ngang. Nặng nhất là khi tay duỗi thẳng ngang. Nhóm yêu cầu mô-men này dưới 80 % sức tối đa của servo (mô-men kẹt), để còn dư sức khi tăng tốc.

== Chuyển động êm bằng đa thức bậc năm

*Dùng để làm gì:* để tay không giật khi bắt đầu và khi dừng. Nếu servo nhảy ngay tới góc mới, tay sẽ rung và vật dễ tuột. Vì vậy mỗi đoạn dài $T$ giây đi theo đa thức bậc năm [1, 2]:

$ q(t) = q_"đầu" + (q_"cuối" - q_"đầu") (10 xi^3 - 15 xi^4 + 6 xi^5), quad xi = t / T $ <eq:quintic-q>

Biến $xi$ chạy từ 0 đến 1. Ở hai đầu, tốc độ và gia tốc đều bằng 0 nên tay không giật. Tốc độ lớn nhất bằng 1.875 lần tốc độ trung bình. Để không vượt tốc độ cho phép $omega_"max"$, cả năm khớp dùng chung thời gian $T$, tính theo khớp quay nhiều nhất:

$ T = 1.875 (max |Delta q|) / omega_"max" $ <eq:quintic-T>
