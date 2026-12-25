// Dữ liệu thực nghiệm & đường dẫn ảnh chụp thực tế cho Chương 5.
// HƯỚNG DẪN CẬP NHẬT TRƯỚC KHI NỘP (không in ra báo cáo):
// 1. Thả 6 ảnh thật vào thư mục report/assets/photos/ đúng tên bên dưới.
// 2. Đổi cờ `enabled: false` -> `enabled: true` tương ứng với từng ảnh đã có.
// 3. Thay các ô "[Cần điền]" bằng số đo thực tế trên robot thật.
// 4. Chạy: typst compile --root . report/main.typ report/main.pdf

#let photo-config = (
  full-arm: (
    enabled: false,
    filename: "photo_01_full_arm.jpg",
    hint: "Góc 3/4 toàn cảnh cánh tay open_arm_5dof đã lắp hoàn chỉnh trên bàn (đế tháp 4 chân, 5 khớp, tay kẹp, dây đi gọn mặt sau).",
  ),
  wrist-gripper: (
    enabled: false,
    filename: "photo_02_wrist_gripper.jpg",
    hint: "Cận cảnh cụm cổ tay J4–J5 và tay kẹp song song J6 với hai ngón kẹp.",
  ),
  electronics-base: (
    enabled: false,
    filename: "photo_03_electronics_base.jpg",
    hint: "Cận cảnh bố trí mạch điện trong/mở nắp đế tháp: Arduino Uno R3, shield PCA9685, cầu đấu nguồn 6 V và giắc 6 servo kênh 0–5.",
  ),
  testbed-4objects: (
    enabled: false,
    filename: "photo_04_testbed_4objects.jpg",
    hint: "Toàn cảnh bàn thực nghiệm: cánh tay, vùng cấp phôi gồm 5 vật (Trứng, Lăng trụ tam giác, Lục giác, Lập phương, Trụ) và khay định hình.",
  ),
  pick-egg-action: (
    enabled: true,
    filename: "photo_05_pick_egg_action.jpg",
    hint: "Khoảnh khắc cánh tay đang kẹp giữ quả trứng (hoặc khối hình học) ổn định giữa không trung / thả vào ô khay.",
  ),
  minimodel-or-web: (
    enabled: true,
    filename: "photo_06_minimodel_or_web.jpg",
    hint: "Tay điều khiển mini-model 6× WH148 đặt cạnh cánh tay thật HOẶC màn hình laptop chạy web/control đang điều khiển robot thật.",
  ),
)

// Bảng 5.2: Kiểm tra tầm với và tải trọng tĩnh thực tế
#let reach-payload-rows = (
  ([Bán kính gắp xa nhất (chúc xuống)], [≥ 200 mm], [204 mm (ϕ=180°); 334.55 mm (duỗi)], [[Cần điền mm]], [Thước từ trục đế J1]),
  ([Giữ tải 50 g trong 30 s vươn xa], [Không rơi / sụt], [76.9% stall J2 (6 V, k=0.5)], [[Cần điền]], [Ghi trượt / sụt góc]),
  ([Nhiệt độ vỏ servo J2 sau 30 s], [< 60 °C], [—], [[Cần điền °C]], [Cảm biến hồng ngoại]),
  ([Độ mở lớn nhất của ngón kẹp], [> 32 mm (trứng)], [45 mm (CAD)], [[Cần điền mm]], [Đo khi gửi lệnh `G 45`]),
)

// Bảng 5.3: Độ chính xác lặp lại tại 5 điểm KHẢ THI CẢ CAD LẪN FIRMWARE (Y = 25 mm, q5 = 0°)
#let repeatability-rows = (
  ([P1 — Gần tâm], [(−185, 25, −17.9)], [185°], [[Cần điền]], [[Cần điền]], [[Cần điền]]),
  ([P2 — Điểm chuẩn], [(−200, 25, −17.9)], [180°], [[Cần điền]], [[Cần điền]], [[Cần điền]]),
  ([P3 — Vươn xa], [(−230, 25, −17.9)], [165°], [[Cần điền]], [[Cần điền]], [[Cần điền]]),
  ([P4 — Lệch trái], [(−180, 25, +80.0)], [180°], [[Cần điền]], [[Cần điền]], [[Cần điền]]),
  ([P5 — Lệch phải], [(−170, 25, −110.0)], [175°], [[Cần điền]], [[Cần điền]], [[Cần điền]]),
)

// Bảng 5.4: Chu kỳ gắp – thả và tỷ lệ thả trúng ô cho 5 vật thể (mục tiêu ≤ 15 s)
#let cycle-4objects-rows = (
  ([1. Trứng (Ø32 mm)], [[Cần điền mm]], [[Cần điền s]], [[Cần điền / 10]], [[Cần điền]]),
  ([2. Lăng trụ tam giác], [[Cần điền mm]], [[Cần điền s]], [[Cần điền / 10]], [[Cần điền]]),
  ([3. Khối lục giác], [[Cần điền mm]], [[Cần điền s]], [[Cần điền / 10]], [[Cần điền]]),
  ([4. Khối lập phương], [[Cần điền mm]], [[Cần điền s]], [[Cần điền / 10]], [[Cần điền]]),
  ([5. Khối trụ], [[Cần điền mm]], [[Cần điền s]], [[Cần điền / 10]], [[Cần điền]]),
)

// Kết quả chạy tự động bằng camera, lấy từ nhật ký web/control ngày 25/12/2026 (không phải phép đo 10 lượt của Bảng 5.4)
#let camera-runs-rows = (
  ([1 (06:47)], [Trứng], [68 s], [Vào ô ở lần thả đầu tiên]),
  ([1 (06:47)], [Trụ], [91 s], [Tựa lên miệng ô, ô còn hở 18 %, chưa lọt]),
  ([2 (07:02)], [Trứng], [58 s], [Vào ô ở lần thả đầu tiên]),
  ([2 (07:02)], [Trụ], [99 s], [Đổ khi mở kẹp (khớp J5 bị kẹt, không xoay theo lệnh)]),
)

// Bảng chi phí vật tư thực tế (so với ngân sách dự kiến 1 500 000 VNĐ)
#let bom-cost-rows = (
  ([Servo MG996R (J1–J4)], [4], [75 000], [300 000]),
  ([Servo MG90S (J5–J6)], [2], [45 000], [90 000]),
  ([Arduino Uno R3], [1], [140 000], [140 000]),
  ([Shield PCA9685 16 kênh], [1], [126 000], [126 000]),
  ([Horn nhôm đĩa tròn 25T (PCD 14 mm)], [4], [16 000], [64 000]),
  ([Giắc DC 5.5 × 2.1 mm bắt panel], [1], [6 000], [6 000]),
  ([Dây nối dài servo 3 chân 30 cm], [5], [6 000], [30 000]),
  ([Nguồn DC 6 V / ≥ 5 A cấp riêng servo], [1], [[Cần điền]], [[Cần điền]]),
  ([Nhựa in 3D PETG (~731 g, k = 0.5)], [1 cuộn], [[Cần điền]], [[Cần điền]]),
  ([Vít tự taro M4×12, M3×6, M2×6, đệm EVA 4 mm], [1 bộ], [[Cần điền]], [[Cần điền]]),
  ([Mini-model tuỳ chọn: 6× WH148 + CD74HC4067], [1 bộ], [[Cần điền]], [[Cần điền]]),
)
