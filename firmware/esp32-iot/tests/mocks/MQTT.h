#pragma once

#include <functional>
#include <string>
#include <vector>
#include "Arduino.h"
#include "WiFiClient.h"

enum lwmqtt_err_t {
  LWMQTT_SUCCESS = 0,
  LWMQTT_NETWORK_FAILED_CONNECT = -3,
  LWMQTT_CONNECTION_DENIED = -10
};

enum lwmqtt_return_code_t {
  LWMQTT_CONNECTION_ACCEPTED = 0,
  LWMQTT_BAD_USERNAME_OR_PASSWORD = 4,
  LWMQTT_NOT_AUTHORIZED = 5
};

struct PublishedMessage {
  uint32_t atMs = 0;
  std::string topic;
  std::string payload;
  bool retained = false;
  int qos = 0;
};

class MQTTClient {
 public:
  explicit MQTTClient(int = 128, int = 128) {}

  using MessageCb = std::function<void(String&, String&)>;

  std::string host;
  uint16_t port = 0;
  WiFiClient* net = nullptr;
  int keepAlive = 60;
  bool cleanSession = true;
  int timeoutMs = 5000;
  MessageCb cb;

  bool isConnected = false;
  bool nextConnectResult = true;
  uint32_t connectDurationMs = 0;
  uint32_t subscribeDurationMs = 0;
  lwmqtt_err_t nextErr = LWMQTT_SUCCESS;
  lwmqtt_return_code_t nextRc = LWMQTT_CONNECTION_ACCEPTED;
  bool nextPublishOk = true;

  int connectCalls = 0;
  int disconnectCalls = 0;
  int loopCalls = 0;
  std::string lastClientId;
  std::string lastUser;
  std::string lastPass;
  std::vector<std::string> subscriptions;
  std::vector<PublishedMessage> published;

  void reset() {
    host.clear();
    port = 0;
    net = nullptr;
    isConnected = false;
    nextConnectResult = true;
    connectDurationMs = 0;
    subscribeDurationMs = 0;
    nextErr = LWMQTT_SUCCESS;
    nextRc = LWMQTT_CONNECTION_ACCEPTED;
    nextPublishOk = true;
    connectCalls = 0;
    disconnectCalls = 0;
    loopCalls = 0;
    lastClientId.clear();
    lastUser.clear();
    lastPass.clear();
    subscriptions.clear();
    published.clear();
  }

  void begin(const char* h, uint16_t p, WiFiClient& n) {
    host = h ? h : "";
    port = p;
    net = &n;
  }

  void setOptions(int ka, bool cs, int to) {
    keepAlive = ka;
    cleanSession = cs;
    timeoutMs = to;
  }

  void onMessage(MessageCb fn) { cb = fn; }

  bool connect(const char* clientId, const char* user = nullptr, const char* pass = nullptr) {
    connectCalls++;
    lastClientId = clientId ? clientId : "";
    lastUser = user ? user : "";
    lastPass = pass ? pass : "";
    if (connectDurationMs > 0) {
      mock_hw::advanceMs(connectDurationMs);
    }
    if (nextConnectResult) {
      isConnected = true;
      nextErr = LWMQTT_SUCCESS;
      nextRc = LWMQTT_CONNECTION_ACCEPTED;
      return true;
    }
    isConnected = false;
    return false;
  }

  bool disconnect() {
    disconnectCalls++;
    isConnected = false;
    return true;
  }

  bool connected() const { return isConnected; }

  bool loop() {
    loopCalls++;
    return isConnected;
  }

  bool subscribe(const String& topic, int = 0) {
    if (subscribeDurationMs > 0) {
      mock_hw::advanceMs(subscribeDurationMs);
    }
    subscriptions.push_back(topic.std_str());
    return true;
  }

  bool publish(const String& topic, const String& payload, bool retained = false, int qos = 0) {
    if (!isConnected || !nextPublishOk) return false;
    published.push_back({mock_hw::g_millis, topic.std_str(), payload.std_str(), retained, qos});
    return true;
  }

  lwmqtt_err_t lastError() const { return nextErr; }
  lwmqtt_return_code_t returnCode() const { return nextRc; }
};
