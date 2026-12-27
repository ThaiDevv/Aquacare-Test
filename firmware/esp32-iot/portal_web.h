#pragma once

#include <Arduino.h>
#include <DNSServer.h>
#include <WebServer.h>
#include <functional>
#include "config_store.h"
#include "uart_bridge.h"

namespace aquacare {

struct RuntimeStatus {
  String macCompact;
  String macColon;
  String apSsid;
  String portalPass;  // Chỉ in ra Serial, không trả qua HTTP
  bool apActive = false;
  String apIp;
  bool wifiConnected = false;
  String wifiIp;
  int32_t rssi = 0;
  bool mqttConnected = false;
  int mqttLastError = 0;
  int mqttReturnCode = 0;
  String mqttLastDetail;
  bool ntpSynced = false;
  String isoTime;
  uint64_t uptimeSec = 0;
  uint64_t nextSeq = 0;
  uint32_t offlineBuffered = 0;
  uint32_t offlineCapacity = 0;
  bool offlineOverflowed = false;
  uint32_t txTelemetryCount = 0;
  uint32_t txHeartbeatCount = 0;
  uint32_t rxCommandCount = 0;
  uint8_t relayBitmap = 0;
  UartStats uart;
};

class PortalWeb {
 public:
  using StatusProvider = std::function<RuntimeStatus()>;
  using ConfigSaveCallback = std::function<bool(const DeviceConfig& newCfg)>;
  using ActionCallback = std::function<void()>;

  void begin(const String& apSsid,
             const String& portalPass,
             DeviceConfig* cfg,
             StatusProvider statusFn,
             ConfigSaveCallback onSave,
             ActionCallback onReset,
             ActionCallback onReboot);

  void startAp();
  void stopAp();
  void ensureServerStarted();
  bool isApActive() const { return apActive_; }
  String apSsid() const { return apSsid_; }
  String apIp() const;
  uint32_t lastActivityMs() const { return lastActivityMs_; }

  void poll();

 private:
  WebServer server_{80};
  DNSServer dns_;
  String apSsid_;
  String portalPass_;
  uint32_t lastActivityMs_ = 0;
  bool serverStarted_ = false;
  bool apActive_ = false;
  DeviceConfig* cfg_ = nullptr;
  StatusProvider statusFn_;
  ConfigSaveCallback onSave_;
  ActionCallback onReset_;
  ActionCallback onReboot_;

  void setupRoutes();
  bool isFromSoftAp();
  bool authorize();
  void handleRoot();
  void handleApiStatus();
  void handleSave();
  void handleReset();
  void handleReboot();
  void handleCaptiveRedirect();
  void handleNotFound();
  void sendNoCacheHeaders();
  void sendActionPage(int httpCode,
                      const char* variant,
                      const char* badgeLabel,
                      const char* title,
                      const String& message,
                      const String& detailHtml,
                      int refreshSec);

  static String htmlEscape(const String& in);
};

}  // namespace aquacare
