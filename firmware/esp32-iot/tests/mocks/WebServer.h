#pragma once

#include <functional>
#include <map>
#include <string>
#include <utility>
#include "Arduino.h"
#include "WiFiClient.h"

enum HTTPMethod {
  HTTP_GET = 1,
  HTTP_POST = 2
};

enum HTTPAuthMethod {
  BASIC_AUTH = 0,
  DIGEST_AUTH = 1
};

class WebServer;
inline WebServer* gLastWebServer = nullptr;

class WebServer {
 public:
  explicit WebServer(uint16_t port = 80) : port_(port) { gLastWebServer = this; }

  using Handler = std::function<void()>;

  // Test inspection state
  bool started = false;
  WiFiClient activeClient;
  std::map<std::string, std::string> reqArgs;
  std::string reqHostHeader;
  bool reqAuthValid = false;
  std::string expectedAuthUser;
  std::string expectedAuthPass;

  int lastStatus = 0;
  std::string lastContentType;
  std::string lastBody;
  std::map<std::string, std::string> lastHeaders;
  bool authRequested = false;
  HTTPAuthMethod lastAuthMethod = BASIC_AUTH;

  void begin() { started = true; }
  void handleClient() {}

  void on(const char* uri, HTTPMethod method, Handler fn) {
    routes_[{method, uri ? uri : ""}] = std::move(fn);
  }

  void onNotFound(Handler fn) { notFound_ = std::move(fn); }

  void sendHeader(const String& name, const String& value, bool = false) {
    lastHeaders[name.std_str()] = value.std_str();
  }

  void send(int code, const char* contentType = "", const String& body = "") {
    lastStatus = code;
    lastContentType = contentType ? contentType : "";
    lastBody = body.std_str();
  }

  WiFiClient& client() { return activeClient; }

  bool authenticate(const char* username, const char* password) {
    expectedAuthUser = username ? username : "";
    expectedAuthPass = password ? password : "";
    return reqAuthValid;
  }

  void requestAuthentication(HTTPAuthMethod mode = BASIC_AUTH, const char* = nullptr, const String& = "") {
    authRequested = true;
    lastAuthMethod = mode;
    lastStatus = 401;
  }

  String hostHeader() const { return String(reqHostHeader); }

  bool hasArg(const char* name) const {
    return name && reqArgs.find(name) != reqArgs.end();
  }

  String arg(const char* name) const {
    if (!name) return "";
    auto it = reqArgs.find(name);
    return (it == reqArgs.end()) ? String("") : String(it->second);
  }

  int args() const { return static_cast<int>(reqArgs.size()); }

  void simulate(HTTPMethod method,
                const std::string& uri,
                const IPAddress& remoteIp,
                bool authValid = false,
                const std::map<std::string, std::string>& formArgs = {},
                const std::string& hostHdr = "") {
    activeClient.mockRemoteIp = remoteIp;
    reqAuthValid = authValid;
    reqArgs = formArgs;
    reqHostHeader = hostHdr;
    lastStatus = 0;
    lastContentType.clear();
    lastBody.clear();
    lastHeaders.clear();
    authRequested = false;

    auto it = routes_.find({method, uri});
    if (it != routes_.end()) {
      it->second();
    } else if (notFound_) {
      notFound_();
    }
  }

 private:
  uint16_t port_;
  std::map<std::pair<HTTPMethod, std::string>, Handler> routes_;
  Handler notFound_;
};
