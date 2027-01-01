#pragma once

#include <cstdint>
#include <cstring>
#include "Arduino.h"

enum esp_mac_type_t {
  ESP_MAC_WIFI_STA = 0
};

inline int esp_read_mac(uint8_t* mac, esp_mac_type_t) {
  if (mac) std::memcpy(mac, mock_hw::g_mac, 6);
  return 0;
}
