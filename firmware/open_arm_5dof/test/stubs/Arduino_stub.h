// Gia lap toi thieu cua loi Arduino de chay open_arm_5dof.ino tren may tinh (chi de kiem thu).
#pragma once
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <string>
#include <vector>
#include <cstdio>

#define DEG_TO_RAD 0.017453292519943295f
#define RAD_TO_DEG 57.29577951308232f
#define E2END 1023

class __FlashStringHelper;
#define F(s) (reinterpret_cast<const __FlashStringHelper*>(s))

template <class A, class B> inline auto min(A a, B b) { return a < b ? a : b; }
template <class A, class B> inline auto max(A a, B b) { return a > b ? a : b; }

inline unsigned long g_ms = 0;
inline unsigned long millis() { return g_ms; }

struct FakeSerial
{
  std::string in, out;
  void begin(long) {}
  int available() { return static_cast<int>(in.size()); }
  int read() { int c = static_cast<unsigned char>(in[0]); in.erase(0, 1); return c; }
  void print(const __FlashStringHelper* s) { out += reinterpret_cast<const char*>(s); }
  void print(const char* s) { out += s; }
  void print(char c) { out += c; }
  void print(int v) { out += std::to_string(v); }
  void print(unsigned int v) { out += std::to_string(v); }
  void print(long v) { out += std::to_string(v); }
  void print(unsigned char v) { out += std::to_string(static_cast<int>(v)); }
  void print(double v, int d = 2) { char b[32]; std::snprintf(b, sizeof b, "%.*f", d, v); out += b; }
  void println() { out += "\n"; }
  template <class T> void println(T v) { print(v); out += "\n"; }
  void println(double v, int d) { print(v, d); out += "\n"; }
};
inline FakeSerial Serial;

struct FakeEEPROM
{
  uint8_t mem[E2END + 1];
  int puts = 0;
  FakeEEPROM() { std::memset(mem, 0xFF, sizeof mem); }
  template <class T> void get(int a, T& v) { std::memcpy(&v, mem + a, sizeof(T)); }
  template <class T> void put(int a, const T& v) { std::memcpy(mem + a, &v, sizeof(T)); puts++; }
};
inline FakeEEPROM EEPROM;

struct FakeWire
{
  uint32_t clockHz = 100000;
  void begin() {}
  void setClock(uint32_t hz) { clockHz = hz; }
};
inline FakeWire Wire;

struct Adafruit_PWMServoDriver
{
  uint16_t ticks[16] = {};
  int writes[16] = {};
  explicit Adafruit_PWMServoDriver(uint8_t) {}
  void begin() {}
  void setOscillatorFrequency(uint32_t) {}
  void setPWMFreq(float) {}
  void setPWM(uint8_t ch, uint16_t on, uint16_t off) { ticks[ch] = off - on; writes[ch]++; }   // độ rộng xung
  void setPin(uint8_t ch, uint16_t v, bool) { ticks[ch] = v; writes[ch]++; }
};
