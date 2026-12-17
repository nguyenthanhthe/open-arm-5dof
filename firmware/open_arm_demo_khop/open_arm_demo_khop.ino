// =====================================================================================
// DEMO TỪNG KHỚP cho cánh tay open_arm_5dof – dùng để quay video
// Arduino Uno R3 + shield PCA9685 (I2C 0x40). Cổng: J1 0, J2 1, J3 2, J4 3, J5 4, kẹp 5.
//
// Mở Serial Monitor 115200, cuối dòng "Newline", rồi gõ một ký tự + Enter:
//   1 … 5   chạy khớp J1 … J5 (đi tới một phía, sang phía kia, về 0)
//   6       tay kẹp: mở hết, khép, mở vừa
//   7       cảnh tổng: cúi xuống tư thế gắp, kẹp, đứng lên
//   a       chạy hết 1 → 7, nghỉ 3 s giữa hai khớp
//   h       về tư thế đứng thẳng
//   e       DỪNG NGAY, giữ tại chỗ
//
// Góc khớp, giới hạn, chiều quay và tốc độ (67,5 °/s) giống hệt firmware/open_arm_5dof,
// nên tay chạy đúng như khi gõ lệnh "J ..." ở firmware chính.
// Nếu đã sửa GOC_GIUA / CHIEU ở firmware chính thì sửa giống hệt ở đây.
// Quay xong, nạp lại firmware/open_arm_5dof để dùng tiếp.
// =====================================================================================

#include <Wire.h>
#include <math.h>
#include <avr/pgmspace.h>
#include <Adafruit_PWMServoDriver.h>

// -------------------------------------------------------------------------------------
// 1. THÔNG SỐ PHẦN CỨNG (chép từ firmware/open_arm_5dof)
// -------------------------------------------------------------------------------------

Adafruit_PWMServoDriver mach(0x40);

const uint8_t SO_TRUC = 6;            // 5 khớp + tay kẹp
const uint8_t SO_KHOP = 5;
const uint8_t TRUC_KEP = 5;
const uint8_t CONG[SO_TRUC] = {0, 1, 2, 3, 4, 5};   // servo 1…6 cắm cổng 0…5 (theo cách đấu của Thế)

const uint16_t XUNG_NHO_NHAT = 500;   // µs = 0°
const uint16_t XUNG_LON_NHAT = 2500;  // µs = 180°

// ---- CẦN CHỈNH SAU KHI LẮP (giữ giống firmware chính) ----
const float GOC_GIUA[SO_TRUC] = {90, 95.4, 94.5, 91.8, 61.2, 147.96};   // đo bằng lệnh R: xung 1500 1560 1550 1520 1180 (vai, xoay J5 đo lại 09/12/2026) kẹp: chạm 2144, mở hết 600
const float CHIEU[SO_TRUC]    = { 1, -1, -1, -1,  1, -1};   // vai (05/12), khuỷu và cổ tay J4 (09/12/2026: J 0 0 90 90 0 kẹp chĩa lên) quay ngược

const float KHOP_NHO_NHAT[SO_KHOP] = {-90, -30, -80, -85, -28};   // khuỷu -80° = servo 174,5°, cổ tay -85° = servo 176,8°; J5 chạm cơ khí ở 800 µs (-34°), dừng ở -28°
const float KHOP_LON_NHAT[SO_KHOP] = { 90,  90,  90,  90,  90};   // vai, khuỷu tới 90° (09/12/2026)

// Tay kẹp ngón trượt: 2144 µs chạm (0 mm), 600 µs mở hết 45 mm, độ mở tỉ lệ thuận với góc servo
const float MM_MOI_DO_KEP = 45.0 / 138.96;
const float TAY_QUAY_NHO_NHAT = 0;
const float TAY_QUAY_LON_NHAT = 138.96;

const uint16_t NHIP_MS = 20;          // mỗi 20 ms
const uint16_t BUOC_XUNG_TOI_DA = 15; // đổi tối đa 15 µs = 67,5 °/s

// -------------------------------------------------------------------------------------
// 2. KỊCH BẢN DEMO
// Mỗi bước: góc 5 khớp (độ), độ mở kẹp (mm), thời gian dừng lại sau khi tới (ms), lời chú thích.
// -------------------------------------------------------------------------------------

struct Buoc
{
  int8_t q[SO_KHOP];
  int8_t kep;
  uint16_t dungMs;
  const char* chu;
};

const char C0[] PROGMEM = "ve 0";
const char C11[] PROGMEM = "J1 de  +45";   const char C12[] PROGMEM = "J1 de  -45";
const char C21[] PROGMEM = "J2 vai +30";   const char C22[] PROGMEM = "J2 vai -20";
const char C31[] PROGMEM = "J3 khuyu +40"; const char C32[] PROGMEM = "J3 khuyu -60";
const char C41[] PROGMEM = "J4 gap co tay +60"; const char C42[] PROGMEM = "J4 gap co tay -60";
const char C51[] PROGMEM = "J5 xoay ban tay +80"; const char C52[] PROGMEM = "J5 xoay ban tay -80";
const char C61[] PROGMEM = "Kep mo 45 mm"; const char C62[] PROGMEM = "Kep khep 0 mm"; const char C63[] PROGMEM = "Kep mo 30 mm";
const char C71[] PROGMEM = "Cui xuong tu the gap"; const char C72[] PROGMEM = "Kep vat";
const char C73[] PROGMEM = "Nha vat"; const char C74[] PROGMEM = "Dung thang";

const Buoc KICH_BAN[] PROGMEM = {
  // khớp 1: chỉ số 0..2
  {{ 45, 0, 0, 0, 0}, 30, 1000, C11}, {{-45, 0, 0, 0, 0}, 30, 1000, C12}, {{0, 0, 0, 0, 0}, 30, 500, C0},
  // khớp 2: 3..5
  {{0,  30, 0, 0, 0}, 30, 1000, C21}, {{0, -20, 0, 0, 0}, 30, 1000, C22}, {{0, 0, 0, 0, 0}, 30, 500, C0},
  // khớp 3: 6..8
  {{0, 0,  40, 0, 0}, 30, 1000, C31}, {{0, 0, -60, 0, 0}, 30, 1000, C32}, {{0, 0, 0, 0, 0}, 30, 500, C0},
  // khớp 4: 9..11
  {{0, 0, 0,  60, 0}, 30, 1000, C41}, {{0, 0, 0, -60, 0}, 30, 1000, C42}, {{0, 0, 0, 0, 0}, 30, 500, C0},
  // khớp 5: 12..14
  {{0, 0, 0, 0,  80}, 30, 1000, C51}, {{0, 0, 0, 0, -80}, 30, 1000, C52}, {{0, 0, 0, 0, 0}, 30, 500, C0},
  // tay kẹp: 15..17
  {{0, 0, 0, 0, 0}, 45, 1000, C61}, {{0, 0, 0, 0, 0}, 0, 1000, C62}, {{0, 0, 0, 0, 0}, 30, 500, C63},
  // cảnh tổng: 18..21
  {{0, 60, 40, 80, 0}, 40, 1000, C71}, {{0, 60, 40, 80, 0}, 10, 1000, C72},
  {{0, 60, 40, 80, 0}, 40, 800, C73},  {{0, 0, 0, 0, 0}, 30, 500, C74},
};
const uint8_t SO_BUOC = sizeof(KICH_BAN) / sizeof(KICH_BAN[0]);

// Mỗi mục: bước đầu, bước cuối (gồm cả bước cuối)
const uint8_t MUC_DAU[7]  = {0, 3, 6,  9, 12, 15, 18};
const uint8_t MUC_CUOI[7] = {2, 5, 8, 11, 14, 17, 21};
const char* const TEN_MUC[7] = {"J1 xoay de", "J2 vai", "J3 khuyu", "J4 gap co tay",
                                "J5 xoay ban tay", "Tay kep", "Canh tong: gap - tha"};

const uint16_t NGHI_GIUA_MUC_MS = 3000;  // khi chạy "a"

// -------------------------------------------------------------------------------------
// 3. ĐỔI ĐƠN VỊ VÀ XUẤT XUNG
// -------------------------------------------------------------------------------------

float trongKhoang(float x, float thap, float cao) { return x < thap ? thap : (x > cao ? cao : x); }

uint16_t gocSangXung(float goc)
{
  goc = trongKhoang(goc, 0, 180);
  return XUNG_NHO_NHAT + goc * (XUNG_LON_NHAT - XUNG_NHO_NHAT) / 180 + 0.5;
}

float khopSangServo(uint8_t truc, float gocKhop) { return GOC_GIUA[truc] + CHIEU[truc] * gocKhop; }

float mmSangTayQuay(float doMo)
{
  return trongKhoang(doMo / MM_MOI_DO_KEP, TAY_QUAY_NHO_NHAT, TAY_QUAY_LON_NHAT);
}

uint16_t xungDangXuat[SO_TRUC];
uint16_t xungDich[SO_TRUC];

void guiXung(uint8_t truc, uint16_t xung) { mach.setPWM(CONG[truc], 0, (uint32_t)xung * 4096 / 20000); }

// Đặt đích theo góc khớp (độ) và độ mở kẹp (mm); luôn bị ép trong giới hạn
void datDich(const int8_t q[SO_KHOP], float kepMm)
{
  for (uint8_t i = 0; i < SO_KHOP; i++)
    xungDich[i] = gocSangXung(khopSangServo(i, trongKhoang(q[i], KHOP_NHO_NHAT[i], KHOP_LON_NHAT[i])));
  xungDich[TRUC_KEP] = gocSangXung(khopSangServo(TRUC_KEP, mmSangTayQuay(kepMm)));
}

uint16_t tienVeDich(uint16_t hienTai, uint16_t dich)
{
  if (hienTai == dich) return hienTai;
  const uint16_t conCach = hienTai < dich ? dich - hienTai : hienTai - dich;
  uint16_t buoc = BUOC_XUNG_TOI_DA;
  if (conCach < 50) buoc = conCach > 4 ? min(conCach / 2, BUOC_XUNG_TOI_DA) : 2;
  if (conCach <= buoc) return dich;
  return hienTai < dich ? hienTai + buoc : hienTai - buoc;
}

bool daToi()
{
  for (uint8_t i = 0; i < SO_TRUC; i++)
    if (xungDangXuat[i] != xungDich[i]) return false;
  return true;
}

// -------------------------------------------------------------------------------------
// 4. CHẠY KỊCH BẢN
// -------------------------------------------------------------------------------------

enum TrangThai { RANH, DANG_DI, DANG_DUNG, NGHI_GIUA_MUC };
TrangThai trangThai = RANH;
uint8_t buocHienTai = 0, buocCuoi = 0;
uint8_t mucHienTai = 0;
bool chayHet = false;
unsigned long lucBatDauDung = 0;
uint16_t dungMsHienTai = 0;

void inChu(const char* chuTrongFlash)
{
  char c;
  while ((c = pgm_read_byte(chuTrongFlash++))) Serial.print(c);
}

void batDauBuoc(uint8_t b)
{
  Buoc x;
  memcpy_P(&x, &KICH_BAN[b], sizeof(Buoc));
  datDich(x.q, x.kep);
  dungMsHienTai = x.dungMs;
  Serial.print(F("  -> ")); inChu(x.chu); Serial.println();
  buocHienTai = b;
  trangThai = DANG_DI;
}

void batDauMuc(uint8_t m)
{
  mucHienTai = m;
  Serial.print(F("== ")); Serial.print(m + 1); Serial.print(F(". ")); Serial.println(TEN_MUC[m]);
  buocCuoi = MUC_CUOI[m];
  batDauBuoc(MUC_DAU[m]);
}

void dungNgay()
{
  for (uint8_t i = 0; i < SO_TRUC; i++) xungDich[i] = xungDangXuat[i];
  trangThai = RANH; chayHet = false;
  Serial.println(F("DUNG - giu tai cho"));
}

void veDungThang()
{
  const int8_t khong[SO_KHOP] = {0, 0, 0, 0, 0};
  datDich(khong, 30);
  trangThai = RANH; chayHet = false;
  Serial.println(F("Ve tu the dung thang"));
}

void inMenu()
{
  Serial.println(F("\n--- DEMO TUNG KHOP open_arm_5dof ---"));
  for (uint8_t m = 0; m < 7; m++) { Serial.print(F("  ")); Serial.print(m + 1); Serial.print(F("  ")); Serial.println(TEN_MUC[m]); }
  Serial.println(F("  a  chay het 1 -> 7\n  h  ve dung thang\n  e  DUNG NGAY"));
}

void xuLyKyTu(char c)
{
  if (c == 'e' || c == 'E') { dungNgay(); return; }
  if (c == 'h' || c == 'H') { veDungThang(); return; }
  if (c == '?') { inMenu(); return; }
  if (trangThai != RANH) { Serial.println(F("Dang chay, cho xong hoac go e")); return; }
  if (c >= '1' && c <= '7') { chayHet = false; batDauMuc(c - '1'); return; }
  if (c == 'a' || c == 'A') { chayHet = true; batDauMuc(0); return; }
}

void capNhatKichBan()
{
  switch (trangThai)
  {
    case DANG_DI:
      if (daToi()) { trangThai = DANG_DUNG; lucBatDauDung = millis(); }
      break;
    case DANG_DUNG:
      if (millis() - lucBatDauDung < dungMsHienTai) break;
      if (buocHienTai < buocCuoi) { batDauBuoc(buocHienTai + 1); break; }
      if (chayHet && mucHienTai + 1 < 7) { trangThai = NGHI_GIUA_MUC; lucBatDauDung = millis(); break; }
      trangThai = RANH; chayHet = false;
      Serial.println(F("Xong. Go so tiep theo."));
      break;
    case NGHI_GIUA_MUC:
      if (millis() - lucBatDauDung >= NGHI_GIUA_MUC_MS) batDauMuc(mucHienTai + 1);
      break;
    default: break;
  }
}

// -------------------------------------------------------------------------------------
// 5. SETUP / LOOP
// -------------------------------------------------------------------------------------

void setup()
{
  Serial.begin(115200);
  Wire.begin();
  mach.begin();
  mach.setOscillatorFrequency(27000000);   // giống firmware chính
  mach.setPWMFreq(50);
  delay(10);

  // Bật máy: tay về đứng thẳng ngay (vị trí cũ của servo không đọc được).
  const int8_t khong[SO_KHOP] = {0, 0, 0, 0, 0};
  datDich(khong, 30);
  for (uint8_t i = 0; i < SO_TRUC; i++) { xungDangXuat[i] = xungDich[i]; guiXung(i, xungDangXuat[i]); }
  inMenu();
}

void loop()
{
  while (Serial.available())
  {
    const char c = Serial.read();
    if (c != '\n' && c != '\r' && c != ' ') xuLyKyTu(c);
  }

  static unsigned long lucNhipTruoc = 0;
  if (millis() - lucNhipTruoc >= NHIP_MS)
  {
    lucNhipTruoc += NHIP_MS;
    for (uint8_t i = 0; i < SO_TRUC; i++)
    {
      const uint16_t moi = tienVeDich(xungDangXuat[i], xungDich[i]);
      if (moi != xungDangXuat[i]) { xungDangXuat[i] = moi; guiXung(i, moi); }
    }
    capNhatKichBan();
  }
}
