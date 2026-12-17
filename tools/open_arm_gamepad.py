#!/usr/bin/env python3
"""
Điều khiển cánh tay open_arm_5dof bằng tay cầm Xbox 360 (hoặc tay cầm XInput bất kỳ) qua cáp USB.

Cần nạp trước firmware/open_arm_5dof (giao thức 3) vào Uno. Chạy:  python tools/open_arm_gamepad.py [COMx]

Góc khớp theo đúng quy ước của firmware và matlab/open_arm_5dof_kinematics.m: q = 0 là tay đứng thẳng.

  Cần trái  ←→        J1 xoay đế
  Cần trái  ↑↓        J2 vai (đẩy lên = cúi tay ra phía trước)
  Cần phải  ↑↓        J3 khuỷu (đẩy lên = gập cẳng tay ra phía trước)
  Cần phải  ←→        J4 gập cổ tay
  LB / RB             J5 xoay bàn tay trái / phải (giữ nút)
  D-pad ←→            J5 xoay từng nấc 5° (căn vật cho khớp khuôn)
  D-pad ↑↓            J4 gập từng nấc 2°
  Cò RT / LT          mở / khép kẹp (bóp càng sâu càng nhanh)
  X                   kẹp nhanh: mở 40 mm ↔ khép
  Y                   BẬT/TẮT khóa "bàn tay chúc thẳng xuống" (J4 tự chỉnh theo vai + khuỷu)
  Giữ A               đi chậm (25 %) để căn chính xác
  B                   về tư thế đứng thẳng (đi mượt bậc 5, chờ xong mới nhận cần gạt)
  Back                DỪNG NGAY, giữ tại chỗ
  Ctrl + C            thoát
"""

import ctypes
import math
import re
import sys
import time

# ----------------------------------------------------------------------------- thông số
# Giới hạn khớp: giống hệt firmware/open_arm_5dof (KHOP_NHO_NHAT / KHOP_LON_NHAT)
Q_MIN = [-90.0, -30.0, -80.0, -85.0, -28.0]   # khuỷu tới -80°, cổ tay tới -85° (servo gần đầu hành trình), J5 chạm cơ khí ở -34° (09/12/2026)
Q_MAX = [90.0, 90.0, 90.0, 90.0, 90.0]   # vai J2, khuỷu J3 tới 90° (09/12/2026)
KEP_MIN, KEP_MAX = 0.0, 45.0          # mm

# Chiều của cần gạt. Khớp nào chạy ngược với cảm giác thì đổi +1 thành -1.
DAO = {"J1": +1, "J2": +1, "J3": +1, "J4": +1, "J5": +1}

TOC_DO = 60.0          # °/s khi gạt hết cần (firmware giới hạn 67,5 °/s)
# Đi mượt: mỗi khớp có tốc độ tối đa riêng (khớp nặng chậm hơn, như TOC_DO_MEM_KHOP của firmware)
# và tăng / giảm tốc dần thay vì giật ngay khi gạt hoặc nhả cần.
# Đế J1 và vai J2 mang cả cánh tay (quán tính lớn, bánh răng MG996R có khe rơ): chậm và êm hơn hẳn
TOC_DO_KHOP = [25.0, 25.0, 35.0, 60.0, 60.0]   # °/s J1…J5 khi gạt hết cần
GIA_TOC = [70.0, 70.0, 110.0, 200.0, 200.0]    # °/s² khi tăng tốc (J1, J2 tới tốc độ tối đa trong ~0,35 s)
GIAM_TOC = [110.0, 110.0, 160.0, 300.0, 300.0]  # °/s² khi nhả cần (J1, J2 trôi thêm ~3°)
BUOC_MAX_KHOP = [0.6, 0.6, 0.85, 1.35, 1.35]   # ° tối đa mỗi nhịp 20 ms (chống nhảy vọt / runaway)
TOC_DO_KEP = 20.0      # mm/s khi bóp hết cò (firmware TOC_DO_MEM_KEP = 125 °/s ≈ 40,5 mm/s)
GIA_TOC_KEP = 80.0     # mm/s² tăng tốc kẹp
GIAM_TOC_KEP = 140.0   # mm/s² giảm tốc kẹp
BUOC_MAX_KEP = 0.5     # mm tối đa mỗi nhịp 20 ms
THOI_GIAN_VE_HOME = 2.5  # s, nút B về đứng thẳng bằng lệnh M (bậc 5)
HE_SO_CHAM = 0.25      # giữ A
NAC_J5, NAC_J4 = 5.0, 2.0
VUNG_CHET = 0.12
KEP_MO_NHANH = 40.0
DT = 0.02              # 50 lần mỗi giây

# Nút XInput
DPAD_UP, DPAD_DOWN, DPAD_LEFT, DPAD_RIGHT = 0x0001, 0x0002, 0x0004, 0x0008
START, BACK = 0x0010, 0x0020
LB, RB = 0x0100, 0x0200
A, B, X, Y = 0x1000, 0x2000, 0x4000, 0x8000


class XINPUT_GAMEPAD(ctypes.Structure):
    _fields_ = [("wButtons", ctypes.c_ushort),
                ("bLeftTrigger", ctypes.c_ubyte),     # 0…255 (không dấu)
                ("bRightTrigger", ctypes.c_ubyte),
                ("sThumbLX", ctypes.c_short), ("sThumbLY", ctypes.c_short),
                ("sThumbRX", ctypes.c_short), ("sThumbRY", ctypes.c_short)]


class XINPUT_STATE(ctypes.Structure):
    _fields_ = [("dwPacketNumber", ctypes.c_ulong), ("Gamepad", XINPUT_GAMEPAD)]


# ----------------------------------------------------------------------------- tiện ích
def kep_trong(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def can_gat(v):
    """Giá trị cần gạt −32768…32767 → −1…1, bỏ vùng chết, cong bậc 2 (gạt nhẹ thì đi rất chậm)."""
    v = max(-1.0, v / 32767.0)
    if abs(v) < VUNG_CHET:
        return 0.0
    t = (abs(v) - VUNG_CHET) / (1.0 - VUNG_CHET)
    return math.copysign(t * t, v)


def doc_trang_thai(dong):
    """'S <H|M|L> q1 q2 q3 q4 q5 w' (góc × 10, mm × 10) → (dang_giu, [q1..q5], w) hoặc None.
    H = HOLD & IDLE, M = MOVING/BUSY (vẫn có lực giữ), L = LIMP (ngắt lực sau '!')."""
    m = re.fullmatch(r"S ([HML])((?: -?\d+){6})", dong.strip())
    if not m:
        return None
    so = [int(s) / 10.0 for s in m.group(2).split()]
    return m.group(1) != "L", so[:5], so[5]


# ----------------------------------------------------------------------------- bộ điều khiển
class DieuKhien:
    """Giữ góc đích của tay, đổi theo tay cầm; trả về các dòng lệnh cần gửi xuống Uno."""

    def __init__(self, q, kep):
        self.q = [kep_trong(q[i], Q_MIN[i], Q_MAX[i]) for i in range(5)]
        self.kep = kep_trong(kep, KEP_MIN, KEP_MAX)
        self.khoa_chuc = False
        self.v = [0.0] * 5      # vận tốc hiện tại của từng khớp (°/s), để tăng / giảm tốc êm
        self.v_kep = 0.0        # vận tốc kẹp hiện tại (mm/s)
        self.cho_den = 0.0      # đang về Home bằng lệnh M: không gửi J tới lúc này
        self.nut_truoc = 0
        self.lenh_j_truoc = None
        self.lenh_g_truoc = None
        self.luc_gui_j = 0.0
        self.bao = ""           # thông báo một lần, in ra màn hình

    def _ap_khoa_chuc(self, dt):
        # Bàn tay chúc thẳng xuống khi q2 + q3 + q4 = 180° (giới hạn bước mỗi nhịp để không giật khi vừa bật khóa)
        muon = 180.0 - self.q[1] - self.q[2]
        dich = kep_trong(muon, Q_MIN[3], Q_MAX[3])
        buoc_max = min(BUOC_MAX_KHOP[3], TOC_DO_KHOP[3] * dt)
        self.q[3] += kep_trong(dich - self.q[3], -buoc_max, buoc_max)
        return abs(dich - muon) < 0.05

    def buoc(self, nut, lx, ly, rx, ry, lt, rt, dt, bay_gio):
        lenh = []
        truoc, self.nut_truoc = self.nut_truoc, nut
        moi_bam = lambda m: bool(nut & m) and not (truoc & m)

        if moi_bam(BACK):
            self.bao = "DUNG - giu tai cho"
            self.lenh_j_truoc = None
            self.v = [0.0] * 5
            self.v_kep = 0.0
            self.cho_den = 0.0
            return ["E"]               # vòng ngoài hỏi "?" để lấy lại góc thật
        if moi_bam(B):
            t = self._thoi_gian_m(self.q, [0.0] * 5, THOI_GIAN_VE_HOME)
            self.q, self.v, self.v_kep, self.khoa_chuc = [0.0] * 5, [0.0] * 5, 0.0, False
            self.kep = 30.0
            self.cho_den = bay_gio + t + 0.1
            self.lenh_j_truoc = "J " + " ".join(f"{v:.1f}" for v in self.q)
            self.luc_gui_j = self.cho_den
            self.lenh_g_truoc = f"G {self.kep:.1f}"
            self.bao = f"Ve tu the dung thang (di muot {t:.1f} s)"
            return [f"M {THOI_GIAN_VE_HOME:.2f} 0 0 0 0 0", self.lenh_g_truoc]
        if bay_gio < self.cho_den:
            return []                  # đang về Home bằng lệnh M: J sẽ hủy M nên chờ xong
        if moi_bam(Y):
            self.khoa_chuc = not self.khoa_chuc
            self.bao = "KHOA chuc xuong: BAT" if self.khoa_chuc else "KHOA chuc xuong: TAT"
        if moi_bam(X):
            self.kep = KEP_MIN if self.kep > (KEP_MIN + KEP_MAX) / 2 else KEP_MO_NHANH
        if moi_bam(DPAD_LEFT):
            self.q[4] -= NAC_J5 * DAO["J5"]
        if moi_bam(DPAD_RIGHT):
            self.q[4] += NAC_J5 * DAO["J5"]
        if moi_bam(DPAD_UP):
            self.q[3] += NAC_J4 * DAO["J4"]
        if moi_bam(DPAD_DOWN):
            self.q[3] -= NAC_J4 * DAO["J4"]

        cham = HE_SO_CHAM if nut & A else 1.0
        xoay = (1.0 if nut & RB else 0.0) - (1.0 if nut & LB else 0.0)
        can = [DAO["J1"] * lx, DAO["J2"] * ly, DAO["J3"] * ry,
               0.0 if self.khoa_chuc else DAO["J4"] * rx, DAO["J5"] * xoay]
        for i in range(5):
            v_muon = can[i] * TOC_DO_KHOP[i] * cham
            # cùng chiều và nhanh hơn: tăng tốc; còn lại (chậm lại, đổi chiều, nhả cần): giảm tốc
            a = GIA_TOC[i] if v_muon * self.v[i] > 0 and abs(v_muon) > abs(self.v[i]) else GIAM_TOC[i]
            if self.v[i] == 0.0 and v_muon != 0.0:
                a = GIA_TOC[i]
            buoc_v = a * dt
            self.v[i] += kep_trong(v_muon - self.v[i], -buoc_v, buoc_v)
            self.q[i] += kep_trong(self.v[i] * dt, -BUOC_MAX_KHOP[i], BUOC_MAX_KHOP[i])
            if self.q[i] <= Q_MIN[i] or self.q[i] >= Q_MAX[i]:
                self.q[i] = kep_trong(self.q[i], Q_MIN[i], Q_MAX[i])
                self.v[i] = 0.0        # chạm giới hạn: dừng hẳn, không dồn vận tốc
        if self.khoa_chuc and not self._ap_khoa_chuc(dt) and not self.bao:
            self.bao = "Chua chuc thang duoc: cui vai/khuyu them (q2 + q3 >= 90)"

        # Cò RT / LT cũng có deadzone 0.12, cong bậc 2 và giới hạn gia tốc / bước tối đa
        rt_v = ((rt - VUNG_CHET) / (1.0 - VUNG_CHET)) ** 2 if rt > VUNG_CHET else 0.0
        lt_v = ((lt - VUNG_CHET) / (1.0 - VUNG_CHET)) ** 2 if lt > VUNG_CHET else 0.0
        v_kep_muon = (rt_v - lt_v) * TOC_DO_KEP * cham
        a_kep = GIA_TOC_KEP if (self.v_kep == 0.0 and v_kep_muon != 0.0) or (
            v_kep_muon * self.v_kep > 0 and abs(v_kep_muon) > abs(self.v_kep)) else GIAM_TOC_KEP
        self.v_kep += kep_trong(v_kep_muon - self.v_kep, -a_kep * dt, a_kep * dt)
        self.kep += kep_trong(self.v_kep * dt, -BUOC_MAX_KEP, BUOC_MAX_KEP)
        if self.kep <= KEP_MIN or self.kep >= KEP_MAX:
            self.kep = kep_trong(self.kep, KEP_MIN, KEP_MAX)
            self.v_kep = 0.0

        lenh_j = "J " + " ".join(f"{v:.1f}" for v in self.q)
        # Gửi khi đổi; nhắc lại mỗi 0,5 s cho chắc
        if lenh_j != self.lenh_j_truoc or bay_gio - self.luc_gui_j > 0.5:
            lenh.append(lenh_j)
            self.lenh_j_truoc, self.luc_gui_j = lenh_j, bay_gio
        # Kẹp chỉ gửi khi đổi: gửi lại liên tục sẽ làm hỏng chức năng chống kẹt của firmware
        lenh_g = f"G {self.kep:.1f}"
        if lenh_g != self.lenh_g_truoc:
            lenh.append(lenh_g)
            self.lenh_g_truoc = lenh_g
        return lenh

    def dong_bo(self, q, kep):
        """Lấy lại góc thật từ Uno (sau khi dừng)."""
        self.q = [kep_trong(q[i], Q_MIN[i], Q_MAX[i]) for i in range(5)]
        self.kep = kep_trong(kep, KEP_MIN, KEP_MAX)
        self.lenh_j_truoc = "J " + " ".join(f"{v:.1f}" for v in self.q)
        self.lenh_g_truoc = f"G {self.kep:.1f}"
        self.khoa_chuc = False
        self.v = [0.0] * 5
        self.v_kep = 0.0
        self.cho_den = 0.0

    @staticmethod
    def _thoi_gian_m(q_dau, q_cuoi, t_yeu_cau):
        """Thời gian thật firmware dùng cho lệnh M: kéo dài nếu khớp nào vượt trần tốc độ riêng."""
        tran = [35.0, 30.0, 45.0, 65.0, 80.0]   # TOC_DO_MEM_KHOP trong firmware
        t = t_yeu_cau
        for i in range(5):
            t = max(t, 1.875 * abs(q_cuoi[i] - q_dau[i]) / (0.95 * min(67.5, tran[i])))
        return t


# ----------------------------------------------------------------------------- kết nối
def tim_cong(chon=None):
    import serial.tools.list_ports as lp
    if chon:
        return chon
    cong = list(lp.comports())
    for p in cong:
        mo_ta = (p.description or "").lower()
        if any(k in mo_ta for k in ("arduino", "ch340", "usb-serial", "usb serial")):
            return p.device
    return cong[0].device if len(cong) == 1 else None


def doc_cac_dong(ser, cho=0.0):
    """Đọc mọi dòng Uno gửi lên (chờ tối đa `cho` giây nếu chưa có gì)."""
    het_han = time.perf_counter() + cho
    dong = []
    while True:
        while ser.in_waiting:
            s = ser.readline().decode(errors="ignore").strip()
            if s:
                dong.append(s)
        if dong or time.perf_counter() >= het_han:
            return dong
        time.sleep(0.01)


def hoi(ser, lenh, tien_to, cho=1.5):
    ser.write((lenh + "\n").encode())
    het_han = time.perf_counter() + cho
    while time.perf_counter() < het_han:
        for s in doc_cac_dong(ser, 0.1):
            if s.startswith(tien_to):
                return s
    return None


def main():
    import serial
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    print("=" * 64)
    print("  TAY CAM XBOX -> CANH TAY open_arm_5dof")
    print("=" * 64)

    try:
        xinput = ctypes.windll.xinput1_4
    except Exception:
        try:
            xinput = ctypes.windll.xinput1_3
        except Exception as e:
            print(f"[!] Khong mo duoc thu vien XInput cua Windows: {e}")
            return 1
    st = XINPUT_STATE()
    tay = next((i for i in range(4) if xinput.XInputGetState(i, ctypes.byref(st)) == 0), None)
    if tay is None:
        print("[!] Khong thay tay cam. Cam tay cam Xbox vao roi chay lai.")
        return 1
    print(f"[+] Tay cam so {tay}")
    try:
        ctypes.windll.winmm.timeBeginPeriod(1)   # đồng hồ Windows 1 ms: nhịp 20 ms đều, tay đi đều hơn
    except Exception:
        pass

    cong = tim_cong(sys.argv[1] if len(sys.argv) > 1 else None)
    if not cong:
        print("[!] Khong tim thay Arduino. Chay lai kem ten cong, vi du: python tools/open_arm_gamepad.py COM5")
        return 1
    try:
        ser = serial.Serial(cong, 115200, timeout=0.05)
    except Exception as e:
        print(f"[!] Khong mo duoc {cong}: {e}\n    Tat Serial Monitor cua Arduino IDE / web studio roi chay lai.")
        return 1
    print(f"[+] Mo {cong}, cho Uno khoi dong...")
    time.sleep(2.0)                      # mở cổng làm Uno reset
    doc_cac_dong(ser)

    v = hoi(ser, "V", "V ")
    if not v or not v.startswith("V 3"):
        print(f"[!] Uno tra loi '{v}'. Can nap firmware/open_arm_5dof (giao thuc 3) truoc.")
        ser.close()
        return 1
    s = hoi(ser, "?", "S ")
    tt = doc_trang_thai(s) if s else None
    if not tt:
        print("[!] Khong doc duoc goc hien tai cua tay.")
        ser.close()
        return 1
    dang_giu, q, kep = tt
    if not dang_giu:
        ser.write(b"E\n")                # đang thả lỏng thì cấp lực lại tại chỗ
    dk = DieuKhien(q, kep)
    dk.dong_bo(q, kep)
    print(f"[+] {v} | tay dang o: " + " ".join(f"{x:.1f}" for x in q) + f" | kep {kep:.1f} mm")
    print("\n" + __doc__.strip().split("\n\n")[-1] + "\n")

    lan_truoc = time.perf_counter() - DT
    try:
        while True:
            bat_dau = time.perf_counter()
            dt_that = min(0.05, max(0.005, bat_dau - lan_truoc))   # thời gian thật giữa 2 nhịp
            lan_truoc = bat_dau
            if xinput.XInputGetState(tay, ctypes.byref(st)) != 0:
                print("\n[!] Mat ket noi tay cam -> dung tay tai cho")
                ser.write(b"E\n")
                break
            g = st.Gamepad
            lenh = dk.buoc(g.wButtons, can_gat(g.sThumbLX), can_gat(g.sThumbLY),
                           can_gat(g.sThumbRX), can_gat(g.sThumbRY),
                           g.bLeftTrigger / 255.0, g.bRightTrigger / 255.0, dt_that, bat_dau)
            for l in lenh:
                ser.write((l + "\n").encode())
            if lenh == ["E"]:
                time.sleep(0.05)
                s = hoi(ser, "?", "S ")
                tt = doc_trang_thai(s) if s else None
                if tt:
                    dk.dong_bo(tt[1], tt[2])

            for d in doc_cac_dong(ser):
                if d.startswith("ERR") or d.startswith("WARN"):
                    dk.bao = d

            dong = ("\r" + " ".join(f"J{i+1} {dk.q[i]:6.1f}" for i in range(5))
                    + f" | kep {dk.kep:4.1f} mm" + (" | CHUC XUONG" if dk.khoa_chuc else "") + " " * 6)
            if dk.bao:
                dong = f"\r-> {dk.bao}" + " " * 40 + "\n" + dong
                dk.bao = ""
            sys.stdout.write(dong)
            sys.stdout.flush()

            con_lai = DT - (time.perf_counter() - bat_dau)
            if con_lai > 0:
                time.sleep(con_lai)
    except KeyboardInterrupt:
        print("\n[+] Thoat: tay giu nguyen tai cho")
        ser.write(b"E\n")
    finally:
        time.sleep(0.05)
        ser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
