# Bộ STL in 3D — open_arm_5dof

Sinh bởi `cad/tools/oa_export.py` từ các STEP xuất từ SolidWorks (`../step/`).
Mỗi file đã ở **hướng in**: mặt tiếp xúc bàn nằm ở z = 0, khung bao đặt giữa x = y = 0.
Lưới đều kín (watertight), thể tích lệch STEP dưới 0.1 %, mọi chi tiết vừa bàn 220 × 220.

## Danh sách in

| File | SL | Thể tích (cm³) | Kích thước in X × Y × Z (mm) | Hướng in | Support | Mặt bám bàn (mm²) | Mặt úp > 45° (mm²) |
|---|---|---|---|---|---|---|---|
| `01_base_tower.stl` | 1 | 141.76 | 135.7 × 130.1 × 83.0 | đáy tháp úp bàn | không | 11513 | 72 |
| `01_base_deck.stl` | 1 | 28.31 | 101.0 × 101.0 × 8.0 | mặt trên (mặt tựa tai servo) úp bàn, gối tai hướng lên | không | 6798 | 0 |
| `01_base_leg.stl` | 4 | 32.47 | 171.9 × 36.0 × 30.0 | nằm phẳng, gân hướng lên, dọc trục x | không (cầu 20 mm trên rãnh ngàm) | 4492 | 577 |
| `02_turret_joint1.stl` | 1 | 117.49 | 108.0 × 108.0 × 85.0 | đĩa úp bàn, cổ hướng lên | không (nóc hốc servo là cầu 20.5 mm; lỗ dây Ø8 giọt nước) | 8708 | 1023 |
| `03_upper_arm_joint2.stl` | 1 | 132.27 | 64.0 × 177.5 × 34.0 | nằm nghiêng: cạnh x = +17 úp bàn, hai má đứng, thớ dọc theo khâu | không (nóc hốc J3 hai mái 45° mở ra mặt -x; ống dây, lỗ dây giọt nước; chân 45° ở mép bàn) | 4788 | 282 |
| `04_forearm_joint3.stl` | 1 | 59.70 | 64.0 × 124.5 × 34.0 | nằm nghiêng: cạnh x = +17 úp bàn, hai má và hai má J4 đứng | không (má J4 nở xuống bàn, gân 45°; cửa sổ J4 mở ra mặt -x; rãnh dây luồn sau) | 2067 | 244 |
| `05b_j4_bushing.stl` | 1 | 0.44 | 13.0 × 13.0 × 6.1 | ống lót J4 in đứng, bậc flange Ø13 úp bàn | không | 118 | 0 |
| `05_wrist_pitch_joint4.stl` | 1 | 37.20 | 41.7 × 64.9 × 72.6 | úp mặt đỉnh cổ Ø32 xuống bàn (Y_DOWN), chạc J4 hướng lên | không (vành định vị J4 chân 45°, lỗ Má B giọt nước, rãnh dây +X 10x8) | 354 | 247 |
| `06_wrist_roll_adapter.stl` | 1 | 13.19 | 56.0 × 38.0 × 18.0 | mặt bích J5 úp bàn (Y_DOWN), váy trượt Ø32.4 hướng lên | không | 1963 | 0 |
| `06_collar_ring_3230.stl` | 1 | 1.89 | 38.0 × 38.0 × 6.0 | dưỡng thử cổ bạc 32.30 in phẳng (chuẩn khớp với 06) | không | 315 | 0 |
| `06_collar_ring_3240.stl` | 1 | 1.86 | 38.0 × 38.0 × 6.0 | dưỡng thử cổ bạc 32.40 in phẳng (tuỳ chọn test khe hở rộng hơn) | không | 310 | 0 |
| `06_collar_ring_3250.stl` | 1 | 1.83 | 38.0 × 38.0 × 6.0 | dưỡng thử cổ bạc 32.50 in phẳng (tuỳ chọn test khe hở) | không | 305 | 0 |
| `07_tc_base_plate.stl` | 1 | 31.70 | 55.0 × 34.0 × 24.3 | đế kẹp Techniccontroller in phẳng úp bàn (đáy đặc 100%) | không (rãnh dây -X 8.5x8 mở thông ngoài) | 1816 | 41 |
| `08_tc_rail_base.stl` | 1 | 15.64 | 60.0 × 40.0 × 13.5 | thanh ray kẹp in phẳng, rãnh trượt chữ T vát tự đỡ 45° | không (gân vát 45° tự đỡ, cầu 20 mm) | 1940 | 201 |
| `09_tc_spur_gear.stl` | 1 | 0.82 | 18.2 × 18.2 × 5.2 | bánh răng m=0.7 z=24 in phẳng (spline0.05 + cổ Ø6.2, vách 2.0 mm) | không (mái côn trong 45°) | 197 | 0 |
| `09_tc_spur_gear_spline0.10.stl` | 1 | 0.82 | 18.2 × 18.2 × 5.2 | bánh răng m=0.7 z=24 biến thể khe hở spline 0.10 mm | không (mái côn trong 45°) | 196 | 0 |
| `09_tc_spur_gear_broach480.stl` | 1 | 0.82 | 18.2 × 18.2 × 5.2 | bánh răng m=0.7 z=24 lỗ trơn Ø4.80 tự chuốt răng | không (mái côn trong 45°) | 192 | 0 |
| `10_tc_finger_a.stl` | 1 | 3.71 | 36.7 × 25.8 × 39.2 | ngón kẹp trái Techniccontroller in nằm, vát 45° gân cổ và gờ trượt | không (vát 45° tự đỡ) | 305 | 139 |
| `10_tc_finger_b.stl` | 1 | 3.71 | 36.7 × 25.8 × 39.2 | ngón kẹp phải Techniccontroller in nằm, vát 45° gân cổ và gờ trượt | không (vát 45° tự đỡ) | 305 | 139 |
| `a03s_stand_base.stl` | 1 | 130.11 | 158.5 × 194.5 × 68.0 | đế ngàm chân tháp in phẳng (Y_UP), cầu yên ngàm 20 mm | không (vát 45°, cầu 20 mm) | 7731 | 303 |
| `a03s_stand_mast_low.stl` | 1 | 91.13 | 32.0 × 209.0 × 28.0 | đoạn cột thấp in đứng | không | 5490 | 0 |
| `a03s_stand_mast_high.stl` | 1 | 91.13 | 32.0 × 209.0 × 28.0 | đoạn cột cao in đứng | không | 5490 | 0 |
| `a03s_stand_cradle_boom.stl` | 1 | 116.56 | 171.4 × 190.8 × 44.1 | tay vươn ngàm A03s xoay phẳng lưng khay 18.82° úp bàn | không (mặt lưng phẳng 100%, vát 45°) | 13421 | 6 |

Tổng thể tích đặc (kể cả 4 chân): **1152 cm³**, khoảng 1463 g PETG nếu in đặc (khoảng 731 g với 3–4 vỏ và 30 % infill).

Gợi ý in: PETG, đầu phun 0.4, lớp 0.2, 4 vỏ, 30–40 % infill (gyroid), **100% KHÔNG SUPPORT** cho mọi chi tiết (`01..10b` và `a03s_stand_*`). Bánh răng kẹp chủ động `09_tc_spur_gear` m=0.7, z=24 (kèm 2 biến thể `spline0.10` & `broach480`, in lớp 0.12–0.16 mm, không support). Lỗ mồi vít tự taro trên thân tay và giá đỡ A03s: M4 Ø3.4, M3 Ø2.5, M2 Ø1.7, M1.7 Ø1.40 (dùng chung 45× vít M4×12, không cần bu-lông dài hay đai ốc).

### Định hướng in & Quy tắc Support (v2 — 100% No Support Toàn Phần)

Toàn bộ 18 chi tiết đợt 2 và các khâu `01..03` đều in **100% không support**: `04` (`X_DOWN`), `05` (`Y_DOWN`), `06` (`Y_DOWN`), `05b` (`Z_UP`), `06_collar_ring_*` / `07` / `08` / `09*` / `10a` / `10b` / `a03s_stand_base` (`Y_UP`), `a03s_stand_mast_low/high` (`Z_UP`), và `a03s_stand_cradle_boom` (xoay phẳng lưng khay 18.82° úp bàn). Rãnh chữ T trên `08` và `10a/b` đã vát gân 45° tự đỡ; đáy `07` lấp đặc và cắt phẳng đỉnh `y_tc=-2.50`; `06` nối với `07` và `08` bằng 8 vít `M4×12` tự taro có sẵn (chỉ mua thêm 1 đĩa tròn kim loại 25T tại J4).

## Vật tư

| Linh kiện | SL | Ghi chú |
|---|---|---|
| Servo MG996R | 4 | J1 (Yaw đế), J2 (Vai Pitch), J3 (Khuỷu Pitch), J4 (Cổ tay Pitch) |
| Servo MG90S | 2 | J5 (Xoay Roll cổ tay - cổ bạc Ø32), J6 (Kẹp song song Techniccontroller m0.7 z24) |
| Horn nhôm 25T đĩa Ø20 (4 lỗ ren M3, PCD 14) | 4 | J1, J2, J3, J4 (bổ sung 1 đĩa tròn kim loại 25T cho J4) |
| Horn nhựa MG90S 4 cánh | 1 | J5 (**bắt buộc doa 4 lỗ từ Ø1.0 lên Ø1.8 mm** trước khi bắt `M1.7×5` vào lỗ mồi Ø1.40 trên `06`) |
| Bu lông M4 hoặc kẹp C bắt bàn | 4 | qua lỗ Ø4.5 ở đầu 4 chân (tuỳ chọn; không bắt bàn thì đặt hoặc kẹp C, không cần mua thêm bu-lông) |
| Vít M4×12 tự taro cho giá đỡ A03s | 6 | 3 khớp nối bậc giá đỡ A03s 4-module (`a03s_stand_*`, lỗ mồi mù Ø3.40 ăn ren 7.4 mm, 0 đai ốc — dùng chung M4×12 với cánh tay) |
| Vít tâm horn/trục (M3 & M2.5×6) | 4 M3 + 2 M2.5×6 | 4× M3 tâm horn 25T (J1–J4) + 2× M2.5×6 tâm horn J5 & bánh răng J6 `09_tc_spur_gear` |
| Arduino Uno R3 + shield PCA9685 cắm chồng | 1 bộ | trên sàn trong lòng tháp, dưới servo J1 |
| Jack DC bắt panel, ren Ø11.8 (lỗ Ø12) | 1 | nguồn servo 6 V, vách tháp phía +z ở y = 45 |
| Dây nối dài servo 3 chân 30 cm | 5 | J2–J6 |

## Vít

| Vít | SL | Vị trí | Theo |
|---|---|---|---|
| M4 × 12 tự taro, lục giác chìm | 16 | tai MG996R J1, J2, J3, J4 (4 mỗi servo) | Chuẩn 4 servo MG996R |
| M4 × 12 tự taro, lục giác chìm | 3 | trục phụ má B của J2, J3, J4 (J4 qua bạc `05b` vào lỗ mồi `04` sâu 6.5) | Trục phụ đối xứng |
| M4 × 12 tự taro, lục giác chìm | 8 | 4 chân vào tháp, 2 vít mỗi chân | Đế tháp 4 chân |
| M4 × 12 tự taro, lục giác chìm | 4 | sàn đỡ servo J1 (`01_base_deck`) vào 4 cột của tháp | Sàn đỡ hai tầng |
| M4 × 12 tự taro, lục giác chìm | 8 | 4 vít từ bích `06` lên đáy `07` + 4 vít từ sàn ray `08` xuống đỉnh `07` | Cụm tay kẹp song song |
| M3 × 6 | 15 | horn nhôm 25T: 3 (J1) + 4 (J2) + 4 (J3) + 4 (J4) | Túi horn nhôm 25T |
| M3 × 6 tự taro | 2 | Uno lên 2 trụ xa cổng (lỗ bo Ø3.2) | Cố định mạch Uno |
| M2 × 6 tự taro | 4 | 2 tai MG90S J5 (`05`) + 2 tai MG90S J6 (`07`) | Bắt servo micro MG90S |
| Vít nhỏ horn MG90S (~M1.7 × 5) | 4 | bắt 4 cánh horn J5 (đã doa Ø1.8) vào 4 lỗ mồi mù Ø1.40 dưới mặt bích `06` | Túi phụ kiện servo MG90S |

Tổng cần: 39 M4 × 12 trên cánh tay + 6 M4 × 12 cho 3 khớp giá đỡ A03s (= 45 M4 × 12), 17 M3 × 6, 4 M2 × 6, 4 vít horn MG90S (vít tự taro trên thân cánh tay & giá đỡ, 0 đai ốc).

### Phần cứng bổ sung & lưu ý lắp ráp bắt buộc

- **Khớp nối giá đỡ A03s 4-module (`a03s_stand_*`)**: **`6× M4×12` tự taro trực tiếp** vào lỗ mồi mù `Ø3.40 mm` trên PETG (độ ăn ren `7.4 mm = 1.85d`, **không cần mua M4×16 hay đai ốc M4**).
- **Vít tâm trục servo (đi kèm servo/horn)**: **`4× M3`** vít tâm horn nhôm 25T (J1–J4) + **`2× M2.5×6`** vít tâm horn nhựa J5 và bánh răng J6 (`09_tc_spur_gear`, bắt buộc siết để giữ bánh răng trên trục đồng MG90S).
- **Doa lỗ horn nhựa J5 (`MG90S-Horn-4`)**: **Bắt buộc doa lỗ trên sừng nhựa từ `Ø1.0 mm` lên `Ø1.8 mm`** trước khi bắt `M1.7×5` vào lỗ mồi mù **`Ø1.40 mm`** trên `06_wrist_roll_adapter` (khuyên chỉ cần bắt **2 vít `M1.7×5` ở 2 cánh dài `±X`** vì 2 cánh ngắn `±Z` vách mỏng `0.9 mm`, kết hợp bôi lớp mỏng keo epoxy vào hốc chữ thập `0.12 mm` của `06` để khử rơ hoàn toàn — vẫn tháo rời khỏi trục servo bằng 1 vít tâm `M2.5×6`).
- **Thứ tự lắp `TC base M4`**: Xoay **`J5 = ±90°`** trước khi siết 4 vít `TC base M4` từ bích `06` lên đáy `07` (ở `J5 = 0°`, 2 vít phía `-X` vướng vai `05`).
- **Dụng cụ siết `deck M4`**: Dùng **lục giác 3 mm (Allen key)** cho 4 vít `deck M4` sát vách trong tháp Ø102.

### Độ ăn ren (đo trên STEP ở tư thế 0)

Chiều dài ren cắn vào vật liệu = thể tích vành ren (từ chân ren tới đỉnh ren) nằm trong chi tiết nhận, chia cho diện tích vành ngoài lỗ mồi thiết kế (`oa_export.engagement`). Lỗ thông và lỗ tai cho 0.

| Nhóm | SL | Vào | Ăn ren (mm) | Đánh giá |
|---|---|---|---|---|
| M4 tai MG996R J1–J4 | 16 | tháp, `02`, `03`, `04` | 8.00…9.60 | ≥ 2 d |
| M4 trục phụ J2, J3, J4 | 3 | lỗ mồi mù `02`, `03`, `04` | 5.90…6.70 | ≥ 1.48 d; vít làm chốt, chạm đáy là cữ |
| M4 chân vào lưỡi tháp | 8 | `01_base_tower` | 6.00…6.00 | 1.5 d |
| M4 sàn đỡ servo J1 | 4 | cột của tháp | 8.00…8.00 | ≥ 2 d |
| M4×12 kẹp cụm Gripper | 8 | lỗ mồi `07_tc_base_plate` (Ø3.4) từ trên xuống & dưới lên | 7.50…10.60 | ≥ 2.4 d thuần PETG |
| M3 Uno | 2 | trụ Ø6 của tháp | 4.35…4.35 | qua bo 1.65 |
| M3 horn nhôm 25T | 15 | lỗ ren của đĩa horn | 1.89…1.89 | trọn chiều dày đĩa 2.0 (lỗ ren mô hình Ø2.53) |
| M2 tai MG90S J5–J6 | 4 | `05`, `07` | 3.30…3.30 | bắt trực tiếp lỗ mồi Ø1.7 |
| M1.7×5 horn J5 | 4 | lỗ mồi mù `06` (Ø1.40) | 2.70…2.70 | bắt từ dưới horn đã doa Ø1.8 lên bích `06` |

## Đế và linh kiện điện

Quyết định 2026-11-08: Uno + shield PCA9685 của v2rad nằm hoàn toàn trong lòng tháp trụ, hai tầng.

- **Tháp** `01_base_tower`: trụ Ø108 (lòng Ø102, thành 3), cao 83, sàn 3, 4 lưỡi ngàm cho chân ở bán kính 52…84.
- **Tầng 1** (sàn): Uno trên 4 trụ cao 4 ở đúng 4 lỗ Ø3.18 của bo (đo trên `Arduino-Uno.step`), cổng hướng +z, góc bo cách thành 0.5. Chỗ trống cho đầu vít trên bo, đo trên mô hình: Ø7.1 ở hai lỗ xa cổng, Ø4.1 ở lỗ cạnh hàng rào chân số, không có ở lỗ cạnh jack (thân jack che mép lỗ): 2 × M3 × 6 ở hai lỗ xa, 2 chốt in Ø2.9 (thấp hơn mặt bo 0.1) ở hai lỗ sát cổng. Shield cắm chồng, đáy shield cao hơn đỉnh vỏ USB-B 0.1 (dán băng cách điện lên vỏ USB); mô hình shield là khối 68.6 × 53.3 × 18.1 gồm cả giắc servo cắm đứng, đỉnh ở y = 37.9. Cửa USB-B 13 × 12 sát sàn, hốc ngoài 17 × 15 phẳng cho đầu cáp đúc; vỏ USB-B lọt vào cửa.
- **Tầng 2**: servo J1 đứng trên `01_base_deck` (sàn đỡ in phẳng, Ø101 × 4, hai gối đỡ tai dày thêm 4, khe cho khối ra dây của servo), mặt tựa tai ở y = 67.8; thân servo (28.3 dưới tai) kết thúc ở y = 39.5, cách đỉnh shield 1.6. Sàn đỡ ngồi trên 4 cột Ø10 của tháp (4 × M4 × 12). Hai cầu đỡ in liền trong tháp sẽ là nhịp treo 76…98 mm và chặn đường đưa bo vào, nên làm thành chi tiết riêng: lắp bo trước, rồi sàn đỡ, rồi servo.
- **Jack DC** Ø12 trên thành phía +z ở y = 45, mặt phẳng Ø18 (thành còn 2.5); dây đi thẳng xuống cầu đấu V+ / GND của shield ngay bên dưới.
- Vì Uno + shield nằm dưới servo J1, J1 và cả cánh tay cao hơn bố trí đầu 28 mm: trục J2 ở y = 128.

## Đi dây servo

Kiểm bằng `oa_cables.py`: mỗi dây servo là chuỗi điểm gắn với khâu; trong một khâu dây đi trong ống của `02`, `03` (x ±5, z −22…−34) và khe của `04` (x ±5, z −14…−28); qua khớp dây là vòng dây chùng quấn quanh trục khớp theo đường ngắn. Các khớp gập J2, J3 đi ở **mặt sau** cánh tay (phía −z, sau má B của khâu quay, cạnh đầu vít trục), qua lỗ Ø8 dưới khớp 22 mm và trên đầu má B: dây không đi qua mặt có horn và servo. Dây kẹp J6 thoát rãnh −X của `07` và rãnh −X của `06`, vòng dọc mặt −X của `05` xuống sống lưng cùng dây J5 (thoát rãnh +X `10×8 mm` của `05`), qua J4 phía sau vào rãnh `04`; dây J4 đi từ đuôi servo J4 qua rãnh chevron 45° vào rãnh `04`. Trong tháp bó dây đi xuống ống của mâm xoay, qua khe của sàn đỡ, cạnh thân servo J1, tới shield.

| Khớp | Dây đi qua | Chiều dài dây căng (mm) | Vòng dây cần (mm) |
|---|---|---|---|
| J1 | J2, J3, J4, J5, J6 | 15.0 … 55.1 | 40 + 20 |
| J2 | J3, J4, J5, J6 | 69.1 … 141.8 | 73 + 20 |
| J3 | J4, J5, J6 | 48.1 … 115.9 | 68 + 20 |
| J4 | J5, J6 | 2.8 … 55.0 | 52 + 20 |
| J5 (xoay) | J6 | 16.6 … 47.5 | 31 + 20 |

Va chạm của dây với mọi chi tiết, servo, horn, vít ở 52 tư thế: **0**. Chiều dài từ servo tới shield ở tư thế 0: J1 36, J2 85, J3 251, J4 422, J5 454, J6 519 mm; dây MG996R dài khoảng 300, MG90S khoảng 250: J3…J6 cần dây nối dài.

## Kiểm tra

- SolidWorks so với bản dựng OCP từ cùng tham số: cả 14 chi tiết lệch 0.000 mm³ (hiệu đối xứng).
- Mô hình servo MG996R, MG90S, trục then MG90S, horn 25T và horn MG90S đặt đúng chỗ: giao với chi tiết in 0.000 mm³ ở mọi khớp.
- Chỗ ngồi của horn: horn 25T úp mặt phẳng lên chi tiết, cổ (r 4.5) về phía servo, đĩa 2.0 chìm trong hốc Ø20.6; horn MG90S tựa vách trong lên đầu trục (mặt trên cao hơn mặt dưới tai 16.35). Giao giữa horn và then của servo còn 1.56 mm³ (25T) và 1.39 mm³ (MG90S): chỉ là chạm răng then.
- **SolidWorks Interference Detection** trên `parts/open_arm_5dof.SLDASM` (100 thành phần, 75 ràng buộc: 64 khoá, 5 đồng trục, 5 khoảng cách, 1 bánh răng; vít M4/M3 mô hình hoá bằng đường kính chân ren 3.14/2.39) ở 106 tư thế: tư thế 0, J1 ±90°, J2 −90…+90°, J3 −135…+45°, J4 ±90°, J5 ±90° (bước 15–45°), tay kẹp tuyến tính 1.0…45.85 mm và 5 tư thế gắp. **Không có cặp giao nào** ngoài các mối lắp then của linh kiện mua sẵn (horn trên trục then servo của nó, trục then MG90S trong đầu hộp số; tối đa 0.00 mm³ mỗi tư thế, cùng một giá trị ở mọi tư thế). Báo cáo từng tư thế: `../interference/*.json`.
- Quét va chạm thứ hai bằng OCP (`oa_sweep.py`) trên STEP của SolidWorks, cùng các tư thế, vít mô hình hoá bằng đường kính danh nghĩa: **không có cặp nào giao nhau**.

## Động học và tải

- Tầm với thực tế: đầu ngón `10_tc_finger_a` cách trục J2 **337.45 mm** khi tay duỗi ngang (tâm má kẹp ~327.45 mm; L1 120, L2 87, L3 61.15 từ trục J4 tới mặt bích `06`, cụm kẹp 69.30 mm từ mặt bích `06`); bán kính làm việc 200 mm nằm gọn giữa vùng làm việc.
- Mô-men tĩnh, kẹp 50 g ở đầu ngón (`oa_export.loads`; J2–J4: tay duỗi ngang hết cỡ; J5: góc xoay xấu nhất; chi tiết in PETG đặc hoặc nửa khối lượng, servo theo datasheet, horn và vít theo vật liệu):

| Khớp | Servo | Khối lượng chuyển động (g) | Mô-men in đặc (kg·cm) | Mô-men nửa khối lượng | Tỉ lệ mô-men kẹt ở 6 V |
|---|---|---|---|---|---|
| J2 | MG996R | 580 / 390 | 11.58 | 8.46 | 105.2 % / 76.9 % |
| J3 | MG996R | 339 / 234 | 4.76 | 3.57 | 43.3 % / 32.4 % |
| J4 | MG996R | 191 / 123 | 1.76 | 1.35 | 16.0 % / 12.3 % |
| J5 | MG90S | 122 / 78 | 0.01 | 0.01 | 0.3 % / 0.3 % |

Mô-men kẹt (datasheet): MG996R 9.4 / 11.0 kg·cm, MG90S 1.8 / 2.2 kg·cm ở 4.8 / 6 V. Tại tầm với duỗi ngang cực đại **337.45 mm** (tải 50 g), J2 chịu **8.46 kg·cm (~76.9 % mô-men kẹt ở 6 V)** với k = 0.5 và sẽ **kẹt (105.2 %)** nếu in đặc 100 %. **Bắt buộc dùng nguồn 6 V ≥ 5 A và in 30–40 % infill** (ở bán kính gắp thiết kế 200 mm mô-men tĩnh thấp hơn nhiều).

- Lực kẹp (J6, MG90S, Techniccontroller rack & pinion m0.7 z24, R_pitch=8.4 mm, η=0.8; F = η·T / r_pitch mỗi má):

| Vật rộng (mm) | Góc tay quay | Lực mỗi má ở 4.8 V / 6 V, kẹt (N) | Vật giữ được ở nửa mô-men kẹt 4.8 V, μ = 0.4 (g) |
|---|---|---|---|
| 10 | 0.0° | 16.8 / 20.5 | 686 |
| 20 | 0.0° | 16.8 / 20.5 | 686 |
| 30 | 0.0° | 16.8 / 20.5 | 686 |
| 40 | 0.0° | 16.8 / 20.5 | 686 |

Tải thiết kế 50 g: hệ số an toàn ≥ 13.7 khi chỉ dùng nửa mô-men kẹt.
- Tay kẹp: Techniccontroller rack & pinion m0.7 z24, thanh trượt chữ T dẫn hướng, hàm mở 1.0…45.85 mm đối xứng hoàn toàn.

## Khác với yêu cầu

| Yêu cầu ban đầu | Đã làm trong v2 | Lý do kỹ thuật |
|---|---|---|
| Cụm kẹp bản lề 4 khâu cũ | Tay kẹp song song Techniccontroller rack & pinion m0.7 z24 + rãnh trượt chữ T 90° | Triệt tiêu độ rơ khớp, kẹp song song chính xác, hành trình 1..46 mm |
| J4 dùng servo nhỏ MG90S | Nâng cấp J4 lên MG996R đặt inline trong khâu `04_forearm` | Tăng gấp 5 lần mô-men uốn cổ tay, triệt tiêu võng khâu khi vươn dài |
| J5 dùng vòng bi kim loại | Cổ bạc trượt in 3D Ø32.0 mm / lỗ 32.30 mm ôm kín 5.3 mm + mặt tì dọc trục 0.25 mm + 3 cỡ dưỡng (`32.30/32.40/32.50`) | Thuần in 3D PETG không support, gánh tải uốn thay trục MG90S |
| Giá đỡ camera điện thoại để bàn | Giá đỡ Samsung Galaxy A03s 4 module ngàm chân tháp số 4 | Góc ngắm 71.2° hội tụ tâm vùng gắp (165, 0, 0), cột 28×28 đặt ngoài tầm với R=377 mm, không va chạm |
| Vít cũ 15 M4, 6 M3 | 39 M4 × 12 (cánh tay) + 6 M4 × 12 (giá đỡ A03s), 17 M3 × 6, 4 M2 × 6, 4 M1.7 × 5 | Thuần tự taro PETG 100% (kể cả cụm kẹp J6 và 3 khớp giá đỡ A03s lỗ mồi Ø3.40 mm, 0 đai ốc); chỉ mua thêm 1 đĩa kim loại 25T tại J4 |
| Trục J2 cao 100 (SPEC), tháp cao 55 hoặc 62 | Trục J2 cao 128, tháp Ø108 × 83 | Uno + shield nằm dưới servo J1 trong lòng tháp: thân MG996R dài 28.3 dưới tai, khối Uno + shield cao 37.9 (nâng J1 và cả tay 28 mm) |
| Hai cầu đỡ tai servo J1 liền trong tháp, ở y = 39.8 | Sàn đỡ riêng `01_base_deck` trên 4 cột, mặt tựa tai ở y = 67.8 | Cầu in liền là nhịp treo 76…98 mm và chặn đường đưa bo vào lòng tháp |
| Mâm xoay Ø96 | Ø108 | Phủ kín miệng tháp Ø108 |

Lưu ý: Chỉ in các file STL trong thư mục `stl/` này được kiểm tra độ kín và thể tích.
