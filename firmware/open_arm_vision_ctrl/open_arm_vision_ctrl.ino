// open_arm_vision_ctrl - 4-DOF (+ optional J6) S-Curve Serial Controller for Vision Bring-Up
// Board: Arduino Uno R3 + PCA9685 16-Channel PWM Servo Shield (I2C 0x40)
//
// Channel mapping (updated 2026-11-27, J1..J6 -> Ch 0..5):
//   - J1 (Base Yaw      - MG996R) -> PCA9685 Ch 0
//   - J2 (Shoulder Pitch- MG996R) -> PCA9685 Ch 1
//   - J3 (Elbow Pitch   - MG996R) -> PCA9685 Ch 2
//   - J4 (Wrist Pitch   - MG996R) -> PCA9685 Ch 3
//   - J5 (Wrist Roll    - MG90S ) -> PCA9685 Ch 4 (not yet controlled by 4-DOF IK)
//   - J6 (Gripper opt.  - MG90S ) -> PCA9685 Ch 5 (dormant until 'G' command)
//
// Safety:
//   - 50 Hz (20 ms) synchronized cosine S-curve interpolation across J1..J4
//   - Peak joint speed capped at 25.0 deg/s (~0.436 rad/s <= 0.50 rad/s)
//   - Instant abort on '!' (LIMP) or 'E' (STOP & HOLD)
//   - Staggered startup to 90 deg (vertical Home) to avoid power brownout
//
// Serial protocol (115200 baud, newline '\n'):
//   J j1 j2 j3 j4  : smooth S-curve move to servo angles (10..170 deg) -> "OK J", then "DONE"
//   G deg          : optional gripper on Ch 5 (56..124 deg + anti-stall) -> "OK G"
//   H              : smooth S-curve move to Home (90 90 90 90)           -> "OK H"
//   !              : emergency LIMP (disable PWM on Ch 0..3,5)           -> "OK LIMP"
//   E              : stop motion and HOLD at current position            -> "OK HOLD"
//   ?              : status "S <H|L> <moving:0|1> j1 j2 j3 j4" (deg*10)
//   V              : version "V 3 25.0 CH0123"

#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include <math.h>
#include <stdlib.h>

constexpr uint8_t PCA9685_ADDRESS = 0x40;
constexpr uint16_t SERVO_FREQUENCY = 50;
constexpr uint16_t SERVO_MIN_US = 500;
constexpr uint16_t SERVO_MAX_US = 2500;
constexpr uint16_t FRAME_MS = 20;           // 50 Hz synchronized frame
constexpr float MAX_SPEED_DEG_S = 25.0f;    // ~0.436 rad/s (<= 0.50 rad/s safety limit)

constexpr uint8_t N_ARM = 4;
// Index order: 0=J1(Base), 1=J2(Shoulder), 2=J3(Elbow), 3=J4(Wrist)
constexpr uint8_t ARM_CH[N_ARM] = {0, 1, 2, 3};
constexpr float ARM_MIN_DEG[N_ARM] = {10.0f, 10.0f, 10.0f, 10.0f};
constexpr float ARM_MAX_DEG[N_ARM] = {170.0f, 170.0f, 170.0f, 170.0f};
constexpr float HOME_DEG[N_ARM]    = {90.0f, 90.0f, 90.0f, 90.0f};

// Optional J6 gripper on Ch 5 (only energized if 'G' is explicitly commanded)
constexpr uint8_t GRIP_CH = 5;
constexpr float GRIP_MIN_DEG = 56.0f;
constexpr float GRIP_MAX_DEG = 124.0f;
constexpr float GRIP_CLAMP_THRESH = 78.0f;
constexpr float GRIP_RELAX_DEG = 3.5f;
constexpr uint16_t GRIP_STALL_MS = 400;

Adafruit_PWMServoDriver pwm(PCA9685_ADDRESS);

float curDeg[N_ARM]    = {90.0f, 90.0f, 90.0f, 90.0f};
float startDeg[N_ARM]  = {90.0f, 90.0f, 90.0f, 90.0f};
float targetDeg[N_ARM] = {90.0f, 90.0f, 90.0f, 90.0f};
uint16_t lastTicks[N_ARM] = {0, 0, 0, 0};

bool limp = false;
bool moving = false;
uint16_t moveStep = 0;
uint16_t moveTotalSteps = 0;

bool gripActive = false;
float gripDeg = 90.0f;
bool gripClamping = false;
bool gripRelaxed = false;
unsigned long gripClampStartMs = 0;

unsigned long lastTickMs = 0;
unsigned long lastStatusMs = 0;

constexpr uint8_t LINE_SIZE = 72;
char lineBuf[LINE_SIZE];
uint8_t lineLen = 0;
bool lineOverflow = false;

static inline float clampf(float v, float lo, float hi)
{
  return v < lo ? lo : (v > hi ? hi : v);
}

static inline uint16_t degToTicks(float deg)
{
  deg = clampf(deg, 0.0f, 180.0f);
  uint16_t us = static_cast<uint16_t>(SERVO_MIN_US + (deg / 180.0f) * (SERVO_MAX_US - SERVO_MIN_US) + 0.5f);
  return static_cast<uint16_t>((static_cast<uint32_t>(us) * 4096UL + 10000UL) / 20000UL);
}

static void writeArmAxis(uint8_t idx, float deg, bool force = false)
{
  deg = clampf(deg, ARM_MIN_DEG[idx], ARM_MAX_DEG[idx]);
  uint16_t ticks = degToTicks(deg);
  if (force || ticks != lastTicks[idx])
  {
    pwm.setPWM(ARM_CH[idx], 0, ticks);
    lastTicks[idx] = ticks;
  }
  curDeg[idx] = deg;
}

static void writeGripper(float deg)
{
  deg = clampf(deg, GRIP_MIN_DEG, GRIP_MAX_DEG);
  pwm.setPWM(GRIP_CH, 0, degToTicks(deg));
  gripDeg = deg;
  gripActive = true;
}

static void printStatus()
{
  Serial.print(F("S "));
  Serial.print(limp ? 'L' : 'H');
  Serial.print(' ');
  Serial.print(moving ? '1' : '0');
  for (uint8_t i = 0; i < N_ARM; i++)
  {
    Serial.print(' ');
    Serial.print(static_cast<int>(curDeg[i] * 10.0f + 0.5f));
  }
  Serial.println();
}

static void startMove(const float goal[N_ARM])
{
  float maxDelta = 0.0f;
  for (uint8_t i = 0; i < N_ARM; i++)
  {
    startDeg[i] = curDeg[i];
    targetDeg[i] = clampf(goal[i], ARM_MIN_DEG[i], ARM_MAX_DEG[i]);
    float d = fabsf(targetDeg[i] - startDeg[i]);
    if (d > maxDelta) maxDelta = d;
  }
  if (maxDelta < 0.15f)
  {
    for (uint8_t i = 0; i < N_ARM; i++) writeArmAxis(i, targetDeg[i]);
    moving = false;
    Serial.println(F("DONE"));
    return;
  }
  // Cosine S-curve peak velocity = (pi/2) * maxDelta / duration <= MAX_SPEED_DEG_S
  float durationMs = (1.5707963f * maxDelta / MAX_SPEED_DEG_S) * 1000.0f;
  uint16_t steps = static_cast<uint16_t>(durationMs / FRAME_MS);
  if (steps < 8) steps = 8;
  moveStep = 0;
  moveTotalSteps = steps;
  moving = true;
}

static bool parseNumbers(const char* s, float* out, uint8_t n)
{
  for (uint8_t i = 0; i < n; i++)
  {
    char* end = nullptr;
    double v = strtod(s, &end);
    if (end == s) return false;
    out[i] = static_cast<float>(v);
    s = end;
  }
  while (*s == ' ' || *s == '\t') s++;
  return *s == '\0';
}

static void processLine(char* cmd)
{
  while (*cmd == ' ' || *cmd == '\t') cmd++;
  if (*cmd == '\0') return;
  char type = *cmd++;

  if (type == '!' )
  {
    for (uint8_t i = 0; i < N_ARM; i++)
    {
      pwm.setPin(ARM_CH[i], 0, false);
      lastTicks[i] = 0;
    }
    if (gripActive) pwm.setPin(GRIP_CH, 0, false);
    limp = true;
    moving = false;
    gripClamping = false;
    Serial.println(F("OK LIMP"));
  }
  else if (type == 'E' || type == 'e')
  {
    limp = false;
    moving = false;
    for (uint8_t i = 0; i < N_ARM; i++)
    {
      targetDeg[i] = curDeg[i];
      writeArmAxis(i, curDeg[i], true);
    }
    Serial.println(F("OK HOLD"));
  }
  else if (type == '?')
  {
    printStatus();
  }
  else if (type == 'V' || type == 'v')
  {
    Serial.print(F("V 3 "));
    Serial.print(MAX_SPEED_DEG_S, 1);
    Serial.println(F(" CH0123"));
  }
  else if (type == 'H' || type == 'h')
  {
    if (limp)
    {
      Serial.println(F("ERR LIMP"));
      return;
    }
    Serial.println(F("OK H"));
    startMove(HOME_DEG);
  }
  else if (type == 'J' || type == 'j')
  {
    float v[N_ARM];
    if (!parseNumbers(cmd, v, N_ARM))
    {
      Serial.println(F("ERR J"));
      return;
    }
    if (limp)
    {
      Serial.println(F("ERR LIMP"));
      return;
    }
    Serial.println(F("OK J"));
    startMove(v);
  }
  else if (type == 'G' || type == 'g')
  {
    float g = 90.0f;
    if (!parseNumbers(cmd, &g, 1))
    {
      Serial.println(F("ERR G"));
      return;
    }
    if (limp)
    {
      Serial.println(F("ERR LIMP"));
      return;
    }
    writeGripper(g);
    gripClamping = (gripDeg <= GRIP_CLAMP_THRESH);
    gripRelaxed = false;
    gripClampStartMs = millis();
    Serial.println(F("OK G"));
  }
  else
  {
    Serial.println(F("ERR UNKNOWN"));
  }
}

static void readSerial()
{
  while (Serial.available() > 0)
  {
    char c = static_cast<char>(Serial.read());
    if (c == '\r') continue;
    if (c == '\n')
    {
      if (lineOverflow) Serial.println(F("ERR LINE"));
      else
      {
        lineBuf[lineLen] = '\0';
        processLine(lineBuf);
      }
      lineLen = 0;
      lineOverflow = false;
    }
    else if (lineLen < LINE_SIZE - 1) lineBuf[lineLen++] = c;
    else lineOverflow = true;
  }
}

void setup()
{
  Serial.begin(115200);
  pinMode(LED_BUILTIN, OUTPUT);

  Wire.begin();
  pwm.begin();
  pwm.setOscillatorFrequency(27000000);
  pwm.setPWMFreq(SERVO_FREQUENCY);
  delay(100);

  // Staggered lock to vertical Home (90 deg) on J1..J4 (Ch 0,1,2,3)
  for (uint8_t i = 0; i < N_ARM; i++)
  {
    writeArmAxis(i, HOME_DEG[i], true);
    delay(450);
  }
  lastTickMs = millis();
  Serial.println(F("READY open_arm_vision_ctrl CH0123"));
}

void loop()
{
  readSerial();

  unsigned long now = millis();
  if (now - lastTickMs < FRAME_MS) return;
  lastTickMs = now;

  // Heartbeat LED
  static uint8_t ledDiv = 0;
  if (++ledDiv >= 25)
  {
    ledDiv = 0;
    digitalWrite(LED_BUILTIN, !digitalRead(LED_BUILTIN));
  }

  if (limp) return;

  // Optional J6 anti-stall backoff
  if (gripActive && gripClamping && !gripRelaxed && (now - gripClampStartMs) >= GRIP_STALL_MS)
  {
    writeGripper(gripDeg + GRIP_RELAX_DEG);
    gripRelaxed = true;
  }

  if (moving)
  {
    moveStep++;
    float u = static_cast<float>(moveStep) / static_cast<float>(moveTotalSteps);
    if (u >= 1.0f) u = 1.0f;
    float ease = 0.5f * (1.0f - cosf(3.14159265f * u));
    for (uint8_t i = 0; i < N_ARM; i++)
    {
      writeArmAxis(i, startDeg[i] + (targetDeg[i] - startDeg[i]) * ease);
    }
    if (now - lastStatusMs >= 120)
    {
      lastStatusMs = now;
      printStatus();
    }
    if (moveStep >= moveTotalSteps)
    {
      for (uint8_t i = 0; i < N_ARM; i++) writeArmAxis(i, targetDeg[i]);
      moving = false;
      printStatus();
      Serial.println(F("DONE"));
    }
  }
}
