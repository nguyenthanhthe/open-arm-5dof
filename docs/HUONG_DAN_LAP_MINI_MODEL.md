# Hướng dẫn lắp mini-model 6 biến trở WH148

Các hình dưới đây được dựng từ STL và vị trí khớp của bộ mini-model. Trong mỗi hình, **cam** là chi tiết vừa lắp, **xanh đậm** là cụm WH148 đang lắp, **vàng** là trục, màu xám là các chi tiết đã lắp. Cụm xanh là hình bao gồm cả thân, chân, ren, long đen và đai ốc. Hình minh họa vị trí lắp, không thể hiện riêng từng vòng đai ốc.

Chuẩn bị 6 biến trở đơn WH148 B10K, 6 đai ốc M7×0,75, 6 long đen, dây mềm và một mạch CD74HC4067. Kiểm tra đai ốc và trục thực tế trước khi lắp. Mô hình dùng long đen ngoài Ø13 × 0,5 mm và đai ốc dày 2,5 mm, hai mặt đối diện cách 11 mm.

Các hình tách rời dùng thân và trục mô phỏng, long đen và đai ốc được tách thành chi tiết riêng. Ba dây màu chỉ minh họa hướng ra khỏi chân, không mô phỏng toàn bộ tuyến dây hay độ cong thực tế. Xem hình tổng thể và kiểm tra thực tế để định tuyến.

## Nhìn một khớp theo chiều trục

```text
   phía thân / chân hàn                              phía tay quay

   [3 chân] [THÂN WH148] ┃ tấm in ┃ [long đen][đai ốc] ──trục khía──►
                         ┃ 2,8 mm ┃                         ╔══════════╗
             gờ chống xoay ► hốc chữ nhật                   ║ lỗ mù    ║
                                                             ║ Ø5,85    ║
                                                             ╚══════════╝
```

Đặt mặt vai ren sát mặt tấm, gờ chống xoay vào hốc chữ nhật ở mặt thân. Luồn ren qua lỗ tròn, lắp long đen và đai ốc phía trục. Siết nhẹ để cố định thân, tránh xoay đứt dây. Đưa lỗ mù của khâu kế tiếp thẳng trục và ép từ từ. Lỗ sâu 9,8 mm, độ ăn danh nghĩa 9,2 mm, còn 0,6 mm đến đáy. Đỡ cụm gần trục khi ép, tránh tỳ lực vào vỏ hoặc chân. In thử chi tiết 07 trước để kiểm tra độ chặt với trục thực.

**Chiều chân cho cả sáu khớp**. Nhìn mặt thân đang tỳ vào tấm, tìm hốc chữ nhật và khe nhỏ 1,6 mm trên vành lỗ. Cho gờ vào hốc. Trong hình học hiện tại, cụm ba chân nằm phía đối diện khe 1,6 mm. Sau khi siết, chân phải còn chỗ hàn và không chạm khâu chuyển động.

## Bước 1 · Đế và J1

![Lắp J1 trên đế và ép chi tiết 02](mini_model_images/buoc_1.png)

![Hình tách rời J1](mini_model_images/tach_roi_j1.png)


1. Hàn trước ba dây mềm vào J1, bọc cách điện từng chân. Đưa thân và dây từ dưới đế 01 lên mặt dưới kệ J1. Dẫn dây ra theo rãnh hở của đế.
2. Gắn gờ vào hốc dưới kệ, đưa ren hướng lên. Lắp long đen rồi đai ốc ở phía trên kệ.
3. Đặt đĩa của chi tiết 02 trên trục J1, mặt có lỗ mù hướng về đầu trục. Ép thẳng, để tai đứng hướng lên như hình.

## Bước 2 · Vai J2

![Lắp J2 và tay trên 03](mini_model_images/buoc_2.png)

![Hình tách rời J2](mini_model_images/tach_roi_j2.png)


Lắp thân J2 ở một bên tai đứng của 02, gờ vào hốc và chân hướng khỏi khe 1,6 mm. Ren và trục đi qua tai, long đen và đai ốc nằm bên trục. Ép đầu có lỗ mù của tay trên 03 vào trục J2. Đầu còn lại của 03 có tấm gắn J3. Giữ một vòng dây mềm tại vai.

## Bước 3 · Khuỷu J3

![Lắp J3 và cẳng tay 04](mini_model_images/buoc_3.png)

![Hình tách rời J3](mini_model_images/tach_roi_j3.png)


Lắp J3 vào tấm ở đầu xa của 03, thân ở mặt có hốc gờ. Đưa ren qua tấm, lắp long đen và đai ốc phía trục. Ép đầu lỗ mù của 04 lên trục J3. Đầu có tấm còn lại của 04 dành cho J4. Chừa dây võng tại khớp khuỷu.

## Bước 4 · Cổ tay J4

![Lắp J4 và cổ tay 05](mini_model_images/buoc_4.png)

![Hình tách rời J4](mini_model_images/tach_roi_j4.png)


Gắn thân J4 vào mặt có hốc trên tấm cuối 04, đặt gờ và chân theo quy tắc chung. Lắp long đen, đai ốc ở mặt phía trục. Ép lỗ mù của 05 lên trục J4. Giá tròn đứng ở đầu xa 05 dành cho J5.

## Bước 5 · Xoay cổ tay J5

![Lắp J5 và tay cầm 06](mini_model_images/buoc_5.png)

![Hình tách rời J5](mini_model_images/tach_roi_j5.png)


Lắp J5 vào giá đứng của 05. Trục J5 hướng dọc theo phần tay cầm 06. Đưa thân vào phía có hốc, căn gờ và xoay cụm chân ra phía đối diện khe. Lắp long đen, đai ốc, sau đó ép đầu lỗ mù của 06 vào trục J5. Chừa vòng dây đủ rộng cho chuyển động xoay J5.

## Bước 6 · Lệnh kẹp J6

![Lắp J6 và cần 07](mini_model_images/buoc_6.png)

![Hình tách rời J6](mini_model_images/tach_roi_j6.png)


Gắn J6 vào tấm ở đầu 06, thân ở phía hốc gờ. Sau khi lắp long đen và đai ốc, ép cần 07 vào trục. Cần 07 điều khiển lệnh đóng mở của kẹp trên tay máy. Căn vị trí điện theo hệ điều khiển trước khi ép chặt. Không xoay vượt điểm dừng của biến trở.

## Bệ nâng 08

Bắt đế 01 lên bệ 08 cao 110 mm khi cần xoay phối hợp hết dải. Tarô các lỗ mù và neo bệ vào bàn theo hướng dẫn `PRINT_README.txt` bên trong gói in [`open_arm_5dof_mini_and_shapes_print.zip`](../cad/stl/open_arm_5dof_mini_and_shapes_print.zip). Dùng đầu vít và long đen cao tổng cộng tối đa 3 mm trên mặt đế. Luồn dây J1 ra rãnh trước khi siết. Với đế đặt trực tiếp trên bàn, tư thế J2 = J3 = −90° có thể làm tay chạm bàn.

## Đi dây

```text
 J6 ───┐
 J5 ───┤  dây dọc 06 ── vòng mềm tại J5
 J4 ───┤  dây dọc 05 ── vòng mềm tại J4
 J3 ───┤  dây dọc 04 ── vòng mềm tại J3
 J2 ───┤  dây dọc 03 ── vòng mềm tại J2
 J1 ───┴── ra rãnh đế 01 ── vòng mềm tại J1 ──► CD74HC4067
```

Dùng dây mềm, đánh dấu J1…J6 tại hai đầu. Cố định dây dọc mặt ngoài từng khâu bằng dây rút hoặc băng mềm, chừa vòng tại mỗi khớp. Tránh lỗ ép, mặt tựa đai ốc và vùng chuyển động. Hình dây ở đây là tuyến đề xuất, chưa được kiểm chứng va chạm dây trong mô phỏng. Xoay chậm từng khớp và kiểm tra dây không bị căng hay kẹp.

## Nối CD74HC4067

Ngắt nguồn khi đấu dây. Với mỗi biến trở, chân giữa là tín hiệu. Hai chân ngoài tạo hai đầu điện trở. Để kiểm tra, dùng đồng hồ đo khoảng 10 kΩ giữa hai chân ngoài và điện trở giữa chân giữa với một chân ngoài thay đổi khi xoay.

| Biến trở | Chân giữa | Một chân ngoài | Chân ngoài còn lại |
|---|---|---|---|
| J1 | C0 | GND chung | 5V chung |
| J2 | C1 | GND chung | 5V chung |
| J3 | C2 | GND chung | 5V chung |
| J4 | C3 | GND chung | 5V chung |
| J5 | C4 | GND chung | 5V chung |
| J6 | C5 | GND chung | 5V chung |

| CD74HC4067 | Nối Arduino Uno |
|---|---|
| VCC | 5V |
| GND và EN | GND |
| SIG hoặc COM | A0 |
| S0, S1, S2, S3 | D2, D3, D4, D5 tương ứng |

```text
5V ──┬── ngoài WH148 J1…J6
     └── VCC CD74HC4067
GND ─┬── ngoài còn lại WH148 J1…J6
     ├── GND và EN CD74HC4067
     └── GND Arduino
giữa J1…J6 ──► C0…C5
SIG ──► A0       S0…S3 ──► D2…D5
```

Kiểm tra nhãn chân thực tế trên module CD74HC4067 vì thứ tự bố trí trên các mạch có thể khác nhau. Nếu số đọc tăng ngược chiều mong muốn, đảo hai dây ngoài của biến trở tương ứng khi đã ngắt nguồn, hoặc đảo chiều trong phần mềm. Trước khi nối điều khiển tay máy, kiểm tra từng kênh thay đổi liên tục và hiệu chuẩn hai đầu hành trình.

Xem thêm [assembly Home 3D](../cad/stl/mini_model/assembly_mini_model_home.glb), [assembly có bệ](../cad/stl/mini_model/assembly_riser_home.glb) và [báo cáo kiểm chứng](../cad/stl/mini_model/VERIFICATION.md).
