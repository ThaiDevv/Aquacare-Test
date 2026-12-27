#include <Arduino.h>
#include <ArduinoJson.h>
#include <MQTT.h>
#include <WiFi.h>
#include <WiFiClient.h>
#include <WiFiClientSecure.h>
#include <esp_mac.h>
#include <esp_timer.h>
#include <math.h>
#include <sys/time.h>
#include <time.h>

#include "config_store.h"
#include "portal_web.h"
#include "protocol_contract.h"
#include "serial_cli.h"
#include "uart_bridge.h"

using namespace aquacare;

namespace {

// Offline PSRAM ring buffer for telemetry when WiFi/MQTT is unavailable
constexpr size_t kOfflineRingCapacity = 512;
constexpr size_t kOfflineBatchSize = 5;
constexpr uint32_t kPendingCmdTimeoutMs = 2500;
constexpr uint32_t kWifiApFallbackMs = 30000;
constexpr const char* kMissingCaDetail = "TLS=ca nhưng chưa có CA PEM, chưa kết nối";
constexpr uint32_t kBootBtnHoldMs = 3000;
constexpr uint32_t kApIdleCloseMs = 180000;  // Đóng SoftAP khi đã có WiFi và 3 phút không ai dùng trang cài đặt
constexpr uint32_t kMqttMaxBackoffMs = 30000;
constexpr int64_t kNtpValidEpoch = 1700000000LL;      // 2023-11-14 UTC

struct OfflineRecord {
  uint64_t seq;
  char recordedAt[32];
  char readingsJson[192];
};

struct PendingUartCmd {
  bool active = false;
  String commandId;
  uint32_t sentAtMs = 0;
};

struct SimChannelState {
  double ph = 7.20;
  double tds = 350.0;
  double temp = 28.0;
  double level = 80.0;
};

ConfigStore gStore;
DeviceConfig gCfg;
UartBridge gUart;
PortalWeb gPortal;
SerialCli gCli;

WiFiClient gPlainNet;
WiFiClientSecure gTlsNet;
MQTTClient gMqtt(4096, 4096);

String gMacCompact;
String gMacColon;
String gApSsid;
String gPortalPass;

bool gNtpConfigured = false;
uint64_t gNextSeq = 1;
uint32_t gLastSeqSaveCount = 0;

OfflineRecord* gOfflineRing = nullptr;
size_t gRingHead = 0;
size_t gRingCount = 0;
bool gRingOverflowed = false;

String gSeenCmdIds[32];
size_t gSeenCmdPos = 0;
PendingUartCmd gPendingCmd;

SimChannelState gSimState;
uint8_t gRelayBitmap = 0;

uint32_t gLastWifiAttemptMs = 0;
uint32_t gWifiDisconnectedSinceMs = 0;
uint32_t gWifiConnectedSinceMs = 0;
bool gWifiWasConnected = false;

uint32_t gLastMqttAttemptMs = 0;
uint32_t gMqttBackoffMs = 2000;
bool gMqttAuthFailed = false;
String gMqttLastDetail = "idle";

uint32_t gLastHeartbeatMs = 0;
uint32_t gLastSimMs = 0;
uint32_t gLastOfflineFlushMs = 0;

uint32_t gTxTelemetryCount = 0;
uint32_t gTxHeartbeatCount = 0;
uint32_t gRxCommandCount = 0;

uint32_t gBootBtnDownSinceMs = 0;
bool gBootBtnHandled = false;
uint32_t gLastLedUpdateMs = 0;

bool gPendingMqttReconfig = false;
bool gPendingWifiReconnect = false;
uint32_t gPendingReconfigAtMs = 0;
bool gPendingReset = false;
bool gPendingReboot = false;
uint32_t gPendingActionAtMs = 0;

uint64_t uptimeSeconds() {
  return static_cast<uint64_t>(esp_timer_get_time() / 1000000ULL);
}

bool isNtpSynced() {
  return static_cast<int64_t>(time(nullptr)) >= kNtpValidEpoch;
}

String formatIsoUtcNow() {
  struct timeval tv;
  gettimeofday(&tv, nullptr);

  time_t sec = tv.tv_sec;
  uint32_t ms = static_cast<uint32_t>(tv.tv_usec / 1000);

  struct tm tmUtc;
  gmtime_r(&sec, &tmUtc);
  char buf[32];
  snprintf(buf, sizeof(buf), "%04d-%02d-%02dT%02d:%02d:%02d.%03luZ",
           tmUtc.tm_year + 1900,
           tmUtc.tm_mon + 1,
           tmUtc.tm_mday,
           tmUtc.tm_hour,
           tmUtc.tm_min,
           tmUtc.tm_sec,
           static_cast<unsigned long>(ms));
  return String(buf);
}

uint64_t allocateSeq() {
  if (isNtpSynced()) {
    uint64_t nowSec = static_cast<uint64_t>(time(nullptr));
    if (nowSec > gNextSeq) {
      gNextSeq = nowSec;
    }
  }
  uint64_t seq = gNextSeq++;
  // Persist seq cleanly to prevent duplicate idempotency keys across reboots
  gLastSeqSaveCount++;
  if (gLastSeqSaveCount >= 1) {
    gStore.saveSeq(gNextSeq);
    gLastSeqSaveCount = 0;
  }
  return seq;
}

void initMacIdentity() {
  uint8_t mac[6] = {0};
  esp_read_mac(mac, ESP_MAC_WIFI_STA);

  char compact[13];
  snprintf(compact, sizeof(compact), "%02X%02X%02X%02X%02X%02X",
           mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
  gMacCompact = compact;

  char colon[18];
  snprintf(colon, sizeof(colon), "%02X:%02X:%02X:%02X:%02X:%02X",
           mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
  gMacColon = colon;

  gApSsid = "AquaCare-Setup-" + gMacCompact.substring(8);
}

void initOfflineRing() {
  if (psramFound()) {
    gOfflineRing = static_cast<OfflineRecord*>(ps_calloc(kOfflineRingCapacity, sizeof(OfflineRecord)));
  }
  if (!gOfflineRing) {
    gOfflineRing = static_cast<OfflineRecord*>(calloc(kOfflineRingCapacity, sizeof(OfflineRecord)));
  }
}

void pushOfflineRecord(uint64_t seq, const String& recordedAt, const String& readingsJson) {
  if (!gOfflineRing) return;
  size_t writeIdx;
  if (gRingCount < kOfflineRingCapacity) {
    writeIdx = (gRingHead + gRingCount) % kOfflineRingCapacity;
    gRingCount++;
  } else {
    writeIdx = gRingHead;
    gRingHead = (gRingHead + 1) % kOfflineRingCapacity;
    gRingOverflowed = true;
  }
  gOfflineRing[writeIdx].seq = seq;
  strlcpy(gOfflineRing[writeIdx].recordedAt, recordedAt.c_str(), sizeof(gOfflineRing[writeIdx].recordedAt));
  strlcpy(gOfflineRing[writeIdx].readingsJson, readingsJson.c_str(), sizeof(gOfflineRing[writeIdx].readingsJson));
}

bool isDuplicateCommand(const String& cmdId) {
  for (size_t i = 0; i < 32; ++i) {
    if (gSeenCmdIds[i] == cmdId) return true;
  }
  return false;
}

void recordSeenCommand(const String& cmdId) {
  gSeenCmdIds[gSeenCmdPos] = cmdId;
  gSeenCmdPos = (gSeenCmdPos + 1) % 32;
}

bool publishAck(const String& commandId,
                const char* status,
                int pulsesDone = -1,
                int localMinterm = -1,
                const char* detail = nullptr) {
  JsonDocument doc;
  doc["commandId"] = commandId;
  doc["status"] = status;
  if (pulsesDone >= 0) doc["pulsesDone"] = pulsesDone;
  if (localMinterm >= 0) doc["localMinterm"] = localMinterm;
  if (detail && detail[0] != '\0') doc["detail"] = detail;

  String out;
  serializeJson(doc, out);

  if (!gMqtt.connected()) {
    Serial.printf("[MQTT] Drop ACK (offline): %s\n", out.c_str());
    return false;
  }
  bool ok = gMqtt.publish(topicAck(gMacCompact), out, false, 1);
  Serial.printf("[MQTT] ACK %s -> %s (%s)\n", commandId.c_str(), status, ok ? "ok" : "fail");
  return ok;
}

bool publishOrBufferTelemetry(uint64_t seq,
                              const String& recordedAt,
                              JsonObjectConst readings,
                              JsonObjectConst faults = JsonObjectConst()) {
  if (readings.isNull() || readings.size() == 0) {
    return false;
  }

  JsonDocument doc;
  doc["seq"] = seq;
  doc["recordedAt"] = recordedAt;
  JsonObject dstReadings = doc["readings"].to<JsonObject>();

  size_t validCount = 0;
  for (JsonPairConst kv : readings) {
    const char* key = kv.key().c_str();
    double val = kv.value().as<double>();
    if (!isfinite(val)) continue;

    if (strcmp(key, "PH") == 0 && (gCfg.adcMask & MASK_PH)) {
      dstReadings["PH"] = val;
      validCount++;
    } else if (strcmp(key, "TDS") == 0 && (gCfg.adcMask & MASK_TDS)) {
      dstReadings["TDS"] = val;
      validCount++;
    } else if (strcmp(key, "TEMP") == 0 && (gCfg.adcMask & MASK_TEMP)) {
      dstReadings["TEMP"] = val;
      validCount++;
    } else if (strcmp(key, "LEVEL") == 0 && (gCfg.adcMask & MASK_LEVEL)) {
      dstReadings["LEVEL"] = val;
      validCount++;
    }
  }

  if (validCount == 0) {
    return false;
  }

  if (!faults.isNull() && faults.size() > 0) {
    JsonObject dstFaults = doc["faults"].to<JsonObject>();
    for (JsonPairConst kv : faults) {
      if (kv.value().is<const char*>()) {
        dstFaults[kv.key()] = kv.value().as<const char*>();
      }
    }
  }

  String readingsOnly;
  serializeJson(dstReadings, readingsOnly);

  if (!gMqtt.connected()) {
    pushOfflineRecord(seq, recordedAt, readingsOnly);
    Serial.printf("[BUF] Offline telemetry buffered seq=%llu (count=%u)\n",
                  static_cast<unsigned long long>(seq),
                  static_cast<unsigned>(gRingCount));
    return false;
  }

  String payload;
  serializeJson(doc, payload);
  bool ok = gMqtt.publish(topicTelemetry(gMacCompact), payload, false, 1);
  if (ok) {
    gTxTelemetryCount++;
    Serial.printf("[MQTT] TX telemetry seq=%llu %s\n",
                  static_cast<unsigned long long>(seq),
                  readingsOnly.c_str());
  } else {
    pushOfflineRecord(seq, recordedAt, readingsOnly);
    Serial.printf("[MQTT] TX telemetry failed (err=%d), buffered seq=%llu\n",
                  static_cast<int>(gMqtt.lastError()),
                  static_cast<unsigned long long>(seq));
  }
  return ok;
}

void publishHeartbeat() {
  if (!gMqtt.connected()) return;

  JsonDocument doc;
  doc["uptimeSec"] = uptimeSeconds();
  doc["fwVersion"] = FW_VERSION;
  if (WiFi.status() == WL_CONNECTED) {
    doc["rssi"] = WiFi.RSSI();
  }

  String payload;
  serializeJson(doc, payload);
  bool ok = gMqtt.publish(topicHeartbeat(gMacCompact), payload, false, 0);
  if (ok) {
    gTxHeartbeatCount++;
    Serial.printf("[MQTT] TX heartbeat %s\n", payload.c_str());
  } else {
    Serial.printf("[MQTT] TX heartbeat failed (err=%d)\n", static_cast<int>(gMqtt.lastError()));
  }
}

void flushOfflineBatch() {
  if (!gMqtt.connected() || !gOfflineRing || gRingCount == 0) return;

  size_t take = (gRingCount < kOfflineBatchSize) ? gRingCount : kOfflineBatchSize;
  uint64_t firstSeq = gOfflineRing[gRingHead].seq;

  JsonDocument doc;
  doc["batchId"] = gMacCompact + "-" + String(static_cast<unsigned long long>(firstSeq)) + "-" + String(take);
  doc["overflowed"] = gRingOverflowed;
  JsonArray recs = doc["records"].to<JsonArray>();

  for (size_t i = 0; i < take; ++i) {
    const OfflineRecord& item = gOfflineRing[(gRingHead + i) % kOfflineRingCapacity];
    JsonObject r = recs.add<JsonObject>();
    r["seq"] = item.seq;
    r["recordedAt"] = item.recordedAt;

    JsonDocument rDoc;
    if (deserializeJson(rDoc, item.readingsJson) == DeserializationError::Ok && rDoc.is<JsonObject>()) {
      r["readings"].set(rDoc.as<JsonObjectConst>());
    }
  }

  String payload;
  serializeJson(doc, payload);
  if (gMqtt.publish(topicOfflineSync(gMacCompact), payload, false, 1)) {
    gRingHead = (gRingHead + take) % kOfflineRingCapacity;
    gRingCount -= take;
    if (gRingCount == 0) gRingOverflowed = false;
    Serial.printf("[MQTT] Flushed %u offline records (remaining=%u)\n",
                  static_cast<unsigned>(take),
                  static_cast<unsigned>(gRingCount));
  }
}

double stepSimValue(double cur, double base, double step, double low, double high, int decimals) {
  double delta = (static_cast<double>(random(-1000, 1001)) / 1000.0) * step;
  double next = cur + delta + (base - cur) * 0.1;
  if (next < low) next = low;
  if (next > high) next = high;
  double scale = pow(10.0, decimals);
  return round(next * scale) / scale;
}

void generateAndSendSimTelemetry() {
  if (!isNtpSynced()) {
    Serial.println(F("[SIM] Chưa có giờ NTP, chưa gửi số đo."));
    return;
  }
  if (gCfg.adcMask == 0) {
    Serial.println(F("[SIM] All channels disabled (adcMask=0x0); skipping telemetry."));
    return;
  }

  gSimState.ph = stepSimValue(gSimState.ph, 7.20, 0.05, 0.0, 14.0, 2);
  gSimState.tds = stepSimValue(gSimState.tds, 350.0, 5.0, 0.0, 2000.0, 0);
  gSimState.temp = stepSimValue(gSimState.temp, 28.0, 0.1, 0.0, 50.0, 1);
  gSimState.level = stepSimValue(gSimState.level, 80.0, 0.5, 0.0, 100.0, 1);

  JsonDocument doc;
  JsonObject readings = doc.to<JsonObject>();
  if (gCfg.adcMask & MASK_PH) readings["PH"] = gSimState.ph;
  if (gCfg.adcMask & MASK_TDS) readings["TDS"] = gSimState.tds;
  if (gCfg.adcMask & MASK_TEMP) readings["TEMP"] = gSimState.temp;
  if (gCfg.adcMask & MASK_LEVEL) readings["LEVEL"] = gSimState.level;

  publishOrBufferTelemetry(allocateSeq(), formatIsoUtcNow(), readings);
}

void handleMqttCommand(String& topic, String& payload) {
  (void)topic;
  gRxCommandCount++;
  Serial.printf("[MQTT] RX command: %s\n", payload.c_str());

  JsonDocument doc;
  DeserializationError err = deserializeJson(doc, payload);
  if (err || !doc.is<JsonObject>()) {
    Serial.printf("[MQTT] Invalid command JSON: %s\n", err.c_str());
    return;
  }

  const char* cmd = doc["cmd"] | "";
  const char* commandId = doc["commandId"] | "";
  if (cmd[0] == '\0' || commandId[0] == '\0') {
    Serial.println(F("[MQTT] Command missing cmd or commandId."));
    return;
  }

  String cmdIdStr(commandId);
  if (isDuplicateCommand(cmdIdStr)) {
    publishAck(cmdIdStr, "DUPLICATE");
    return;
  }
  recordSeenCommand(cmdIdStr);

  // Validate SET_SAFETY_PARAMS invariant (FR-DEV-004) before forwarding anywhere
  if (strcmp(cmd, "SET_SAFETY_PARAMS") == 0) {
    if (!doc["allowedMintermMask"].is<uint32_t>() ||
        !isValidSafetyMintermMask(doc["allowedMintermMask"].as<uint32_t>())) {
      publishAck(cmdIdStr, "REJECTED_LOCAL", -1, -1, "invalid allowedMintermMask");
      return;
    }
  }

  if (strcmp(cmd, "SET_MASK") == 0) {
    if (!doc["adcMask"].is<int>()) {
      publishAck(cmdIdStr, "REJECTED_LOCAL", -1, -1, "missing adcMask");
      return;
    }
    int mask = doc["adcMask"].as<int>();
    if (mask < 0 || mask > 15) {
      publishAck(cmdIdStr, "REJECTED_LOCAL", -1, -1, "adcMask out of range 0..15");
      return;
    }
    gCfg.adcMask = static_cast<uint8_t>(mask);
    gStore.save(gCfg);
  }

  if (strcmp(cmd, "OTA") == 0) {
    const char* sha = doc["sha256"] | "";
    if (strlen(sha) != 64) {
      publishAck(cmdIdStr, "REJECTED_LOCAL", -1, -1, "invalid sha256");
      return;
    }
    publishAck(cmdIdStr, "REJECTED_LOCAL", -1, -1, "OTA pull not enabled in esp32-0.1.0");
    return;
  }

  if (gCfg.dataMode == DataMode::Sim) {
    if (strcmp(cmd, "RELAY") == 0) {
      const char* relay = doc["relay"] | "";
      bool on = doc["on"] | false;
      if (strcmp(relay, "PUMP") == 0) {
        if (on) gRelayBitmap |= 0x01;
        else gRelayBitmap &= ~0x01;
      } else if (strcmp(relay, "AERATOR") == 0) {
        if (on) gRelayBitmap |= 0x02;
        else gRelayBitmap &= ~0x02;
      } else {
        publishAck(cmdIdStr, "REJECTED_LOCAL", -1, -1, "unknown relay");
        return;
      }
      publishAck(cmdIdStr, "APPLIED");
      return;
    }
    if (strcmp(cmd, "FEEDER") == 0) {
      int pulseMs = doc["pulseMs"] | 0;
      int count = doc["count"] | 0;
      if (pulseMs <= 0 || count <= 0) {
        publishAck(cmdIdStr, "REJECTED_LOCAL", 0, -1, "invalid pulseMs/count");
        return;
      }
      publishAck(cmdIdStr, "APPLIED", count, 31, "simulated");
      return;
    }
    publishAck(cmdIdStr, "APPLIED");
    return;
  }

  // UART mode: forward command JSON with CRC-16 to STM32F411CEU6 on GPIO17/18
  gUart.sendJson(payload);
  gPendingCmd.active = true;
  gPendingCmd.commandId = cmdIdStr;
  gPendingCmd.sentAtMs = millis();
}

void handleUartFrameFromStm32(const String& jsonPayload) {
  Serial.printf("[UART1] RX STM32: %s\n", jsonPayload.c_str());

  JsonDocument doc;
  DeserializationError err = deserializeJson(doc, jsonPayload);
  if (err || !doc.is<JsonObject>()) {
    Serial.printf("[UART1] Invalid JSON from STM32: %s\n", err.c_str());
    return;
  }

  // Case 1: ACK frame from STM32
  if (doc["commandId"].is<const char*>() && doc["status"].is<const char*>()) {
    String cmdId = doc["commandId"].as<const char*>();
    const char* status = doc["status"].as<const char*>();
    int pulses = doc["pulsesDone"].is<int>() ? doc["pulsesDone"].as<int>() : -1;
    int minterm = doc["localMinterm"].is<int>() ? doc["localMinterm"].as<int>() : -1;
    const char* detail = doc["detail"].is<const char*>() ? doc["detail"].as<const char*>() : nullptr;

    if (gPendingCmd.active && gPendingCmd.commandId == cmdId) {
      gPendingCmd.active = false;
    }
    publishAck(cmdId, status, pulses, minterm, detail);
    return;
  }

  // Case 2: Telemetry frame from STM32
  if (doc["readings"].is<JsonObject>()) {
    if (!isNtpSynced() && !doc["recordedAt"].is<const char*>()) {
      Serial.println(F("[UART1] Chưa có giờ NTP, bỏ số đo không có recordedAt."));
      return;
    }
    uint64_t seq = doc["seq"].is<uint64_t>() ? doc["seq"].as<uint64_t>() : allocateSeq();
    String recAt = doc["recordedAt"].is<const char*>()
                       ? String(doc["recordedAt"].as<const char*>())
                       : formatIsoUtcNow();
    JsonObjectConst faults = doc["faults"].is<JsonObject>()
                                 ? doc["faults"].as<JsonObjectConst>()
                                 : JsonObjectConst();
    publishOrBufferTelemetry(seq, recAt, doc["readings"].as<JsonObjectConst>(), faults);
  }
}

void configureMqttClient() {
  gMqtt.disconnect();
  gMqttAuthFailed = false;
  gMqttBackoffMs = 2000;
  gLastMqttAttemptMs = 0;

  if (gCfg.tlsMode == TlsMode::Off) {
    gMqtt.begin(gCfg.mqttHost.c_str(), gCfg.mqttPort, gPlainNet);
  } else {
    gTlsNet.stop();
    gTlsNet.setHandshakeTimeout(8);
    if (gCfg.tlsMode == TlsMode::Insecure) {
      Serial.println(F("[MQTT] CẢNH BÁO: TLS=insecure, bo không kiểm chứng chỉ của broker."));
      gTlsNet.setInsecure();
    } else {
      // Thiếu CA thì pollMqtt() không kết nối, không tự hạ xuống insecure
      gTlsNet.setCACert(gCfg.caCertPem.c_str());
    }
    gMqtt.begin(gCfg.mqttHost.c_str(), gCfg.mqttPort, gTlsNet);
  }

  gMqtt.setOptions(60, true, 5000);
  gMqtt.onMessage(handleMqttCommand);
}

void startWifiStation() {
  if (gCfg.wifiSsid.isEmpty()) {
    gPortal.startAp();
    return;
  }

  wifi_mode_t targetMode = gPortal.isApActive() ? WIFI_AP_STA : WIFI_STA;
  WiFi.mode(targetMode);
  WiFi.setAutoReconnect(true);
  WiFi.begin(gCfg.wifiSsid.c_str(), gCfg.wifiPass.c_str());
  gLastWifiAttemptMs = millis();
  gWifiDisconnectedSinceMs = millis();
  Serial.printf("[WIFI] Connecting to SSID='%s'...\n", gCfg.wifiSsid.c_str());
}

void pollWifi() {
  bool connected = (WiFi.status() == WL_CONNECTED);
  if (connected && !gWifiWasConnected) {
    gWifiWasConnected = true;
    gWifiConnectedSinceMs = millis();
    String ipStr = WiFi.localIP().toString();
    Serial.printf("[WIFI] Connected! IP=%s RSSI=%d dBm\n",
                  ipStr.c_str(),
                  WiFi.RSSI());
    gPortal.ensureServerStarted();
    Serial.printf("[PORTAL] Web UI ready on LAN: http://%s/\n", ipStr.c_str());
    if (!gNtpConfigured) {
      configTime(0, 0, "pool.ntp.org", "time.google.com", "time.cloudflare.com");
      gNtpConfigured = true;
    }
    gMqttBackoffMs = 2000;
    gLastMqttAttemptMs = 0;
  } else if (!connected && gWifiWasConnected) {
    gWifiWasConnected = false;
    gWifiDisconnectedSinceMs = millis();
    Serial.println(F("[WIFI] Disconnected."));
  }

  if (connected && gPortal.isApActive()) {
    uint32_t now = millis();
    if (now - gWifiConnectedSinceMs >= kApIdleCloseMs && now - gPortal.lastActivityMs() >= kApIdleCloseMs) {
      Serial.println(F("[WIFI] Đã có WiFi, đóng SoftAP."));
      gPortal.stopAp();
    }
  }

  if (!connected && !gCfg.wifiSsid.isEmpty()) {
    uint32_t now = millis();
    if (now - gLastWifiAttemptMs >= 15000) {
      gLastWifiAttemptMs = now;
      WiFi.reconnect();
    }
    // Safety net: open SoftAP fallback if STA cannot connect for 30s so user is never locked out
    if (!gPortal.isApActive() && (now - gWifiDisconnectedSinceMs >= kWifiApFallbackMs)) {
      Serial.println(F("[WIFI] STA timeout 30s -> opening SoftAP setup fallback."));
      gPortal.startAp();
    }
  }
}

void pollMqtt() {
  if (WiFi.status() != WL_CONNECTED || gCfg.mqttHost.isEmpty()) {
    return;
  }

  if (gMqtt.connected()) {
    gMqtt.loop();
    return;
  }

  if (gCfg.tlsMode == TlsMode::VerifyCA && gCfg.caCertPem.isEmpty()) {
    if (gMqttLastDetail != kMissingCaDetail) {
      gMqttLastDetail = kMissingCaDetail;
      Serial.printf("[MQTT] %s\n", kMissingCaDetail);
    }
    return;
  }

  uint32_t now = millis();
  if (gLastMqttAttemptMs != 0 && (now - gLastMqttAttemptMs < gMqttBackoffMs)) {
    return;
  }
  gLastMqttAttemptMs = now;

  String clientId = "esp32-" + gMacCompact;
  const char* user = gCfg.mqttUser.isEmpty() ? gMacCompact.c_str() : gCfg.mqttUser.c_str();
  const char* pass = gCfg.mqttPass.isEmpty() ? nullptr : gCfg.mqttPass.c_str();

  Serial.printf("[MQTT] Connecting %s:%u (tls=%s, user=%s)...\n",
                gCfg.mqttHost.c_str(),
                gCfg.mqttPort,
                tlsModeToStr(gCfg.tlsMode),
                user);

  if (gMqtt.connect(clientId.c_str(), user, pass)) {
    gMqttBackoffMs = 2000;
    gMqttAuthFailed = false;
    gMqttLastDetail = "connected";
    String cmdTopic = topicCommands(gMacCompact);
    bool subOk = gMqtt.subscribe(cmdTopic, 1);
    Serial.printf("[MQTT] Connected! Subscribed %s (QoS 1): %s\n",
                  cmdTopic.c_str(), subOk ? "ok" : "fail");
    publishHeartbeat();
    gLastHeartbeatMs = now;
  } else {
    lwmqtt_err_t err = gMqtt.lastError();
    lwmqtt_return_code_t rc = gMqtt.returnCode();
    char tlsErr[96] = {0};
    if (gCfg.tlsMode != TlsMode::Off) {
      gTlsNet.lastError(tlsErr, sizeof(tlsErr));
    }

    // returnCode() giữ giá trị cũ khi lỗi mạng, nên phải xét cả lastError()
    gMqttAuthFailed = err == LWMQTT_CONNECTION_DENIED &&
                      (rc == LWMQTT_BAD_USERNAME_OR_PASSWORD || rc == LWMQTT_NOT_AUTHORIZED);
    if (gMqttAuthFailed) {
      // Vẫn thử lại, vì tài khoản có thể được cấp trên broker sau khi bo đã bật
      gMqttBackoffMs = kMqttMaxBackoffMs;
      gMqttLastDetail = "auth rejected (update MQTT user/pass)";
    } else if (tlsErr[0] != '\0') {
      gMqttLastDetail = String("TLS: ") + tlsErr;
    } else {
      gMqttLastDetail = "connect failed";
    }

    Serial.printf("[MQTT] Connect failed: %s (err=%d rc=%d, retry in %lus)\n",
                  gMqttLastDetail.c_str(),
                  static_cast<int>(err),
                  static_cast<int>(rc),
                  static_cast<unsigned long>(gMqttBackoffMs / 1000));

    if (gMqttBackoffMs < kMqttMaxBackoffMs) {
      gMqttBackoffMs = min<uint32_t>(kMqttMaxBackoffMs, gMqttBackoffMs * 2);
    }
  }
}

void pollBootButton() {
  bool pressed = (digitalRead(PIN_BOOT_BTN) == LOW);
  uint32_t now = millis();
  if (pressed) {
    if (gBootBtnDownSinceMs == 0) {
      gBootBtnDownSinceMs = now;
      gBootBtnHandled = false;
    } else if (!gBootBtnHandled && (now - gBootBtnDownSinceMs >= kBootBtnHoldMs)) {
      gBootBtnHandled = true;
      Serial.println(F("[BTN] BOOT held 3s -> starting SoftAP Captive Portal."));
      gPortal.startAp();
    }
  } else {
    gBootBtnDownSinceMs = 0;
    gBootBtnHandled = false;
  }
}

void updateStatusLed() {
#if defined(ESP_ARDUINO_VERSION_MAJOR) && (ESP_ARDUINO_VERSION_MAJOR >= 3)
  uint32_t now = millis();
  if (now - gLastLedUpdateMs < 250) return;
  gLastLedUpdateMs = now;
  bool phase = ((now / 500) % 2) == 0;

  if (gMqttAuthFailed) {
    rgbLedWrite(PIN_STATUS_RGB_LED, phase ? 20 : 0, 0, 0);  // Red blink: auth error
  } else if (gMqtt.connected()) {
    if (gCfg.dataMode == DataMode::Sim) {
      rgbLedWrite(PIN_STATUS_RGB_LED, 0, 12, 16);  // Cyan steady: connected (sim)
    } else {
      rgbLedWrite(PIN_STATUS_RGB_LED, 0, 16, 0);   // Green steady: connected (uart)
    }
  } else if (gPortal.isApActive() && gCfg.wifiSsid.isEmpty()) {
    rgbLedWrite(PIN_STATUS_RGB_LED, 0, 0, phase ? 18 : 2);  // Blue blink: SoftAP provisioning
  } else {
    rgbLedWrite(PIN_STATUS_RGB_LED, phase ? 16 : 2, phase ? 10 : 1, 0);  // Amber blink: connecting
  }
#endif
}

RuntimeStatus buildStatus() {
  RuntimeStatus st;
  st.macCompact = gMacCompact;
  st.macColon = gMacColon;
  st.apSsid = gApSsid;
  st.portalPass = gPortalPass;
  st.apActive = gPortal.isApActive();
  st.apIp = gPortal.apIp();
  st.wifiConnected = (WiFi.status() == WL_CONNECTED);
  st.wifiIp = st.wifiConnected ? WiFi.localIP().toString() : "";
  st.rssi = st.wifiConnected ? WiFi.RSSI() : 0;
  st.mqttConnected = gMqtt.connected();
  st.mqttLastError = static_cast<int>(gMqtt.lastError());
  st.mqttReturnCode = static_cast<int>(gMqtt.returnCode());
  st.mqttLastDetail = gMqttLastDetail;
  st.ntpSynced = isNtpSynced();
  st.isoTime = formatIsoUtcNow();
  st.uptimeSec = uptimeSeconds();
  st.nextSeq = gNextSeq;
  st.offlineBuffered = static_cast<uint32_t>(gRingCount);
  st.offlineCapacity = static_cast<uint32_t>(kOfflineRingCapacity);
  st.offlineOverflowed = gRingOverflowed;
  st.txTelemetryCount = gTxTelemetryCount;
  st.txHeartbeatCount = gTxHeartbeatCount;
  st.rxCommandCount = gRxCommandCount;
  st.relayBitmap = gRelayBitmap;
  st.uart = gUart.stats();
  return st;
}

bool applyNewConfig(const DeviceConfig& next) {
  bool wifiChanged = (next.wifiSsid != gCfg.wifiSsid) || (next.wifiPass != gCfg.wifiPass);
  bool mqttChanged = (next.mqttHost != gCfg.mqttHost) ||
                     (next.mqttPort != gCfg.mqttPort) ||
                     (next.mqttUser != gCfg.mqttUser) ||
                     (next.mqttPass != gCfg.mqttPass) ||
                     (next.tlsMode != gCfg.tlsMode) ||
                     (next.caCertPem != gCfg.caCertPem);
  bool enteredSim = (next.dataMode == DataMode::Sim) && (gCfg.dataMode != DataMode::Sim);

  if (!gStore.save(next)) {
    return false;
  }
  gCfg = next;

  if (enteredSim) {
    gLastSimMs = 0;
  }

  // Defer WiFi/MQTT tear-down slightly so any in-flight HTTP /save response flushes cleanly first
  if (mqttChanged) {
    gPendingMqttReconfig = true;
  }
  if (wifiChanged) {
    gPendingWifiReconnect = true;
  }
  if (mqttChanged || wifiChanged) {
    gPendingReconfigAtMs = millis() + 350;
  }
  return true;
}

void resetFactoryConfig() {
  gStore.reset();
  ConfigStore::setDefaults(gCfg);
  gMqtt.disconnect();
  WiFi.disconnect(true);
  gWifiWasConnected = false;
  configureMqttClient();
  gPortal.startAp();
}

void schedulePortalReset() {
  gPendingReset = true;
  gPendingActionAtMs = millis() + 350;
}

void schedulePortalReboot() {
  gPendingReboot = true;
  gPendingActionAtMs = millis() + 350;
}

}  // namespace

void setup() {
  pinMode(PIN_BOOT_BTN, INPUT_PULLUP);
  bool bootHeldAtStart = (digitalRead(PIN_BOOT_BTN) == LOW);

  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && (millis() - t0) < 2000) {
    delay(10);
  }

  initMacIdentity();
  initOfflineRing();
  gStore.begin();
  gStore.load(gCfg);
  WiFi.mode(WIFI_STA);  // esp_random() cần bật sóng WiFi để đủ ngẫu nhiên
  gPortalPass = gStore.loadOrCreatePortalPass();
  uint64_t savedSeq = gStore.loadSeq();
  gNextSeq = (savedSeq > 0) ? savedSeq : 1;

  Serial.println();
  Serial.println(F("================================================="));
  Serial.printf("  AquaCare ESP32-S3 IoT Firmware %s\n", FW_VERSION);
  Serial.println(F("================================================="));
  Serial.printf("Chip   : %s rev %d\n", ESP.getChipModel(), ESP.getChipRevision());
  Serial.printf("Flash  : %u MB | PSRAM: %u MB (found: %s)\n",
                static_cast<unsigned>(ESP.getFlashChipSize() / (1024 * 1024)),
                static_cast<unsigned>(ESP.getPsramSize() / (1024 * 1024)),
                psramFound() ? "yes" : "no");
  Serial.printf("MAC    : %s (MQTT topic MAC: %s)\n", gMacColon.c_str(), gMacCompact.c_str());
  Serial.printf("Mode   : %s | MQTT: %s:%u (tls=%s) | adcMask=0x%X\n",
                dataModeToStr(gCfg.dataMode),
                gCfg.mqttHost.c_str(),
                gCfg.mqttPort,
                tlsModeToStr(gCfg.tlsMode),
                gCfg.adcMask);

  // STM32 UART1 bridge on GPIO18 (RX) / GPIO17 (TX) per hardware/pinout.md
  gUart.begin(PIN_UART_STM_RX, PIN_UART_STM_TX, UART_STM_BAUD);
  gUart.onFrame(handleUartFrameFromStm32);
  Serial.printf("[UART1] STM32 bridge ready on RX=GPIO%u TX=GPIO%u @ %lu baud\n",
                PIN_UART_STM_RX, PIN_UART_STM_TX, static_cast<unsigned long>(UART_STM_BAUD));

  // Web portal & Captive DNS
  gPortal.begin(
      gApSsid,
      gPortalPass,
      &gCfg,
      buildStatus,
      applyNewConfig,
      schedulePortalReset,
      schedulePortalReboot);

  // Serial CLI
  CliCallbacks cbs;
  cbs.getStatus = buildStatus;
  cbs.applyConfig = applyNewConfig;
  cbs.setAp = [](bool on) { on ? gPortal.startAp() : gPortal.stopAp(); };
  cbs.triggerSimOnce = generateAndSendSimTelemetry;
  cbs.sendUartJson = [](const String& payload) { return gUart.sendJson(payload); };
  cbs.resetConfig = resetFactoryConfig;
  cbs.reboot = []() { ESP.restart(); };
  gCli.begin(&gCfg, cbs);

  configureMqttClient();

  if (gCfg.wifiSsid.isEmpty() || bootHeldAtStart) {
    if (bootHeldAtStart) {
      Serial.println(F("[BOOT] GPIO0 held -> opening SoftAP Captive Portal."));
    } else {
      Serial.println(F("[BOOT] WiFi SSID unset in NVS -> opening SoftAP Captive Portal."));
    }
    gPortal.startAp();
    if (!gCfg.wifiSsid.isEmpty()) {
      startWifiStation();
    }
  } else {
    startWifiStation();
    gPortal.ensureServerStarted();
  }

  Serial.println(F("[CLI] Ready (115200 baud). Type 'help' or 'status'."));
}

void loop() {
  uint32_t now = millis();

  gCli.poll();
  gPortal.poll();
  gUart.poll();
  pollBootButton();

  // Apply deferred portal actions / network reconfigurations after HTTP responses finish flushing
  if (gPendingReset && static_cast<int32_t>(now - gPendingActionAtMs) >= 0) {
    gPendingReset = false;
    resetFactoryConfig();
  }
  if (gPendingReboot && static_cast<int32_t>(now - gPendingActionAtMs) >= 0) {
    gPendingReboot = false;
    ESP.restart();
  }
  if ((gPendingMqttReconfig || gPendingWifiReconnect) &&
      static_cast<int32_t>(now - gPendingReconfigAtMs) >= 0) {
    bool doMqtt = gPendingMqttReconfig;
    bool doWifi = gPendingWifiReconnect;
    gPendingMqttReconfig = false;
    gPendingWifiReconnect = false;
    if (doMqtt) {
      configureMqttClient();
    }
    if (doWifi) {
      gMqtt.disconnect();
      WiFi.disconnect(false);
      gWifiWasConnected = false;
      startWifiStation();
    }
  }

  pollWifi();
  pollMqtt();
  now = millis();  // pollMqtt() ghi mốc mới hơn đầu vòng lặp; dùng now cũ thì phép trừ bên dưới tràn số

  // Expire pending STM32 command ACK if STM32 did not reply
  if (gPendingCmd.active && (now - gPendingCmd.sentAtMs >= kPendingCmdTimeoutMs)) {
    String timedOutId = gPendingCmd.commandId;
    gPendingCmd.active = false;
    publishAck(timedOutId, "TIMEOUT", -1, -1, "STM32 UART no response");
  }

  // Periodic Heartbeat (QoS 0, 15..30s per contracts/asyncapi.yaml)
  if (gMqtt.connected() &&
      (now - gLastHeartbeatMs >= static_cast<uint32_t>(gCfg.heartbeatIntervalSec) * 1000UL)) {
    gLastHeartbeatMs = now;
    publishHeartbeat();
  }

  // Periodic Simulated Telemetry when in 'sim' mode
  if (gCfg.dataMode == DataMode::Sim &&
      (now - gLastSimMs >= static_cast<uint32_t>(gCfg.telemetryIntervalSec) * 1000UL)) {
    gLastSimMs = now;
    generateAndSendSimTelemetry();
  }

  // Drain offline PSRAM ring buffer FIFO when MQTT is online
  if (gMqtt.connected() && gRingCount > 0 && (now - gLastOfflineFlushMs >= 1000UL)) {
    gLastOfflineFlushMs = now;
    flushOfflineBatch();
  }

  updateStatusLed();
  delay(5);
}
