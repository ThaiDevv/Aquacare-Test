// Host C++17 unit tests for AquaCare ESP32-S3 firmware (OOP-33 / OOP-68).
// Compiles and executes the real firmware sources without modifying any production code.

#include <cmath>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
#include <Preferences.h>

// Include the real Arduino sketch directly in this test TU using host mocks
#include "../esp32-iot.ino"

namespace {

struct TestRecord {
  std::string id;
  std::string group;
  std::string title;
  bool passed = true;
  std::vector<std::string> failures;
  std::string note;
};

std::vector<TestRecord> gResults;
TestRecord* gCurrent = nullptr;

void beginTest(const std::string& id, const std::string& group, const std::string& title) {
  gResults.push_back({id, group, title, true, {}, ""});
  gCurrent = &gResults.back();
}

void check(bool cond, const std::string& msg) {
  if (!cond && gCurrent) {
    gCurrent->passed = false;
    gCurrent->failures.push_back(msg);
  }
}

void resetAllFirmwareState() {
  Preferences::clearAll();
  WiFi.reset();
  gTlsNet.reset();
  gMqtt.reset();
  Serial.clearTx();
  Serial.rxQueue.clear();
  Serial1.clearTx();
  Serial1.rxQueue.clear();
  mock_hw::resetClock(0, 0);
  mock_hw::g_boot_pin_level = HIGH;
  mock_hw::g_restart_count = 0;
  mock_hw::g_rand_state = 0x12345678u;
  mock_hw::g_mac[0] = 0x44;
  mock_hw::g_mac[1] = 0x1B;
  mock_hw::g_mac[2] = 0xF6;
  mock_hw::g_mac[3] = 0xFD;
  mock_hw::g_mac[4] = 0xCA;
  mock_hw::g_mac[5] = 0x24;

  gNtpConfigured = false;
  gNextSeq = 1;
  gLastSeqSaveCount = 0;
  gRingHead = 0;
  gRingCount = 0;
  gRingOverflowed = false;
  gSeenCmdPos = 0;
  for (auto& s : gSeenCmdIds) s = "";
  gPendingCmd = PendingUartCmd{};
  gRelayBitmap = 0;
  gLastWifiAttemptMs = 0;
  gWifiDisconnectedSinceMs = 0;
  gWifiConnectedSinceMs = 0;
  gWifiWasConnected = false;
  gLastMqttAttemptMs = 0;
  gMqttBackoffMs = 2000;
  gMqttAuthFailed = false;
  gMqttLastDetail = "idle";
  gLastHeartbeatMs = 0;
  gLastSimMs = 0;
  gLastOfflineFlushMs = 0;
  gTxTelemetryCount = 0;
  gTxHeartbeatCount = 0;
  gRxCommandCount = 0;
  gBootBtnDownSinceMs = 0;
  gBootBtnHandled = false;
  gLastLedUpdateMs = 0;
  gPendingMqttReconfig = false;
  gPendingWifiReconnect = false;
  gPendingReconfigAtMs = 0;
  gPendingReset = false;
  gPendingReboot = false;
  gPendingActionAtMs = 0;

  if (gPortal.isApActive()) {
    gPortal.stopAp();
  }
}

std::string jsonEscape(const std::string& in) {
  std::string out;
  for (unsigned char c : in) {
    switch (c) {
      case '"': out += "\\\""; break;
      case '\\': out += "\\\\"; break;
      case '\n': out += "\\n"; break;
      case '\r': out += "\\r"; break;
      case '\t': out += "\\t"; break;
      default: out.push_back(static_cast<char>(c)); break;
    }
  }
  return out;
}

// ============================================================================
// UT-FW-01: protocol_contract.h (constants, topics, parsers, CRC-16, safety mask)
// ============================================================================
void run_UT_FW_01() {
  beginTest("UT-FW-01", "UT-FW-CORE", "Hop dong protocol_contract.h: topic, TLS/Data mode, CRC-16 va hang so");

  check(std::string(FW_VERSION) == "esp32-0.1.0", "FW_VERSION phai la esp32-0.1.0");
  check(std::string(BOARD_MODEL) == "ESP32-S3-N16R8", "BOARD_MODEL phai la ESP32-S3-N16R8");
  check(DEFAULT_MQTT_PORT == 8883, "DEFAULT_MQTT_PORT phai la 8883");
  check(MIN_HEARTBEAT_INTERVAL_SEC == 15 && MAX_HEARTBEAT_INTERVAL_SEC == 30, "Bien heartbeat phai la 15..30s");
  check(DEFAULT_HEARTBEAT_INTERVAL_SEC >= 15 && DEFAULT_HEARTBEAT_INTERVAL_SEC <= 30, "Default heartbeat nam trong 15..30s");

  const String mac = "441BF6FDCA24";
  check(topicTelemetry(mac) == "aquacare/nodes/441BF6FDCA24/telemetry", "topicTelemetry khop AsyncAPI");
  check(topicHeartbeat(mac) == "aquacare/nodes/441BF6FDCA24/heartbeat", "topicHeartbeat khop AsyncAPI");
  check(topicOfflineSync(mac) == "aquacare/nodes/441BF6FDCA24/offline-sync", "topicOfflineSync khop AsyncAPI");
  check(topicCommands(mac) == "aquacare/nodes/441BF6FDCA24/commands", "topicCommands khop AsyncAPI");
  check(topicAck(mac) == "aquacare/nodes/441BF6FDCA24/ack", "topicAck khop AsyncAPI");

  TlsMode tm = TlsMode::Off;
  check(parseTlsMode("ca", tm) && tm == TlsMode::VerifyCA, "parseTlsMode('ca')");
  check(parseTlsMode(" STRICT ", tm) && tm == TlsMode::VerifyCA, "parseTlsMode(' STRICT ')");
  check(parseTlsMode("insecure", tm) && tm == TlsMode::Insecure, "parseTlsMode('insecure')");
  check(parseTlsMode("off", tm) && tm == TlsMode::Off, "parseTlsMode('off')");
  check(!parseTlsMode("tls13", tm), "parseTlsMode tu choi gia tri la");

  DataMode dm = DataMode::Uart;
  check(parseDataMode("sim", dm) && dm == DataMode::Sim, "parseDataMode('sim')");
  check(parseDataMode("uart", dm) && dm == DataMode::Uart, "parseDataMode('uart')");
  check(!parseDataMode("spi", dm), "parseDataMode tu choi gia tri la");

  // Standard CRC-16/CCITT-FALSE check vector: "123456789" -> 0x29B1
  const char* vec = "123456789";
  uint16_t crc = crc16Ccitt(reinterpret_cast<const uint8_t*>(vec), std::strlen(vec));
  check(crc == 0x29B1, "crc16Ccitt('123456789') phai bang 0x29B1");

  check(isValidSafetyMintermMask(0x80000000UL), "FULL mask hop le");
  check(isValidSafetyMintermMask(0x80008000UL), "NO_TEMP mask hop le");
  check(isValidSafetyMintermMask(0x80800000UL), "NO_PH mask hop le");
  check(isValidSafetyMintermMask(0x80808080UL), "NO_TEMP_NO_PH mask hop le");
  check(!isValidSafetyMintermMask(0xFFFFFFFFUL), "Mask ngoai 4 gia tri bi tu choi");
}

// ============================================================================
// UT-FW-02: config_store.cpp (defaults, NVS bounds, portal_pass persistence)
// ============================================================================
void run_UT_FW_02() {
  beginTest("UT-FW-02", "UT-FW-CORE", "ConfigStore NVS: mac dinh TLS=ca, gioi han bien heartbeat 15..30s va portal_pass ben vung");
  resetAllFirmwareState();

  ConfigStore store;
  check(store.begin(), "ConfigStore::begin() thanh cong");

  DeviceConfig defCfg;
  store.load(defCfg);
  check(defCfg.tlsMode == TlsMode::VerifyCA, "Mac dinh tlsMode phai la VerifyCA (NFR-SEC-001)");
  check(defCfg.mqttPort == 8883, "Mac dinh mqttPort phai la 8883");
  check(defCfg.mqttUser.isEmpty(), "Mac dinh mqttUser rong de firmware dung MAC cua bo");
  check(defCfg.heartbeatIntervalSec == 20, "Mac dinh heartbeatIntervalSec la 20s");

  // Save out-of-range heartbeat & telemetry intervals and verify clamping
  DeviceConfig lowCfg = defCfg;
  lowCfg.wifiSsid = "Pond-Net-A";
  lowCfg.wifiPass = "SecretWifiA";
  lowCfg.mqttHost = "mqtt.aquacare.test";
  lowCfg.heartbeatIntervalSec = 5;    // < 15 -> clamp to 15
  lowCfg.telemetryIntervalSec = 0;    // invalid -> fallback 5
  lowCfg.adcMask = 0xFF;              // masked to 0x0F
  check(store.save(lowCfg), "save(lowCfg) thanh cong");

  DeviceConfig loaded;
  store.load(loaded);
  check(loaded.wifiSsid == "Pond-Net-A", "Luu va doc lai wifiSsid");
  check(loaded.heartbeatIntervalSec == 15, "Clamp bien duoi heartbeatIntervalSec=5 -> 15");
  check(loaded.telemetryIntervalSec == 5, "Fallback telemetryIntervalSec=0 -> 5");
  check(loaded.adcMask == 0x0F, "adcMask bi cat ve 4 bit thap 0x0F");

  DeviceConfig highCfg = loaded;
  highCfg.heartbeatIntervalSec = 90;  // > 30 -> clamp to 30
  highCfg.telemetryIntervalSec = 3601; // > 3600 -> fallback 5
  check(store.save(highCfg), "save(highCfg) thanh cong");
  store.load(loaded);
  check(loaded.heartbeatIntervalSec == 30, "Clamp bien tren heartbeatIntervalSec=90 -> 30");
  check(loaded.telemetryIntervalSec == 5, "Fallback telemetryIntervalSec=3601 -> 5");

  // Portal password must be 10 chars, avoid confusing chars (0/o/1/l/i), and survive reset()
  String pass1 = store.loadOrCreatePortalPass();
  check(pass1.length() == 10, "portal_pass dai dung 10 ky tu");
  const std::string p1 = pass1.std_str();
  check(p1.find_first_of("0o1liO") == std::string::npos, "portal_pass khong chua ky tu de nham 0/o/1/l/i");

  check(store.reset(), "ConfigStore::reset() thanh cong");
  store.load(loaded);
  check(loaded.wifiSsid.isEmpty(), "Sau reset() wifiSsid phai rong");
  String pass2 = store.loadOrCreatePortalPass();
  check(pass2 == pass1, "portal_pass o namespace aquacare-sys khong mat sau reset()");

  store.saveSeq(42001ULL);
  check(store.loadSeq() == 42001ULL, "Luu va doc lai seq chong trung lap");
}

// ============================================================================
// UT-FW-03: serial_cli.cpp (WiFi change without reflash, validation, secret redaction)
// ============================================================================
void run_UT_FW_03() {
  beginTest("UT-FW-03", "UT-FW-CORE", "SerialCli: doi WiFi/MQTT khong nap lai firmware, chan bien interval va che mat khau");
  resetAllFirmwareState();
  setup();
  Serial.clearTx();

  // Change WiFi with spaces in SSID/pass via Serial CLI
  Serial.injectRx("set wifi \"Trai Ca 2\" \"WifiPass_99!\"\n");
  gCli.poll();
  check(gCfg.wifiSsid == "Trai Ca 2", "CLI set wifi luu dung SSID co dau cach");
  check(gCfg.wifiPass == "WifiPass_99!", "CLI set wifi luu dung mat khau");
  check(Serial.txLog.find("WifiPass_99!") == std::string::npos, "Log CLI khong duoc in mat khau WiFi dang ro");
  check(Serial.txLog.find("***") != std::string::npos, "Log CLI phai che mat khau WiFi bang ***");

  // Save MQTT and verify password redaction on CLI & status
  Serial.clearTx();
  Serial.injectRx("set mqtt broker.example 8883 441BF6FDCA24 \"MqttSecret_88!\"\nstatus\n");
  gCli.poll();
  check(gCfg.mqttHost == "broker.example" && gCfg.mqttPort == 8883, "CLI set mqtt cap nhat host/port");
  check(gCfg.mqttPass == "MqttSecret_88!", "CLI set mqtt luu dung password");
  check(Serial.txLog.find("MqttSecret_88!") == std::string::npos, "Log CLI/status khong duoc lo mat khau MQTT");

  // Reject out-of-range heartbeat interval (< 15 or > 30) and invalid port
  gCfg.heartbeatIntervalSec = 20;
  Serial.clearTx();
  Serial.injectRx("set interval 5 14\nset interval 5 31\nset mqtt broker.example 0\nset tls badmode\n");
  gCli.poll();
  check(gCfg.heartbeatIntervalSec == 20, "CLI tu choi hb_sec=14 va hb_sec=31, giu nguyen 20");
  check(gCfg.mqttPort == 8883, "CLI tu choi port=0");

  // Accept valid boundary intervals 15 and 30
  Serial.injectRx("set interval 10 15\n");
  gCli.poll();
  check(gCfg.telemetryIntervalSec == 10 && gCfg.heartbeatIntervalSec == 15, "CLI chap nhan bien hb_sec=15");
  Serial.injectRx("set interval 10 30\n");
  gCli.poll();
  check(gCfg.heartbeatIntervalSec == 30, "CLI chap nhan bien hb_sec=30");
}

// ============================================================================
// UT-FW-04: portal_web.cpp (Digest auth, no-store, no secret leak, WiFi change via /save, XSS)
// ============================================================================
void run_UT_FW_04() {
  beginTest("UT-FW-04", "UT-FW-CORE", "PortalWeb: Digest Auth LAN, /api/status no-store khong lo mat khau, /save doi WiFi & XSS escape");
  resetAllFirmwareState();
  setup();

  gCfg.wifiSsid = "Wifi_Old_<script>";
  gCfg.wifiPass = "SuperSecretWifiPass";
  gCfg.mqttPass = "SuperSecretMqttPass";
  gCfg.tlsMode = TlsMode::VerifyCA;
  gCfg.caCertPem = "";
  WiFi.curStatus = WL_CONNECTED;
  WiFi.staIp = IPAddress(192, 168, 1, 88);
  gPortal.stopAp();

  check(gLastWebServer != nullptr, "WebServer phai duoc khoi tao");

  // 1. Unauthenticated LAN request -> 401 Digest Auth
  gLastWebServer->simulate(HTTP_GET, "/api/status", IPAddress(192, 168, 1, 20), false);
  check(gLastWebServer->lastStatus == 401 && gLastWebServer->authRequested, "LAN chua dang nhap bi chan 401");
  check(gLastWebServer->lastAuthMethod == DIGEST_AUTH, "Portal dung DIGEST_AUTH thay vi Basic plain text");
  check(gLastWebServer->expectedAuthUser == "admin", "Portal username phai la admin");
  check(gLastWebServer->expectedAuthPass == gPortalPass.std_str(), "Portal dung dung mat khau rieng cua bo");

  // 2. Authenticated LAN GET /api/status -> 200, no-store, NO passwords leaked
  gLastWebServer->simulate(HTTP_GET, "/api/status", IPAddress(192, 168, 1, 20), true);
  check(gLastWebServer->lastStatus == 200, "LAN co auth GET /api/status -> 200");
  check(gLastWebServer->lastHeaders["Cache-Control"].find("no-store") != std::string::npos, "Header Cache-Control phai co no-store");
  check(gLastWebServer->lastBody.find("SuperSecretWifiPass") == std::string::npos, "/api/status khong lo wifiPass");
  check(gLastWebServer->lastBody.find("SuperSecretMqttPass") == std::string::npos, "/api/status khong lo mqttPass");
  check(gLastWebServer->lastBody.find(gPortalPass.std_str()) == std::string::npos, "/api/status khong lo portalPass");

  // 3. GET / escapes XSS in SSID (note: page itself has a legitimate inline <script> tag at footer)
  gLastWebServer->simulate(HTTP_GET, "/", IPAddress(192, 168, 1, 20), true);
  check(gLastWebServer->lastStatus == 200, "GET / tra 200");
  check(gLastWebServer->lastBody.find("Wifi_Old_<script>") == std::string::npos, "HTML escape chan <script> tu SSID");
  check(gLastWebServer->lastBody.find("Wifi_Old_&lt;script&gt;") != std::string::npos, "SSID duoc escape thanh Wifi_Old_&lt;script&gt;");

  // 4. POST /save changes WiFi without reflashing, keeps pass if blank, warns when CA missing
  gLastWebServer->simulate(
      HTTP_POST,
      "/save",
      IPAddress(192, 168, 1, 20),
      true,
      {
          {"wifi_ssid", "Wifi_New_B"},
          {"wifi_pass", ""},
          {"tls_mode", "ca"},
          {"ca_pem", ""},
          {"hb_sec", "50"},
      });
  check(gLastWebServer->lastStatus == 200, "POST /save tra 200");
  check(gCfg.wifiSsid == "Wifi_New_B", "POST /save doi sang WiFi moi");
  check(gCfg.wifiPass == "SuperSecretWifiPass", "De trong wifi_pass giu nguyen mat khau cu");
  check(gCfg.heartbeatIntervalSec == 30, "POST /save clamp hb_sec=50 -> 30");
  check(gPendingWifiReconnect, "POST /save dat lich reconnect WiFi tre 350ms de tra tron ven HTTP");
  check(gLastWebServer->lastBody.find("Chưa có CA Certificate PEM") != std::string::npos, "Canh bao ro khi TLS=ca nhung thieu CA PEM");

  // 5. Subnet collision safety: if STA IP is also 192.168.4.x, remote 192.168.4.x must still authenticate
  gPortal.startAp();
  WiFi.staIp = IPAddress(192, 168, 4, 99);
  gLastWebServer->simulate(HTTP_GET, "/api/status", IPAddress(192, 168, 4, 2), false);
  check(gLastWebServer->lastStatus == 401, "Khi LAN trung dai 192.168.4.x van bat buoc xac thuc");
}

// ============================================================================
// UT-FW-05: TLS VerifyCA strict guard, default MAC username, auth & TLS error backoff
// ============================================================================
void run_UT_FW_05() {
  beginTest("UT-FW-05", "UT-FW-CORE", "Bao mat TLS=ca: thieu CA khong ket noi & khong ha insecure; MAC user mac dinh; backoff khi loi auth/TLS");
  resetAllFirmwareState();
  setup();

  WiFi.curStatus = WL_CONNECTED;
  gCfg.wifiSsid = "PondWifi";
  gCfg.mqttHost = "broker.aquacare.test";
  gCfg.mqttPort = 8883;
  gCfg.mqttUser = "";  // empty -> must default to 12-hex MAC
  gCfg.mqttPass = "NodeSecret";
  gCfg.tlsMode = TlsMode::VerifyCA;
  gCfg.caCertPem = "";
  configureMqttClient();

  // Case 1: Missing CA PEM in VerifyCA mode -> MUST NOT connect, MUST NOT call setInsecure()
  pollMqtt();
  check(gMqtt.connectCalls == 0, "TLS=ca nhung thieu CA PEM: khong goi gMqtt.connect()");
  check(gTlsNet.setInsecureCalls == 0 && !gTlsNet.insecureFlag, "Khong tu ha xuong setInsecure()");
  check(gMqttLastDetail == kMissingCaDetail, "Ghi ro thong bao thieu CA PEM");

  // Case 2: Provide CA PEM -> connects with username == MAC 12-hex
  gCfg.caCertPem = "-----BEGIN CERTIFICATE-----\nFAKE-TEST-CA\n-----END CERTIFICATE-----";
  configureMqttClient();
  check(gTlsNet.setCaCertCalls >= 1 && !gTlsNet.insecureFlag, "Da nap CA PEM qua setCACert");
  check(gTlsNet.handshakeTimeoutSec == 8, "Handshake timeout dat 8s de tranh treo vo han");

  // Simulate wrong password -> auth rejected, backoff = 30s, retries automatically after 30s
  gMqtt.nextConnectResult = false;
  gMqtt.nextErr = LWMQTT_CONNECTION_DENIED;
  gMqtt.nextRc = LWMQTT_BAD_USERNAME_OR_PASSWORD;
  mock_hw::resetClock(1000, 0);
  pollMqtt();
  check(gMqtt.connectCalls == 1, "Thu ket noi lan 1");
  check(gMqtt.lastUser == "441BF6FDCA24", "Username mac dinh phai la MAC 12-hex viet hoa");
  check(gMqttAuthFailed, "Bat co gMqttAuthFailed khi sai mat khau");
  check(gMqttBackoffMs == 30000, "Auth rejected dat backoff 30s");

  // Before 30s elapsed -> must not hammer broker
  mock_hw::advanceMs(29999);
  pollMqtt();
  check(gMqtt.connectCalls == 1, "Chua du 30s backoff thi khong goi connect lai");

  // At 30s -> retries automatically (does not hang forever)
  mock_hw::advanceMs(1);
  pollMqtt();
  check(gMqtt.connectCalls == 2, "Sau 30s tu thu lai khi bi tu choi dang nhap (khong treo)");

  // Case 3: Simulate wrong CA / wrong hostname TLS error -> exponential backoff 2s -> 4s -> 8s -> 16s -> 30s
  gMqtt.nextErr = LWMQTT_NETWORK_FAILED_CONNECT;
  gMqtt.nextRc = LWMQTT_BAD_USERNAME_OR_PASSWORD;  // stale rc from previous failure!
  gTlsNet.mockTlsError = "X509 - Certificate verification failed";
  configureMqttClient();
  gMqtt.connectCalls = 0;
  mock_hw::resetClock(5000, 0);

  uint32_t expectedBackoffs[5] = {4000, 8000, 16000, 30000, 30000};
  uint32_t waitBeforeAttempt = 0;
  for (int i = 0; i < 5; ++i) {
    mock_hw::advanceMs(waitBeforeAttempt);
    pollMqtt();
    check(!gMqttAuthFailed, "Loi mang/TLS khong bi nham la auth rejected du returnCode cu con luu");
    check(gMqttLastDetail.startsWith("TLS: "), "Ghi ro chi tiet loi TLS");
    check(gMqttBackoffMs == expectedBackoffs[i], "Backoff mu tang dung 2->4->8->16->30s");
    waitBeforeAttempt = gMqttBackoffMs;
  }
  check(gMqtt.connectCalls == 5, "Da thu lai 5 lan voi backoff mu, khong treo");
}

// ============================================================================
// UT-FW-06: Normal Heartbeat 10-minute (600s) contract & interval check (hb_sec=20)
// ============================================================================
void run_UT_FW_06() {
  beginTest("UT-FW-06", "UT-FW-CORE", "Heartbeat 10 phut (600s) voi hb_sec=20s: dung schema contracts/asyncapi.yaml, QoS 0 va delta 15..30s");
  resetAllFirmwareState();
  setup();

  gCfg.wifiSsid = "PondWifi";
  gCfg.mqttHost = "broker.aquacare.test";
  gCfg.mqttPort = 8883;
  gCfg.tlsMode = TlsMode::VerifyCA;
  gCfg.caCertPem = "-----BEGIN CERTIFICATE-----\nVALID-CA\n-----END CERTIFICATE-----";
  gCfg.heartbeatIntervalSec = 20;
  gCfg.dataMode = DataMode::Uart;
  WiFi.curStatus = WL_CONNECTED;
  WiFi.curRssi = -58;
  configureMqttClient();

  gMqtt.nextConnectResult = true;
  gMqtt.connectDurationMs = 500;  // fast 0.5s TLS handshake
  mock_hw::resetClock(1000, 1735700000);

  // Step loop for 600 seconds in 100ms ticks (deterministic, zero real sleep)
  const uint32_t startMs = mock_hw::g_millis;
  while (mock_hw::g_millis - startMs <= 600000UL) {
    loop();
    mock_hw::advanceMs(95);  // loop() already calls delay(5)
  }

  std::vector<PublishedMessage> hbs;
  for (const auto& m : gMqtt.published) {
    if (m.topic == "aquacare/nodes/441BF6FDCA24/heartbeat") {
      hbs.push_back(m);
    }
  }

  check(hbs.size() >= 29 && hbs.size() <= 32, "Trong 600s voi hb_sec=20 phai gui 29..32 heartbeat");
  uint64_t prevUptime = 0;
  for (size_t i = 0; i < hbs.size(); ++i) {
    check(hbs[i].qos == 0 && !hbs[i].retained, "Heartbeat phai gui QoS 0 va retain=false");
    JsonDocument doc;
    DeserializationError err = deserializeJson(doc, String(hbs[i].payload));
    check(!err && doc.is<JsonObject>(), "Payload heartbeat phai la JSON object hop le");
    check(doc["uptimeSec"].is<uint64_t>(), "Co truong uptimeSec dang integer");
    check(std::string(doc["fwVersion"] | "") == "esp32-0.1.0", "fwVersion phai la esp32-0.1.0");
    check(doc["rssi"].is<int>() && doc["rssi"].as<int>() == -58, "Co truong rssi nguyen khi WiFi connected");
    uint64_t up = doc["uptimeSec"].as<uint64_t>();
    if (i > 0) {
      check(up >= prevUptime, "uptimeSec phai tang don dieu");
      double deltaSec = static_cast<double>(hbs[i].atMs - hbs[i - 1].atMs) / 1000.0;
      check(deltaSec >= 15.0 && deltaSec <= 30.0,
            "Khoang cach heartbeat phai trong [15, 30]s, thuc te=" + std::to_string(deltaSec));
    }
    prevUptime = up;
  }
}

// ============================================================================
// UT-FW-07: Boundary check (hb_sec=15s + 3s TLS handshake) vs AsyncAPI 15..30s spec
// (Expected from contracts/asyncapi.yaml: EVERY consecutive heartbeat interval >= 15.0s)
// ============================================================================
void run_UT_FW_07() {
  beginTest("UT-FW-07", "UT-FW-HB-EDGE", "Bien chu ky heartbeat hb_sec=15s khi TLS handshake mat 3s (doi chieu nguon asyncapi.yaml 15..30s)");
  resetAllFirmwareState();
  setup();

  gCfg.wifiSsid = "PondWifi";
  gCfg.mqttHost = "broker.aquacare.test";
  gCfg.mqttPort = 8883;
  gCfg.tlsMode = TlsMode::VerifyCA;
  gCfg.caCertPem = "-----BEGIN CERTIFICATE-----\nVALID-CA\n-----END CERTIFICATE-----";
  gCfg.heartbeatIntervalSec = 15;  // Valid lower bound in contracts/asyncapi.yaml (15..30s)
  gCfg.dataMode = DataMode::Uart;
  WiFi.curStatus = WL_CONNECTED;
  configureMqttClient();

  // Simulate realistic 3.0s RSA-2048 TLS handshake + 200ms subscribe on ESP32-S3
  gMqtt.nextConnectResult = true;
  gMqtt.connectDurationMs = 3000;
  gMqtt.subscribeDurationMs = 200;
  mock_hw::resetClock(10000, 1735700000);

  // Run 40s of simulated loop
  const uint32_t startMs = mock_hw::g_millis;
  while (mock_hw::g_millis - startMs <= 40000UL) {
    loop();
    mock_hw::advanceMs(95);
  }

  std::vector<PublishedMessage> hbs;
  for (const auto& m : gMqtt.published) {
    if (m.topic == "aquacare/nodes/441BF6FDCA24/heartbeat") hbs.push_back(m);
  }

  check(hbs.size() >= 2, "Phai gui du it nhat 2 heartbeat trong 40s");
  if (hbs.size() >= 2) {
    double firstDeltaSec = static_cast<double>(hbs[1].atMs - hbs[0].atMs) / 1000.0;
    std::ostringstream oss;
    oss << "HB#1@" << hbs[0].atMs << "ms, HB#2@" << hbs[1].atMs << "ms -> delta=" << firstDeltaSec << "s";
    gCurrent->note = oss.str();
    // esp32-iot.ino:644 chup now=millis() truoc gMqtt.connect() (dong 660) va gMqtt.subscribe() (dong 665),
    // sau do dong 669 gan gLastHeartbeatMs = now thay vi millis() sau publishHeartbeat().
    check(firstDeltaSec >= 15.0 && firstDeltaSec <= 30.0,
          "Khoang cach giua HB#1 va HB#2 phai trong [15, 30]s theo contracts/asyncapi.yaml, thuc te=" +
              std::to_string(firstDeltaSec) +
              "s (do esp32-iot.ino:669 gan gLastHeartbeatMs=now chup tai dong 644 truoc gMqtt.connect() dong 660 va subscribe() dong 665)");
  }
}

// ============================================================================
// UT-FW-08: uart_bridge.cpp (CRC-16 frame validation, error counting, overflow guard)
// ============================================================================
void run_UT_FW_08() {
  beginTest("UT-FW-08", "UT-FW-CORE", "UartBridge: kiem khung CRC-16 dung/sai va chong tran bo dem dong");
  resetAllFirmwareState();

  UartBridge bridge;
  std::vector<std::string> frames;
  bridge.begin(PIN_UART_STM_RX, PIN_UART_STM_TX, UART_STM_BAUD);
  bridge.onFrame([&](const String& payload) { frames.push_back(payload.std_str()); });

  // Valid CRC-16 frame
  std::string body = "{\"readings\":{\"PH\":7.2}}";
  uint16_t crc = crc16Ccitt(reinterpret_cast<const uint8_t*>(body.data()), body.size());
  char crcHex[8];
  std::snprintf(crcHex, sizeof(crcHex), "*%04X\n", crc);
  Serial1.injectRx(body + crcHex);

  // Corrupted CRC-16 frame
  Serial1.injectRx(body + "*0000\n");

  // Plain JSON frame (bring-up compatibility)
  Serial1.injectRx("{\"readings\":{\"TEMP\":28.5}}\n");

  // Overflowed line (> 2048 bytes)
  Serial1.injectRx(std::string(2100, 'A') + "\n");

  bridge.poll();
  check(frames.size() == 2, "Chi nhan 2 frame hop le (CRC dung + JSON thuan)");
  check(bridge.stats().rxCrcErrors == 1, "Dem dung 1 loi CRC");
  check(bridge.stats().rxOverflows == 1, "Dem dung 1 loi tran bo dem");

  Serial1.clearTx();
  check(bridge.sendJson("{\"cmd\":\"RELAY\"}"), "sendJson gui thanh cong");
  check(Serial1.txLog.find("*")== Serial1.txLog.rfind("*") && Serial1.txLog.back() == '\n',
        "Khung TX dinh kem dung duoi *XXXX\\n");
}

// ============================================================================
// UT-FW-09: WiFi disconnect, 15s reconnect, 30s SoftAP fallback, 180s SoftAP idle auto-close
// ============================================================================
void run_UT_FW_09() {
  beginTest("UT-FW-09", "UT-FW-CORE", "WiFi reconnect 15s, SoftAP fallback sau 30s mat WiFi va tu dong dong SoftAP sau 180s");
  resetAllFirmwareState();
  setup();

  gCfg.wifiSsid = "PondWifi";
  WiFi.curStatus = WL_CONNECTED;
  mock_hw::resetClock(1000, 1735700000);
  pollWifi();
  check(gWifiWasConnected, "Ghi nhan trang thai WiFi da ket noi");
  if (gPortal.isApActive()) gPortal.stopAp();

  // Disconnect WiFi
  WiFi.curStatus = WL_DISCONNECTED;
  mock_hw::advanceMs(1000);
  pollWifi();
  check(!gWifiWasConnected, "Phat hien mat WiFi");
  check(!gPortal.isApActive(), "Chua mo SoftAP ngay khi moi mat WiFi");

  // After 15s -> triggers WiFi.reconnect()
  int beforeRec = WiFi.reconnectCount;
  mock_hw::advanceMs(15000);
  pollWifi();
  check(WiFi.reconnectCount == beforeRec + 1, "Goi WiFi.reconnect() sau 15s mat ket noi");
  check(!gPortal.isApActive(), "Tai 15s chua mo SoftAP fallback");

  // After 30s total disconnected -> opens SoftAP fallback
  mock_hw::advanceMs(15000);
  pollWifi();
  check(gPortal.isApActive(), "Sau 30s mat WiFi tu dong mo SoftAP fallback");

  // WiFi recovers -> stays open before 180s, auto-closes at >= 180s idle
  WiFi.curStatus = WL_CONNECTED;
  mock_hw::advanceMs(1000);
  pollWifi();
  check(gPortal.isApActive(), "Vua co lai WiFi chua dong ngay SoftAP");

  mock_hw::advanceMs(179000);
  pollWifi();
  check(gPortal.isApActive(), "Truoc 180s chua dong SoftAP");

  mock_hw::advanceMs(1000);
  pollWifi();
  check(!gPortal.isApActive(), "Sau 180s khong ai dung portal, SoftAP tu dong dong");
}

// ============================================================================
// UT-FW-10: NTP guard (no telemetry before NTP sync; heartbeat still sent; telemetry sent after NTP)
// ============================================================================
void run_UT_FW_10() {
  beginTest("UT-FW-10", "UT-FW-CORE", "NTP guard: chua co gio NTP khong gui telemetry nhung van gui heartbeat; co NTP gui du 4 kenh UTC");
  resetAllFirmwareState();
  setup();

  gCfg.wifiSsid = "PondWifi";
  gCfg.mqttHost = "broker.aquacare.test";
  gCfg.mqttPort = 8883;
  gCfg.tlsMode = TlsMode::VerifyCA;
  gCfg.caCertPem = "-----BEGIN CERTIFICATE-----\nVALID-CA\n-----END CERTIFICATE-----";
  gCfg.dataMode = DataMode::Sim;
  gCfg.adcMask = MASK_ALL;
  WiFi.curStatus = WL_CONNECTED;
  configureMqttClient();

  // Epoch = 0 (before NTP sync)
  mock_hw::resetClock(2000, 0);
  pollMqtt();
  check(gMqtt.connected(), "Ket noi MQTT thanh cong du chua dong bo NTP");
  check(gTxHeartbeatCount == 1, "Van gui heartbeat ngay khi noi MQTT du chua co NTP");

  size_t pubBefore = gMqtt.published.size();
  generateAndSendSimTelemetry();
  check(gMqtt.published.size() == pubBefore && gTxTelemetryCount == 0,
        "Chua co gio NTP: khong gui telemetry gia 1970");

  // Now NTP syncs (2027-01-01T00:00:00Z = 1798761600)
  mock_hw::g_epoch_sec = 1798761600LL;
  generateAndSendSimTelemetry();
  check(gTxTelemetryCount == 1, "Sau khi co gio NTP gui telemetry thanh cong");
  check(!gMqtt.published.empty(), "Co ban tin telemetry duoc publish");
  const auto& last = gMqtt.published.back();
  check(last.topic == "aquacare/nodes/441BF6FDCA24/telemetry" && last.qos == 1, "Topic telemetry QoS 1");
  JsonDocument doc;
  check(!deserializeJson(doc, String(last.payload)), "Telemetry payload la JSON hop le");
  check(std::string(doc["recordedAt"] | "").rfind("Z") == std::string(doc["recordedAt"] | "").size() - 1,
        "recordedAt dung dinh dang ISO 8601 UTC ket thuc bang Z");
  check(doc["readings"].is<JsonObject>(), "Co doi tuong readings");
}

}  // namespace

int main(int argc, char** argv) {
  std::string jsonOutPath;
  for (int i = 1; i + 1 < argc; ++i) {
    if (std::string(argv[i]) == "--json-out") {
      jsonOutPath = argv[i + 1];
    }
  }

  run_UT_FW_01();
  run_UT_FW_02();
  run_UT_FW_03();
  run_UT_FW_04();
  run_UT_FW_05();
  run_UT_FW_06();
  run_UT_FW_07();
  run_UT_FW_08();
  run_UT_FW_09();
  run_UT_FW_10();

  int passed = 0;
  int failed = 0;
  std::cout << "=== AquaCare ESP32-S3 Host Unit Tests (OOP-68 / OOP-33) ===\n";
  for (const auto& r : gResults) {
    if (r.passed) {
      passed++;
      std::cout << "[PASS] " << r.id << " (" << r.group << ") - " << r.title;
      if (!r.note.empty()) std::cout << " | " << r.note;
      std::cout << "\n";
    } else {
      failed++;
      std::cout << "[FAIL] " << r.id << " (" << r.group << ") - " << r.title;
      if (!r.note.empty()) std::cout << " | " << r.note;
      std::cout << "\n";
      for (const auto& f : r.failures) {
        std::cout << "       -> " << f << "\n";
      }
    }
  }
  std::cout << "Summary: " << passed << " PASSED, " << failed << " FAILED, total " << gResults.size() << "\n";

  if (!jsonOutPath.empty()) {
    std::ofstream out(jsonOutPath);
    out << "{\n";
    out << "  \"total\": " << gResults.size() << ",\n";
    out << "  \"passed\": " << passed << ",\n";
    out << "  \"failed\": " << failed << ",\n";
    out << "  \"tests\": [\n";
    for (size_t i = 0; i < gResults.size(); ++i) {
      const auto& r = gResults[i];
      out << "    {\n";
      out << "      \"id\": \"" << jsonEscape(r.id) << "\",\n";
      out << "      \"group\": \"" << jsonEscape(r.group) << "\",\n";
      out << "      \"title\": \"" << jsonEscape(r.title) << "\",\n";
      out << "      \"status\": \"" << (r.passed ? "PASSED" : "FAILED") << "\",\n";
      out << "      \"note\": \"" << jsonEscape(r.note) << "\",\n";
      out << "      \"failures\": [";
      for (size_t j = 0; j < r.failures.size(); ++j) {
        if (j > 0) out << ", ";
        out << "\"" << jsonEscape(r.failures[j]) << "\"";
      }
      out << "]\n";
      out << "    }" << (i + 1 < gResults.size() ? "," : "") << "\n";
    }
    out << "  ]\n}\n";
  }

  // Exit 0 if every core test passed and only expected product defect tests (if any) are reported in JSON;
  // callers inspect JSON per group (`UT-FW-CORE` vs `UT-FW-HB-EDGE`).
  return (failed == 0) ? 0 : 1;
}
