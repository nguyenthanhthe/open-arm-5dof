// open_arm_5dof - Bench Test Tung Dong Co Servo (J1 -> J6, Kenh 0 -> 5 PCA9685)
// Board: Arduino Uno R3 + PCA9685 16-Channel PWM Servo Shield (I2C 0x40)
//
// Serial Monitor: 115200 baud, Line ending: Newline (\n) hoac Both NL & CR
// Cac lenh ho tro:
//   T <1..6>      : Test rieng 1 servo (90 -> 45 -> 135 -> 90), vd: "T 1", "T 4"
//   A             : Tu dong quet lan luot J1..J6 dai hep an toan (60 -> 120 -> 90)
//   F             : Quet lan luot J1..J6 dai rong (20 -> 160 -> 90) - CHI DUNG KHI CHUA LAP HORN / KHONG VUONG CO KHI
//   <1..6> <goc>  : Quay muot khop J1..J6 toi goc 0..180, vd: "1 120", "J6 40"
//   P <1..6> <us> : Xuat truc tiep do rong xung (500..2500 us) cho J1..J6
//   H             : Dua tat ca J1..J6 ve 90 do (1500 us) va giu
//   R             : Tha long tat ca dong co (tat xung PWM)
//   S             : Xem trang thai goc hien tai

#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

constexpr uint8_t PCA9685_ADDRESS = 0x40;
constexpr uint16_t SERVO_FREQUENCY = 50; // 50 Hz (chu ky 20 ms)

constexpr uint16_t SERVO_MIN_US = 500;   // 0 do
constexpr uint16_t SERVO_MAX_US = 2500;  // 180 do

constexpr uint8_t N_JOINTS = 6;
constexpr uint8_t SERVO_CHANNELS[N_JOINTS] = {0, 1, 2, 3, 4, 5};
// ponytail: per-joint soft limits (J6 56..124 deg = 68 deg stroke prevents MG90S gear stall)
constexpr float JOINT_MIN_DEG[N_JOINTS] = {0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 56.0f};
constexpr float JOINT_MAX_DEG[N_JOINTS] = {180.0f, 180.0f, 180.0f, 180.0f, 180.0f, 124.0f};
constexpr float J6_CLOSE_THRESH_DEG = 75.0f;
constexpr float J6_ANTISTALL_BACKOFF_DEG = 3.5f;
constexpr unsigned long J6_ANTISTALL_HOLD_MS = 400UL;
const char* const JOINT_NAMES[N_JOINTS] = {
  "J1 (Ch0 - De/MG996R)",
  "J2 (Ch1 - Vai/MG996R)",
  "J3 (Ch2 - Khuyu/MG996R)",
  "J4 (Ch3 - Co tay/MG996R)",
  "J5 (Ch4 - Roll/MG90S)",
  "J6 (Ch5 - Kep/MG90S)"
};

Adafruit_PWMServoDriver pwm(PCA9685_ADDRESS);

float currentAngles[N_JOINTS] = {90.0f, 90.0f, 90.0f, 90.0f, 90.0f, 90.0f};
bool attached[N_JOINTS] = {true, true, true, true, true, true};
unsigned long j6LastMoveMs = 0;
bool j6Relaxed = true;

inline float clampDeg(float deg)
{
  if (deg < 0.0f) return 0.0f;
  if (deg > 180.0f) return 180.0f;
  return deg;
}

inline float clampJointDeg(uint8_t idx, float deg)
{
  if (idx >= N_JOINTS) return clampDeg(deg);
  if (deg < JOINT_MIN_DEG[idx]) return JOINT_MIN_DEG[idx];
  if (deg > JOINT_MAX_DEG[idx]) return JOINT_MAX_DEG[idx];
  return deg;
}

inline uint16_t degToUs(float deg)
{
  deg = clampDeg(deg);
  return static_cast<uint16_t>(SERVO_MIN_US + (deg / 180.0f) * (SERVO_MAX_US - SERVO_MIN_US));
}

void writeJointPulseUs(uint8_t idx, uint16_t us)
{
  if (idx >= N_JOINTS) return;
  uint16_t minUs = degToUs(JOINT_MIN_DEG[idx]);
  uint16_t maxUs = degToUs(JOINT_MAX_DEG[idx]);
  if (minUs < 450) minUs = 450;
  if (maxUs > 2550) maxUs = 2550;
  if (us < minUs) us = minUs;
  if (us > maxUs) us = maxUs;
  uint16_t ticks = static_cast<uint16_t>((static_cast<uint32_t>(us) * 4096UL) / 20000UL);
  pwm.setPWM(SERVO_CHANNELS[idx], 0, ticks);
  attached[idx] = true;
  if (idx == 5)
  {
    currentAngles[idx] = clampJointDeg(idx, (static_cast<float>(us) - SERVO_MIN_US) * 180.0f / (SERVO_MAX_US - SERVO_MIN_US));
    j6LastMoveMs = millis();
    j6Relaxed = (currentAngles[idx] >= J6_CLOSE_THRESH_DEG);
  }
}

void writeJointAngle(uint8_t idx, float deg)
{
  if (idx >= N_JOINTS) return;
  deg = clampJointDeg(idx, deg);
  writeJointPulseUs(idx, degToUs(deg));
  currentAngles[idx] = deg;
}

void smoothMoveJoint(uint8_t idx, float targetDeg, uint8_t stepDelayMs = 15)
{
  if (idx >= N_JOINTS) return;
  targetDeg = clampJointDeg(idx, targetDeg);

  if (!attached[idx])
  {
    writeJointAngle(idx, currentAngles[idx]);
    delay(100);
  }

  float pos = currentAngles[idx];
  float step = (targetDeg >= pos) ? 1.0f : -1.0f;

  while (fabs(targetDeg - pos) >= 1.0f)
  {
    pos += step;
    writeJointAngle(idx, pos);
    delay(stepDelayMs);
  }
  writeJointAngle(idx, targetDeg);
}

void checkJ6AntiStall()
{
  if (!attached[5] || j6Relaxed) return;
  if (currentAngles[5] < J6_CLOSE_THRESH_DEG && (millis() - j6LastMoveMs) >= J6_ANTISTALL_HOLD_MS)
  {
    float backedOff = clampJointDeg(5, currentAngles[5] + J6_ANTISTALL_BACKOFF_DEG);
    writeJointAngle(5, backedOff);
    j6Relaxed = true;
    Serial.print(F("[SAFETY] J6 anti-stall backoff -> "));
    Serial.print(backedOff, 1);
    Serial.println(F(" deg"));
  }
}

void testSingleJoint(uint8_t idx, float minDeg, float maxDeg)
{
  if (idx >= N_JOINTS) return;
  minDeg = clampJointDeg(idx, minDeg);
  maxDeg = clampJointDeg(idx, maxDeg);
  Serial.print(F("\n[TEST] "));
  Serial.print(JOINT_NAMES[idx]);
  Serial.print(F(" : 90 -> "));
  Serial.print(minDeg, 0);
  Serial.print(F(" -> "));
  Serial.print(maxDeg, 0);
  Serial.println(F(" -> 90 do"));

  smoothMoveJoint(idx, 90.0f, 12);
  delay(200);
  smoothMoveJoint(idx, minDeg, 15);
  delay(350);
  smoothMoveJoint(idx, maxDeg, 15);
  delay(350);
  smoothMoveJoint(idx, 90.0f, 15);
  delay(250);

  Serial.print(F("  -> XONG "));
  Serial.print(JOINT_NAMES[idx]);
  Serial.println(F(" (dang giu 90 do)."));
}

void runSequentialTest(float minDeg, float maxDeg)
{
  Serial.println(F("\n================================================"));
  Serial.print(F("TEST LAN LUOT J1 -> J6 (Dai: "));
  Serial.print(minDeg, 0);
  Serial.print(F(" .. "));
  Serial.print(maxDeg, 0);
  Serial.println(F(" do)"));
  Serial.println(F("================================================"));

  for (uint8_t i = 0; i < N_JOINTS; i++)
  {
    testSingleJoint(i, minDeg, maxDeg);
  }
  Serial.println(F("\n>> HOAN TAT TEST CA 6 SERVO (tat ca da ve 90 do)."));
}

void homeAll()
{
  Serial.println(F("\n>> Dang dua lan luot J1 -> J6 ve 90 do (1500 us)..."));
  for (uint8_t i = 0; i < N_JOINTS; i++)
  {
    smoothMoveJoint(i, 90.0f, 15);
    delay(200);
  }
  Serial.println(F(">> Da khoa tat ca J1..J6 o 90 do."));
}

void releaseAll()
{
  for (uint8_t i = 0; i < N_JOINTS; i++)
  {
    pwm.setPin(SERVO_CHANNELS[i], 0, false);
    attached[i] = false;
  }
  Serial.println(F("\n>> DA THA LONG TAT CA SERVO (ngat xung PWM)."));
}

void printStatus()
{
  Serial.println(F("\n--- TRANG THAI SERVO ---"));
  for (uint8_t i = 0; i < N_JOINTS; i++)
  {
    Serial.print(F("  "));
    Serial.print(JOINT_NAMES[i]);
    Serial.print(F(" : "));
    if (attached[i])
    {
      Serial.print(currentAngles[i], 1);
      Serial.print(F(" deg ("));
      Serial.print(degToUs(currentAngles[i]));
      Serial.println(F(" us)"));
    }
    else
    {
      Serial.println(F("RELEASED (tat xung)"));
    }
  }
}

void printMenu()
{
  Serial.println(F("\n========================================================"));
  Serial.println(F("    open_arm_5dof - BENCH TEST SERVO (KENH 0..5)        "));
  Serial.println(F("========================================================"));
  Serial.println(F("  T <1..6>      : Test rieng 1 servo (90->45->135->90)  "));
  Serial.println(F("  A             : Test lan luot J1..J6 dai hep (60..120)"));
  Serial.println(F("  F             : Test lan luot J1..J6 dai rong(20..160)"));
  Serial.println(F("  <1..6> <goc>  : Quay muot khop toi goc 0..180 (vd: 1 45)"));
  Serial.println(F("  P <1..6> <us> : Xuat xung us truc tiep (500..2500 us)  "));
  Serial.println(F("  H             : Dua tat ca ve 90 do va giu            "));
  Serial.println(F("  R             : Tha long tat ca (tat xung PWM)        "));
  Serial.println(F("  S             : In trang thai hien tai                "));
  Serial.println(F("========================================================"));
}

int parseJointArg(String token)
{
  token.trim();
  if (token.startsWith("J") || token.startsWith("j"))
  {
    token = token.substring(1);
  }
  int n = token.toInt();
  if (n >= 1 && n <= N_JOINTS) return n - 1;
  return -1;
}

void setup()
{
  Serial.begin(115200);
  while (!Serial && millis() < 1500);

  Wire.begin();
  pwm.begin();
  pwm.setPWMFreq(SERVO_FREQUENCY);
  delay(100);

  Serial.println(F("\nDang dua lan luot J1 -> J6 ve 90 do (1500 us)..."));
  for (uint8_t i = 0; i < N_JOINTS; i++)
  {
    writeJointAngle(i, 90.0f);
    delay(350);
  }

  printMenu();
  printStatus();
}

void loop()
{
  checkJ6AntiStall();
  if (Serial.available() <= 0) return;

  String input = Serial.readStringUntil('\n');
  input.trim();
  if (input.length() == 0) return;

  if (input.equalsIgnoreCase("A"))
  {
    runSequentialTest(60.0f, 120.0f);
    printMenu();
  }
  else if (input.equalsIgnoreCase("F"))
  {
    runSequentialTest(20.0f, 160.0f);
    printMenu();
  }
  else if (input.equalsIgnoreCase("H"))
  {
    homeAll();
  }
  else if (input.equalsIgnoreCase("R"))
  {
    releaseAll();
  }
  else if (input.equalsIgnoreCase("S"))
  {
    printStatus();
  }
  else
  {
    int sp1 = input.indexOf(' ');
    if (sp1 <= 0)
    {
      Serial.println(F("Lenh khong hop le. Go 'T 1', '1 120', 'A', 'F', 'H', 'R' hoac 'S'."));
      return;
    }

    String tok1 = input.substring(0, sp1);
    String rest = input.substring(sp1 + 1);
    rest.trim();

    if (tok1.equalsIgnoreCase("T"))
    {
      int idx = parseJointArg(rest);
      if (idx >= 0) testSingleJoint(idx, 45.0f, 135.0f);
      else Serial.println(F("Loi: Nhap T 1 .. T 6."));
    }
    else if (tok1.equalsIgnoreCase("P"))
    {
      int sp2 = rest.indexOf(' ');
      if (sp2 <= 0)
      {
        Serial.println(F("Cu phap: P <1..6> <us> (vd: P 1 1500)"));
        return;
      }
      int idx = parseJointArg(rest.substring(0, sp2));
      int us = rest.substring(sp2 + 1).toInt();
      if (idx >= 0 && us >= 450 && us <= 2550)
      {
        writeJointPulseUs(idx, static_cast<uint16_t>(us));
        Serial.print(F("-> "));
        Serial.print(JOINT_NAMES[idx]);
        Serial.print(F(" = "));
        Serial.print(us);
        Serial.println(F(" us"));
      }
      else
      {
        Serial.println(F("Loi: J1..J6 va xung 450..2550 us."));
      }
    }
    else
    {
      int idx = parseJointArg(tok1);
      float deg = rest.toFloat();
      if (idx >= 0 && deg >= 0.0f && deg <= 180.0f)
      {
        float clamped = clampJointDeg(idx, deg);
        Serial.print(F("-> Quay "));
        Serial.print(JOINT_NAMES[idx]);
        Serial.print(F(" -> "));
        Serial.print(clamped, 1);
        Serial.println(F(" deg"));
        smoothMoveJoint(idx, clamped, 15);
      }
      else
      {
        Serial.println(F("Loi: Nhap '<1..6> <0..180>' (vd: '1 90' hoac 'J4 120')."));
      }
    }
  }
}
