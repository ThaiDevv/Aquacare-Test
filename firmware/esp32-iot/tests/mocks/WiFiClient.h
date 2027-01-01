#pragma once

#include "WiFi.h"

class WiFiClient {
 public:
  IPAddress mockRemoteIp{192, 168, 1, 100};
  IPAddress remoteIP() const { return mockRemoteIp; }
  virtual void stop() {}
  virtual ~WiFiClient() = default;
};
