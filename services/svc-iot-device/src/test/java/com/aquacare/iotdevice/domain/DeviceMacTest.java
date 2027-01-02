package com.aquacare.iotdevice.domain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.NullSource;
import org.junit.jupiter.params.provider.ValueSource;

/**
 * Unit tests for {@link DeviceMac} (UT-IOT-01, asyncapi.yaml).
 */
class DeviceMacTest {

  @Test
  @DisplayName("UT-IOT-01: đổi MAC hai chiều A1:B2:C3:D4:E5:F6 <-> A1B2C3D4E5F6 giữ nguyên giá trị")
  void shouldRoundTripColonAndCompactFormats() {
    DeviceMac fromColon = DeviceMac.parseColonFormat("A1:B2:C3:D4:E5:F6");
    assertThat(fromColon.compact()).isEqualTo("A1B2C3D4E5F6");
    assertThat(fromColon.colonSeparated()).isEqualTo("A1:B2:C3:D4:E5:F6");

    DeviceMac fromCompact = DeviceMac.parseCompactFormat(fromColon.compact());
    assertThat(fromCompact.colonSeparated()).isEqualTo("A1:B2:C3:D4:E5:F6");
    assertThat(fromCompact.compact()).isEqualTo("A1B2C3D4E5F6");
    assertThat(fromCompact).isEqualTo(fromColon);
  }

  @ParameterizedTest(name = "compact sai: [{0}]")
  @NullSource
  @ValueSource(strings = {"A1B2C3D4E5F", "A1B2C3D4E5F60", "a1b2c3d4e5f6"})
  @DisplayName("UT-IOT-01: từ chối MAC compact 11 ký tự, 13 ký tự, chữ thường hoặc null")
  void shouldRejectInvalidCompactMac(String raw) {
    assertThat(DeviceMac.isValidCompactFormat(raw)).isFalse();
    assertThatThrownBy(() -> DeviceMac.parseCompactFormat(raw))
        .isInstanceOf(IllegalArgumentException.class);
  }

  @ParameterizedTest(name = "colon sai: [{0}]")
  @NullSource
  @ValueSource(strings = {"A1:B2:C3:D4:E5", "A1:B2:C3:D4:E5:F6:00", "a1:b2:c3:d4:e5:f6"})
  @DisplayName("UT-IOT-01: từ chối MAC có dấu hai chấm sai độ dài, chữ thường hoặc null")
  void shouldRejectInvalidColonMac(String raw) {
    assertThat(DeviceMac.isValidColonFormat(raw)).isFalse();
    assertThatThrownBy(() -> DeviceMac.parseColonFormat(raw))
        .isInstanceOf(IllegalArgumentException.class);
  }
}
