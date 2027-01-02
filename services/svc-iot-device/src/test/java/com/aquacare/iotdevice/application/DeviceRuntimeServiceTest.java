package com.aquacare.iotdevice.application;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.aquacare.iotdevice.IotProperties;
import com.aquacare.iotdevice.domain.DeviceRuntimeState;
import com.aquacare.iotdevice.domain.MaskSyncStatus;
import com.aquacare.iotdevice.infrastructure.DeviceOutboxPublisher;
import com.aquacare.iotdevice.infrastructure.DeviceRuntimeStateRepository;
import com.aquacare.iotdevice.infrastructure.ProcessedEventRepository;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;

/**
 * Unit tests for {@link DeviceRuntimeService#detectAndMarkOfflineDevices()} (UT-IOT-10, SRS:1407,
 * V-14).
 */
class DeviceRuntimeServiceTest {

  private static final Instant NOW = Instant.parse("2027-01-02T05:05:00Z");
  private static final UUID POND_ID = UUID.fromString("77777777-7777-4777-8777-777777777777");

  private static DeviceRuntimeState offlineState(String compactMac, UUID pondId) {
    Instant lastHb = NOW.minusSeconds(91);
    return new DeviceRuntimeState(
        compactMac,
        pondId,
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
        100L,
        -62,
        false,
        lastHb,
        NOW,
        NOW,
        NOW.minusSeconds(600),
        NOW.minusSeconds(600),
        NOW);
  }

  @Test
  @DisplayName("UT-IOT-10: ghi đúng 2 sự kiện DeviceOffline vào Outbox theo ngưỡng 90 giây (V-14)")
  void shouldAppendTwoDeviceOfflineEventsUsing90SecondCutoff() {
    DeviceRuntimeStateRepository stateRepo = mock(DeviceRuntimeStateRepository.class);
    ProcessedEventRepository processedRepo = mock(ProcessedEventRepository.class);
    DeviceOutboxPublisher outboxPublisher = mock(DeviceOutboxPublisher.class);
    LiveTelemetryHub liveHub = mock(LiveTelemetryHub.class);
    DeviceCommandService commandService = mock(DeviceCommandService.class);
    IotProperties properties =
        new IotProperties(
            new IotProperties.Mqtt("tcp://invalid:1883", "user", "pass", "test-client"),
            null,
            null,
            null,
            null);

    DeviceRuntimeService service =
        new DeviceRuntimeService(
            stateRepo,
            processedRepo,
            outboxPublisher,
            liveHub,
            commandService,
            properties,
            Clock.fixed(NOW, ZoneOffset.UTC));

    DeviceRuntimeState bound = offlineState("A1B2C3D4E5F6", POND_ID);
    DeviceRuntimeState unbound = offlineState("112233445566", null);

    ArgumentCaptor<Instant> cutoffCaptor = ArgumentCaptor.forClass(Instant.class);
    when(stateRepo.markExpiredDevicesOffline(cutoffCaptor.capture(), eq(NOW)))
        .thenReturn(List.of(bound, unbound));

    List<DeviceRuntimeState> marked = service.detectAndMarkOfflineDevices();

    assertThat(cutoffCaptor.getValue()).isEqualTo(NOW.minusSeconds(90));
    assertThat(marked).containsExactly(bound, unbound);
    verify(outboxPublisher, times(1)).appendDeviceOffline(bound, NOW);
    verify(outboxPublisher, times(1)).appendDeviceOffline(unbound, NOW);
    verify(outboxPublisher, times(2)).appendDeviceOffline(any(DeviceRuntimeState.class), eq(NOW));
    verify(liveHub, times(1)).publishDeviceStatus(eq(POND_ID), any(DeviceStatusSnapshot.class));
  }
}
