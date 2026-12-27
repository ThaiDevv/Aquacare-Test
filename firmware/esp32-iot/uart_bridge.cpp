#include "uart_bridge.h"
#include "protocol_contract.h"

namespace aquacare {

namespace {

bool parseHex16(const char* s, uint16_t& out) {
  if (!s) return false;
  uint16_t val = 0;
  for (int i = 0; i < 4; ++i) {
    char c = s[i];
    uint8_t nib = 0;
    if (c >= '0' && c <= '9') nib = static_cast<uint8_t>(c - '0');
    else if (c >= 'A' && c <= 'F') nib = static_cast<uint8_t>(c - 'A' + 10);
    else if (c >= 'a' && c <= 'f') nib = static_cast<uint8_t>(c - 'a' + 10);
    else return false;
    val = static_cast<uint16_t>((val << 4) | nib);
  }
  out = val;
  return true;
}

}  // namespace

void UartBridge::begin(uint8_t rxPin, uint8_t txPin, uint32_t baud) {
  serial_ = &Serial1;
  rxBuf_.reserve(512);
  serial_->setRxBufferSize(2048);
  serial_->begin(baud, SERIAL_8N1, rxPin, txPin);
}

void UartBridge::poll() {
  if (!serial_) return;

  while (serial_->available() > 0) {
    int ch = serial_->read();
    if (ch < 0) break;
    char c = static_cast<char>(ch);

    if (c == '\r') continue;

    if (c == '\n') {
      if (!overflowed_ && rxBuf_.length() > 0) {
        processLine(rxBuf_);
      }
      rxBuf_ = "";
      overflowed_ = false;
      continue;
    }

    if (overflowed_) continue;

    if (rxBuf_.length() >= kMaxLineLen) {
      overflowed_ = true;
      stats_.rxOverflows++;
      rxBuf_ = "";
      continue;
    }

    rxBuf_ += c;
  }
}

void UartBridge::processLine(String& line) {
  line.trim();
  if (line.isEmpty()) return;

  String payload;
  // Check optional "*XXXX" CRC-16/CCITT-FALSE trailer
  int starIdx = line.lastIndexOf('*');
  if (starIdx > 0 && static_cast<size_t>(line.length() - starIdx) == 5) {
    uint16_t expectedCrc = 0;
    if (parseHex16(line.c_str() + starIdx + 1, expectedCrc)) {
      payload = line.substring(0, starIdx);
      uint16_t actualCrc = crc16Ccitt(
          reinterpret_cast<const uint8_t*>(payload.c_str()), payload.length());
      if (actualCrc != expectedCrc) {
        stats_.rxCrcErrors++;
        return;
      }
    } else {
      // Not a 4-hex trailer; fall back to raw JSON if it starts with '{'
      payload = line;
    }
  } else {
    payload = line;
  }

  if (!payload.startsWith("{")) {
    return;
  }

  stats_.rxFrames++;
  stats_.lastRxMs = millis();
  if (callback_) {
    callback_(payload);
  }
}

bool UartBridge::sendJson(const String& jsonPayload) {
  if (!serial_ || jsonPayload.isEmpty()) return false;
  uint16_t crc = crc16Ccitt(
      reinterpret_cast<const uint8_t*>(jsonPayload.c_str()), jsonPayload.length());
  char trailer[8];
  snprintf(trailer, sizeof(trailer), "*%04X\n", crc);
  serial_->print(jsonPayload);
  serial_->print(trailer);
  stats_.txFrames++;
  return true;
}

}  // namespace aquacare
