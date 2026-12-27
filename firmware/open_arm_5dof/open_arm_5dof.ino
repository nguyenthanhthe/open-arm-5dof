// =====================================================================================
// FIRMWARE CÁNH TAY ROBOT open_arm_5dof
// Arduino Uno R3 + shield PCA9685 (16 kênh, địa chỉ I2C 0x40)
// 6 servo: J1 đế, J2 vai, J3 khuỷu, J4 gập cổ tay (MG996R) · J5 xoay bàn tay, J6 kẹp (MG90S)
//
// Máy tính gửi lệnh qua cáp USB (115200 bps), mỗi lệnh một dòng:
//   J q1 q2 q3 q4 q5   đưa 5 khớp tới các góc này (độ)
//   G w                mở tay kẹp w mm (0 = khép, 45 = mở hết)
//   M t q1 q2 q3 q4 q5 đi MƯỢT tới 5 góc này trong t giây: mọi khớp xuất phát và tới nơi cùng lúc,
//                      tăng tốc / giảm tốc êm (quỹ đạo bậc 5). Trả lời "OK M <t thật>": t được kéo dài
//                      nếu ngắn quá so với tốc độ tối đa. Lệnh J, H, Z, R, E, ! hủy chuyển động này.
//   H                  về tư thế nghỉ (tay đứng thẳng)
//   Z                  cả 6 servo về giữa hành trình (1500 µs), dùng khi gắn đĩa servo
//   R truc xung        gửi xung thô cho một trục (0…5), chỉ dùng khi căn chỉnh
//   !                  thả lỏng mọi servo
//   E                  giữ nguyên tại chỗ (cấp lực lại sau "!")
//   ?                  hỏi trạng thái: "S <H|M|L> q1 q2 q3 q4 q5 w" (H=giữ/đứng yên, M=đang chạy, L=thả lỏng; góc ×10, mm ×10)
//   F v                tốc độ tối đa v °/s cho J, M, G (22,5…180; bật máy 67,5). Dùng khi tay chạy theo
//                      bàn tay người qua camera. Trả lời "OK F <v thật>". E, H, ! đưa về 67,5.
//   V                  hỏi phiên bản: "V 3 <tốc độ tối đa hiện tại °/s>"
//
// Góc khớp theo đúng quy ước của matlab/open_arm_5dof_kinematics.m: q = 0 là tay đứng thẳng.
// Góc servo = góc giữa + chiều × góc khớp. Góc giữa đo riêng từng khớp lúc tay đứng thẳng (GOC_GIUA).
// =====================================================================================

#include <Wire.h>
#include <EEPROM.h>
#include <math.h>
#include <Adafruit_PWMServoDriver.h>

// -------------------------------------------------------------------------------------
// 1. THÔNG SỐ PHẦN CỨNG
// -------------------------------------------------------------------------------------

const uint8_t PHIEN_BAN = 3;

Adafruit_PWMServoDriver mach(0x40);   // mạch PCA9685
const uint16_t TAN_SO_XUNG = 50;      // 50 Hz = mỗi 20 ms một xung

const uint8_t SO_TRUC = 6;            // 5 khớp + tay kẹp
const uint8_t SO_KHOP = 5;
const uint8_t TRUC_KEP = 5;           // trục cuối cùng là tay kẹp

// Cổng trên mạch PCA9685, theo thứ tự J1 J2 J3 J4 J5 kẹp
const uint8_t CONG[SO_TRUC] = {0, 1, 2, 3, 4, 5};   // servo 1…6 cắm cổng 0…5 (theo cách đấu của Thế)

// Độ rộng xung: 500 µs = 0°, 2500 µs = 180°
const uint16_t XUNG_NHO_NHAT = 500;
const uint16_t XUNG_LON_NHAT = 2500;

// ---- CẦN CHỈNH SAU KHI LẮP ----
// góc servo = GOC_GIUA + CHIEU × góc khớp
// Gửi "J 0 0 0 0 0": khớp nào chưa thẳng thì sửa GOC_GIUA của khớp đó.
// Gửi "J 0 20 0 0 0": nếu vai nghiêng ra SAU thì đổi CHIEU của vai thành -1. Làm lần lượt từng khớp.
const float GOC_GIUA[SO_TRUC] = {90, 95.4, 94.5, 91.8, 61.2, 147.96};   // đo bằng lệnh R: xung 1500 1560 1550 1520 1180 (vai, xoay J5 đo lại 09/12/2026) kẹp: chạm 2144, mở hết 600
const float CHIEU[SO_TRUC]    = { 1, -1, -1, -1,  1, -1};   // vai (05/12), khuỷu và cổ tay J4 (09/12/2026: J 0 0 90 90 0 kẹp chĩa lên) quay ngược

// Giới hạn góc khớp (độ), đã kiểm tra va chạm trên CAD.
// Khuỷu J3: CAD cho tới -135° nhưng servo chỉ quay 180° nên dừng ở -80°.
const float KHOP_NHO_NHAT[SO_KHOP] = {-90, -30, -80, -85, -28};   // khuỷu -80° = servo 174,5°, cổ tay -85° = servo 176,8°; J5 chạm cơ khí ở 800 µs (-34°), dừng ở -28°
// Vai J2: đã lắp lại đĩa servo (09/12/2026), đứng thẳng ở 1560 µs: cúi trước tới 90° (servo còn 5,4°).
const float KHOP_LON_NHAT[SO_KHOP] = { 90,  90,  90,  90, 115};   // khuỷu gập trước tới 90° (09/12/2026, servo còn 4,5°); J5 115° = servo 176,2° (20/12/2026)

// Tay kẹp ngón trượt (bánh răng – thanh răng): độ mở tỉ lệ thuận với góc servo.
// Đo 05/12/2026: 2144 µs hai ngón chạm nhau (0 mm), 600 µs mở hết 45 mm.
// "Góc tay quay" θ ở đây = số độ servo đã quay ra kể từ lúc khép: θ = 0 → 0 mm, θ = 139 → 45 mm.
const float MM_MOI_DO_KEP = 45.0 / 138.96;   // 0,324 mm cho mỗi độ servo
// G 0 = khép CÓ ÉP: servo được lệnh quay quá điểm chạm KEP_EP_THEM độ, nên hai ngón luôn khép kín
// và ép vào vật bằng lực lớn (servo vị trí đẩy mạnh khi còn lệch xa đích), không chỉ vừa chạm.
const float KEP_EP_THEM = 9.0;        // độ servo (≈ 2,9 mm quá điểm chạm)
const float TAY_QUAY_NHO_NHAT = -KEP_EP_THEM;   // độ: khép hẳn + ép
const float TAY_QUAY_LON_NHAT = 138.96;  // độ: mở hết 45 mm
const float KEP_MO_TOI_DA = 45;       // mm

// Tư thế nghỉ: tay đứng thẳng (ít tốn lực nhất); khi bật máy lần đầu, kẹp mở 30 mm
const float TU_THE_NGHI[SO_KHOP] = {0, 0, 0, 0, 0};
const float KEP_KHI_BAT_MAY = 30;     // mm

// Đi từ từ: mỗi 20 ms chỉ đổi xung tối đa 15 µs (= 1,35° mỗi lần = 67,5°/s)
const uint16_t NHIP_MS = 20;
const uint16_t BUOC_XUNG_TOI_DA = 15;      // mặc định khi bật máy
const uint16_t BUOC_XUNG_NHO_NHAT = 5;     // lệnh F: 22,5 °/s
const uint16_t BUOC_XUNG_LON_NHAT = 40;    // lệnh F: 180 °/s (MG996R không tải ~ 400 °/s ở 6 V)

// Giới hạn tốc độ riêng khi chạy mượt (M, G) theo quán tính từng khớp (°/s)
const float TOC_DO_MEM_KHOP[SO_KHOP] = {35.0, 30.0, 45.0, 65.0, 80.0};
const float TOC_DO_MEM_KEP = 125.0;        // °/s servo kẹp (~40,5 mm/s đỉnh)
// Lệnh G đổi ít hơn mức này (tay cầm bóp cò gửi liên tục 50 lần/s) thì bám đều như lệnh J,
// không chạy bậc 5: bậc 5 mỗi lần bắt đầu từ vận tốc 0 nên gửi liên tục sẽ làm kẹp bò khựng.
const float LECH_KEP_BAM_THEO = 6.0;       // độ servo kẹp (≈ 2 mm)

// Chống kẹt tay kẹp: kẹp vật quá 0,4 s thì nới ra 2,0° servo (≈ 0,65 mm) để MG90S không nóng
const uint16_t THOI_GIAN_KEP_MS = 400;
const float GOC_NOI_KEP = 2.0;          // độ servo kẹp: nới ít, vẫn còn ép ~7,0° quá điểm chạm khi G 0
const float DANG_KEP_VAT_DUOI_MM = 40;  // lệnh mở nhỏ hơn mức này = đang kẹp vật

const uint16_t BAO_MOI_MS = 50;         // khi đang chạy, báo trạng thái mỗi 50 ms (trang web vẽ theo góc thật)
const uint16_t LUU_SAU_MS = 3500;       // đứng yên >= 3,5 s và lệch > 1° mới lưu góc vào bộ nhớ
const float NGUONG_LUU_DO = 1.0f;       // độ servo: nhỏ hơn mức này không ghi EEPROM để tránh khựng giữa chuỗi

// -------------------------------------------------------------------------------------
// 2. TRẠNG THÁI
// -------------------------------------------------------------------------------------

float gocServoMuonToi[SO_TRUC];   // góc servo cần tới (độ)
uint16_t xungDangXuat[SO_TRUC];   // xung đang gửi ra mỗi servo (µs)
float viTriXung[SO_TRUC];         // vị trí bám theo (µs, số thực) của 5 khớp
float vanTocXung[SO_TRUC];        // vận tốc bám theo (µs mỗi nhịp 20 ms)
// ≈ 300 °/s²: 300 × 2000/180 µs/s² × (0,02 s)²
const float GIA_TOC_XUNG = 1.33f;  // µs mỗi nhịp²
bool dangThaLong = false;
uint16_t buocXung = BUOC_XUNG_TOI_DA;   // µs mỗi nhịp 20 ms, đổi bằng lệnh F
bool daCanhBao[2] = {false, false};   // [0] cho lệnh J, [1] cho lệnh G

// Chuyển động mượt (lệnh M cho J1..J5 và lệnh G cho J6)
bool dangChayMem = false;
float gocMemDau[SO_KHOP], gocMemCuoi[SO_KHOP];   // góc servo đầu và cuối (độ)
unsigned long lucBatDauMem = 0;
float thoiGianMemMs = 1;

bool dangChayMemKep = false;
float gocKepDau = 0, gocKepCuoi = 0;
unsigned long lucBatDauMemKep = 0;
float thoiGianMemKepMs = 1;

bool kepDangGiuVat = false;
bool kepDaNoiRa = false;
unsigned long lucBatDauKep = 0;

bool nhipTruocDangChay = false;
unsigned long lucNhipTruoc = 0;
unsigned long lucBaoTruoc = 0;
unsigned long dungYenTuLuc = 0;
bool canLuu = false;                  // góc đích khác với lần lưu gần nhất

const uint8_t DO_DAI_DONG = 64;
char dongLenh[DO_DAI_DONG];
uint8_t soKyTu = 0;
bool dongQuaDai = false;

// Một bản ghi trong bộ nhớ EEPROM: góc cuối cùng của 6 servo (14 byte)
struct __attribute__((packed)) BanGhi
{
  uint8_t soThuTu;
  uint16_t xung[SO_TRUC];
  uint8_t maKiemTra;
};

// -------------------------------------------------------------------------------------
// 3. ĐỔI ĐƠN VỊ
// -------------------------------------------------------------------------------------

// Ép giá trị nằm trong khoảng [thap, cao]
float trongKhoang(float giaTri, float thap, float cao)
{
  if (giaTri < thap) return thap;
  if (giaTri > cao) return cao;
  return giaTri;
}

uint16_t gocSangXung(float goc)
{
  goc = trongKhoang(goc, 0, 180);
  return XUNG_NHO_NHAT + goc * (XUNG_LON_NHAT - XUNG_NHO_NHAT) / 180 + 0.5;
}

float xungSangGoc(uint16_t xung)
{
  xung = trongKhoang(xung, XUNG_NHO_NHAT, XUNG_LON_NHAT);
  return (xung - XUNG_NHO_NHAT) * 180.0 / (XUNG_LON_NHAT - XUNG_NHO_NHAT);
}

float khopSangServo(uint8_t truc, float gocKhop) { return GOC_GIUA[truc] + CHIEU[truc] * gocKhop; }
float servoSangKhop(uint8_t truc, float gocServo) { return (gocServo - GOC_GIUA[truc]) * CHIEU[truc]; }

// Độ mở tay kẹp (mm) từ góc tay quay (độ), và ngược lại
float tayQuaySangMm(float gocTayQuay)
{
  return gocTayQuay * MM_MOI_DO_KEP;
}

float mmSangTayQuay(float doMo)
{
  return trongKhoang(doMo / MM_MOI_DO_KEP, TAY_QUAY_NHO_NHAT, TAY_QUAY_LON_NHAT);
}

// Góc servo nhỏ nhất / lớn nhất được phép của một trục (suy ra từ giới hạn khớp)
float servoThapNhat(uint8_t truc)
{
  const float a = khopSangServo(truc, truc < SO_KHOP ? KHOP_NHO_NHAT[truc] : TAY_QUAY_NHO_NHAT);
  const float b = khopSangServo(truc, truc < SO_KHOP ? KHOP_LON_NHAT[truc] : TAY_QUAY_LON_NHAT);
  return trongKhoang(min(a, b), 0, 180);
}

float servoCaoNhat(uint8_t truc)
{
  const float a = khopSangServo(truc, truc < SO_KHOP ? KHOP_NHO_NHAT[truc] : TAY_QUAY_NHO_NHAT);
  const float b = khopSangServo(truc, truc < SO_KHOP ? KHOP_LON_NHAT[truc] : TAY_QUAY_LON_NHAT);
  return trongKhoang(max(a, b), 0, 180);
}

// -------------------------------------------------------------------------------------
// 4. XUẤT XUNG RA SERVO
// -------------------------------------------------------------------------------------

// Mỗi servo bắt đầu xung lệch nhau 600 bước (~2,9 ms) thay vì cùng lúc: dòng khởi động của 6 servo
// không dồn vào một thời điểm nên nguồn 6 V ít bị sụt, servo ít rung.
const uint16_t LECH_PHA = 600;
uint16_t demDaGui[SO_TRUC] = {0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF};

void guiXung(uint8_t truc, uint16_t xung)
{
  // Mạch chia 20 ms thành 4096 bước
  const uint16_t dem = (uint32_t)xung * 4096 / 20000;
  if (dem == demDaGui[truc]) return;   // không đổi thì không ghi lại: bớt I2C, không làm méo xung đang phát
  demDaGui[truc] = dem;
  const uint16_t bat = truc * LECH_PHA;
  mach.setPWM(CONG[truc], bat, bat + dem);
}

// Bám đích có giới hạn gia tốc cho 5 khớp và kẹp (lệnh J, H, Z, R và tay cầm gửi liên tục):
// tăng tốc từ từ, phanh vừa đủ để dừng đúng đích không vọt, nên đế và vai MG996R không giật.
// Chuyển động M đã là quỹ đạo bậc 5 nên đi thẳng theo quỹ đạo.
float bamTheoKhop(uint8_t i, float dich)
{
  // tốc độ cao (lệnh F khi theo tay qua camera) thì cho gia tốc lớn theo, để bám sát bàn tay
  // theo tay qua camera (F nhanh): gia tốc vừa phải, rung nhỏ còn sót của bàn tay không thành giật
  // xoay cổ tay J5 và kẹp (MG90S, rất nhẹ): theo camera thì nhanh và nhạy hơn hẳn các khớp nặng
  const bool nhanh = buocXung > BUOC_XUNG_TOI_DA;
  const bool nhe = i >= 4;
  const float a = nhanh ? buocXung / (nhe ? 5.0f : 11.0f) : GIA_TOC_XUNG;
  const float vMax = nhanh && nhe ? buocXung * 1.6f : (float)buocXung;
  const float conCach = dich - viTriXung[i];
  const float vPhanh = sqrt(2.0f * a * fabs(conCach) + a * a / 4) - a / 2;   // phanh kịp theo nhịp rời rạc, không vọt
  float vMuon = min(vMax, vPhanh);
  if (conCach < 0) vMuon = -vMuon;
  vanTocXung[i] += trongKhoang(vMuon - vanTocXung[i], -a, a);
  viTriXung[i] += vanTocXung[i];
  if (fabs(dich - viTriXung[i]) < 1.0f && fabs(vanTocXung[i]) <= 2.0f * a)
  {
    viTriXung[i] = dich;   // tới nơi: khớp đúng đích, hết vận tốc
    vanTocXung[i] = 0;
  }
  return viTriXung[i];
}

void dongBoBamTheo(uint8_t i)
{
  viTriXung[i] = xungDangXuat[i];
  vanTocXung[i] = 0;
}

bool dangChay()
{
  if (dangChayMem || dangChayMemKep) return true;
  for (uint8_t i = 0; i < SO_TRUC; i++)
    if (xungDangXuat[i] != gocSangXung(gocServoMuonToi[i])) return true;
  for (uint8_t i = 0; i < SO_TRUC; i++)
    if (vanTocXung[i] != 0) return true;
  return false;
}

// Đặt góc đích cho một servo (luôn bị ép trong giới hạn của trục đó)
void datDich(uint8_t truc, float gocServo)
{
  gocServoMuonToi[truc] = trongKhoang(gocServo, servoThapNhat(truc), servoCaoNhat(truc));
  canLuu = true;
}

// -------------------------------------------------------------------------------------
// 5. ĐỌC SỐ VÀ BÁO TRẠNG THÁI
// -------------------------------------------------------------------------------------

// Đọc đúng n số cách nhau bởi dấu cách; sai thì trả về false
bool docCacSo(const char* chuoi, float* ketQua, uint8_t n)
{
  for (uint8_t i = 0; i < n; i++)
  {
    char* hetSo;
    ketQua[i] = strtod(chuoi, &hetSo);
    if (hetSo == chuoi) return false;   // không có số nào
    chuoi = hetSo;
  }
  while (*chuoi == ' ' || *chuoi == '\t') chuoi++;
  return *chuoi == '\0';               // không được thừa gì phía sau
}

void inSoNhan10(float giaTri)
{
  Serial.print(' ');
  Serial.print((long)(giaTri * 10 + (giaTri >= 0 ? 0.5 : -0.5)));
}

void baoTrangThai()
{
  Serial.print(F("S "));
  Serial.print(dangThaLong ? 'L' : (dangChay() ? 'M' : 'H'));
  for (uint8_t i = 0; i < SO_KHOP; i++)
    inSoNhan10(servoSangKhop(i, xungSangGoc(xungDangXuat[i])));
  inSoNhan10(max(0.0f, tayQuaySangMm(servoSangKhop(TRUC_KEP, xungSangGoc(xungDangXuat[TRUC_KEP])))));
  Serial.println();
}

// -------------------------------------------------------------------------------------
// 6. NHỚ GÓC CUỐI VÀO EEPROM
// Ghi xoay vòng 70 ô để không mòn một ô nhớ; khi bật máy lấy bản ghi mới nhất.
// -------------------------------------------------------------------------------------

const uint8_t SO_O_NHO = 70;   // 70 × 14 byte = 980 / 1024 byte
static_assert(SO_O_NHO * sizeof(BanGhi) <= E2END + 1, "EEPROM khong du cho");
int8_t oMoiNhat = -1;          // -1 = chưa có bản ghi nào
uint8_t soThuTuMoiNhat = 0;
uint16_t xungDaLuu[SO_TRUC] = {0, 0, 0, 0, 0, 0};
bool daCoBanGhiLuu = false;

uint8_t tinhMaKiemTra(const uint8_t* duLieu, uint8_t doDai)
{
  uint8_t ma = 0x6B;   // khác firmware cũ, để không đọc nhầm bản ghi của cánh tay cũ
  while (doDai--)
  {
    ma ^= *duLieu++;
    for (uint8_t b = 0; b < 8; b++) ma = (ma & 0x80) ? (ma << 1) ^ 0x07 : ma << 1;
  }
  return ma;
}

bool docBanGhi(uint8_t o, BanGhi& bg)
{
  EEPROM.get(o * sizeof(BanGhi), bg);
  if (bg.maKiemTra != tinhMaKiemTra((const uint8_t*)&bg, sizeof(BanGhi) - 1)) return false;
  for (uint8_t i = 0; i < SO_TRUC; i++)
    if (bg.xung[i] < XUNG_NHO_NHAT || bg.xung[i] > XUNG_LON_NHAT) return false;
  return true;
}

// Lấy góc đã lưu lần trước; trả về false nếu bộ nhớ còn trống
bool layGocDaLuu()
{
  BanGhi bg, moiNhat = {};
  for (uint8_t o = 0; o < SO_O_NHO; o++)
  {
    if (!docBanGhi(o, bg)) continue;
    const uint8_t moiHon = bg.soThuTu - moiNhat.soThuTu;   // vẫn đúng khi số thứ tự quay vòng
    if (oMoiNhat < 0 || (moiHon > 0 && moiHon < 128))
    {
      moiNhat = bg;
      oMoiNhat = o;
    }
  }
  if (oMoiNhat < 0) return false;
  soThuTuMoiNhat = moiNhat.soThuTu;
  for (uint8_t i = 0; i < SO_TRUC; i++)
  {
    xungDaLuu[i] = moiNhat.xung[i];
    gocServoMuonToi[i] = trongKhoang(xungSangGoc(moiNhat.xung[i]), servoThapNhat(i), servoCaoNhat(i));
  }
  daCoBanGhiLuu = true;
  return true;
}

void luuGocHienTai()
{
  BanGhi bg;
  bool khacDangKe = !daCoBanGhiLuu;
  for (uint8_t i = 0; i < SO_TRUC; i++)
  {
    bg.xung[i] = gocSangXung(gocServoMuonToi[i]);
    if (!khacDangKe && fabs(xungSangGoc(bg.xung[i]) - xungSangGoc(xungDaLuu[i])) > NGUONG_LUU_DO)
      khacDangKe = true;
  }
  if (!khacDangKe)
  {
    canLuu = false;
    return;
  }
  bg.soThuTu = ++soThuTuMoiNhat;
  bg.maKiemTra = tinhMaKiemTra((const uint8_t*)&bg, sizeof(BanGhi) - 1);
  oMoiNhat = (oMoiNhat + 1) % SO_O_NHO;
  EEPROM.put(oMoiNhat * sizeof(BanGhi), bg);
  for (uint8_t i = 0; i < SO_TRUC; i++) xungDaLuu[i] = bg.xung[i];
  daCoBanGhiLuu = true;
  canLuu = false;
}

// -------------------------------------------------------------------------------------
// 7. CÁC LỆNH
// -------------------------------------------------------------------------------------

float tocDoHienTai()   // °/s
{
  return buocXung * (1000.0 / NHIP_MS) * 180.0 / (XUNG_LON_NHAT - XUNG_NHO_NHAT);
}

// "J q1 q2 q3 q4 q5"
void lenhDatKhop(const char* phanSo)
{
  dangChayMem = false;   // hủy chuyển động mượt (M) đang chạy
  float goc[SO_KHOP];
  if (!docCacSo(phanSo, goc, SO_KHOP)) { Serial.println(F("ERR J")); return; }
  if (dangThaLong) { Serial.println(F("ERR LIMP")); return; }

  bool biCat = false;
  for (uint8_t i = 0; i < SO_KHOP; i++)
  {
    const float gocHopLe = trongKhoang(goc[i], KHOP_NHO_NHAT[i], KHOP_LON_NHAT[i]);
    if (gocHopLe != goc[i]) biCat = true;
    datDich(i, khopSangServo(i, gocHopLe));
  }
  // Máy tính gửi tới 50 lần/giây: chỉ cảnh báo một lần
  if (biCat && !daCanhBao[0]) Serial.println(F("WARN CLAMPED"));
  daCanhBao[0] = biCat;
}

// "M t q1 q2 q3 q4 q5": quỹ đạo bậc 5, các khớp tới nơi cùng lúc
void lenhDiMuot(const char* phanSo)
{
  float so[1 + SO_KHOP];
  if (!docCacSo(phanSo, so, 1 + SO_KHOP) || !(so[0] >= 0)) { Serial.println(F("ERR M")); return; }
  if (dangThaLong) { Serial.println(F("ERR LIMP")); return; }

  bool biCat = false;
  const float tocDoToiDa = tocDoHienTai();
  float tNganNhat = 0;
  for (uint8_t i = 0; i < SO_KHOP; i++)
  {
    const float gocHopLe = trongKhoang(so[1 + i], KHOP_NHO_NHAT[i], KHOP_LON_NHAT[i]);
    if (gocHopLe != so[1 + i]) biCat = true;
    gocMemDau[i] = xungSangGoc(xungDangXuat[i]);   // xuất phát từ chỗ servo đang đứng thật
    gocMemCuoi[i] = trongKhoang(khopSangServo(i, gocHopLe), servoThapNhat(i), servoCaoNhat(i));
    // Vận tốc lớn nhất của quỹ đạo bậc 5 = 1,875 × quãng đường / thời gian: giữ dưới 95 % trần từng khớp
    const float vMax = min(tocDoToiDa, TOC_DO_MEM_KHOP[i]);
    const float lech = fabs(gocMemCuoi[i] - gocMemDau[i]);
    tNganNhat = max(tNganNhat, 1.875f * lech / (0.95f * vMax));
  }
  const float t = max(so[0], tNganNhat);
  thoiGianMemMs = max(t * 1000.0f, 1.0f);
  lucBatDauMem = millis();
  dangChayMem = true;
  canLuu = true;
  Serial.print(F("OK M "));
  Serial.println(t, 2);
  if (biCat) Serial.println(F("WARN CLAMPED"));
}

// Mỗi nhịp: đặt góc đích theo quỹ đạo bậc 5  s(τ) = 10τ³ − 15τ⁴ + 6τ⁵
void chayMem(unsigned long bayGio)
{
  if (dangChayMem)
  {
    const float tau = min(1.0f, (bayGio - lucBatDauMem) / thoiGianMemMs);
    const float h = tau * tau * tau * (10 + tau * (-15 + 6 * tau));
    for (uint8_t i = 0; i < SO_KHOP; i++) gocServoMuonToi[i] = gocMemDau[i] + (gocMemCuoi[i] - gocMemDau[i]) * h;
    if (tau >= 1) dangChayMem = false;
  }
  if (dangChayMemKep)
  {
    const float tau = min(1.0f, (bayGio - lucBatDauMemKep) / thoiGianMemKepMs);
    const float h = tau * tau * tau * (10 + tau * (-15 + 6 * tau));
    gocServoMuonToi[TRUC_KEP] = gocKepDau + (gocKepCuoi - gocKepDau) * h;
    if (tau >= 1) dangChayMemKep = false;
  }
}

// "G w"
void lenhTayKep(const char* phanSo)
{
  float doMo;
  if (!docCacSo(phanSo, &doMo, 1)) { Serial.println(F("ERR G")); return; }
  if (dangThaLong) { Serial.println(F("ERR LIMP")); return; }

  const float doMoHopLe = trongKhoang(doMo, 0, KEP_MO_TOI_DA);
  // dưới 0,5 mm coi như "khép hết": đi tới tận mức ép (quá điểm chạm)
  const float tayQuayDich = doMoHopLe < 0.5f ? TAY_QUAY_NHO_NHAT : mmSangTayQuay(doMoHopLe);
  const float gocCuoi = trongKhoang(khopSangServo(TRUC_KEP, tayQuayDich),
                                    servoThapNhat(TRUC_KEP), servoCaoNhat(TRUC_KEP));
  gocKepDau = xungSangGoc(xungDangXuat[TRUC_KEP]);
  gocKepCuoi = gocCuoi;
  const float lech = fabs(gocKepCuoi - gocKepDau);
  // Đang theo tay qua camera (lệnh F nhanh hơn mặc định): kẹp bám ngay theo tốc độ F, không chạy bậc 5
  // (bậc 5 bị trần TOC_DO_MEM_KEP và luôn bắt đầu từ vận tốc 0, nên nắm tay lại mà kẹp đóng trễ)
  if (lech > LECH_KEP_BAM_THEO && buocXung <= BUOC_XUNG_TOI_DA)
  {
    // Kẹp MG90S nhẹ: chạy đủ TOC_DO_MEM_KEP (125 °/s) ở tốc độ mặc định 67,5 °/s; nếu F hạ thấp hơn thì giảm tỉ lệ
    const float tiLe = min(1.0f, tocDoHienTai() / 67.5f);
    const float vKep = TOC_DO_MEM_KEP * tiLe;
    const float t = max(0.18f, 1.875f * lech / (0.95f * vKep));
    thoiGianMemKepMs = t * 1000.0f;
    lucBatDauMemKep = millis();
    dangChayMemKep = true;
    canLuu = true;
  }
  else
  {
    dangChayMemKep = false;
    datDich(TRUC_KEP, gocCuoi);
  }
  kepDangGiuVat = doMoHopLe < DANG_KEP_VAT_DUOI_MM;
  kepDaNoiRa = false;
  lucBatDauKep = millis();

  const bool biCat = doMoHopLe != doMo;
  if (biCat && !daCanhBao[1]) Serial.println(F("WARN CLAMPED"));
  daCanhBao[1] = biCat;
}

// "R truc xung": chỉ dùng khi căn chỉnh
void lenhXungTho(const char* phanSo)
{
  dangChayMem = false;   // hủy chuyển động mượt (M) đang chạy
  float so[2];
  const bool hopLe = docCacSo(phanSo, so, 2) && so[0] >= 0 && so[0] < SO_TRUC && so[0] == (int)so[0];
  if (!hopLe) { Serial.println(F("ERR R")); return; }
  if (dangThaLong) { Serial.println(F("ERR LIMP")); return; }

  const uint8_t truc = so[0];
  if (truc == TRUC_KEP)
  {
    dangChayMemKep = false;
    kepDangGiuVat = false;
  }
  datDich(truc, xungSangGoc(trongKhoang(so[1], XUNG_NHO_NHAT, XUNG_LON_NHAT)));
  Serial.println(F("OK R"));
}

void lenhVeNghi()
{
  dangChayMem = false;   // hủy chuyển động mượt (M) đang chạy
  if (dangThaLong) { Serial.println(F("ERR LIMP")); return; }
  buocXung = BUOC_XUNG_TOI_DA;
  for (uint8_t i = 0; i < SO_KHOP; i++) datDich(i, khopSangServo(i, TU_THE_NGHI[i]));
  Serial.println(F("OK H"));
}

void lenhVeGiua()
{
  dangChayMem = false;   // hủy chuyển động mượt (M) đang chạy
  dangChayMemKep = false;
  if (dangThaLong) { Serial.println(F("ERR LIMP")); return; }
  for (uint8_t i = 0; i < SO_TRUC; i++) datDich(i, 90);
  kepDangGiuVat = false;
  Serial.println(F("OK Z"));
}

void lenhThaLong()
{
  dangChayMem = false;   // hủy chuyển động mượt (M) đang chạy
  dangChayMemKep = false;
  buocXung = BUOC_XUNG_TOI_DA;
  for (uint8_t i = 0; i < SO_TRUC; i++)
  {
    mach.setPin(CONG[i], 0, false);   // tắt xung
    demDaGui[i] = 0xFFFF;             // lần cấp lực lại phải ghi xung mới
  }
  dangThaLong = true;
  kepDangGiuVat = false;
  kepDaNoiRa = false;
  Serial.println(F("OK LIMP"));
}

void lenhGiuTaiCho()
{
  dangChayMem = false;   // hủy chuyển động mượt (M) đang chạy
  dangChayMemKep = false;
  buocXung = BUOC_XUNG_TOI_DA;
  for (uint8_t i = 0; i < SO_TRUC; i++)
  {
    gocServoMuonToi[i] = trongKhoang(xungSangGoc(xungDangXuat[i]), servoThapNhat(i), servoCaoNhat(i));
    xungDangXuat[i] = gocSangXung(gocServoMuonToi[i]);
    dongBoBamTheo(i);
    guiXung(i, xungDangXuat[i]);
  }
  dangThaLong = false;
  Serial.println(F("OK HOLD"));
}

void lenhPhienBan()
{
  Serial.print(F("V "));
  Serial.print(PHIEN_BAN);
  Serial.print(' ');
  Serial.println(tocDoHienTai(), 1);
}

// "F v": tốc độ tối đa v °/s
void lenhTocDo(const char* phanSo)
{
  float v;
  if (!docCacSo(phanSo, &v, 1) || !(v > 0)) { Serial.println(F("ERR F")); return; }
  const float buoc = v * (XUNG_LON_NHAT - XUNG_NHO_NHAT) / 180.0 * NHIP_MS / 1000.0;
  buocXung = (uint16_t)trongKhoang(buoc + 0.5, BUOC_XUNG_NHO_NHAT, BUOC_XUNG_LON_NHAT);
  Serial.print(F("OK F "));
  Serial.println(tocDoHienTai(), 1);
}

void xuLyLenh(char* dong)
{
  while (*dong == ' ' || *dong == '\t') dong++;
  if (*dong == '\0') return;
  const char loai = *dong++;

  switch (loai)
  {
    case 'J': lenhDatKhop(dong); break;
    case 'G': lenhTayKep(dong); break;
    case 'M': lenhDiMuot(dong); break;
    case 'R': lenhXungTho(dong); break;
    case 'H': lenhVeNghi(); break;
    case 'Z': lenhVeGiua(); break;
    case '!': lenhThaLong(); break;
    case 'E': lenhGiuTaiCho(); break;
    case '?': baoTrangThai(); break;
    case 'V': lenhPhienBan(); break;
    case 'F': lenhTocDo(dong); break;
    default:  Serial.println(F("ERR UNKNOWN")); break;
  }
}

// Gom từng ký tự thành một dòng; gặp xuống dòng thì xử lý lệnh
void docSerial()
{
  while (Serial.available() > 0)
  {
    const char c = Serial.read();
    if (c == '\r') continue;
    if (c == '\n')
    {
      if (dongQuaDai) Serial.println(F("ERR LINE"));
      else
      {
        dongLenh[soKyTu] = '\0';
        xuLyLenh(dongLenh);
      }
      soKyTu = 0;
      dongQuaDai = false;
    }
    else if (soKyTu < DO_DAI_DONG - 1) dongLenh[soKyTu++] = c;
    else dongQuaDai = true;
  }
}

// -------------------------------------------------------------------------------------
// 8. CÁC VIỆC LÀM MỖI NHỊP 20 ms
// -------------------------------------------------------------------------------------

// Kẹp vật đủ lâu thì nới ra một chút (theo chiều mở).
// Đếm 0,4 s từ lúc xung kẹp tới đích (kẹp ngón trượt đi xa nên có thể mất hơn 0,4 s).
void chongKetTayKep(unsigned long bayGio)
{
  if (!kepDangGiuVat || kepDaNoiRa) return;
  if (dangChayMemKep) { lucBatDauKep = bayGio; return; }
  const uint16_t dich = gocSangXung(gocServoMuonToi[TRUC_KEP]);
  const uint16_t conCach = xungDangXuat[TRUC_KEP] > dich ? xungDangXuat[TRUC_KEP] - dich : dich - xungDangXuat[TRUC_KEP];
  if (conCach > buocXung * 2) { lucBatDauKep = bayGio; return; }   // chưa kẹp tới nơi
  if (bayGio - lucBatDauKep < THOI_GIAN_KEP_MS) return;
  dangChayMemKep = false;
  const float tayQuay = servoSangKhop(TRUC_KEP, gocServoMuonToi[TRUC_KEP]) + GOC_NOI_KEP;
  datDich(TRUC_KEP, khopSangServo(TRUC_KEP, trongKhoang(tayQuay, TAY_QUAY_NHO_NHAT, TAY_QUAY_LON_NHAT)));
  kepDaNoiRa = true;
}

void diMotBuoc()
{
  for (uint8_t i = 0; i < SO_TRUC; i++)
  {
    const uint16_t dich = gocSangXung(gocServoMuonToi[i]);
    if (i < SO_KHOP ? dangChayMem : dangChayMemKep)
    {
      vanTocXung[i] = dich - viTriXung[i];   // M, G: theo đúng quỹ đạo bậc 5, nhớ vận tốc để nối êm
      viTriXung[i] = dich;
      xungDangXuat[i] = dich;
    }
    else
      xungDangXuat[i] = (uint16_t)(bamTheoKhop(i, dich) + 0.5f);
    guiXung(i, xungDangXuat[i]);
  }
}

// Đang chạy: báo mỗi 50 ms (BAO_MOI_MS); vừa dừng: báo thêm một lần; đứng yên 3,5 s (LUU_SAU_MS): lưu góc
void baoVaLuu(unsigned long bayGio)
{
  const bool dangChayNhipNay = dangChay();
  if (dangChayNhipNay && bayGio - lucBaoTruoc >= BAO_MOI_MS)
  {
    baoTrangThai();
    lucBaoTruoc = bayGio;
  }
  if (nhipTruocDangChay && !dangChayNhipNay) baoTrangThai();
  if (dangChayNhipNay || nhipTruocDangChay) dungYenTuLuc = bayGio;
  nhipTruocDangChay = dangChayNhipNay;

  if (canLuu && !dangChayNhipNay && bayGio - dungYenTuLuc >= LUU_SAU_MS) luuGocHienTai();
}

// -------------------------------------------------------------------------------------
// 9. KHỞI ĐỘNG VÀ VÒNG LẶP
// -------------------------------------------------------------------------------------

void setup()
{
  Serial.begin(115200);
  for (uint8_t i = 0; i < SO_TRUC; i++) demDaGui[i] = 0xFFFF;

  Wire.begin();
  Wire.setClock(400000);
  mach.begin();
  mach.setOscillatorFrequency(27000000);   // mạch thật chạy ~27 MHz; sketch căn giữa dùng cùng số này
  mach.setPWMFreq(TAN_SO_XUNG);

  // Có góc đã lưu thì về đúng chỗ cũ (tay không giật khi Uno bị reset), không thì về tư thế nghỉ
  if (!layGocDaLuu())
  {
    for (uint8_t i = 0; i < SO_KHOP; i++)
      gocServoMuonToi[i] = trongKhoang(khopSangServo(i, TU_THE_NGHI[i]), servoThapNhat(i), servoCaoNhat(i));
    gocServoMuonToi[TRUC_KEP] = trongKhoang(khopSangServo(TRUC_KEP, mmSangTayQuay(KEP_KHI_BAT_MAY)),
                                            servoThapNhat(TRUC_KEP), servoCaoNhat(TRUC_KEP));
  }
  for (uint8_t i = 0; i < SO_TRUC; i++)
  {
    xungDangXuat[i] = gocSangXung(gocServoMuonToi[i]);
    dongBoBamTheo(i);
    guiXung(i, xungDangXuat[i]);
  }

  lucNhipTruoc = millis();
  Serial.println(F("open_arm_5dof ready"));
}

void loop()
{
  docSerial();

  const unsigned long bayGio = millis();
  if (bayGio - lucNhipTruoc < NHIP_MS) return;   // chưa tới nhịp 20 ms tiếp theo
  if (bayGio - lucNhipTruoc > 2 * NHIP_MS) lucNhipTruoc = bayGio;
  else lucNhipTruoc += NHIP_MS;
  if (dangThaLong) return;

  chayMem(bayGio);
  chongKetTayKep(bayGio);
  diMotBuoc();
  baoVaLuu(bayGio);
}
