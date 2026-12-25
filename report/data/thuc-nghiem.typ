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
    hint: "Toàn cảnh cánh tay đã lắp xong trên bàn, chụp chéo để thấy đủ các khớp.",
  ),
  wrist-gripper: (
    enabled: false,
    filename: "photo_02_wrist_gripper.jpg",
    hint: "Cận cảnh cổ tay và tay kẹp, thấy rõ hai ngón.",
  ),
  electronics-base: (
    enabled: false,
    filename: "photo_03_electronics_base.jpg",
    hint: "Cận cảnh Arduino, mạch PCA9685, dây nguồn 6 V và sáu dây servo.",
  ),
  testbed-4objects: (
    enabled: false,
    filename: "photo_04_testbed_4objects.jpg",
    hint: "Toàn cảnh bàn thử: cánh tay, đủ năm vật và khuôn.",
  ),
  pick-egg-action: (
    enabled: true,
    filename: "photo_08_luot_1.jpg",
    hint: "Khoảnh khắc cánh tay đang kẹp giữ quả trứng (hoặc khối hình học) ổn định giữa không trung / thả vào ô khay.",
  ),
  minimodel-or-web: (
    enabled: true,
    filename: "photo_06_minimodel_or_web.jpg",
    hint: "Tay điều khiển mini-model 6× WH148 đặt cạnh cánh tay thật HOẶC màn hình laptop chạy web/control đang điều khiển robot thật.",
  ),
)

// Kiểm tra tầm với và tải trọng tĩnh thực tế
#let reach-payload-rows = (
  ([Tầm gắp xa nhất khi bàn tay hướng thẳng xuống], [≥ 200 mm], [204 mm], [[Cần điền mm]], [Thước, đo từ trục đế]),
  ([Giữ vật 50 g trong 30 giây ở tầm với lớn nhất], [Vật không rơi, tay không võng], [Tải bằng 77 % mô-men kẹt], [[Cần điền]], [Quan sát độ võng]),
  ([Nhiệt độ vỏ servo vai sau 30 giây], [< 60 °C], [—], [[Cần điền °C]], [Nhiệt kế hồng ngoại]),
  ([Độ mở lớn nhất của tay kẹp], [> 32 mm (trứng)], [45 mm], [[Cần điền mm]], [Thước kẹp, khi mở hoàn toàn]),
)

// Độ lặp lại ở 5 điểm. Khi đo: cao 25 mm, J5 = 0°, góc nghiêng bàn tay lần lượt 185°, 180°, 165°, 180°, 175°
#let repeatability-rows = (
  ([P1, gần], [186 mm], [−185; −17.9], [[Cần điền]], [[Cần điền]], [[Cần điền]]),
  ([P2, giữa], [201 mm], [−200; −17.9], [[Cần điền]], [[Cần điền]], [[Cần điền]]),
  ([P3, xa], [231 mm], [−230; −17.9], [[Cần điền]], [[Cần điền]], [[Cần điền]]),
  ([P4, một bên], [197 mm], [−180; 80], [[Cần điền]], [[Cần điền]], [[Cần điền]]),
  ([P5, bên còn lại], [202 mm], [−170; −110], [[Cần điền]], [[Cần điền]], [[Cần điền]]),
)

// Chu kỳ gắp – thả và tỷ lệ thả trúng ô cho 5 vật thể (mục tiêu ≤ 15 s)
#let cycle-4objects-rows = (
  ([Trứng], [[Cần điền mm]], [[Cần điền s]], [[Cần điền / 10]], [[Cần điền]]),
  ([Khối tam giác], [[Cần điền mm]], [[Cần điền s]], [[Cần điền / 10]], [[Cần điền]]),
  ([Khối lục giác], [[Cần điền mm]], [[Cần điền s]], [[Cần điền / 10]], [[Cần điền]]),
  ([Khối vuông], [[Cần điền mm]], [[Cần điền s]], [[Cần điền / 10]], [[Cần điền]]),
  ([Khối trụ], [[Cần điền mm]], [[Cần điền s]], [[Cần điền / 10]], [[Cần điền]]),
)

// Kết quả chạy tự động bằng camera, lấy từ nhật ký web/control ngày 25/12/2026 (không phải phép đo 10 lượt)
#let camera-runs-rows = (
  ([1], [Trứng], [68 giây], [*Đạt* ngay lần thả đầu tiên]),
  ([1], [Khối trụ], [91 giây], [Không đạt, khối tựa trên miệng ô]),
  ([2], [Trứng], [58 giây], [*Đạt* ngay lần thả đầu tiên]),
  ([2], [Khối trụ], [99 giây], [Không đạt, khối đổ khi mở kẹp do khớp J5 bị kẹt]),
)

// Bảng chi phí vật tư thực tế (so với ngân sách dự kiến 1 500 000 VNĐ)
#let bom-cost-rows = (
  ([Servo MG996R (J1–J4)], [4], [75 000], [300 000]),
  ([Servo MG90S (J5–J6)], [2], [45 000], [90 000]),
  ([Arduino Uno R3], [1], [140 000], [140 000]),
  ([Mạch PCA9685 điều khiển 16 servo], [1], [126 000], [126 000]),
  ([Đĩa nhôm gắn trục servo], [4], [16 000], [64 000]),
  ([Giắc cắm nguồn], [1], [6 000], [6 000]),
  ([Dây nối dài servo 30 cm], [5], [6 000], [30 000]),
  ([Nguồn 6 V, từ 5 A trở lên], [1], [[Cần điền]], [[Cần điền]]),
  ([Nhựa PETG (dùng khoảng 731 g)], [1 cuộn], [[Cần điền]], [[Cần điền]]),
  ([Ốc vít các loại], [1 bộ], [[Cần điền]], [[Cần điền]]),
  ([Mô hình điều khiển thu nhỏ (tuỳ chọn)], [1 bộ], [[Cần điền]], [[Cần điền]]),
)
