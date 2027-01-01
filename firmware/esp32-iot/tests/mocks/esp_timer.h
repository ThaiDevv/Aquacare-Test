#pragma once

#include <cstdint>
#include "Arduino.h"

inline int64_t esp_timer_get_time() {
  return static_cast<int64_t>(mock_hw::g_millis) * 1000LL;
}
