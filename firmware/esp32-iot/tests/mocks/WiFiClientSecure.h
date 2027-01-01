#pragma once

#include <cstring>
#include <string>
#include "WiFiClient.h"

class WiFiClientSecure : public WiFiClient {
 public:
  bool insecureFlag = false;
  std::string caCert;
  uint32_t handshakeTimeoutSec = 0;
  std::string mockTlsError;
  int setInsecureCalls = 0;
  int setCaCertCalls = 0;
  int stopCalls = 0;

  void reset() {
    insecureFlag = false;
    caCert.clear();
    handshakeTimeoutSec = 0;
    mockTlsError.clear();
    setInsecureCalls = 0;
    setCaCertCalls = 0;
    stopCalls = 0;
  }

  void stop() override { stopCalls++; }
  void setHandshakeTimeout(uint32_t sec) { handshakeTimeoutSec = sec; }
  void setInsecure() {
    insecureFlag = true;
    setInsecureCalls++;
  }
  void setCACert(const char* rootCA) {
    insecureFlag = false;
    caCert = rootCA ? rootCA : "";
    setCaCertCalls++;
  }
  int lastError(char* buf, size_t size) const {
    if (!buf || size == 0) return 0;
    if (mockTlsError.empty()) {
      buf[0] = '\0';
      return 0;
    }
    std::strncpy(buf, mockTlsError.c_str(), size - 1);
    buf[size - 1] = '\0';
    return -1;
  }
};
