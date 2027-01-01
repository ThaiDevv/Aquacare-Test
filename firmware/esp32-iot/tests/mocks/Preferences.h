#pragma once

#include <cstdint>
#include <map>
#include <string>
#include "Arduino.h"

class Preferences {
 public:
  struct Entry {
    std::string strVal;
    uint64_t numVal = 0;
  };

  static std::map<std::string, std::map<std::string, Entry>>& store() {
    static std::map<std::string, std::map<std::string, Entry>> db;
    return db;
  }

  static void clearAll() { store().clear(); }

  bool begin(const char* ns, bool readOnly = false) {
    ns_ = ns ? ns : "";
    readOnly_ = readOnly;
    opened_ = true;
    return true;
  }

  void end() { opened_ = false; }

  bool clear() {
    if (!opened_ || readOnly_) return false;
    store()[ns_].clear();
    return true;
  }

  bool remove(const char* key) {
    if (!opened_ || readOnly_ || !key) return false;
    return store()[ns_].erase(key) > 0;
  }

  size_t putString(const char* key, const String& value) {
    if (!opened_ || readOnly_ || !key) return 0;
    store()[ns_][key].strVal = value.std_str();
    return value.length();
  }

  String getString(const char* key, const String& def = "") {
    if (!opened_ || !key) return def;
    auto& nsMap = store()[ns_];
    auto it = nsMap.find(key);
    if (it == nsMap.end()) return def;
    return String(it->second.strVal);
  }

  size_t putUChar(const char* key, uint8_t value) {
    if (!opened_ || readOnly_ || !key) return 0;
    store()[ns_][key].numVal = value;
    return 1;
  }

  uint8_t getUChar(const char* key, uint8_t def = 0) {
    if (!opened_ || !key) return def;
    auto& nsMap = store()[ns_];
    auto it = nsMap.find(key);
    if (it == nsMap.end()) return def;
    return static_cast<uint8_t>(it->second.numVal);
  }

  size_t putUShort(const char* key, uint16_t value) {
    if (!opened_ || readOnly_ || !key) return 0;
    store()[ns_][key].numVal = value;
    return sizeof(uint16_t);
  }

  uint16_t getUShort(const char* key, uint16_t def = 0) {
    if (!opened_ || !key) return def;
    auto& nsMap = store()[ns_];
    auto it = nsMap.find(key);
    if (it == nsMap.end()) return def;
    return static_cast<uint16_t>(it->second.numVal);
  }

  size_t putULong64(const char* key, uint64_t value) {
    if (!opened_ || readOnly_ || !key) return 0;
    store()[ns_][key].numVal = value;
    return sizeof(uint64_t);
  }

  uint64_t getULong64(const char* key, uint64_t def = 0) {
    if (!opened_ || !key) return def;
    auto& nsMap = store()[ns_];
    auto it = nsMap.find(key);
    if (it == nsMap.end()) return def;
    return it->second.numVal;
  }

 private:
  std::string ns_;
  bool readOnly_ = false;
  bool opened_ = false;
};
