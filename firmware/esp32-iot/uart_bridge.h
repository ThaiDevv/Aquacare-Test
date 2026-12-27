#pragma once

#include <Arduino.h>
#include <functional>

namespace aquacare {

struct UartStats {
  uint32_t rxFrames = 0;
  uint32_t rxCrcErrors = 0;
  uint32_t rxOverflows = 0;
  uint32_t txFrames = 0;
  uint32_t lastRxMs = 0;
};

// Line-delimited JSON frame bridge over UART1 (GPIO18 RX / GPIO17 TX) for STM32F411CEU6.
// Wire format:
//   TX (ESP32 -> STM32): <json>*<4HEX_CRC16>\n
//   RX (STM32 -> ESP32): <json>*<4HEX_CRC16>\n  OR  <json>\n (plain JSON accepted for bring-up)
class UartBridge {
 public:
  using FrameCallback = std::function<void(const String& jsonPayload)>;

  void begin(uint8_t rxPin, uint8_t txPin, uint32_t baud);
  void onFrame(FrameCallback cb) { callback_ = cb; }
  void poll();
  bool sendJson(const String& jsonPayload);

  const UartStats& stats() const { return stats_; }

 private:
  static constexpr size_t kMaxLineLen = 2048;

  HardwareSerial* serial_ = nullptr;
  FrameCallback callback_ = nullptr;
  String rxBuf_;
  bool overflowed_ = false;
  UartStats stats_;

  void processLine(String& line);
};

}  // namespace aquacare
