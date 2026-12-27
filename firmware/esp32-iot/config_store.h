#pragma once

#include <Arduino.h>
#include "protocol_contract.h"

namespace aquacare {

struct DeviceConfig {
  String wifiSsid;
  String wifiPass;
  String mqttHost;
  uint16_t mqttPort;
  String mqttUser;  // Trống = dùng MAC (NFR-SEC-001)
  String mqttPass;
  TlsMode tlsMode;
  String caCertPem;
  DataMode dataMode;
  uint16_t telemetryIntervalSec;
  uint16_t heartbeatIntervalSec;
  uint8_t adcMask;
};

class ConfigStore {
 public:
  bool begin();
  void load(DeviceConfig& cfg);
  bool save(const DeviceConfig& cfg);
  bool reset();

  uint64_t loadSeq();
  void saveSeq(uint64_t seq);

  // Mật khẩu trang cài đặt, sinh ngẫu nhiên một lần cho mỗi bo và không mất khi reset cấu hình
  String loadOrCreatePortalPass();

  static void setDefaults(DeviceConfig& cfg);

 private:
  static constexpr const char* kNamespace = "aquacare";
  static constexpr const char* kSystemNamespace = "aquacare-sys";
};

}  // namespace aquacare
