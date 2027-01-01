#pragma once

#include <algorithm>
#include <cctype>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <string>
#include <sys/time.h>
#include <time.h>

#ifndef F
#define F(x) (x)
#endif
#ifndef PROGMEM
#define PROGMEM
#endif
#ifndef FPSTR
#define FPSTR(x) (x)
#endif

constexpr int HEX = 16;
constexpr int DEC = 10;
constexpr int INPUT = 0;
constexpr int OUTPUT = 1;
constexpr int INPUT_PULLUP = 2;
constexpr int LOW = 0;
constexpr int HIGH = 1;
constexpr uint32_t SERIAL_8N1 = 0x800001c;

using std::min;
using std::max;

class String {
 public:
  String() = default;
  String(const char* s) : s_(s ? s : "") {}
  String(const std::string& s) : s_(s) {}
  String(char c) : s_(1, c) {}
  String(int v) : s_(std::to_string(v)) {}
  String(unsigned int v) : s_(std::to_string(v)) {}
  String(long v) : s_(std::to_string(v)) {}
  String(unsigned long v) : s_(std::to_string(v)) {}
  String(long long v) : s_(std::to_string(v)) {}
  String(unsigned long long v) : s_(std::to_string(v)) {}
  String(uint8_t v, int base) {
    if (base == HEX) {
      char buf[16];
      std::snprintf(buf, sizeof(buf), "%x", static_cast<unsigned>(v));
      s_ = buf;
    } else {
      s_ = std::to_string(static_cast<unsigned>(v));
    }
  }

  const char* c_str() const { return s_.c_str(); }
  size_t length() const { return s_.size(); }
  bool isEmpty() const { return s_.empty(); }
  void reserve(size_t n) { s_.reserve(n); }

  void trim() {
    size_t a = 0;
    while (a < s_.size() && std::isspace(static_cast<unsigned char>(s_[a]))) ++a;
    size_t b = s_.size();
    while (b > a && std::isspace(static_cast<unsigned char>(s_[b - 1]))) --b;
    s_ = s_.substr(a, b - a);
  }

  void toLowerCase() {
    for (char& c : s_) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
  }

  int toInt() const {
    if (s_.empty()) return 0;
    return std::atoi(s_.c_str());
  }

  String substring(size_t beginIndex) const {
    if (beginIndex >= s_.size()) return String("");
    return String(s_.substr(beginIndex));
  }

  String substring(size_t beginIndex, size_t endIndex) const {
    if (beginIndex >= s_.size() || endIndex <= beginIndex) return String("");
    if (endIndex > s_.size()) endIndex = s_.size();
    return String(s_.substr(beginIndex, endIndex - beginIndex));
  }

  bool startsWith(const char* prefix) const {
    if (!prefix) return false;
    size_t n = std::strlen(prefix);
    return s_.size() >= n && s_.compare(0, n, prefix) == 0;
  }

  bool startsWith(const String& prefix) const { return startsWith(prefix.c_str()); }

  int lastIndexOf(char ch) const {
    size_t pos = s_.rfind(ch);
    return (pos == std::string::npos) ? -1 : static_cast<int>(pos);
  }

  char operator[](size_t i) const { return s_[i]; }
  char& operator[](size_t i) { return s_[i]; }

  String& operator+=(const String& rhs) { s_ += rhs.s_; return *this; }
  String& operator+=(const char* rhs) { if (rhs) s_ += rhs; return *this; }
  String& operator+=(char c) { s_.push_back(c); return *this; }

  bool operator==(const String& rhs) const { return s_ == rhs.s_; }
  bool operator==(const char* rhs) const { return s_ == (rhs ? rhs : ""); }
  bool operator!=(const String& rhs) const { return !(*this == rhs); }
  bool operator!=(const char* rhs) const { return !(*this == rhs); }
  bool operator<(const String& rhs) const { return s_ < rhs.s_; }

  const std::string& std_str() const { return s_; }

 private:
  std::string s_;
};

inline String operator+(const String& a, const String& b) { String r = a; r += b; return r; }
inline String operator+(const String& a, const char* b) { String r = a; r += b; return r; }
inline String operator+(const char* a, const String& b) { String r(a); r += b; return r; }

// Deterministic mock clock & hardware state for host unit testing
namespace mock_hw {
inline uint32_t g_millis = 0;
inline int64_t g_epoch_sec = 0;  // 0 = NTP not synced yet
inline uint32_t g_epoch_usec = 0;
inline int g_boot_pin_level = HIGH;
inline uint32_t g_restart_count = 0;
inline uint32_t g_rand_state = 0x12345678u;
inline bool g_psram_found = true;
inline uint8_t g_mac[6] = {0x44, 0x1B, 0xF6, 0xFD, 0xCA, 0x24};

inline void resetClock(uint32_t ms = 0, int64_t epochSec = 0) {
  g_millis = ms;
  g_epoch_sec = epochSec;
  g_epoch_usec = 0;
}

inline void advanceMs(uint32_t deltaMs) {
  g_millis += deltaMs;
  if (g_epoch_sec > 0) {
    uint64_t totalUsec = static_cast<uint64_t>(g_epoch_usec) + static_cast<uint64_t>(deltaMs) * 1000ULL;
    g_epoch_sec += static_cast<int64_t>(totalUsec / 1000000ULL);
    g_epoch_usec = static_cast<uint32_t>(totalUsec % 1000000ULL);
  }
}
}  // namespace mock_hw

inline uint32_t millis() { return mock_hw::g_millis; }
inline void delay(uint32_t ms) { mock_hw::advanceMs(ms); }
inline void pinMode(uint8_t, uint8_t) {}
inline int digitalRead(uint8_t) { return mock_hw::g_boot_pin_level; }
inline bool psramFound() { return mock_hw::g_psram_found; }
inline void* ps_calloc(size_t n, size_t sz) { return std::calloc(n, sz); }

inline long random(long low, long high) {
  if (high <= low) return low;
  mock_hw::g_rand_state = mock_hw::g_rand_state * 1664525u + 1013904223u;
  return low + static_cast<long>(mock_hw::g_rand_state % static_cast<uint32_t>(high - low));
}

inline void configTime(long, int, const char*, const char* = nullptr, const char* = nullptr) {}

inline time_t aquacare_mock_time(time_t* t) {
  time_t v = static_cast<time_t>(mock_hw::g_epoch_sec);
  if (t) *t = v;
  return v;
}

inline int aquacare_mock_gettimeofday(struct timeval* tv, void*) {
  if (tv) {
    tv->tv_sec = static_cast<time_t>(mock_hw::g_epoch_sec);
    tv->tv_usec = static_cast<suseconds_t>(mock_hw::g_epoch_usec);
  }
  return 0;
}

class HardwareSerial {
 public:
  std::deque<char> rxQueue;
  std::string txLog;

  void begin(unsigned long, uint32_t = SERIAL_8N1, int8_t = -1, int8_t = -1) {}
  void setRxBufferSize(size_t) {}
  explicit operator bool() const { return true; }

  int available() const { return static_cast<int>(rxQueue.size()); }
  int read() {
    if (rxQueue.empty()) return -1;
    char c = rxQueue.front();
    rxQueue.pop_front();
    return static_cast<unsigned char>(c);
  }

  void injectRx(const std::string& data) {
    for (char c : data) rxQueue.push_back(c);
  }

  void clearTx() { txLog.clear(); }

  size_t print(const String& s) { txLog += s.std_str(); return s.length(); }
  size_t print(const char* s) { if (s) { txLog += s; return std::strlen(s); } return 0; }
  size_t println() { txLog += "\n"; return 1; }
  size_t println(const String& s) { txLog += s.std_str(); txLog += "\n"; return s.length() + 1; }
  size_t println(const char* s) { size_t n = print(s); txLog += "\n"; return n + 1; }

  int printf(const char* fmt, ...) {
    char buf[1024];
    va_list ap;
    va_start(ap, fmt);
    int n = std::vsnprintf(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    if (n > 0) {
      size_t len = static_cast<size_t>(n) < sizeof(buf) ? static_cast<size_t>(n) : sizeof(buf) - 1;
      txLog.append(buf, len);
    }
    return n;
  }
};

inline HardwareSerial Serial;
inline HardwareSerial Serial1;

class EspClass {
 public:
  const char* getChipModel() const { return "ESP32-S3"; }
  int getChipRevision() const { return 2; }
  uint32_t getFlashChipSize() const { return 16u * 1024u * 1024u; }
  uint32_t getPsramSize() const { return 8u * 1024u * 1024u; }
  uint32_t getFreeHeap() const { return 245760u; }
  void restart() { mock_hw::g_restart_count++; }
};

inline EspClass ESP;

// Redirect POSIX time/gettimeofday inside firmware TU to deterministic mock clock
#define time aquacare_mock_time
#define gettimeofday aquacare_mock_gettimeofday
