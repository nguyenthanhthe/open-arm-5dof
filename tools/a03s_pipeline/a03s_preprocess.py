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
            gamma_max: float = 1.6) -> np.ndarray:
    """Gamma tự động (theo median luminance, out = in^gamma) + CLAHE kênh L (LAB).

    gamma < 1 làm sáng ảnh tối, gamma > 1 dịu ảnh cháy sáng; gamma được giải
    từ median sao cho độ sáng sau chỉnh tiến về target_brightness.
    """
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    med = float(np.median(gray))
    if med > 1.0:
        gamma = float(np.clip(
            np.log(target_brightness / 255.0) / np.log(max(med, 1.0) / 255.0),
            gamma_min, gamma_max))
    else:
        gamma = gamma_min  # gần đen toàn phần: kéo sáng tối đa
    lut = np.array([((i / 255.0) ** gamma) * 255.0
                    for i in range(256)], dtype=np.uint8)
    out = cv2.LUT(frame, lut)

    lab = cv2.cvtColor(out, cv2.COLOR_BGR2LAB)
    clahe = cv2.createCLAHE(clipLimit=clahe_clip, tileGridSize=tile)
    lab[..., 0] = clahe.apply(lab[..., 0])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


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
