// =====================================================================================
// CĂN GIỮA 6 SERVO cho cánh tay open_arm_5dof
// Giữ cả 6 servo ở giữa hành trình (1500 µs = 90°) để gắn đĩa servo khi tay đứng thẳng.
// Cổng PCA9685: J1 0, J2 1, J3 2, J4 3, J5 4, kẹp 5.
//
// Dùng CÙNG tần số dao động (27 MHz) với firmware/open_arm_5dof. Nếu khác, "1500 µs" của hai
// chương trình lệch nhau khoảng 8 % và khớp sẽ lệch ~10° sau khi lắp.
// Mở Serial Monitor 115200 để xem từng bước. Gắn xong đĩa servo thì nạp firmware/open_arm_5dof.
// =====================================================================================

#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

Adafruit_PWMServoDriver mach(0x40);
const uint16_t XUNG_GIUA = 1500;   // µs

const uint8_t SO_SERVO = 6;
const uint8_t CONG[SO_SERVO] = {0, 1, 2, 3, 4, 5};   // servo 1…6 cắm cổng 0…5 (theo cách đấu của Thế)
const char* const TEN[SO_SERVO] = {"J1 de (MG996R)", "J2 vai (MG996R)", "J3 khuyu (MG996R)",
                                   "J4 gap co tay (MG90S)", "J5 xoay ban tay (MG90S)", "J6 tay kep (MG90S)"};

void guiXung(uint8_t cong, uint16_t xung)
{
  mach.setPWM(cong, 0, (uint32_t)xung * 4096 / 20000);   // 20 ms chia 4096 bước
}

void setup()
{
  Serial.begin(115200);
  Wire.begin();
  mach.begin();
  mach.setOscillatorFrequency(27000000);   // giống firmware/open_arm_5dof
  mach.setPWMFreq(50);
  delay(100);

  Serial.println(F("open_arm_5dof: dua 6 servo ve giua (1500 us), lan luot tung con"));
  for (uint8_t i = 0; i < SO_SERVO; i++)
  {
    Serial.print('[');
    Serial.print(i + 1);
    Serial.print(F("/6] cong "));
    Serial.print(CONG[i]);
    Serial.print(F(": "));
    Serial.println(TEN[i]);
    guiXung(CONG[i], XUNG_GIUA);
    delay(800);   // từng con một để nguồn không bị sụt
  }
  Serial.println(F("Xong. Gan dia servo sao cho tay dung thang, kep he 7.6 mm."));
}

void loop()
{
  for (uint8_t i = 0; i < SO_SERVO; i++) guiXung(CONG[i], XUNG_GIUA);
  delay(500);
}
