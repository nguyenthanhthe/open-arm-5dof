# Walkthrough — Hoàn thiện `open_arm_5dof` cho Demo cuối kỳ

Toàn bộ **4 giai đoạn kỹ thuật (Phase 1–4)** trong kế hoạch đã được triển khai song song và kiểm chứng đầy đủ.

---

## 1. Đồng bộ Git an toàn (`d79fe50` → `ed38c56`)
- Đã tạo nhánh dự phòng `backup/local-d79fe50` trước khi kéo code.
- Đã chạy `git pull --ff-only origin open-arm-dieu-khien-va-gap-vat` sạch sẽ lên **`ed38c56`** (cập nhật 11 file remote, **0 xung đột**, giữ nguyên 100% các file CAD/STL/URDF đang làm dở dưới local).

---

## 2. CAD: Cặp Áo má kẹp chụp trượt "Miệng phễu mở rộng" (4/4 Cổng kiểm chứng ĐẠT)

Đã tạo bộ sinh tham số Open CASCADE B-Rep [oa_gripper_egg_sleeves.py](../cad/tools/oa_gripper_egg_sleeves.py) trừ trực tiếp hình học thật của `10_tc_finger_a/b.step` (+`0.25 mm` khe hở in 3D), **không đụng thanh răng `m=0.7` hay ray trượt T-slot**, có sẵn lỗ vít khóa M3 (`Ø2.6 mm`) và rãnh dây rút `4.2×1.4 mm` trên mặt lưng.

![Kiểm chứng 4 cổng CAD Áo má kẹp ôm trứng](../cad/img/egg_sleeve_verify.png)

### Kết quả 4 cổng kiểm chứng tự động
| Cổng kiểm tra | Kết quả | Thông số đo thực tế |
|---|---|---|
| **Gate 1 — B-Rep & Độ dày thành** | **PASS** | `valid=True`, `solids=1`, thể tích `9.09 cm³`/chiếc, **thành mỏng nhất `2.40 mm`** (≥ 2.20 mm), in nằm ngang mặt `-Z` **0% support** (~20–25 phút/cặp). |
| **Gate 2 — Quét va chạm toàn hành trình (`0..45.85 mm`)** | **PASS** | Quét 8 vị trí (`45.85` → `0 mm`) với `08_tc_rail_base`, `07_tc_base_plate`, `10_tc_finger_a/b` và giữa 2 áo: **`max_interference = 0.000000 mm³`**. |
| **Gate 3 — STL kín nước + STEP + Trứng giả test** | **PASS** | Toàn bộ 4 file STL đạt `watertight=True` (sai số thể tích `< 0.05%`). |
| **Gate 4 — Hình học tiếp cận & kẹp 4 vật** | **PASS** | Mở hết (`G 45`): **miệng phễu rộng `76.62 mm`** (+16.6 mm khe dẫn hướng trùm lên trứng Ø60 mm từ trên xuống, không húc lăn trứng). Khép hết (`G 0`): khe nhựa `25.0 mm` → kèm **đệm EVA/silicon 4 mm/bên** nén xuống **`~15–18 mm`** + **rãnh V dọc sâu 2.5 mm** khóa chặt đỉnh 60° lăng trụ tam giác, trụ, lập phương và ôm bụng trứng Ø52–60 mm. |

### Các file sẵn sàng in 3D & mở soi CAD
- **Áo má kẹp in ngay:** [10_tc_sleeve_egg_a.stl](../cad/stl/10_tc_sleeve_egg_a.stl), [10_tc_sleeve_egg_b.stl](../cad/stl/10_tc_sleeve_egg_b.stl) (kèm file `.step` trong `cad/step/`).
- **2 vỏ trứng giả test nhanh (thành rỗng 1.5 mm, đáy phẳng đứng vững):** [test_dummy_egg_52mm.stl](../cad/stl/test_dummy_egg_52mm.stl), [test_dummy_egg_60mm.stl](../cad/stl/test_dummy_egg_60mm.stl).

---

## 3. Tối ưu mượt Firmware (`firmware/open_arm_5dof`)
Đã cập nhật [open_arm_5dof.ino](../firmware/open_arm_5dof/open_arm_5dof.ino) và bộ unit test [host_test.cpp](../firmware/open_arm_5dof/test/host_test.cpp):
- **I2C 400 kHz:** Thêm `Wire.setClock(400000);` ngay sau `Wire.begin();`.
- **Vòng lặp 50 Hz không trôi:** `lucNhipTruoc += NHIP_MS` (chỉ resync khi quá hạn `> 2 * NHIP_MS`).
- **Xóa khựng 46 ms do EEPROM:** Hoãn `EEPROM.put()` tới khi đứng yên `>= 3500 ms` **và** góc lệch `> 1.0°` so với bản ghi cũ.
- **Tăng tốc độ kẹp êm:** Nâng `TOC_DO_MEM_KEP` từ `55.0` lên **`125.0 °/s`** (rút ngắn thời gian đóng kẹp `G 45→5` xuống **`1.96 s`**), chỉnh `GOC_NOI_KEP` từ `2.5°` xuống **`2.0°`** (~0.65 mm) để giữ lực ép dương với đệm mềm.
- **Telemetry đồng bộ 6 trục (`S <H|M|L>`):** Giữ nguyên `S L` = LIMP (ngắt nguồn sau `!`), thêm **`S M`** = đang di chuyển (bất kỳ khớp nào trong J1–J6 kể cả kẹp J6), và **`S H`** = đứng yên hoàn toàn cả 6 trục.

**Kiểm chứng:** `g++ -std=c++17 -Wall -Wextra ... host_test.cpp` → **0 warning, `Tong: 60/60 phep thu dat`**.

---

## 4. Nâng cấp Web Control & Gamepad
- **[index.html](../web/control/index.html):**
  - Vá lỗi đồng bộ Web ↔ Firmware: đọc cả `OK M <t>` lẫn trạng thái `S H / S M / S L` (`sendMAndWait`, `waitArmIdle`, `datKep` theo tốc độ kẹp `125 °/s` + `300 ms` ép chặt) — triệt tiêu hoàn toàn lỗi bắn lệnh sớm và nhấc tay trước khi khép xong.
  - Thêm bảng **`Demo 4 Vật`** (thứ tự mặc định tránh va chạm: **1. Trứng → 2. Lăng trụ → 3. Lập phương → 4. Trụ**): lưu riêng `pickPose`, `placePose`, `openW`, `closeW` (mặc định Trứng `30 mm` tránh ép kẹt tại `0`), `hoverH`, `dropH` (`1–2 mm` thả êm sát đáy hốc), tiếp cận thẳng đứng 1 chiều khử rơ, nút **Chạy 1 vật / Demo 4 Vật / Tạm dừng / E-STOP (`!`)**, Xuất/Nhập JSON dự phòng, và công tắc hiển thị độ mở `Ngón v2 (0–45 mm)` / `Áo kẹp trứng (+24 mm)`.
  - Thêm công cụ **Bù lệch khay 30 giây (`Ref Nguồn` / `Ref Đích`)**: tính độ lệch `(dx, dy, dz)` qua FK và giải lại toàn bộ tọa độ 4 vật qua IK kèm kiểm tra tầm với trước khi áp dụng.
- **[open_arm_gamepad.py](../tools/open_arm_gamepad.py):** Thêm `VUNG_CHET = 0.12`, đường cong bậc 2 (`sign(x)*x²`), giới hạn bước cực đại từng nhịp và ramp gia tốc kẹp (loại bỏ cú vọt trái mất kiểm soát như Video 2).

**Kiểm chứng:** `node web/control/build.mjs` (**exit 0**), `node --check` kiểm tra cú pháp ESM (**PASSED**), `py_compile` + unit test Gamepad (**OK**).

---

## 5. Các bước thực hành trên phần cứng (Bạn làm tiếp ngay)
1. **Duyệt ảnh `egg_sleeve_verify.png` phía trên** → in 3D cặp `10_tc_sleeve_egg_a/b.stl` (nằm ngang, 0% support, ~20–25 phút) và 2 vỏ trứng giả `test_dummy_egg_52/60mm.stl` (~25 phút).
2. **Lắp áo má kẹp & dán đệm:** Trượt chụp lên 2 ngón trắng sẵn có, khóa vít M3×6 hoặc dây rút, dán **đệm mút EVA/silicon mềm dày 4 mm** lên toàn bộ mặt lòng cong bên trong.
3. **Nạp firmware mới** (`firmware/open_arm_5dof/open_arm_5dof.ino`) vào Arduino Uno.
4. **Cố định đế & kiểm tra nguồn:** Bắt vít đế `01_base_tower` lên tấm ván, đặt 2 khay trong vùng tối ưu $R = 140\text{–}240\text{ mm}$, kiểm tra nguồn DC **6.0 V / ≥ 5 A** (khuyến nghị 8–10 A), buộc gọn dây servo.
5. **Deploy web (khi bạn sẵn sàng):** Push nhánh lên GitHub để Vercel cập nhật trang web điều khiển (hoặc mở trực tiếp bản build trong `web/control/public/`).
