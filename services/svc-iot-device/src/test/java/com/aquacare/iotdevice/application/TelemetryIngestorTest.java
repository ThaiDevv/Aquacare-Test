package com.aquacare.iotdevice.application;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.aquacare.iotdevice.domain.SensorChannel;
import com.aquacare.iotdevice.domain.TelemetryLog;
import com.aquacare.iotdevice.domain.TelemetryRecord;
import com.aquacare.iotdevice.infrastructure.DeviceOutboxPublisher;
import com.aquacare.iotdevice.infrastructure.TelemetryLogRepository;
import java.time.Clock;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

/**
 * Unit tests for {@link TelemetryIngestor#onTelemetry(String, TelemetryRecord)} (UT-IOT-08,
 * FR-MON-001).
 */
class TelemetryIngestorTest {

  private static final String MAC = "A1B2C3D4E5F6";
  private static final UUID POND_ID = UUID.fromString("44444444-4444-4444-8444-444444444444");
  private static final Instant RECORDED_AT = Instant.parse("2027-01-02T05:00:00Z");
  private static final Instant NOW = Instant.parse("2027-01-02T05:00:02Z");

  private DeviceRuntimeService deviceRuntimeService;
  private TelemetryLogRepository repository;
  private LiveTelemetryHub liveHub;
  private DeviceOutboxPublisher outboxPublisher;
  private ThresholdEvaluator thresholdEvaluator;
  private TelemetryIngestor ingestor;

  @BeforeEach
  void setUp() {
    deviceRuntimeService = mock(DeviceRuntimeService.class);
    repository = mock(TelemetryLogRepository.class);
    liveHub = mock(LiveTelemetryHub.class);
    outboxPublisher = mock(DeviceOutboxPublisher.class);
    thresholdEvaluator = mock(ThresholdEvaluator.class);
    ingestor =
        new TelemetryIngestor(
            deviceRuntimeService,
            repository,
            liveHub,
            outboxPublisher,
            thresholdEvaluator,
            Clock.fixed(NOW, ZoneOffset.UTC));
  }

  private static TelemetryRecord sampleRecord(long seq) {
    return new TelemetryRecord(seq, RECORDED_AT, Map.of(SensorChannel.PH, 7.2), 0, Map.of());
  }

  @Test
  @DisplayName("UT-IOT-08: bỏ qua khi MAC chưa gắn ao, không lưu/đẩy WS/phát sự kiện")
  void shouldIgnoreUnboundMac() {
    when(deviceRuntimeService.resolvePondId(MAC)).thenReturn(Optional.empty());

    ingestor.onTelemetry(MAC, sampleRecord(1));

    verifyNoInteractions(repository, liveHub, outboxPublisher, thresholdEvaluator);
  }

  @Test
  @DisplayName("UT-IOT-08: MAC đã gắn ao và bản tin mới thì lưu, đẩy WS và phát sự kiện đúng 1 lần")
  void shouldPersistPublishAndEmitOnceForBoundNewRecord() {
    TelemetryRecord record = sampleRecord(2);
    TelemetryLog savedRow =
        new TelemetryLog(
            10L,
            MAC,
            POND_ID,
            SensorChannel.PH,
            7.2,
            null,
            false,
            MAC + ":2:PH",
            OffsetDateTime.ofInstant(RECORDED_AT, ZoneOffset.UTC),
            OffsetDateTime.ofInstant(NOW, ZoneOffset.UTC));
    when(deviceRuntimeService.resolvePondId(MAC)).thenReturn(Optional.of(POND_ID));
    when(repository.insertIgnoringDuplicates(MAC, POND_ID, record)).thenReturn(List.of(savedRow));

    ingestor.onTelemetry(MAC, record);

    verify(repository, times(1)).insertIgnoringDuplicates(MAC, POND_ID, record);
    verify(outboxPublisher, times(1))
        .appendTelemetryIngested(eq(POND_ID), eq(MAC), any(TelemetryRecord.class), eq(NOW));
    verify(thresholdEvaluator, times(1))
        .evaluate(eq(POND_ID), eq(Map.of(SensorChannel.PH, 7.2)), eq(RECORDED_AT));
    verify(liveHub, times(1)).publish(eq(POND_ID), any());
  }

  @Test
  @DisplayName("UT-IOT-08: bản tin trùng không đẩy WebSocket, không phát sự kiện, không so ngưỡng")
  void shouldSkipDuplicateTelemetry() {
    TelemetryRecord record = sampleRecord(3);
    when(deviceRuntimeService.resolvePondId(MAC)).thenReturn(Optional.of(POND_ID));
    when(repository.insertIgnoringDuplicates(MAC, POND_ID, record)).thenReturn(List.of());

    ingestor.onTelemetry(MAC, record);

    verify(repository, times(1)).insertIgnoringDuplicates(MAC, POND_ID, record);
    verifyNoInteractions(liveHub, outboxPublisher, thresholdEvaluator);
  }
}
