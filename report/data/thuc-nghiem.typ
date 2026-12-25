// Dữ liệu thực nghiệm & đường dẫn ảnh chụp thực tế cho Chương 5.
// HƯỚNG DẪN CẬP NHẬT TRƯỚC KHI NỘP (không in ra báo cáo):
// 1. Thả 6 ảnh thật vào thư mục report/assets/photos/ đúng tên bên dưới.
// 2. Đổi cờ `enabled: false` -> `enabled: true` tương ứng với từng ảnh đã có.
// 3. Chạy: typst compile --root . report/main.typ report/main.pdf

#let photo-config = (
  full-arm: (
    enabled: true,
    filename: "photo_01_full_arm.jpg",
    hint: "Toàn cảnh cánh tay đã lắp xong trên bàn, chụp chéo để thấy đủ các khớp.",
  ),
  wrist-gripper: (
    enabled: true,
    filename: "photo_02_wrist_gripper.jpg",
    hint: "Cận cảnh cổ tay và tay kẹp, thấy rõ hai ngón.",
  ),
  electronics-base: (
    enabled: true,
    filename: "photo_03_electronics_base.jpg",
    hint: "Cận cảnh Arduino, mạch PCA9685, dây nguồn 6 V và sáu dây servo.",
  ),
  testbed-4objects: (
    enabled: true,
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

// Kết quả chạy tự động bằng camera, lấy từ nhật ký web/control ngày 25/12/2026
#let camera-runs-rows = (
  ([1], [Trứng], [68 giây], [*Đạt* ngay lần thả đầu tiên]),
  ([1], [Khối trụ], [91 giây], [Không đạt, khối tựa trên miệng ô]),
  ([2], [Trứng], [58 giây], [*Đạt* ngay lần thả đầu tiên]),
  ([2], [Khối trụ], [99 giây], [Không đạt, khối đổ khi mở kẹp do khớp J5 bị kẹt]),
)

// Thử từng vật với khuôn mới, rạng sáng 26/12/2026: đối chiếu từ hình camera đã ghi
#let single-runs-rows = (
  ([Trứng], [0], [Đạt], [Vào ô ngay lần thử đầu]),
  ([Khối vuông], [0], [Đạt], [Vào ô ngay lần thử đầu]),
  ([Khối lục giác], [2], [Đạt], [Hai lần đầu ngón kẹp sát mép nên khối bị đổ]),
  ([Khối trụ], [3], [Đạt], [Kẹp tuột; khối đẩy lệch khuôn; khối nghiêng rồi đổ trên miệng ô]),
  ([Khối tam giác], [Ít nhất 4], [Đạt], [Kẹp hụt; đã kẹp nhưng không đưa tới ô; khối lệch và đổ cạnh ô]),
)

// Chạy liên tục cả năm vật với khuôn mới, 26/12/2026
#let full-runs-rows = (
  ([1], [Đạt], [Không thử], [Không thử], [Không đạt], [Không đạt], [*1/5*]),
  ([2], [Đạt], [Đạt], [Đạt], [Không đạt], [Không đạt], [*3/5*]),
)
