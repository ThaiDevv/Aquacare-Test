#pragma once

#include <cstdint>
#include "WiFi.h"

enum class DNSReplyCode {
  NoError = 0
};

class DNSServer {
 public:
  bool started = false;
  void setErrorReplyCode(DNSReplyCode) {}
  bool start(uint16_t, const String&, const IPAddress&) { started = true; return true; }
  void stop() { started = false; }
  void processNextRequest() {}
};
