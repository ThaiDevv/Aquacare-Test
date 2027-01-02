package com.aquacare.iotdevice.domain;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Duration;
import java.time.Instant;
import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

/**
 * Unit tests for {@link DeviceRuntimeState#isStaleHeartbeat(HeartbeatRecord, Instant, Duration)}
 * (UT-IOT-07, OOP-29 TC-OOP29-05A..05C).
 */
class DeviceRuntimeStateTest {

  private static final Instant BASE_TIME = Instant.parse("2027-01-02T05:00:00Z");
  private static final Duration REBOOT_TOLERANCE = Duration.ofSeconds(5);

  private static DeviceRuntimeState stateWith(Instant lastHeartbeatAt, Long lastUptimeSec) {
    return new DeviceRuntimeState(
        "A1B2C3D4E5F6",
        UUID.fromString("33333333-3333-4333-8333-333333333333"),
        15,
        15,
        MaskSyncStatus.SYNCED,
        null,
        null,
        null,
        null,
        null,
        0,
        "v1.0.0",
        lastUptimeSec,
        -60,
        lastHeartbeatAt != null,
        lastHeartbeatAt,
        null,
        lastHeartbeatAt,
        BASE_TIME,
        BASE_TIME,
        BASE_TIME);
  }

  @Test
  @DisplayName("UT-IOT-07: chỉ heartbeat đến trễ và trùng bị coi là cũ")
  void shouldClassifyOnlyLateAndDuplicateHeartbeatsAsStale() {
    DeviceRuntimeState initial = stateWith(null, null);
    assertThat(
            initial.isStaleHeartbeat(
                new HeartbeatRecord(0L, "v1.0.0", -60), BASE_TIME, REBOOT_TOLERANCE))
        .as("bản tin đầu tiên")
        .isFalse();

    DeviceRuntimeState current = stateWith(BASE_TIME, 120L);

    assertThat(
            current.isStaleHeartbeat(
                new HeartbeatRecord(115L, "v1.0.0", -60),
                BASE_TIME.minusSeconds(5),
                REBOOT_TOLERANCE))
        .as("đến trễ")
        .isTrue();

    assertThat(
            current.isStaleHeartbeat(
                new HeartbeatRecord(120L, "v1.0.0", -60),
                BASE_TIME.plusSeconds(10),
                REBOOT_TOLERANCE))
        .as("trùng lặp")
        .isTrue();

    assertThat(
            current.isStaleHeartbeat(
                new HeartbeatRecord(150L, "v1.0.0", -60),
                BASE_TIME.plusSeconds(30),
                REBOOT_TOLERANCE))
        .as("uptimeSec tăng")
        .isFalse();

    assertThat(
            current.isStaleHeartbeat(
                new HeartbeatRecord(10L, "v1.0.0", -60),
                BASE_TIME.plusSeconds(30),
                REBOOT_TOLERANCE))
        .as("bo vừa khởi động lại")
        .isFalse();
  }
}
