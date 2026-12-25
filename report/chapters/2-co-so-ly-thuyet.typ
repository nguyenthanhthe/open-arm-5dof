#import "../uet.typ": *

= Cơ sở lý thuyết

== Tay máy chuỗi hở năm bậc tự do

Cánh tay robot `open_arm_5dof` thuộc lớp tay máy nối tiếp chuỗi hở (*serial open-chain manipulator*) gồm năm khớp quay đơn trục (R–R–R–R–R) nối tiếp từ đế cố định đến khâu tác động cuối:
- *Khớp J1 (Base Yaw):* Quay quanh trục thẳng đứng $Y$, xác định mặt phẳng đứng làm việc của toàn bộ cánh tay.
- *Khớp J2 (Shoulder Pitch), J3 (Elbow Pitch), J4 (Wrist Pitch):* Ba khớp quay có trục song song với nhau (song song trục $Z$ của hệ trục cánh tay) và vuông góc với mặt phẳng làm việc, tạo thành cơ cấu phẳng ba khâu xác định đồng thời bán kính vươn $r$, độ cao $Y$ và góc nghiêng mặt bích cổ tay $phi$.
- *Khớp J5 (Wrist Roll):* Quay quanh trục dọc của cổ tay vuông góc với mặt bích tay kẹp, cho phép xoay định hướng ngón kẹp độc lập với góc xoay đế J1.

So với cấu hình 4 bậc tự do, việc bổ sung khớp J5 mang lại bậc tự do thứ năm về hướng (*roll*), đặc biệt cần thiết khi gắp các vật không đối xứng trục (như khối lăng trụ tam giác hoặc quả trứng đặt nghiêng) và thả vào các lỗ định hình được bố trí tự do trên mặt phẳng khay.

== Phép biến đổi thuần nhất và quy ước Denavit–Hartenberg

Để biểu diễn vị trí và hướng của mỗi khâu trong không gian ba chiều, người ta gắn vào từng khâu một hệ toạ độ Descartes cục bộ và sử dụng ma trận biến đổi thuần nhất $4 times 4$ [1, 2]:

$ T = mat(R, p; 0^top, 1) in "SE"(3), quad R in "SO"(3), quad p in bb(R)^3 $ <eq:se3>

Theo quy ước Denavit–Hartenberg (D-H) chuẩn, mối quan hệ giữa hệ toạ độ khâu $i - 1$ và khâu $i$ được mô tả bởi bốn tham số gồm góc khớp $theta_i$, độ dời dọc trục khớp $d_i$, chiều dài khâu $a_i$ và góc xoắn $alpha_i$:

$ A_i = mat(
  cos theta_i, -sin theta_i cos alpha_i, sin theta_i sin alpha_i, a_i cos theta_i;
  sin theta_i, cos theta_i cos alpha_i, -cos theta_i sin alpha_i, a_i sin theta_i;
  0, sin alpha_i, cos alpha_i, d_i;
  0, 0, 0, 1
) $ <eq:dh>

Trong mô hình lập trình thực tế, mỗi phép quay và tịnh tiến dọc theo các trục chính ($X, Y, Z$) cũng có thể viết trực tiếp dưới dạng tích chuỗi các ma trận thuần nhất cơ sở $R_y(q_1)$, $T_y(H_2)$, $R_z(q_2)$, ..., giúp biểu thức gọn rõ, khớp hoàn toàn với hệ toạ độ mặc định của SolidWorks và OpenCASCADE (trục $Y$ hướng lên) mà không phát sinh nhầm dấu khi hiệu chuẩn ngoài thực tế. Vị trí và tư thế của đầu kẹp nhận được qua phép nhân chuỗi:

$ T_"tip"(q) = product_(i=1)^(5) T_i(q_i) $ <eq:chain>

Bài toán *động học thuận* (FK) xác định $T_"tip"$ khi biết vector góc khớp $q = [q_1, q_2, q_3, q_4, q_5]^top$. Ngược lại, bài toán *động học nghịch* (IK) tìm $q$ thoả mãn vị trí đích $p = (X, Y, Z)$, góc nghiêng bàn tay $phi$ và góc xoay cổ tay $q_5$ trong phạm vi giới hạn cơ khí của từng khớp.

== Động cơ servo RC và điều chế độ rộng xung PWM

Động cơ servo RC là cơ cấu chấp hành vòng kín nội bộ tích hợp sẵn động cơ một chiều, hộp giảm tốc kim loại, biến trở phản hồi góc trục ra và mạch so sánh vị trí. Góc đặt của servo được truyền dưới dạng tín hiệu điều chế độ rộng xung (PWM) chu kỳ `20 ms` (tần số `50 Hz`). Đối với các dòng servo MG996R [3] và MG90S [4] sử dụng trong đề tài, dải xung tiêu chuẩn từ `500 µs` đến `2500 µs` tương ứng tuyến tính với góc trục ra từ $0 degree$ đến $180 degree$:

$ t_"xung" = 500 + theta_"servo" / 180 degree dot 2000 quad (mu"s") $ <eq:pwm>

Trong hệ thống nhúng, mạch mở rộng PCA9685 [5] giao tiếp qua bus I2C và tạo xung PWM độ phân giải 12-bit (`4096` mức trên mỗi chu kỳ `20 ms`). Bước lượng tử thời gian tối thiểu của mỗi mức đếm là:

$ Delta t_"min" = (20 000 thin mu"s") / 4096 approx 4.88 thin mu"s" $ <eq:pca-res>

Đổi sang độ phân giải góc trên trục servo:

$ Delta theta_"min" = (4.88 thin mu"s") / (2000 thin mu"s") dot 180 degree approx 0.44 degree $ <eq:pca-deg>

Ở biên vùng làm việc cách tâm đế khoảng $R = 335" mm"$, sai số rời rạc hoá tối đa do bộ đếm 12-bit tại khớp đế J1 là $R dot Delta theta_"min" approx 335 dot (0.4395 pi / 180) approx 2.57" mm"$, còn ở bán kính gắp tiêu chuẩn `200 mm` chỉ khoảng `1.53 mm`. Điều này cho thấy việc lựa chọn tần số `50 Hz` và hiệu chuẩn bộ dao động `27 MHz` của PCA9685 đóng vai trò then chốt để đạt độ chính xác `±3 mm`.

Do vi điều khiển không đọc ngược biến trở bên trong servo, toàn bộ hệ thống hoạt động ở chế độ *vòng hở ở cấp điều khiển trung tâm*. Độ chính xác thực tế phụ thuộc trực tiếp vào độ cứng vững của khâu, việc loại bỏ khe hở lắp ghép (*backlash*) và biên dự phòng mô-men của động cơ so với tải trọng.

== Cơ cấu kẹp song song bánh răng – thanh răng

Cơ cấu tay kẹp song song chuyển đổi chuyển động quay của servo MG90S thành chuyển động tịnh tiến đối xứng của hai ngón kẹp thông qua một bánh răng trụ ăn khớp đồng thời với hai thanh răng bố trí ngược phía nhau. Với bánh răng có mô-đun $m$ và số răng $z$, đường kính và bán kính vòng chia được xác định bởi:

$ d_p = m dot z, quad R_"pitch" = d_p / 2 $ <eq:gear-d>

Khi trục servo truyền mô-men $tau_"servo"$ (đơn vị `N·m`) vào bánh răng, mô-men này chia đều cho hai thanh răng, nên lực đẩy lên mỗi thanh răng trong trạng thái lý tưởng (bỏ qua ma sát ray) bằng:

$ F_n = tau_"servo" / (2 R_"pitch") $ <eq:rack-f>

Do hai ngón kẹp ép đồng thời từ hai phía lên vật thể có hệ số ma sát tiếp xúc $mu$ giữa vật và bề mặt má kẹp, tổng lực ma sát giữ vật chống lại trọng lực là:

$ F_"giữ" = 2 mu F_n = (mu tau_"servo") / R_"pitch" $ <eq:grip-hold>

Từ @eq:grip-hold, khối lượng vật cực đại giữ được theo phương thẳng đứng với hệ số sử dụng mô-men an toàn $eta$ (ví dụ $eta = 0.5$ để tránh quá nhiệt servo) là:

$ m_"max" = (eta dot F_"giữ") / g = (eta mu tau_"stall") / (g dot R_"pitch") $ <eq:grip-mass>

*Quy ước đơn vị mô-men:* Các bảng thông số servo RC thường công bố mô-men theo đơn vị lực kỹ thuật `kgf·cm` (hay viết tắt là `kg·cm`), với hệ số quy đổi sang hệ SI là `1 kgf·cm = 0.0981 N·m` (`g = 9.81 m/s²`). Khi thay đồng thời `tau_stall` theo `kgf·cm` và `R_pitch` theo `cm` vào @eq:grip-mass, gia tốc trọng trường $g$ tự triệt tiêu về trị số: $m_"max" ["kg"] = (2 eta mu tau_"stall" ["kgf·cm"]) / (R_"pitch" ["cm"])$.

== Tĩnh học mô-men khớp

Mô-men tĩnh lớn nhất đặt lên các khớp pitch (J2, J3, J4) xuất hiện khi cánh tay vươn ngang hoàn toàn (các khâu nằm ngang so với phương thẳng đứng). Theo nguyên lý cân bằng tĩnh, mô-men trọng lực tổng cộng tại khớp thứ $i$ (theo hệ SI là `N·m`, chia `0.0981` để đổi sang `kgf·cm`) bằng tổng tích trọng lượng và cánh tay đòn nằm ngang của toàn bộ các khâu, động cơ và tải trọng nằm phía sau khớp đó:

$ tau_i = sum_(k in cal(D)_i) m_k g (r_k - r_i) + m_"tải" g (r_"tải" - r_i) $ <eq:static-torque>

trong đó $cal(D)_i$ là tập hợp tất cả các phần tử vật chất từ khớp $i$ đến đầu kẹp, $r_k - r_i$ là khoảng cách chiếu theo phương ngang tới trục khớp $i$. Khi in 3D bằng công nghệ FDM, khối lượng thực của chi tiết nhựa phụ thuộc mạnh vào mật độ lấp đầy (*infill*). Do đó mô hình tính toán cần áp dụng hệ số khối lượng hiệu dụng $k in (0, 1]$ (với `30–40%` gyroid infill và 4 lớp vỏ thành, khối lượng tương đương khoảng $k = 0.5$ so với thể tích đặc). Tỷ lệ tải tĩnh $lambda_i = tau_i / tau_"stall"$ nên được giữ dưới `80%` ở điện áp làm việc `6.0 V` để đảm bảo servo còn đủ mô-men dự phòng cho gia tốc động và bù sụt áp nguồn.

== Quy hoạch quỹ đạo đa thức bậc năm

Nếu truyền trực tiếp góc đích dạng bước nhảy tới servo, gia tốc tức thời sẽ rất lớn, gây rung lắc kết cấu nhựa, làm trượt vật kẹp và tạo đỉnh dòng khởi động kéo sụt áp nguồn. Để đảm bảo cả vị trí, vận tốc và gia tốc đều liên tục, mỗi đoạn chuyển động từ $q_0$ đến $q_1$ trong thời gian $T$ sử dụng đa thức chuẩn hoá bậc năm (*quintic polynomial*) [1, 2]:

$ s(xi) = 10 xi^3 - 15 xi^4 + 6 xi^5, quad xi = t / T in [0, 1] $ <eq:quintic-s>

Biểu thức góc, vận tốc và gia tốc của khớp thứ $j$ lần lượt là:

$ q_j(t) = q_(j,0) + Delta q_j dot (10 xi^3 - 15 xi^4 + 6 xi^5) $ <eq:quintic-q>
$ dot(q)_j(t) = (Delta q_j) / T (30 xi^2 - 60 xi^3 + 30 xi^4) $ <eq:quintic-v>
$ dot.double(q)_j(t) = (Delta q_j) / T^2 (60 xi - 180 xi^2 + 120 xi^3) $ <eq:quintic-a>

Tại biên $xi = 0$ và $xi = 1$, ta có $dot(q)_j = 0$ và $dot.double(q)_j = 0$. Vận tốc cực đại đạt được tại giữa hành trình ($xi = 0.5$) và gia tốc cực đại đạt tại $xi = (3 plus.minus sqrt(3))/6$:

$ |dot(q)_(j,max)| = 1.875 |Delta q_j| / T, quad |dot.double(q)_(j,max)| approx 5.774 |Delta q_j| / T^2 $ <eq:quintic-vmax>

Để toàn bộ năm khớp khởi hành và kết thúc đồng bộ mà không vượt quá vận tốc góc tối đa cho phép $omega_"max"$, thời gian di chuyển chung $T$ của đoạn được chọn theo khớp có biên độ góc lớn nhất (với chặn dưới $T_"min" = 0.3" s"$):

$ T = max(1.875 (max_j |Delta q_j|) / omega_"max", thin T_"min") $ <eq:quintic-T>
