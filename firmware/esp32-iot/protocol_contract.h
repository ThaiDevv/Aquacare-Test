#pragma once

#include <Arduino.h>

namespace aquacare {

// Firmware identification (matches MqttHeartbeat.fwVersion, max 64 chars)
constexpr const char* FW_VERSION = "esp32-0.1.0";
constexpr const char* BOARD_MODEL = "ESP32-S3-N16R8";

// Hardware pinout matching hardware/pinout.md (OOP-10, Rev 0.4)
// Reserved/forbidden pins on ESP32-S3-N16R8:
//   GPIO33-37 (Octal PSRAM / Flash), GPIO19-20 (USB CDC/JTAG),
//   GPIO43-44 (UART0), GPIO3/45/46 (strapping).
constexpr uint8_t PIN_UART_STM_RX = 18;  // J22.11 UART_ESP_RX <- STM32 PA9 via R16 (1k)
constexpr uint8_t PIN_UART_STM_TX = 17;  // J22.10 UART_ESP_TX -> STM32 PA10 via R17 (1k)
constexpr uint32_t UART_STM_BAUD = 115200;

constexpr uint8_t PIN_BOOT_BTN = 0;         // GPIO0 BOOT button (active LOW)
constexpr uint8_t PIN_STATUS_RGB_LED = 48;  // Onboard WS2812 RGB LED on ESP32-S3-DevKit N16R8

// Defaults aligned with repo (.env.example, infra/mosquitto/mosquitto.conf, contracts/asyncapi.yaml)
constexpr const char* DEFAULT_MQTT_HOST = "192.168.58.26";
constexpr uint16_t DEFAULT_MQTT_PORT = 8883;

constexpr uint16_t DEFAULT_TELEMETRY_INTERVAL_SEC = 5;
constexpr uint16_t DEFAULT_HEARTBEAT_INTERVAL_SEC = 20;
constexpr uint16_t MIN_HEARTBEAT_INTERVAL_SEC = 15;
constexpr uint16_t MAX_HEARTBEAT_INTERVAL_SEC = 30;

// Sensor channel bitmask for SET_MASK (contracts/asyncapi.yaml MqttSetMask)
constexpr uint8_t MASK_PH    = 0x01;  // bit0
constexpr uint8_t MASK_TDS   = 0x02;  // bit1
constexpr uint8_t MASK_TEMP  = 0x04;  // bit2
constexpr uint8_t MASK_LEVEL = 0x08;  // bit3
constexpr uint8_t MASK_ALL   = 0x0F;

// Allowed safety minterm masks (FR-DEV-004, contracts/asyncapi.yaml MqttSafetyParams)
inline bool isValidSafetyMintermMask(uint32_t mask) {
  return mask == 0x80000000UL ||  // 2147483648 (FULL)
         mask == 0x80008000UL ||  // 2147516416 (NO_TEMP)
         mask == 0x80800000UL ||  // 2155872256 (NO_PH)
         mask == 0x80808080UL;    // 2155905152 (NO_TEMP_NO_PH)
}

enum class TlsMode : uint8_t {
  Off = 0,       // Plain TCP (e.g. port 1883)
  Insecure = 1,  // TLS 1.2+ không kiểm chứng chỉ, chỉ để chẩn đoán, phải tự chọn
  VerifyCA = 2   // Mặc định: TLS 1.2+, kiểm CA và SAN bằng PEM lưu trong NVS
};

enum class DataMode : uint8_t {
  Uart = 0,  // Heartbeat + STM32 UART bridge (GPIO17/18)
  Sim = 1    // Heartbeat + simulated telemetry (matches tools/node-simulator/simulator.py)
};

inline const char* tlsModeToStr(TlsMode m) {
  switch (m) {
    case TlsMode::Off: return "off";
    case TlsMode::Insecure: return "insecure";
    case TlsMode::VerifyCA: return "ca";
  }
  return "ca";
}

inline bool parseTlsMode(const String& s, TlsMode& out) {
  String v = s;
  v.trim();
  v.toLowerCase();
  if (v == "off" || v == "none" || v == "0" || v == "false") {
    out = TlsMode::Off;
    return true;
  }
  if (v == "insecure" || v == "skip" || v == "1") {
    out = TlsMode::Insecure;
    return true;
  }
  if (v == "ca" || v == "verify" || v == "strict" || v == "2") {
    out = TlsMode::VerifyCA;
    return true;
  }
  return false;
}

inline const char* dataModeToStr(DataMode m) {
  return (m == DataMode::Sim) ? "sim" : "uart";
}

inline bool parseDataMode(const String& s, DataMode& out) {
  String v = s;
  v.trim();
  v.toLowerCase();
  if (v == "uart" || v == "stm32" || v == "0") {
    out = DataMode::Uart;
    return true;
  }
  if (v == "sim" || v == "test" || v == "1") {
    out = DataMode::Sim;
    return true;
  }
  return false;
}

// CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF) for STM32 <-> ESP32 UART frames (HW-006)
inline uint16_t crc16Ccitt(const uint8_t* data, size_t len) {
  uint16_t crc = 0xFFFF;
  for (size_t i = 0; i < len; ++i) {
    crc ^= static_cast<uint16_t>(data[i]) << 8;
    for (int bit = 0; bit < 8; ++bit) {
      if (crc & 0x8000) {
        crc = static_cast<uint16_t>((crc << 1) ^ 0x1021);
      } else {
        crc <<= 1;
      }
    }
  }
  return crc;
}

// MQTT topic builders (MAC is 12 uppercase hex chars without colons, e.g. 441BF6FDCA24)
inline String topicTelemetry(const String& compactMac) {
  return "aquacare/nodes/" + compactMac + "/telemetry";
}

inline String topicHeartbeat(const String& compactMac) {
  return "aquacare/nodes/" + compactMac + "/heartbeat";
}

inline String topicOfflineSync(const String& compactMac) {
  return "aquacare/nodes/" + compactMac + "/offline-sync";
}

inline String topicCommands(const String& compactMac) {
  return "aquacare/nodes/" + compactMac + "/commands";
}

inline String topicAck(const String& compactMac) {
  return "aquacare/nodes/" + compactMac + "/ack";
}

}  // namespace aquacare
