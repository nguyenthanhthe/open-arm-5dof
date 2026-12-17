// Kiểm thử firmware open_arm_5dof trên máy tính: biên dịch CHÍNH file .ino với phần cứng giả lập.
// Chạy trong thư mục firmware/open_arm_5dof:
//   python -m ziglang c++ -std=c++17 -I test/stubs test/host_test.cpp -o host_test.exe
//   host_test.exe
#include "Arduino_stub.h"
#include "../open_arm_5dof.ino"

#include <cstdio>
#include <string>

static int soDat = 0, soLoi = 0;

static void kiemTra(bool dung, const char* ten, const std::string& chiTiet = "")
{
  std::printf("[%s] %s%s%s\n", dung ? "DAT" : "LOI", ten, chiTiet.empty() ? "" : "  -> ", chiTiet.c_str());
  (dung ? soDat : soLoi)++;
}

// Gửi một dòng lệnh, trả về những gì Arduino in ra
static std::string guiLenh(const char* lenh)
{
  Serial.out.clear();
  Serial.in += lenh;
  Serial.in += "\n";
  docSerial();
  return Serial.out;
}

// Cho vòng lặp chạy tới khi các servo dừng; trả về bước xung lớn nhất trong một nhịp
static int choDung(int toiDa = 2000)
{
  int buocLonNhat = 0;
  for (int k = 0; k < toiDa; k++)
  {
    uint16_t truoc[SO_TRUC];
    for (int i = 0; i < SO_TRUC; i++) truoc[i] = xungDangXuat[i];
    g_ms += NHIP_MS;
    loop();
    for (int i = 0; i < SO_TRUC; i++) buocLonNhat = std::max(buocLonNhat, std::abs(int(xungDangXuat[i]) - int(truoc[i])));
    if (!dangChay() && k > 2) break;
  }
  return buocLonNhat;
}

// Hỏi "?" và tách 6 số: 5 góc khớp × 10, độ mở kẹp × 10
static std::vector<long> hoiTrangThai()
{
  std::string s = guiLenh("?");
  std::vector<long> v;
  const char* p = s.c_str() + 4;   // bỏ "S H "
  char* het;
  for (int i = 0; i < 6; i++) { v.push_back(std::strtol(p, &het, 10)); p = het; }
  return v;
}

static std::string chuoi(const std::vector<long>& v, int n = 5)
{
  std::string s;
  for (int i = 0; i < n; i++) s += (i ? " " : "") + std::to_string(v[i]);
  return s;
}

static uint16_t xungTrenCong(uint8_t cong) { return mach.ticks[cong]; }
static uint16_t soBuoc(uint16_t xung) { return uint16_t(uint32_t(xung) * 4096UL / 20000UL); }

// Giả lập rút cáp rồi cắm lại: mọi biến về ban đầu, chỉ EEPROM còn giữ
static void khoiDongLai()
{
  dangThaLong = false; dangChayMem = false; dangChayMemKep = false; oMoiNhat = -1; soThuTuMoiNhat = 0; canLuu = false; nhipTruocDangChay = false;
  daCoBanGhiLuu = false; lucNhipTruoc = g_ms; dungYenTuLuc = g_ms;
  kepDangGiuVat = kepDaNoiRa = false; daCanhBao[0] = daCanhBao[1] = false;
  soKyTu = 0; dongQuaDai = false; Serial.in.clear(); Serial.out.clear();
  setup();
}

int main()
{
  // ---- bật máy lần đầu (EEPROM trống) ----
  setup();
  bool caNamGiua = true;
  for (int i = 0; i < SO_KHOP; i++) caNamGiua &= xungDangXuat[i] == gocSangXung(GOC_GIUA[i]);
  kiemTra(caNamGiua, "Bat may lan dau: 5 khop o tu the nghi (q = 0, xung GOC_GIUA)");
  auto tt = hoiTrangThai();
  kiemTra(tt[0] == 0 && tt[1] == 0 && tt[4] == 0 && std::abs(tt[5] - 300) <= 2, "Lenh ?: goc 0, kep mo 30 mm", std::to_string(tt[5]) + " (mm x10)");
  kiemTra(guiLenh("V") == "V 3 67.5\n", "Lenh V: giao thuc 3, 67.5 do/s");
  kiemTra(Wire.clockHz == 400000, "I2C Fast Mode 400 kHz", std::to_string(Wire.clockHz));
  kiemTra(mach.writes[4] > 0 && mach.writes[5] > 0 && mach.writes[6] == 0 && mach.writes[13] == 0, "J5 cong 4, kep cong 5, khong dung cong thua");

  // ---- vòng lặp 50 Hz không trôi nhịp ----
  {
    unsigned long moc0 = lucNhipTruoc;
    g_ms = moc0 + NHIP_MS + 5;
    loop();
    kiemTra(lucNhipTruoc == moc0 + NHIP_MS, "Loop 50 Hz khong troi (+= NHIP_MS khi tre 5 ms)", std::to_string(lucNhipTruoc - moc0));
    g_ms = lucNhipTruoc + 3 * NHIP_MS;
    loop();
    kiemTra(lucNhipTruoc == g_ms, "Loop 50 Hz resync khi tre > 2*NHIP_MS");
  }

  // ---- lệnh J ----
  std::string traLoi = guiLenh("J 10 20 30 -40 50");
  int buoc = choDung();
  tt = hoiTrangThai();
  kiemTra(traLoi.empty() && tt[0] == 100 && tt[1] == 200 && tt[2] == 300 && tt[3] == -400 && tt[4] == 500, "J 10 20 30 -40 50: 5 khop toi dung goc", chuoi(tt));
  kiemTra(buoc <= BUOC_XUNG_TOI_DA, "Di tu tu: moi nhip doi toi da 15 us (67.5 do/s)", "lon nhat " + std::to_string(buoc) + " us");
  kiemTra(xungTrenCong(4) == soBuoc(gocSangXung(GOC_GIUA[4] + 50)), "J5 = 50 do -> dung xung tren cong 4");

  // ---- vượt giới hạn ----
  kiemTra(guiLenh("J 0 -60 -120 0 0") == "WARN CLAMPED\n", "J vuot gioi han: bao WARN CLAMPED");
  kiemTra(guiLenh("J 0 -60 -120 0 0").empty(), "Gui lai lenh do: khong bao lai");
  choDung();
  tt = hoiTrangThai();
  kiemTra(tt[1] == -300 && tt[2] == -800, "Vai dung o -30, khuyu dung o -80 do", chuoi(tt));
  guiLenh("J 0 0 0 0 0");
  choDung();

  // ---- tay kẹp ----
  guiLenh("G 20");
  choDung();
  tt = hoiTrangThai();
  kiemTra(std::abs(tt[5] - 200) <= 3, "G 20: kep mo 20 mm", std::to_string(tt[5]) + " (mm x10)");
  kiemTra(std::abs(tayQuaySangMm(0)) < 0.01f && std::abs(tayQuaySangMm(138.96f) - 45) < 0.05f && gocSangXung(khopSangServo(TRUC_KEP, 0)) == 2144 && gocSangXung(khopSangServo(TRUC_KEP, mmSangTayQuay(45))) == 600, "Kep ngon truot: 0 mm = 2144 us, 45 mm = 600 us");
  // kiểm tra kẹp đi mượt bậc 5 (G 45 -> G 5 khởi động êm từ vận tốc 0, tốc độ 125 °/s, báo S M khi chỉ J6 chạy)
  guiLenh("G 45");
  choDung();
  unsigned long tKep0 = g_ms;
  guiLenh("G 5");
  kiemTra(guiLenh("?").rfind("S M ", 0) == 0, "S bao M khi chi kep J6 dang chay");
  uint16_t xKep0 = xungDangXuat[TRUC_KEP]; g_ms += NHIP_MS; loop(); g_ms += NHIP_MS; loop();
  kiemTra(std::abs(int(xungDangXuat[TRUC_KEP]) - int(xKep0)) <= 6, "G 45 -> G 5: kep khoi dong em (gia toc tu 0)");
  choDung();
  unsigned long dtKep = g_ms - tKep0;
  kiemTra(dtKep >= 1600 && dtKep <= 2400, "TOC_DO_MEM_KEP = 125 do/s: G 45->5 xong ~2.0 s", std::to_string(dtKep) + " ms");
  kiemTra(guiLenh("?").rfind("S H ", 0) == 0, "S bao H khi ca 6 truc (ke ca J6) da dung");
  tt = hoiTrangThai();
  kiemTra(std::abs(tt[5] - 50) <= 3, "G 5: kep toi dung 5 mm", std::to_string(tt[5]) + " (mm x10)");
  // sau khi kẹp mượt tới nơi, chờ > 0.4 s thì tự nới chống nóng (GOC_NOI_KEP = 2.0° ≈ 0.65 mm)
  long truocKhiNoi = hoiTrangThai()[5];
  for (int k = 0; k < 40; k++) { g_ms += NHIP_MS; loop(); }
  choDung();
  long sauKhiNoi = hoiTrangThai()[5];
  kiemTra(sauKhiNoi >= truocKhiNoi + 5 && sauKhiNoi <= truocKhiNoi + 8, "Chong ket: kep vat 0.4 s thi noi 2.0 do (~0.65 mm)", std::to_string(truocKhiNoi) + " -> " + std::to_string(sauKhiNoi));

  // ---- M: chuyển động mượt bậc 5 ----
  {
    guiLenh("J 0 0 0 0 0"); choDung();
    std::string tl = guiLenh("M 2.5 40 30 -40 60 -20");
    kiemTra(tl.rfind("OK M 2.50", 0) == 0, "M 2.5 ...: tra loi OK M 2.50", tl);
    kiemTra(guiLenh("?").rfind("S M ", 0) == 0, "S bao M khi M dang chay");
    // giữa chừng (1.24 s): mọi khớp đi đúng nửa quãng đường (bậc 5 đối xứng)
    for (int k = 0; k < 62; k++) { g_ms += NHIP_MS; loop(); }
    auto giua = hoiTrangThai();
    bool nuaDuong = std::abs(giua[0] - 200) <= 15 && std::abs(giua[1] - 150) <= 15 && std::abs(giua[3] - 300) <= 15;
    kiemTra(nuaDuong, "M: sau 1.25 s moi khop di dung nua duong, toi cung luc", chuoi(giua));
    int buoc = choDung();
    auto cuoi = hoiTrangThai();
    kiemTra(cuoi[0] == 400 && cuoi[1] == 300 && cuoi[2] == -400 && cuoi[3] == 600 && cuoi[4] == -200, "M: toi dung dich", chuoi(cuoi));
    kiemTra(guiLenh("?").rfind("S H ", 0) == 0, "S bao H khi M da dung");
    kiemTra(buoc <= BUOC_XUNG_TOI_DA, "M: khong vuot toc do toi da", std::to_string(buoc));
    // đầu quỹ đạo: tăng tốc từ 0 (nhịp đầu đi rất ít)
    guiLenh("M 2.5 0 0 0 0 0");
    uint16_t x0 = xungDangXuat[0]; g_ms += NHIP_MS; loop(); g_ms += NHIP_MS; loop();
    kiemTra(std::abs(int(xungDangXuat[0]) - int(x0)) <= 1, "M: bat dau em (gia toc tu 0)");
    choDung();
    // quá nhanh: tự kéo dài theo trần tốc độ riêng J1 (35 do/s) -> >= 5.0 s
    tl = guiLenh("M 0.1 90 0 0 0 0");
    double tJ1 = std::strtod(tl.c_str() + 5, nullptr);
    kiemTra(tl.rfind("OK M ", 0) == 0 && tJ1 >= 5.0, "M J1 qua nhanh: tu keo dai theo tran 35 do/s", tl);
    for (int k = 0; k < 20; k++) { g_ms += NHIP_MS; loop(); }
    guiLenh("E");
    uint16_t dungO = xungDangXuat[0];
    choDung();
    kiemTra(xungDangXuat[0] == dungO, "E huy M: dung ngay tai cho");
    // kiểm tra trần tốc độ riêng J2 (30 do/s): quay 30 do mất >= 1.9 s
    guiLenh("J 0 0 0 0 0"); choDung();
    tl = guiLenh("M 0.1 0 30 0 0 0");
    double tJ2 = std::strtod(tl.c_str() + 5, nullptr);
    kiemTra(tl.rfind("OK M ", 0) == 0 && tJ2 >= 1.9, "M J2 qua nhanh: tu keo dai theo tran 30 do/s", tl);
    guiLenh("E");
    kiemTra(guiLenh("M 1 0 0 0").rfind("ERR M", 0) == 0, "M thieu so: ERR M");
    guiLenh("J 0 0 0 0 0"); choDung();
  }

  // ---- F: tốc độ theo tay ----
  {
    kiemTra(guiLenh("F 135") == "OK F 135.0\n", "F 135: tra loi OK F 135.0", guiLenh("V"));
    guiLenh("J -60 0 0 0 0");
    int buocNhanh = choDung();
    kiemTra(buocNhanh == 30, "F 135: moi nhip doi 30 us", std::to_string(buocNhanh));
    kiemTra(guiLenh("F 999") == "OK F 180.0\n", "F qua lon: cat ve 180");
    kiemTra(guiLenh("F 1") == "OK F 22.5\n", "F qua nho: cat ve 22.5");
    kiemTra(guiLenh("F abc") == "ERR F\n" && guiLenh("F -5") == "ERR F\n", "F sai: ERR F");
    guiLenh("F 180"); guiLenh("E");
    kiemTra(guiLenh("V") == "V 3 67.5\n", "E: tra toc do ve 67.5");
    guiLenh("J 0 0 0 0 0");
    kiemTra(choDung() <= BUOC_XUNG_TOI_DA, "Sau E: lai di 15 us moi nhip");
  }

  // ---- Z, R ----
  kiemTra(guiLenh("Z") == "OK Z\n", "Lenh Z");
  choDung();
  bool ve1500 = true;
  for (int i = 0; i < SO_TRUC; i++) ve1500 &= xungDangXuat[i] == 1500;
  kiemTra(ve1500, "Z: ca 6 servo ve dung 1500 us de gan dia servo");
  kiemTra(guiLenh("R 1 1300") == "OK R\n", "R 1 1700: xung tho cho vai");
  choDung();
  kiemTra(xungDangXuat[1] == 1300, "Vai nhan dung 1300 us");
  guiLenh("R 1 2600");
  choDung();
  kiemTra(xungDangXuat[1] == gocSangXung(servoCaoNhat(1)), "R qua 2500 us: bi cat ve gioi han vai");
  kiemTra(guiLenh("R 9 1500") == "ERR R\n", "R truc khong ton tai: ERR R");

  // ---- thả lỏng / giữ ----
  kiemTra(guiLenh("!") == "OK LIMP\n" && xungTrenCong(0) == 0, "!: tha long, tat xung");
  kiemTra(guiLenh("?").rfind("S L ", 0) == 0, "S bao L khi tha long");
  kiemTra(guiLenh("J 0 0 0 0 0") == "ERR LIMP\n", "J khi dang tha long: ERR LIMP");
  kiemTra(guiLenh("E") == "OK HOLD\n" && !dangThaLong, "E: cap luc lai");
  kiemTra(guiLenh("?").rfind("S H ", 0) == 0, "S bao H sau E");

  // ---- về nghỉ ----
  guiLenh("J 30 30 30 30 30");
  choDung();
  kiemTra(guiLenh("H") == "OK H\n", "Lenh H");
  choDung();
  tt = hoiTrangThai();
  kiemTra(tt[0] == 0 && tt[1] == 0 && tt[2] == 0 && tt[3] == 0 && tt[4] == 0, "H: 5 khop ve 0", chuoi(tt));

  // ---- lệnh sai ----
  kiemTra(guiLenh("J 1 2") == "ERR J\n", "J thieu so: ERR J");
  kiemTra(guiLenh("G abc") == "ERR G\n", "G sai: ERR G");
  kiemTra(guiLenh("X") == "ERR UNKNOWN\n", "Lenh la: ERR UNKNOWN");
  std::string dongDai(100, 'J');
  kiemTra(guiLenh(dongDai.c_str()) == "ERR LINE\n", "Dong qua dai: ERR LINE");

  // ---- nhớ góc khi khởi động lại (trễ 3.5 s, chỉ ghi khi lệch > 1°) ----
  guiLenh("J -20 40 -10 25 -20");
  choDung();
  int putsTruoc = EEPROM.puts;
  for (int k = 0; k < 100; k++) { g_ms += NHIP_MS; loop(); }   // mới đứng yên 2.0 s (< 3.5 s)
  kiemTra(canLuu && EEPROM.puts == putsTruoc, "Dung yen 2.0 s (< 3.5 s): chua ghi EEPROM");
  for (int k = 0; k < 100; k++) { g_ms += NHIP_MS; loop(); }   // tổng 4.0 s (>= 3.5 s)
  kiemTra(!canLuu && EEPROM.puts == putsTruoc + 1, "Dung yen >= 3.5 s (lech > 1 do): da luu goc vao EEPROM");
  // nhích nhỏ 0.5° (< 1.0°): đứng yên >= 3.5 s KHÔNG ghi lại EEPROM
  putsTruoc = EEPROM.puts;
  guiLenh("J -19.5 40 -10 25 -20");
  choDung();
  for (int k = 0; k < 200; k++) { g_ms += NHIP_MS; loop(); }
  kiemTra(!canLuu && EEPROM.puts == putsTruoc, "Nhich <= 1.0 do: bo qua EEPROM.put()");
  khoiDongLai();
  tt = hoiTrangThai();
  kiemTra(tt[0] == -200 && tt[1] == 400 && tt[2] == -100 && tt[3] == 250 && tt[4] == -200, "Khoi dong lai: tay o nguyen cho, khong giat", chuoi(tt));

  std::printf("\nTong: %d/%d phep thu dat\n", soDat, soDat + soLoi);
  return soLoi ? 1 : 0;
}
