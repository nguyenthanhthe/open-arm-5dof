r"""Tiền xử lý ảnh camera A03s cho bộ nhận diện phôi hình học.

Camera A03s trong xưởng/phòng thường cho ảnh tối và tương phản thấp (ảnh mean
~45-60/255 trong đo trên thực tế). Trước khi đưa vào phân đoạn màu/hình dạng,
ảnh cần: (1) chỉnh gamma tự động đưa độ sáng trung bình về mức đích, rồi
(2) CLAHE trên kênh độ sáng LAB để kéo chi tiết vùng tối mà không cháy vùng sáng.

Dùng làm thư viện:
    from a03s_preprocess import enhance
    frame2 = enhance(frame)          # gamma tự động + CLAHE

Chạy thử so sánh trước/sau:
    python a03s_preprocess.py vao.png truoc_sau.png
"""

from __future__ import annotations

import sys

import cv2
import numpy as np


def enhance(frame: np.ndarray,
            target_brightness: float = 115.0,
            clahe_clip: float = 2.0,
            tile: tuple[int, int] = (8, 8),
            gamma_min: float = 0.35,
            gamma_max: float = 1.0) -> np.ndarray:
    """Gamma tự động (theo median luminance, out = in^gamma) + CLAHE kênh L (LAB).

    Ảnh đã sáng bằng hoặc hơn target_brightness thì trả về nguyên vẹn. gamma được giải
    từ median sao cho độ sáng sau chỉnh tiến về target_brightness.
    """
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    med = float(np.median(gray))
    if med >= target_brightness:      # hình đã đủ sáng: giữ nguyên (chỉnh nữa chỉ làm tối và loang lổ)
        return frame
    if med > 1.0:
        gamma = float(np.clip(
            np.log(target_brightness / 255.0) / np.log(max(med, 1.0) / 255.0),
            gamma_min, gamma_max))
    else:
        gamma = gamma_min  # gần đen toàn phần: kéo sáng tối đa
    # nhân cả ba kênh cùng một hệ số theo độ sáng điểm ảnh: sáng lên mà không nhạt màu (khuôn, vật nhận theo màu)
    muc = np.arange(256) / 255.0
    lut = (np.maximum(muc, 1e-3) ** (gamma - 1.0)).clip(1.0, 6.0).astype(np.float32)
    k = cv2.merge([cv2.LUT(gray, lut)] * 3)
    out = cv2.multiply(frame, k, dtype=cv2.CV_8U)

    lab = cv2.cvtColor(out, cv2.COLOR_BGR2LAB)
    clahe = cv2.createCLAHE(clipLimit=clahe_clip, tileGridSize=tile)
    lab[..., 0] = clahe.apply(lab[..., 0])
    out = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    # gần đủ sáng thì chỉnh nhẹ dần, để hình không giật sáng/tối khi độ sáng ở sát mốc
    w = min(1.0, (target_brightness - med) / 30.0)
    return cv2.addWeighted(out, w, frame, 1.0 - w, 0.0)


def main(argv: list[str] | None = None) -> int:
    ap_in, ap_out = (argv or sys.argv[1:]), None
    if len(ap_in) < 2:
        print("Dùng: python a03s_preprocess.py <vao.png> <truoc_sau.png>", file=sys.stderr)
        return 2
    src, dst = ap_in[0], ap_in[1]
    frame = cv2.imread(src)
    if frame is None:
        print(f"Không đọc được ảnh: {src}", file=sys.stderr)
        return 1
    out = enhance(frame)
    g0 = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    g1 = cv2.cvtColor(out, cv2.COLOR_BGR2GRAY)
    print(f"Độ sáng: {g0.mean():.0f} -> {g1.mean():.0f} | "
          f"Tương phản (std): {g0.std():.0f} -> {g1.std():.0f} | "
          f"Độ nét (varLap): {cv2.Laplacian(g0, cv2.CV_64F).var():.1f} -> "
          f"{cv2.Laplacian(g1, cv2.CV_64F).var():.1f}")
    side = np.hstack([frame, out])
    cv2.imwrite(dst, side)
    print(f"Đã lưu so sánh trước|sau: {dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
