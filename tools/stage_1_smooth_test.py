#!/usr/bin/env python3
"""
STAGE 1: Kiểm thử điều khiển vị trí mượt (quỹ đạo bậc 5) cho open_arm_5dof.

Áp dụng quy tắc an toàn robot thật (physical-robot-safety) và kiểm thử từng chặng (iteration):
  - Cần nạp trước firmware/open_arm_5dof (giao thức 3) bản mới nhất.
  - Đã đảo lại dây J3 (cổng 2) <-> J4 (cổng 3) và cố định chân đế trước khi chạy.
  - Chạy:  python tools/stage_1_smooth_test.py [COMx]

Tổng thời gian chạy ~35–40 giây. Bấm Ctrl+C bất kỳ lúc nào để dừng mượt và tự về Home.
"""

import msvcrt
import os
import signal
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_arm_gamepad import doc_cac_dong, doc_trang_thai, hoi, tim_cong  # noqa: E402

KEP_MM_MOI_S = 17.8  # tốc độ đỉnh xấp xỉ khi G chạy bậc 5 (55 °/s servo)


class DungKhanCap(Exception):
    pass


def cho_an_toan(ser, giay):
    """Chờ `giay` giây, đồng thời bắt Space/Esc và đọc cảnh báo từ Uno."""
    het_han = time.perf_counter() + giay
    while time.perf_counter() < het_han:
        while msvcrt.kbhit():
            if msvcrt.getwch() in (" ", "\x1b"):
                raise DungKhanCap("Nguoi dung bam phim dung")
        for d in doc_cac_dong(ser):
            if d.startswith("ERR") or d.startswith("WARN"):
                print(f"   [Uno] {d}")
        time.sleep(0.02)


def di_muot(ser, q, t_yeu_cau=1.5, nhan="", nghi=0.3):
    """Gửi lệnh M bậc 5, đọc thời gian thực t_that từ Uno và chờ tới nơi."""
    lenh = f"M {t_yeu_cau:.2f} " + " ".join(f"{x:.1f}" for x in q)
    tl = hoi(ser, lenh, "OK M", cho=1.5)
    if not tl:
        raise RuntimeError(f"Uno khong phan hoi lenh: {lenh}")
    t_that = float(tl.split()[2])
    print(f"   -> {nhan:<34} ({t_that:4.2f} s)  {q}")
    cho_an_toan(ser, t_that + 0.15 + nghi)


def kep_muot(ser, w_mm, nhan="", nghi=0.5):
    """Gửi lệnh G (quỹ đạo bậc 5 trên J6) và chờ khép/mở xong."""
    s = hoi(ser, "?", "S ")
    tt = doc_trang_thai(s) if s else None
    tu_mm = tt[2] if tt else 30.0
    ser.write(f"G {w_mm:.1f}\n".encode())
    t_du_kien = max(0.35, 1.875 * abs(w_mm - tu_mm) / (0.95 * KEP_MM_MOI_S))
    print(f"   -> {nhan:<34} (kep -> {w_mm:4.1f} mm, ~{t_du_kien:4.2f} s)")
    cho_an_toan(ser, t_du_kien + 0.2 + nghi)


def ve_home_an_toan(ser):
    """Đưa tay mượt về tư thế nghỉ [0,0,0,0,0] và mở kẹp 30 mm trước khi ngắt kết nối."""
    print("\n[HOME] Dang dua tay muot ve tu the dung thang an toan...")
    try:
        ser.write(b"E\n")
        time.sleep(0.05)
        doc_cac_dong(ser)
        tl = hoi(ser, "M 2.5 0 0 0 0 0", "OK M", cho=1.5)
        t_that = float(tl.split()[2]) if tl else 3.0
        ser.write(b"G 30.0\n")
        time.sleep(t_that + 0.4)
    except Exception as e:
        print(f"   [!] Loi khi ve Home: {e}")


def main():
    import serial

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    def _xu_ly_tin_hieu(signum, frame):
        raise DungKhanCap(f"Nhan tin hieu {signum}")

    signal.signal(signal.SIGINT, _xu_ly_tin_hieu)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _xu_ly_tin_hieu)

    cong = tim_cong(sys.argv[1] if len(sys.argv) > 1 else None)
    if not cong:
        print("[!] Khong tim thay Arduino. Chay lai kem ten cong: python tools/stage_1_smooth_test.py COM5")
        return 1

    try:
        ser = serial.Serial(cong, 115200, timeout=0.05)
    except Exception as e:
        print(f"[!] Khong mo duoc {cong}: {e}")
        return 1

    print(f"[+] Da mo {cong}, cho Uno khoi dong...")
    time.sleep(2.0)
    doc_cac_dong(ser)

    try:
        v = hoi(ser, "V", "V ")
        if not v or not v.startswith("V 3"):
            print(f"[!] Uno tra loi '{v}'. Can nap firmware/open_arm_5dof (giao thuc 3) ban moi nhat.")
            return 1
        print(f"[+] Ket noi OK: {v} (bam Space/Esc hoac Ctrl+C de dung an toan)")

        ser.write(b"E\n")
        time.sleep(0.05)
        doc_cac_dong(ser)

        print("\n=== BUOC 1/4: VE HOME CHUAN ===")
        di_muot(ser, [0, 0, 0, 0, 0], 2.0, "Dung thang Home", nghi=0.4)
        kep_muot(ser, 30.0, "Mo kep chuan 30 mm", nghi=0.4)

        print("\n=== BUOC 2/4: KIEM TRA MUOT TUNG KHOP (M bac 5) ===")
        di_muot(ser, [35, 0, 0, 0, 0], 1.5, "J1 De +35", nghi=0.3)
        di_muot(ser, [-35, 0, 0, 0, 0], 2.5, "J1 De -35", nghi=0.3)
        di_muot(ser, [0, 0, 0, 0, 0], 1.5, "J1 ve 0", nghi=0.3)

        di_muot(ser, [0, 25, 0, 0, 0], 1.5, "J2 Vai +25", nghi=0.3)
        di_muot(ser, [0, -15, 0, 0, 0], 2.0, "J2 Vai -15", nghi=0.3)
        di_muot(ser, [0, 0, 0, 0, 0], 1.2, "J2 ve 0", nghi=0.3)

        di_muot(ser, [0, 0, 30, 0, 0], 1.2, "J3 Khuyu +30 (kiem tra dung kenh)", nghi=0.3)
        di_muot(ser, [0, 0, -40, 0, 0], 2.0, "J3 Khuyu -40", nghi=0.3)
        di_muot(ser, [0, 0, 0, 0, 0], 1.5, "J3 ve 0", nghi=0.3)

        di_muot(ser, [0, 0, 0, 45, 0], 1.2, "J4 Co tay +45 (kiem tra dung kenh)", nghi=0.3)
        di_muot(ser, [0, 0, 0, -45, 0], 1.8, "J4 Co tay -45", nghi=0.3)
        di_muot(ser, [0, 0, 0, 0, 0], 1.2, "J4 ve 0", nghi=0.3)

        di_muot(ser, [0, 0, 0, 0, 60], 1.2, "J5 Xoay co +60", nghi=0.3)
        di_muot(ser, [0, 0, 0, 0, -25], 1.8, "J5 Xoay co -25", nghi=0.3)
        di_muot(ser, [0, 0, 0, 0, 0], 1.2, "J5 ve 0", nghi=0.3)

        print("\n=== BUOC 3/4: KIEM TRA KEP J6 MUOT (G bac 5) ===")
        kep_muot(ser, 45.0, "Mo het 45 mm", nghi=0.5)
        kep_muot(ser, 5.0, "Khep em ve 5 mm", nghi=0.5)
        kep_muot(ser, 30.0, "Mo lai 30 mm", nghi=0.4)

        print("\n=== BUOC 4/4: PHUONG AN GAP GIA LAP PHAI HOP 5 KHOP ===")
        di_muot(ser, [0, 30, 25, 45, 0], 2.5, "Cui xuong tu the gap", nghi=0.25)
        kep_muot(ser, 15.0, "Khep kep gia lap", nghi=0.5)
        kep_muot(ser, 35.0, "Nha kep gia lap", nghi=0.3)
        di_muot(ser, [0, 0, 0, 0, 0], 2.5, "Dung len ve Home", nghi=0.2)

        print("\n[OK] HOAN THANH STAGE 1! Gui video quay lai de kiem tra do muot.")
        return 0
    except DungKhanCap as e:
        print(f"\n[!] Dung khan cap: {e}")
        return 1
    finally:
        ve_home_an_toan(ser)
        ser.close()


if __name__ == "__main__":
    sys.exit(main())
