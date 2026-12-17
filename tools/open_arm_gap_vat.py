#!/usr/bin/env python3
"""
GẮP VẬT BỎ VÀO KHUÔN với cánh tay open_arm_5dof: dạy điểm bằng tay cầm Xbox, rồi chạy tự động thật mượt.

Cần: firmware/open_arm_5dof (có lệnh M), tay cầm Xbox (chỉ cần khi dạy điểm). Chạy:
    python tools/open_arm_gap_vat.py [COMx]

CÁCH DẠY (làm 1 lần, điểm được lưu vào tools/open_arm_gap_vat.json):
  Lái tay bằng tay cầm như script open_arm_gamepad.py (giữ A để đi chậm khi căn).
  1 … 5   chọn vật số 1 … 5
  g       lưu điểm GẮP của vật đang chọn: hạ kẹp ôm quanh vật, bóp LT khép kẹp vừa chạm vật, rồi bấm g
  t       lưu điểm THẢ của vật đang chọn: đưa vật vào đúng lỗ khuôn (xoay J5 cho khớp hình), rồi bấm t
  c       lưu tư thế CHỜ (tay đứng chờ trước và sau khi gắp)
  x       xóa điểm của vật đang chọn
CHẠY:
  o       chạy tự động vật đang chọn          r   chạy tự động tất cả vật đã dạy
  + / -   tăng / giảm tốc độ tự động          h   về tư thế chờ
  Space hoặc Esc   DỪNG NGAY (tay giữ tại chỗ)      q   thoát

Mỗi lần gắp: chờ → trên vật (kẹp mở) → hạ thẳng xuống → kẹp → nhấc thẳng lên → sang trên khuôn
→ hạ thẳng xuống → nhả → nhấc lên → chờ. Mọi đoạn đi bằng quỹ đạo bậc 5 (lệnh M của firmware):
các khớp xuất phát và tới nơi cùng lúc, tăng tốc và giảm tốc êm, không giật.
"""

import ctypes
import json
import math
import msvcrt
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_arm_gamepad import (DieuKhien, XINPUT_STATE, Q_MIN, Q_MAX, KEP_MAX, DT,  # noqa: E402
                              can_gat, doc_cac_dong, doc_trang_thai, hoi, tim_cong)

# ----------------------------------------------------------------------------- thông số
TEP_DIEM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "open_arm_gap_vat.json")
L1, L2 = 120.0, 87.0          # mm: trục vai → trục khuỷu → trục cổ tay (CAD open_arm_5dof)
NANG = 50.0                   # mm: nhấc vật lên / hạ xuống thẳng đứng bao nhiêu
MO_THEM = 15.0                # mm: kẹp mở rộng hơn vật bấy nhiêu khi tiến vào và khi nhả
EP_THEM = 2.0                 # mm: kẹp ép thêm vào vật (firmware tự nới 1,1 mm sau 0,4 s)
TOC_DO_MAC_DINH = 0.5         # 50 % tốc độ tối đa (67,5 °/s): đẹp và êm khi quay video
CHAM_KHI_HA = 0.7             # đoạn hạ / nhấc đi chậm bằng nửa tốc độ chuyển
TOC_DO_SERVO = 67.5           # °/s, như firmware
MM_MOI_GIAY_KEP = 45.0 / 138.96 * TOC_DO_SERVO   # tốc độ kẹp ngón trượt ≈ 21,9 mm/s
CHO_MAC_DINH = [0.0, 20.0, 45.0, 90.0, 0.0]       # tư thế chờ nếu chưa dạy: cúi nhẹ, kẹp chúc xuống


class DungLai(Exception):
    pass


# ----------------------------------------------------------------------------- động học phẳng
def dau_co_tay(q):
    """Vị trí trục cổ tay J4 so với trục vai, trong mặt phẳng tay gập: (r ngang, z đứng), mm."""
    a2, a23 = math.radians(q[1]), math.radians(q[1] + q[2])
    return L1 * math.sin(a2) + L2 * math.sin(a23), L1 * math.cos(a2) + L2 * math.cos(a23)


def nang_len(q, h):
    """Tư thế giống q nhưng đầu kẹp cao hơn h mm, bàn tay giữ nguyên hướng (q2 + q3 + q4 không đổi).
    Hướng bàn tay không đổi nên đầu kẹp đi đúng bằng cổ tay: chỉ cần giải 2 khâu L1, L2."""
    r, z = dau_co_tay(q)
    z += h
    c3 = (r * r + z * z - L1 * L1 - L2 * L2) / (2 * L1 * L2)
    if abs(c3) > 1:
        return None
    q3 = math.degrees(math.acos(c3)) * (1 if q[2] >= 0 else -1)
    q2 = math.degrees(math.atan2(r, z) - math.atan2(L2 * math.sin(math.radians(q3)),
                                                     L1 + L2 * math.cos(math.radians(q3))))
    q4 = q[1] + q[2] + q[3] - q2 - q3
    # Kẹp chúc thẳng xuống cần q4 = 180 − q2 − q3: nhấc lên thì q4 có thể vượt 90°.
    # Khi đó cho bàn tay nghiêng tối đa 25° (đủ an toàn ở độ cao trên vật), lúc hạ xuống lại thẳng như điểm đã dạy.
    q4_hop_le = min(Q_MAX[3], max(Q_MIN[3], q4))
    if abs(q4_hop_le - q4) > 25:
        return None
    moi = [q[0], q2, q3, q4_hop_le, q[4]]
    if any(not (Q_MIN[i] - 1e-6 <= moi[i] <= Q_MAX[i] + 1e-6) for i in range(5)):
        return None
    return moi


def tren(q, h=NANG):
    """Nhấc lên h mm; không tới được thì thử thấp dần (tối thiểu 15 mm)."""
    while h >= 15:
        moi = nang_len(q, h)
        if moi:
            return moi, h
        h -= 5
    return None, 0


# ----------------------------------------------------------------------------- lưu điểm
def doc_diem():
    if os.path.exists(TEP_DIEM):
        with open(TEP_DIEM, encoding="utf-8") as f:
            d = json.load(f)
    else:
        d = {}
    d.setdefault("cho", CHO_MAC_DINH)
    d.setdefault("vat", {})
    d.setdefault("toc_do", TOC_DO_MAC_DINH)
    return d


def ghi_diem(d):
    with open(TEP_DIEM, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


# ----------------------------------------------------------------------------- nói chuyện với Uno
class Tay:
    def __init__(self, ser):
        self.ser = ser

    def gui(self, lenh):
        self.ser.write((lenh + "\n").encode())

    def kiem_tra_dung(self):
        """Space / Esc trong lúc chạy tự động = dừng ngay."""
        while msvcrt.kbhit():
            k = msvcrt.getwch()
            if k in (" ", "\x1b"):
                self.gui("E")
                raise DungLai()

    def cho(self, giay):
        het = time.perf_counter() + giay
        while time.perf_counter() < het:
            self.kiem_tra_dung()
            for d in doc_cac_dong(self.ser):
                if d.startswith("ERR") or d.startswith("WARN"):
                    print(f"\n   Uno: {d}")
            time.sleep(0.01)

    def trang_thai(self):
        s = hoi(self.ser, "?", "S ")
        return doc_trang_thai(s) if s else None

    def di(self, q, toc_do, ten=""):
        """Đi mượt (bậc 5) tới q; thời gian theo khớp phải quay xa nhất."""
        tt = self.trang_thai()
        if not tt:
            raise RuntimeError("khong doc duoc goc hien tai")
        lech = max(abs(q[i] - tt[1][i]) for i in range(5))
        t = max(0.4, 1.875 * lech / (TOC_DO_SERVO * toc_do))
        self.gui("M %.2f " % t + " ".join(f"{v:.1f}" for v in q))
        t_that = t
        for d in doc_cac_dong(self.ser, 0.3):
            if d.startswith("OK M"):
                t_that = float(d.split()[2])
            elif d.startswith("ERR") or d.startswith("WARN"):
                print(f"\n   Uno: {d}")
        print(f"   -> {ten:<26} {t_that:4.1f} s   " + " ".join(f"{v:6.1f}" for v in q))
        self.cho(t_that + 0.15)

    def kep(self, w, ten=""):
        tt = self.trang_thai()
        tu = tt[2] if tt else KEP_MAX
        self.gui(f"G {w:.1f}")
        print(f"   -> {ten:<26} kep {w:4.1f} mm")
        self.cho(abs(w - tu) / MM_MOI_GIAY_KEP + 0.35)


# ----------------------------------------------------------------------------- một lần gắp – thả
def ke_hoach(d, so):
    """Các tư thế của một lần gắp vật số `so`; trả về (danh sách bước, lỗi)."""
    v = d["vat"].get(str(so))
    if not v or "gap" not in v or "tha" not in v:
        return None, f"vat {so} chua day du diem GAP (g) va THA (t)"
    gap, tha, w = v["gap"], v["tha"], v["kep"]
    tren_gap, h1 = tren(gap)
    tren_tha, h2 = tren(tha)
    if not tren_gap or not tren_tha:
        return None, f"vat {so}: khong nhac len thang duoc tu diem da day (qua sat gioi han khop)"
    mo = min(KEP_MAX, w + MO_THEM)
    return [
        ("di", d["cho"], "tu the cho", 1.0),
        ("kep", mo, "mo kep"),
        ("di", tren_gap, f"tren vat ({h1:.0f} mm)", 1.0),
        ("di", gap, "ha xuong vat", CHAM_KHI_HA),
        ("kep", max(0.0, w - EP_THEM), "kep vat"),
        ("di", tren_gap, "nhac vat len", CHAM_KHI_HA),
        ("di", tren_tha, f"tren khuon ({h2:.0f} mm)", 1.0),
        ("di", tha, "ha vao khuon", CHAM_KHI_HA),
        ("kep", mo, "nha vat"),
        ("di", tren_tha, "nhac len", CHAM_KHI_HA),
    ], None


def chay(tay, d, cac_vat):
    toc = d["toc_do"]
    for so in cac_vat:
        buoc, loi = ke_hoach(d, so)
        if loi:
            print(f"[!] {loi}")
            return
        print(f"\n[+] GAP VAT {so}  (toc do {toc * 100:.0f} %)")
        for b in buoc:
            if b[0] == "di":
                tay.di(b[1], toc * b[3], b[2])
            else:
                tay.kep(b[1], b[2])
    tay.di(d["cho"], toc, "ve tu the cho")
    print("[+] Xong.")


# ----------------------------------------------------------------------------- chương trình chính
def main():
    import serial
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    print("=" * 64 + "\n  GAP VAT BO VAO KHUON - open_arm_5dof\n" + "=" * 64)

    xinput, tay_cam, st = None, None, XINPUT_STATE()
    for ten in ("xinput1_4", "xinput1_3"):
        try:
            xinput = getattr(ctypes.windll, ten)
            break
        except Exception:
            pass
    if xinput:
        tay_cam = next((i for i in range(4) if xinput.XInputGetState(i, ctypes.byref(st)) == 0), None)
    print(f"[+] Tay cam so {tay_cam}" if tay_cam is not None else "[!] Khong thay tay cam: chi chay tu dong duoc")

    cong = tim_cong(sys.argv[1] if len(sys.argv) > 1 else None)
    if not cong:
        print("[!] Khong tim thay Arduino. Chay kem ten cong, vi du: python tools/open_arm_gap_vat.py COM9")
        return 1
    try:
        ser = serial.Serial(cong, 115200, timeout=0.05)
    except Exception as e:
        print(f"[!] Khong mo duoc {cong}: {e}\n    Tat Serial Monitor / trang web / script tay cam roi chay lai.")
        return 1
    print(f"[+] Mo {cong}, cho Uno khoi dong...")
    time.sleep(2.0)
    doc_cac_dong(ser)
    tay = Tay(ser)
    v = hoi(ser, "V", "V ")
    if not v or not v.startswith("V 3"):
        print(f"[!] Uno tra loi '{v}'. Can nap firmware/open_arm_5dof.")
        return 1
    tt = tay.trang_thai()
    if not tt:
        print("[!] Khong doc duoc goc hien tai cua tay.")
        return 1
    if not tt[0]:
        tay.gui("E")
    dk = DieuKhien(tt[1], tt[2])
    dk.dong_bo(tt[1], tt[2])
    d = doc_diem()
    vat = 1
    print(f"[+] {v} | diem da day: {sorted(d['vat'].keys()) or 'chua co'} | tep {TEP_DIEM}")
    print("\n" + __doc__.strip().split("\n\n")[2] + "\n")

    def dong_bo_lai():
        t = tay.trang_thai()
        if t:
            dk.dong_bo(t[1], t[2])

    try:
        while True:
            bat_dau = time.perf_counter()
            # ---- phím ----
            while msvcrt.kbhit():
                k = msvcrt.getwch().lower()
                if k == "q":
                    raise KeyboardInterrupt
                if k in "12345":
                    vat = int(k)
                    dk.bao = f"Dang chon vat {vat}: {d['vat'].get(str(vat), 'chua day')}"
                elif k in ("g", "t", "c"):
                    q, w = [round(x, 1) for x in dk.q], round(dk.kep, 1)
                    if k == "c":
                        d["cho"] = q
                        dk.bao = "Da luu tu the CHO"
                    else:
                        v_ = d["vat"].setdefault(str(vat), {})
                        if k == "g":
                            v_["gap"], v_["kep"] = q, w
                            dk.bao = f"Da luu diem GAP vat {vat} (kep {w} mm)"
                        else:
                            v_["tha"] = q
                            dk.bao = f"Da luu diem THA vat {vat}"
                        if k == "g" and not tren(q)[0]:
                            dk.bao += "  [!] khong nhac thang len duoc tu day: cui vai it hon"
                    ghi_diem(d)
                elif k == "x":
                    d["vat"].pop(str(vat), None)
                    ghi_diem(d)
                    dk.bao = f"Da xoa vat {vat}"
                elif k in "+=-":
                    d["toc_do"] = min(0.9, max(0.2, d["toc_do"] + (0.1 if k in "+=" else -0.1)))
                    ghi_diem(d)
                    dk.bao = f"Toc do tu dong: {d['toc_do'] * 100:.0f} %"
                elif k in ("o", "r", "h"):
                    print()
                    try:
                        if k == "h":
                            tay.di(d["cho"], d["toc_do"], "ve tu the cho")
                        else:
                            ds = [vat] if k == "o" else sorted(int(s) for s in d["vat"])
                            chay(tay, d, ds)
                    except DungLai:
                        print("\n[!] DUNG - tay giu tai cho")
                    dong_bo_lai()
                elif k in (" ", "\x1b"):
                    tay.gui("E")
                    time.sleep(0.05)
                    dong_bo_lai()
                    dk.bao = "DUNG - giu tai cho"

            # ---- tay cầm (dạy điểm) ----
            if tay_cam is not None:
                if xinput.XInputGetState(tay_cam, ctypes.byref(st)) != 0:
                    print("\n[!] Mat tay cam -> dung tay tai cho")
                    tay.gui("E")
                    tay_cam = None
                else:
                    g = st.Gamepad
                    lenh = dk.buoc(g.wButtons, can_gat(g.sThumbLX), can_gat(g.sThumbLY),
                                   can_gat(g.sThumbRX), can_gat(g.sThumbRY),
                                   g.bLeftTrigger / 255.0, g.bRightTrigger / 255.0, DT, bat_dau)
                    for l in lenh:
                        tay.gui(l)
                    if lenh == ["E"]:
                        time.sleep(0.05)
                        dong_bo_lai()
            for s in doc_cac_dong(ser):
                if s.startswith("ERR") or s.startswith("WARN"):
                    dk.bao = s

            dong = ("\r[vat %d] " % vat + " ".join(f"J{i + 1} {dk.q[i]:6.1f}" for i in range(5))
                    + f" | kep {dk.kep:4.1f} mm" + (" | CHUC XUONG" if dk.khoa_chuc else "") + " " * 4)
            if dk.bao:
                dong = f"\r-> {dk.bao}" + " " * 30 + "\n" + dong
                dk.bao = ""
            sys.stdout.write(dong)
            sys.stdout.flush()
            con_lai = DT - (time.perf_counter() - bat_dau)
            if con_lai > 0:
                time.sleep(con_lai)
    except KeyboardInterrupt:
        print("\n[+] Thoat: tay giu nguyen tai cho")
        tay.gui("E")
    finally:
        time.sleep(0.05)
        ser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
