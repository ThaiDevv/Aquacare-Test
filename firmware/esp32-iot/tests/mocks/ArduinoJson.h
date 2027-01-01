#pragma once

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <memory>
#include <sstream>
#include <string>
#include <vector>
#include "Arduino.h"

class DeserializationError {
 public:
  enum Code { Ok = 0, InvalidInput = 1, EmptyInput = 2 };
  DeserializationError(Code c = Ok) : code_(c) {}
  explicit operator bool() const { return code_ != Ok; }
  bool operator==(Code c) const { return code_ == c; }
  bool operator!=(Code c) const { return code_ != c; }
  const char* c_str() const {
    switch (code_) {
      case Ok: return "Ok";
      case EmptyInput: return "EmptyInput";
      default: return "InvalidInput";
    }
  }

 private:
  Code code_;
};

struct JsonValue {
  enum class Type { Null, Bool, Int, UInt, Double, String, Object, Array };
  Type type = Type::Null;
  bool bVal = false;
  int64_t iVal = 0;
  uint64_t uVal = 0;
  double dVal = 0.0;
  std::string sVal;
  std::map<std::string, std::shared_ptr<JsonValue>> obj;
  std::vector<std::shared_ptr<JsonValue>> arr;
};

class JsonKey {
 public:
  explicit JsonKey(const std::string& k) : k_(k) {}
  const char* c_str() const { return k_.c_str(); }
 private:
  std::string k_;
};

class JsonObjectConst;
class JsonObject;
class JsonArray;

class JsonVariantConst {
 public:
  explicit JsonVariantConst(std::shared_ptr<JsonValue> v = nullptr) : v_(std::move(v)) {}

  template <typename T>
  bool is() const;

  template <typename T>
  T as() const;

  const char* operator|(const char* def) const {
    if (v_ && v_->type == JsonValue::Type::String) return v_->sVal.c_str();
    return def;
  }

  bool operator|(bool def) const {
    if (v_ && v_->type == JsonValue::Type::Bool) return v_->bVal;
    return def;
  }

  int operator|(int def) const {
    if (!v_) return def;
    if (v_->type == JsonValue::Type::Int) return static_cast<int>(v_->iVal);
    if (v_->type == JsonValue::Type::UInt) return static_cast<int>(v_->uVal);
    if (v_->type == JsonValue::Type::Double) return static_cast<int>(v_->dVal);
    return def;
  }

  std::shared_ptr<JsonValue> raw() const { return v_; }

 protected:
  std::shared_ptr<JsonValue> v_;
};

class JsonPairConst {
 public:
  JsonPairConst(const std::string& k, std::shared_ptr<JsonValue> v) : key_(k), val_(std::move(v)) {}
  JsonKey key() const { return key_; }
  JsonVariantConst value() const { return val_; }
 private:
  JsonKey key_;
  JsonVariantConst val_;
};

class JsonObjectConst {
 public:
  explicit JsonObjectConst(std::shared_ptr<JsonValue> v = nullptr) : v_(std::move(v)) {}
  bool isNull() const { return !v_ || v_->type != JsonValue::Type::Object; }
  size_t size() const { return isNull() ? 0 : v_->obj.size(); }
  std::shared_ptr<JsonValue> raw() const { return v_; }

  class Iterator {
   public:
    using MapIt = std::map<std::string, std::shared_ptr<JsonValue>>::const_iterator;
    explicit Iterator(MapIt it) : it_(it) {}
    bool operator!=(const Iterator& o) const { return it_ != o.it_; }
    Iterator& operator++() { ++it_; return *this; }
    JsonPairConst operator*() const { return JsonPairConst(it_->first, it_->second); }
   private:
    MapIt it_;
  };

  Iterator begin() const {
    static const std::map<std::string, std::shared_ptr<JsonValue>> empty;
    return Iterator(isNull() ? empty.begin() : v_->obj.begin());
  }
  Iterator end() const {
    static const std::map<std::string, std::shared_ptr<JsonValue>> empty;
    return Iterator(isNull() ? empty.end() : v_->obj.end());
  }

 private:
  std::shared_ptr<JsonValue> v_;
};

class JsonVariant : public JsonVariantConst {
 public:
  explicit JsonVariant(std::shared_ptr<JsonValue> v) : JsonVariantConst(std::move(v)) {}

  JsonVariant& operator=(const char* s) {
    v_->type = JsonValue::Type::String;
    v_->sVal = s ? s : "";
    return *this;
  }
  JsonVariant& operator=(const String& s) {
    v_->type = JsonValue::Type::String;
    v_->sVal = s.std_str();
    return *this;
  }
  JsonVariant& operator=(bool b) {
    v_->type = JsonValue::Type::Bool;
    v_->bVal = b;
    return *this;
  }
  JsonVariant& operator=(int x) {
    v_->type = JsonValue::Type::Int;
    v_->iVal = x;
    return *this;
  }
  JsonVariant& operator=(long x) {
    v_->type = JsonValue::Type::Int;
    v_->iVal = x;
    return *this;
  }
  JsonVariant& operator=(uint8_t x) {
    v_->type = JsonValue::Type::UInt;
    v_->uVal = x;
    return *this;
  }
  JsonVariant& operator=(uint16_t x) {
    v_->type = JsonValue::Type::UInt;
    v_->uVal = x;
    return *this;
  }
  JsonVariant& operator=(uint32_t x) {
    v_->type = JsonValue::Type::UInt;
    v_->uVal = x;
    return *this;
  }
  JsonVariant& operator=(uint64_t x) {
    v_->type = JsonValue::Type::UInt;
    v_->uVal = x;
    return *this;
  }
  JsonVariant& operator=(double d) {
    v_->type = JsonValue::Type::Double;
    v_->dVal = d;
    return *this;
  }

  template <typename T>
  T to();

  bool set(JsonObjectConst src) {
    if (src.isNull()) return false;
    v_->type = JsonValue::Type::Object;
    v_->obj = src.raw()->obj;
    return true;
  }
};

class JsonObject {
 public:
  explicit JsonObject(std::shared_ptr<JsonValue> v = nullptr) : v_(std::move(v)) {}

  JsonVariant operator[](const char* key) {
    if (v_->type != JsonValue::Type::Object) {
      v_->type = JsonValue::Type::Object;
      v_->obj.clear();
    }
    auto& slot = v_->obj[key ? key : ""];
    if (!slot) slot = std::make_shared<JsonValue>();
    return JsonVariant(slot);
  }

  JsonVariant operator[](const String& key) { return (*this)[key.c_str()]; }
  JsonVariant operator[](const JsonKey& key) { return (*this)[key.c_str()]; }

  operator JsonObjectConst() const { return JsonObjectConst(v_); }

  std::shared_ptr<JsonValue> raw() const { return v_; }

 private:
  std::shared_ptr<JsonValue> v_;
};

class JsonArray {
 public:
  explicit JsonArray(std::shared_ptr<JsonValue> v = nullptr) : v_(std::move(v)) {}

  template <typename T>
  T add();

  std::shared_ptr<JsonValue> raw() const { return v_; }

 private:
  std::shared_ptr<JsonValue> v_;
};

template <>
inline JsonObject JsonVariant::to<JsonObject>() {
  v_->type = JsonValue::Type::Object;
  v_->obj.clear();
  return JsonObject(v_);
}

template <>
inline JsonArray JsonVariant::to<JsonArray>() {
  v_->type = JsonValue::Type::Array;
  v_->arr.clear();
  return JsonArray(v_);
}

template <>
inline JsonObject JsonArray::add<JsonObject>() {
  if (v_->type != JsonValue::Type::Array) {
    v_->type = JsonValue::Type::Array;
    v_->arr.clear();
  }
  auto elem = std::make_shared<JsonValue>();
  elem->type = JsonValue::Type::Object;
  v_->arr.push_back(elem);
  return JsonObject(elem);
}

template <>
inline bool JsonVariantConst::is<const char*>() const {
  return v_ && v_->type == JsonValue::Type::String;
}
template <>
inline bool JsonVariantConst::is<int>() const {
  return v_ && (v_->type == JsonValue::Type::Int || v_->type == JsonValue::Type::UInt);
}
template <>
inline bool JsonVariantConst::is<uint32_t>() const {
  return v_ && ((v_->type == JsonValue::Type::UInt && v_->uVal <= UINT32_MAX) ||
                (v_->type == JsonValue::Type::Int && v_->iVal >= 0 && v_->iVal <= UINT32_MAX));
}
template <>
inline bool JsonVariantConst::is<uint64_t>() const {
  return v_ && (v_->type == JsonValue::Type::UInt || (v_->type == JsonValue::Type::Int && v_->iVal >= 0));
}
template <>
inline bool JsonVariantConst::is<JsonObject>() const {
  return v_ && v_->type == JsonValue::Type::Object;
}
template <>
inline bool JsonVariantConst::is<JsonObjectConst>() const {
  return v_ && v_->type == JsonValue::Type::Object;
}

template <>
inline const char* JsonVariantConst::as<const char*>() const {
  return (v_ && v_->type == JsonValue::Type::String) ? v_->sVal.c_str() : nullptr;
}
template <>
inline int JsonVariantConst::as<int>() const {
  if (!v_) return 0;
  if (v_->type == JsonValue::Type::Int) return static_cast<int>(v_->iVal);
  if (v_->type == JsonValue::Type::UInt) return static_cast<int>(v_->uVal);
  if (v_->type == JsonValue::Type::Double) return static_cast<int>(v_->dVal);
  return 0;
}
template <>
inline uint32_t JsonVariantConst::as<uint32_t>() const {
  if (!v_) return 0;
  if (v_->type == JsonValue::Type::UInt) return static_cast<uint32_t>(v_->uVal);
  if (v_->type == JsonValue::Type::Int && v_->iVal >= 0) return static_cast<uint32_t>(v_->iVal);
  return 0;
}
template <>
inline uint64_t JsonVariantConst::as<uint64_t>() const {
  if (!v_) return 0;
  if (v_->type == JsonValue::Type::UInt) return v_->uVal;
  if (v_->type == JsonValue::Type::Int && v_->iVal >= 0) return static_cast<uint64_t>(v_->iVal);
  return 0;
}
template <>
inline double JsonVariantConst::as<double>() const {
  if (!v_) return 0.0;
  if (v_->type == JsonValue::Type::Double) return v_->dVal;
  if (v_->type == JsonValue::Type::Int) return static_cast<double>(v_->iVal);
  if (v_->type == JsonValue::Type::UInt) return static_cast<double>(v_->uVal);
  return 0.0;
}
template <>
inline JsonObjectConst JsonVariantConst::as<JsonObjectConst>() const {
  return JsonObjectConst((v_ && v_->type == JsonValue::Type::Object) ? v_ : nullptr);
}

class JsonDocument {
 public:
  JsonDocument() : root_(std::make_shared<JsonValue>()) {}

  JsonVariant operator[](const char* key) {
    if (root_->type != JsonValue::Type::Object) {
      root_->type = JsonValue::Type::Object;
      root_->obj.clear();
    }
    auto& slot = root_->obj[key ? key : ""];
    if (!slot) slot = std::make_shared<JsonValue>();
    return JsonVariant(slot);
  }

  JsonVariant operator[](const String& key) { return (*this)[key.c_str()]; }
  JsonVariant operator[](const JsonKey& key) { return (*this)[key.c_str()]; }

  operator JsonObjectConst() const { return JsonObjectConst(root_); }

  template <typename T>
  T to() {
    return JsonVariant(root_).to<T>();
  }

  template <typename T>
  bool is() const {
    return JsonVariantConst(root_).is<T>();
  }

  template <typename T>
  T as() const {
    return JsonVariantConst(root_).as<T>();
  }

  std::shared_ptr<JsonValue> raw() const { return root_; }
  void setRaw(std::shared_ptr<JsonValue> v) { root_ = std::move(v); }

 private:
  std::shared_ptr<JsonValue> root_;
};

namespace aquacare_json_detail {

inline void escapeJsonString(const std::string& s, std::string& out) {
  out.push_back('"');
  for (unsigned char c : s) {
    switch (c) {
      case '"': out += "\\\""; break;
      case '\\': out += "\\\\"; break;
      case '\b': out += "\\b"; break;
      case '\f': out += "\\f"; break;
      case '\n': out += "\\n"; break;
      case '\r': out += "\\r"; break;
      case '\t': out += "\\t"; break;
      default:
        if (c < 0x20) {
          char buf[8];
          std::snprintf(buf, sizeof(buf), "\\u%04x", c);
          out += buf;
        } else {
          out.push_back(static_cast<char>(c));
        }
        break;
    }
  }
  out.push_back('"');
}

inline void serializeValue(const std::shared_ptr<JsonValue>& v, std::string& out) {
  if (!v || v->type == JsonValue::Type::Null) {
    out += "null";
    return;
  }
  switch (v->type) {
    case JsonValue::Type::Bool:
      out += v->bVal ? "true" : "false";
      break;
    case JsonValue::Type::Int:
      out += std::to_string(v->iVal);
      break;
    case JsonValue::Type::UInt:
      out += std::to_string(v->uVal);
      break;
    case JsonValue::Type::Double: {
      char buf[64];
      std::snprintf(buf, sizeof(buf), "%.6g", v->dVal);
      out += buf;
      break;
    }
    case JsonValue::Type::String:
      escapeJsonString(v->sVal, out);
      break;
    case JsonValue::Type::Object: {
      out.push_back('{');
      bool first = true;
      for (const auto& kv : v->obj) {
        if (!first) out.push_back(',');
        first = false;
        escapeJsonString(kv.first, out);
        out.push_back(':');
        serializeValue(kv.second, out);
      }
      out.push_back('}');
      break;
    }
    case JsonValue::Type::Array: {
      out.push_back('[');
      for (size_t i = 0; i < v->arr.size(); ++i) {
        if (i > 0) out.push_back(',');
        serializeValue(v->arr[i], out);
      }
      out.push_back(']');
      break;
    }
    default:
      out += "null";
      break;
  }
}

class MiniParser {
 public:
  explicit MiniParser(const std::string& s) : s_(s) {}

  bool parse(std::shared_ptr<JsonValue>& out) {
    skipWs();
    if (!parseValue(out)) return false;
    skipWs();
    return pos_ == s_.size();
  }

 private:
  const std::string& s_;
  size_t pos_ = 0;

  void skipWs() {
    while (pos_ < s_.size() && std::isspace(static_cast<unsigned char>(s_[pos_]))) ++pos_;
  }

  bool parseValue(std::shared_ptr<JsonValue>& out) {
    skipWs();
    if (pos_ >= s_.size()) return false;
    char c = s_[pos_];
    if (c == '{') return parseObject(out);
    if (c == '[') return parseArray(out);
    if (c == '"') {
      std::string str;
      if (!parseString(str)) return false;
      out = std::make_shared<JsonValue>();
      out->type = JsonValue::Type::String;
      out->sVal = std::move(str);
      return true;
    }
    if (s_.compare(pos_, 4, "true") == 0) {
      pos_ += 4;
      out = std::make_shared<JsonValue>();
      out->type = JsonValue::Type::Bool;
      out->bVal = true;
      return true;
    }
    if (s_.compare(pos_, 5, "false") == 0) {
      pos_ += 5;
      out = std::make_shared<JsonValue>();
      out->type = JsonValue::Type::Bool;
      out->bVal = false;
      return true;
    }
    if (s_.compare(pos_, 4, "null") == 0) {
      pos_ += 4;
      out = std::make_shared<JsonValue>();
      out->type = JsonValue::Type::Null;
      return true;
    }
    return parseNumber(out);
  }

  bool parseString(std::string& out) {
    if (pos_ >= s_.size() || s_[pos_] != '"') return false;
    ++pos_;
    out.clear();
    while (pos_ < s_.size()) {
      char c = s_[pos_++];
      if (c == '"') return true;
      if (c == '\\') {
        if (pos_ >= s_.size()) return false;
        char e = s_[pos_++];
        switch (e) {
          case '"': out.push_back('"'); break;
          case '\\': out.push_back('\\'); break;
          case '/': out.push_back('/'); break;
          case 'n': out.push_back('\n'); break;
          case 'r': out.push_back('\r'); break;
          case 't': out.push_back('\t'); break;
          default: out.push_back(e); break;
        }
      } else {
        out.push_back(c);
      }
    }
    return false;
  }

  bool parseNumber(std::shared_ptr<JsonValue>& out) {
    size_t start = pos_;
    if (pos_ < s_.size() && s_[pos_] == '-') ++pos_;
    bool hasDigits = false;
    while (pos_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[pos_]))) {
      hasDigits = true;
      ++pos_;
    }
    bool isFloat = false;
    if (pos_ < s_.size() && s_[pos_] == '.') {
      isFloat = true;
      ++pos_;
      while (pos_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[pos_]))) ++pos_;
    }
    if (pos_ < s_.size() && (s_[pos_] == 'e' || s_[pos_] == 'E')) {
      isFloat = true;
      ++pos_;
      if (pos_ < s_.size() && (s_[pos_] == '+' || s_[pos_] == '-')) ++pos_;
      while (pos_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[pos_]))) ++pos_;
    }
    if (!hasDigits) return false;
    std::string tok = s_.substr(start, pos_ - start);
    out = std::make_shared<JsonValue>();
    if (isFloat) {
      out->type = JsonValue::Type::Double;
      out->dVal = std::strtod(tok.c_str(), nullptr);
    } else if (tok[0] == '-') {
      out->type = JsonValue::Type::Int;
      out->iVal = std::strtoll(tok.c_str(), nullptr, 10);
    } else {
      out->type = JsonValue::Type::UInt;
      out->uVal = std::strtoull(tok.c_str(), nullptr, 10);
    }
    return true;
  }

  bool parseObject(std::shared_ptr<JsonValue>& out) {
    ++pos_;  // '{'
    out = std::make_shared<JsonValue>();
    out->type = JsonValue::Type::Object;
    skipWs();
    if (pos_ < s_.size() && s_[pos_] == '}') {
      ++pos_;
      return true;
    }
    while (pos_ < s_.size()) {
      skipWs();
      std::string key;
      if (!parseString(key)) return false;
      skipWs();
      if (pos_ >= s_.size() || s_[pos_] != ':') return false;
      ++pos_;
      std::shared_ptr<JsonValue> val;
      if (!parseValue(val)) return false;
      out->obj[key] = std::move(val);
      skipWs();
      if (pos_ < s_.size() && s_[pos_] == ',') {
        ++pos_;
        continue;
      }
      if (pos_ < s_.size() && s_[pos_] == '}') {
        ++pos_;
        return true;
      }
      return false;
    }
    return false;
  }

  bool parseArray(std::shared_ptr<JsonValue>& out) {
    ++pos_;  // '['
    out = std::make_shared<JsonValue>();
    out->type = JsonValue::Type::Array;
    skipWs();
    if (pos_ < s_.size() && s_[pos_] == ']') {
      ++pos_;
      return true;
    }
    while (pos_ < s_.size()) {
      std::shared_ptr<JsonValue> elem;
      if (!parseValue(elem)) return false;
      out->arr.push_back(std::move(elem));
      skipWs();
      if (pos_ < s_.size() && s_[pos_] == ',') {
        ++pos_;
        continue;
      }
      if (pos_ < s_.size() && s_[pos_] == ']') {
        ++pos_;
        return true;
      }
      return false;
    }
    return false;
  }
};

}  // namespace aquacare_json_detail

inline size_t serializeJson(const JsonDocument& doc, String& out) {
  std::string s;
  aquacare_json_detail::serializeValue(doc.raw(), s);
  out = String(s);
  return s.size();
}

inline size_t serializeJson(const JsonObject& obj, String& out) {
  std::string s;
  aquacare_json_detail::serializeValue(obj.raw(), s);
  out = String(s);
  return s.size();
}

inline DeserializationError deserializeJson(JsonDocument& doc, const String& input) {
  if (input.isEmpty()) return DeserializationError::EmptyInput;
  aquacare_json_detail::MiniParser parser(input.std_str());
  std::shared_ptr<JsonValue> root;
  if (!parser.parse(root)) return DeserializationError::InvalidInput;
  doc.setRaw(std::move(root));
  return DeserializationError::Ok;
}
