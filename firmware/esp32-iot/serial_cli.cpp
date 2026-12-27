#include "serial_cli.h"

namespace aquacare {

void SerialCli::begin(DeviceConfig* cfg, const CliCallbacks& cbs) {
  cfg_ = cfg;
  cbs_ = cbs;
  lineBuf_.reserve(256);
}

void SerialCli::poll() {
  while (Serial.available() > 0) {
    int ch = Serial.read();
    if (ch < 0) break;
    char c = static_cast<char>(ch);

    if (c == '\r') continue;
    if (c == '\n') {
      String cmd = lineBuf_;
      lineBuf_ = "";
      cmd.trim();
      if (!cmd.isEmpty()) {
        executeLine(cmd);
      }
      continue;
    }

    if (lineBuf_.length() < kMaxLineLen) {
      lineBuf_ += c;
    }
  }
}

int SerialCli::tokenize(const String& line, String tokens[], int maxTokens) {
  int count = 0;
  size_t i = 0;
  size_t n = line.length();

  while (i < n && count < maxTokens) {
    while (i < n && (line[i] == ' ' || line[i] == '\t')) ++i;
    if (i >= n) break;

    String tok;
    if (line[i] == '"' || line[i] == '\'') {
      char quote = line[i++];
      while (i < n && line[i] != quote) {
        if (line[i] == '\\' && i + 1 < n) {
          ++i;
        }
        tok += line[i++];
      }
      if (i < n && line[i] == quote) ++i;
    } else {
      while (i < n && line[i] != ' ' && line[i] != '\t') {
        tok += line[i++];
      }
    }
    tokens[count++] = tok;
  }
  return count;
}

void SerialCli::printHelp() {
  Serial.println(F("\n=== AquaCare ESP32-S3 Serial CLI ==="));
  Serial.println(F("  help                                  - Show this command list"));
  Serial.println(F("  status                                - Show device, WiFi, MQTT, UART status"));
  Serial.println(F("  set wifi <ssid> [pass]                - Save WiFi credentials (quote if spaces)"));
  Serial.println(F("  set mqtt <host> <port> [user] [pass]  - Save MQTT broker settings"));
  Serial.println(F("  set tls <off|insecure|ca>             - Set MQTT TLS mode"));
  Serial.println(F("  set mode <uart|sim>                   - Set data mode (uart=STM32, sim=test)"));
  Serial.println(F("  set interval <tel_sec> [hb_sec]       - Set telemetry & heartbeat (15-30s) intervals"));
  Serial.println(F("  ap <on|off>                           - Start or stop SoftAP Captive Portal"));
  Serial.println(F("  sim-once                              - Publish/buffer one simulated telemetry sample"));
  Serial.println(F("  uart-tx <json>                        - Send raw JSON frame with CRC16 to STM32 UART1"));
  Serial.println(F("  reset-cfg                             - Erase NVS config and restore defaults"));
  Serial.println(F("  reboot                                - Restart ESP32-S3"));
  Serial.println(F("===================================="));
}

void SerialCli::printStatus() {
  if (!cfg_ || !cbs_.getStatus) return;
  RuntimeStatus st = cbs_.getStatus();

  Serial.println(F("\n--- AquaCare Node Status ---"));
  Serial.printf("Firmware   : %s (%s)\n", FW_VERSION, BOARD_MODEL);
  Serial.printf("Chip       : %s rev %d | Flash: %u MB | PSRAM: %u MB (%s) | FreeHeap: %u B\n",
                ESP.getChipModel(),
                ESP.getChipRevision(),
                static_cast<unsigned>(ESP.getFlashChipSize() / (1024 * 1024)),
                static_cast<unsigned>(ESP.getPsramSize() / (1024 * 1024)),
                psramFound() ? "yes" : "no",
                static_cast<unsigned>(ESP.getFreeHeap()));
  Serial.printf("MAC        : %s (MQTT: %s)\n", st.macColon.c_str(), st.macCompact.c_str());
  Serial.printf("Uptime     : %llu s | Time(UTC): %s (%s)\n",
                static_cast<unsigned long long>(st.uptimeSec),
                st.isoTime.c_str(),
                st.ntpSynced ? "NTP" : "chưa có giờ NTP");
  Serial.printf("SoftAP     : %s | SSID=%s | PASS=%s | IP=%s\n",
                st.apActive ? "ON" : "OFF",
                st.apSsid.c_str(),
                st.portalPass.c_str(),
                st.apActive ? st.apIp.c_str() : "-");
  Serial.printf("WiFi STA   : %s | SSID=%s | Pass=%s | IP=%s | RSSI=%ld dBm\n",
                st.wifiConnected ? "CONNECTED" : "DISCONNECTED",
                cfg_->wifiSsid.isEmpty() ? "(unset)" : cfg_->wifiSsid.c_str(),
                cfg_->wifiPass.isEmpty() ? "(empty)" : "***",
                st.wifiConnected ? st.wifiIp.c_str() : "-",
                static_cast<long>(st.rssi));
  Serial.printf("MQTT       : %s | %s:%u | TLS=%s | User=%s | Pass=%s\n",
                st.mqttConnected ? "CONNECTED" : "DISCONNECTED",
                cfg_->mqttHost.c_str(),
                cfg_->mqttPort,
                tlsModeToStr(cfg_->tlsMode),
                cfg_->mqttUser.isEmpty() ? st.macCompact.c_str() : cfg_->mqttUser.c_str(),
                cfg_->mqttPass.isEmpty() ? "(empty)" : "***");
  if (!st.mqttConnected && !st.mqttLastDetail.isEmpty()) {
    Serial.printf("MQTT Info  : %s (err=%d rc=%d)\n",
                  st.mqttLastDetail.c_str(), st.mqttLastError, st.mqttReturnCode);
  }
  Serial.printf("Topics     : tel=%s | hb=%s | cmd=%s | ack=%s\n",
                topicTelemetry(st.macCompact).c_str(),
                topicHeartbeat(st.macCompact).c_str(),
                topicCommands(st.macCompact).c_str(),
                topicAck(st.macCompact).c_str());
  Serial.printf("Data Mode  : %s | adcMask=0x%X | telInt=%us | hbInt=%us | nextSeq=%llu\n",
                dataModeToStr(cfg_->dataMode),
                cfg_->adcMask,
                cfg_->telemetryIntervalSec,
                cfg_->heartbeatIntervalSec,
                static_cast<unsigned long long>(st.nextSeq));
  Serial.printf("Counters   : hb=%lu | tel=%lu | cmd=%lu | offlineBuf=%lu/%lu (overflow=%s)\n",
                static_cast<unsigned long>(st.txHeartbeatCount),
                static_cast<unsigned long>(st.txTelemetryCount),
                static_cast<unsigned long>(st.rxCommandCount),
                static_cast<unsigned long>(st.offlineBuffered),
                static_cast<unsigned long>(st.offlineCapacity),
                st.offlineOverflowed ? "yes" : "no");
  Serial.printf("UART1 STM32: RX=GPIO%u TX=GPIO%u @ %lu | rxFrames=%lu crcErr=%lu txFrames=%lu\n",
                PIN_UART_STM_RX,
                PIN_UART_STM_TX,
                static_cast<unsigned long>(UART_STM_BAUD),
                static_cast<unsigned long>(st.uart.rxFrames),
                static_cast<unsigned long>(st.uart.rxCrcErrors),
                static_cast<unsigned long>(st.uart.txFrames));
  Serial.println(F("----------------------------"));
}

void SerialCli::executeLine(const String& rawLine) {
  if (!cfg_) return;

  // Special-case uart-tx so raw JSON keeps quotes intact
  if (rawLine.startsWith("uart-tx ")) {
    String payload = rawLine.substring(8);
    payload.trim();
    if (payload.isEmpty()) {
      Serial.println(F("[CLI] Usage: uart-tx <json>"));
      return;
    }
    bool ok = cbs_.sendUartJson && cbs_.sendUartJson(payload);
    Serial.printf("[CLI] uart-tx: %s\n", ok ? "OK" : "FAILED");
    return;
  }

  String tok[8];
  int argc = tokenize(rawLine, tok, 8);
  if (argc <= 0) return;

  String cmd = tok[0];
  cmd.toLowerCase();

  if (cmd == "help" || cmd == "?") {
    printHelp();
    return;
  }
  if (cmd == "status") {
    printStatus();
    return;
  }
  if (cmd == "reset-cfg") {
    Serial.println(F("[CLI] Resetting NVS configuration..."));
    if (cbs_.resetConfig) cbs_.resetConfig();
    return;
  }
  if (cmd == "reboot") {
    Serial.println(F("[CLI] Rebooting ESP32-S3..."));
    delay(100);
    if (cbs_.reboot) cbs_.reboot();
    return;
  }
  if (cmd == "sim-once") {
    if (cbs_.triggerSimOnce) cbs_.triggerSimOnce();
    return;
  }
  if (cmd == "ap") {
    if (argc < 2) {
      Serial.println(F("[CLI] Usage: ap <on|off>"));
      return;
    }
    String v = tok[1];
    v.toLowerCase();
    if (v == "on" || v == "1") {
      if (cbs_.setAp) cbs_.setAp(true);
    } else if (v == "off" || v == "0") {
      if (cbs_.setAp) cbs_.setAp(false);
    } else {
      Serial.println(F("[CLI] Usage: ap <on|off>"));
    }
    return;
  }

  if (cmd == "set") {
    if (argc < 3) {
      Serial.println(F("[CLI] Missing arguments. Type 'help' for usage."));
      return;
    }
    String sub = tok[1];
    sub.toLowerCase();
    DeviceConfig next = *cfg_;

    if (sub == "wifi") {
      next.wifiSsid = tok[2];
      next.wifiPass = (argc >= 4) ? tok[3] : "";
      if (cbs_.applyConfig && cbs_.applyConfig(next)) {
        Serial.printf("[CLI] Saved WiFi SSID='%s' (pass=%s)\n",
                      next.wifiSsid.c_str(),
                      next.wifiPass.isEmpty() ? "empty" : "***");
      } else {
        Serial.println(F("[CLI] Failed to save WiFi config."));
      }
      return;
    }

    if (sub == "mqtt") {
      if (argc < 4) {
        Serial.println(F("[CLI] Usage: set mqtt <host> <port> [user] [pass]"));
        return;
      }
      int port = tok[3].toInt();
      if (port < 1 || port > 65535) {
        Serial.println(F("[CLI] Invalid port (1..65535)."));
        return;
      }
      next.mqttHost = tok[2];
      next.mqttPort = static_cast<uint16_t>(port);
      if (argc >= 5) next.mqttUser = tok[4];
      if (argc >= 6) next.mqttPass = tok[5];
      if (cbs_.applyConfig && cbs_.applyConfig(next)) {
        Serial.printf("[CLI] Saved MQTT %s:%u user='%s' pass=%s\n",
                      next.mqttHost.c_str(),
                      next.mqttPort,
                      next.mqttUser.c_str(),
                      next.mqttPass.isEmpty() ? "empty" : "***");
      } else {
        Serial.println(F("[CLI] Failed to save MQTT config."));
      }
      return;
    }

    if (sub == "tls") {
      TlsMode tm = next.tlsMode;
      if (!parseTlsMode(tok[2], tm)) {
        Serial.println(F("[CLI] Invalid TLS mode. Use: off | insecure | ca"));
        return;
      }
      next.tlsMode = tm;
      if (cbs_.applyConfig && cbs_.applyConfig(next)) {
        Serial.printf("[CLI] Saved TLS mode=%s\n", tlsModeToStr(tm));
      }
      return;
    }

    if (sub == "mode") {
      DataMode dm = next.dataMode;
      if (!parseDataMode(tok[2], dm)) {
        Serial.println(F("[CLI] Invalid data mode. Use: uart | sim"));
        return;
      }
      next.dataMode = dm;
      if (cbs_.applyConfig && cbs_.applyConfig(next)) {
        Serial.printf("[CLI] Saved data mode=%s\n", dataModeToStr(dm));
      }
      return;
    }

    if (sub == "interval") {
      int tel = tok[2].toInt();
      if (tel < 1 || tel > 3600) {
        Serial.println(F("[CLI] Telemetry interval must be 1..3600 sec."));
        return;
      }
      next.telemetryIntervalSec = static_cast<uint16_t>(tel);
      if (argc >= 4) {
        int hb = tok[3].toInt();
        if (hb < MIN_HEARTBEAT_INTERVAL_SEC || hb > MAX_HEARTBEAT_INTERVAL_SEC) {
          Serial.printf("[CLI] Heartbeat interval must be %u..%u sec (asyncapi.yaml).\n",
                        MIN_HEARTBEAT_INTERVAL_SEC, MAX_HEARTBEAT_INTERVAL_SEC);
          return;
        }
        next.heartbeatIntervalSec = static_cast<uint16_t>(hb);
      }
      if (cbs_.applyConfig && cbs_.applyConfig(next)) {
        Serial.printf("[CLI] Saved intervals: telemetry=%us heartbeat=%us\n",
                      next.telemetryIntervalSec, next.heartbeatIntervalSec);
      }
      return;
    }

    Serial.printf("[CLI] Unknown setting '%s'. Type 'help'.\n", sub.c_str());
    return;
  }

  Serial.printf("[CLI] Unknown command '%s'. Type 'help'.\n", cmd.c_str());
}

}  // namespace aquacare
