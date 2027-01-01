#pragma once

#include <cstdint>
#include <cstdio>
#include "Arduino.h"

enum wifi_mode_t {
  WIFI_OFF = 0,
  WIFI_STA = 1,
  WIFI_AP = 2,
  WIFI_AP_STA = 3
};

enum wl_status_t {
  WL_IDLE_STATUS = 0,
  WL_NO_SSID_AVAIL = 1,
  WL_CONNECTED = 3,
  WL_DISCONNECTED = 6
};

class IPAddress {
 public:
  IPAddress() : o_{0, 0, 0, 0} {}
  IPAddress(uint8_t a, uint8_t b, uint8_t c, uint8_t d) : o_{a, b, c, d} {}
  uint8_t operator[](int i) const { return o_[i]; }
  String toString() const {
    char buf[24];
    std::snprintf(buf, sizeof(buf), "%u.%u.%u.%u", o_[0], o_[1], o_[2], o_[3]);
    return String(buf);
  }

 private:
  uint8_t o_[4];
};

class WiFiClass {
 public:
  wifi_mode_t curMode = WIFI_OFF;
  wl_status_t curStatus = WL_DISCONNECTED;
  bool autoReconnect = false;
  IPAddress staIp{192, 168, 1, 50};
  IPAddress apIp{192, 168, 4, 1};
  int32_t curRssi = -52;
  String lastSsid;
  String lastPass;
  String apSsid;
  String apPass;
  bool apRunning = false;
  int beginCount = 0;
  int reconnectCount = 0;
  int disconnectCount = 0;

  void reset() {
    curMode = WIFI_OFF;
    curStatus = WL_DISCONNECTED;
    autoReconnect = false;
    staIp = IPAddress(192, 168, 1, 50);
    apIp = IPAddress(192, 168, 4, 1);
    curRssi = -52;
    lastSsid = "";
    lastPass = "";
    apSsid = "";
    apPass = "";
    apRunning = false;
    beginCount = 0;
    reconnectCount = 0;
    disconnectCount = 0;
  }

  bool mode(wifi_mode_t m) { curMode = m; return true; }
  wifi_mode_t getMode() const { return curMode; }
  void setAutoReconnect(bool v) { autoReconnect = v; }

  wl_status_t begin(const char* ssid, const char* pass = nullptr) {
    lastSsid = ssid ? ssid : "";
    lastPass = pass ? pass : "";
    beginCount++;
    return curStatus;
  }

  bool reconnect() {
    reconnectCount++;
    return true;
  }

  bool disconnect(bool wifioff = false) {
    (void)wifioff;
    disconnectCount++;
    curStatus = WL_DISCONNECTED;
    return true;
  }

  wl_status_t status() const { return curStatus; }
  IPAddress localIP() const { return staIp; }
  int32_t RSSI() const { return curRssi; }

  bool softAP(const char* ssid, const char* pass = nullptr) {
    apSsid = ssid ? ssid : "";
    apPass = pass ? pass : "";
    apRunning = true;
    return true;
  }

  bool softAPConfig(const IPAddress& ip, const IPAddress&, const IPAddress&) {
    apIp = ip;
    return true;
  }

  IPAddress softAPIP() const { return apIp; }

  bool softAPdisconnect(bool wifioff = false) {
    (void)wifioff;
    apRunning = false;
    return true;
  }
};

inline WiFiClass WiFi;
