#pragma once

#include <cstdint>
#include "Arduino.h"

inline uint32_t esp_random() {
  mock_hw::g_rand_state = mock_hw::g_rand_state * 1664525u + 1013904223u;
  return mock_hw::g_rand_state;
}
