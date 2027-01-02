package com.aquacare.iotdevice.application;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.aquacare.iotdevice.domain.OfflineSyncBatch;
import com.aquacare.iotdevice.domain.OfflineSyncConfirmation;
import com.aquacare.iotdevice.domain.SensorChannel;
import com.aquacare.iotdevice.domain.TelemetryLog;
import com.aquacare.iotdevice.domain.TelemetryRecord;
import com.aquacare.iotdevice.infrastructure.DeviceOutboxPublisher;
import com.aquacare.iotdevice.infrastructure.MqttOfflineSyncAckPublisher;
import com.aquacare.iotdevice.infrastructure.OfflineSyncBatchRepository;
import com.aquacare.iotdevice.infrastructure.TelemetryLogRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.time.Clock;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.TransactionStatus;
import org.springframework.transaction.support.SimpleTransactionStatus;
import org.springframework.transaction.support.TransactionTemplate;

/**
 * Unit tests for offline-sync batch deduplication (UT-S4-1, FR-DEV-002, NFR-REL-002, NFR-REL-004,
 * SRS:1008, OOP-42).
 */
class OfflineSyncBatchDedupTest {

  private static final ObjectMapper JSON = new ObjectMapper();
  private static final String MAC = "A1B2C3D4E5F6";
  private static final UUID POND_ID = UUID.fromString("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb");
  private static final Instant NOW = Instant.parse("2027-01-02T05:20:00Z");

  private DeviceRuntimeService deviceRuntimeService;
  private TelemetryLogRepository telemetryLogRepository;
  private OfflineSyncBatchRepository batchRepository;
  private MqttOfflineSyncAckPublisher ackPublisher;
  private DeviceOutboxPublisher outboxPublisher;
  private List<String> events;
  private OfflineSyncService service;

  private TransactionTemplate recordingTxTemplate() {
    return new TransactionTemplate(
        new PlatformTransactionManager() {
          @Override
          public TransactionStatus getTransaction(TransactionDefinition definition) {
            events.add("tx:begin");
            return new SimpleTransactionStatus();
          }

          @Override
          public void commit(TransactionStatus status) {
            events.add("tx:commit");
          }

          @Override
          public void rollback(TransactionStatus status) {
            events.add("tx:rollback");
          }
        });
  }

  @BeforeEach
  void setUp() {
    deviceRuntimeService = mock(DeviceRuntimeService.class);
    telemetryLogRepository = mock(TelemetryLogRepository.class);
    batchRepository = mock(OfflineSyncBatchRepository.class);
    ackPublisher = mock(MqttOfflineSyncAckPublisher.class);
    outboxPublisher = mock(DeviceOutboxPublisher.class);
    events = new ArrayList<>();
    service =
        new OfflineSyncService(
            deviceRuntimeService,
            telemetryLogRepository,
            batchRepository,
            ackPublisher,
            outboxPublisher,
            recordingTxTemplate(),
            Clock.fixed(NOW, ZoneOffset.UTC));
  }

  @Test
  @DisplayName("UT-S4-1: khử trùng nội bộ theo (seq, recordedAt micro-giây) và giữ feederEvent")
  void shouldDeduplicateWithinBatchAndCountFeederOnlyRecords() throws Exception {
    String raw =
        "{"
            + "\"batchId\":\"batch-01\","
            + "\"overflowed\":true,"
            + "\"records\":["
            + "{\"seq\":10,\"recordedAt\":\"2027-01-02T05:00:00.123456100Z\",\"readings\":{\"PH\":7.1}},"
            + "{\"seq\":10,\"recordedAt\":\"2027-01-02T12:00:00.123456900+07:00\",\"readings\":{\"PH\":7.1}},"
            + "{\"seq\":10,\"recordedAt\":\"2027-01-02T05:01:00Z\",\"readings\":{\"PH\":7.3}},"
            + "{\"seq\":11,\"recordedAt\":\"2027-01-02T05:02:00Z\",\"feederEvent\":{\"status\":\"APPLIED\",\"pulses\":2}}"
            + "]}";

    OfflineSyncBatch batch = OfflineSyncBatch.from(JSON.readTree(raw));

    assertThat(batch.batchId()).isEqualTo("batch-01");
    assertThat(batch.overflowed()).isTrue();
    assertThat(batch.records()).hasSize(2);
    assertThat(batch.intraBatchDuplicates()).isEqualTo(1);
    assertThat(batch.feederOnlyRecords()).isEqualTo(1);
    assertThat(batch.totalRecordCount()).isEqualTo(4);
  }

  @Test
  @DisplayName("UT-S4-1: từ chối batchId, records, overflowed sai và chỉ rõ chỉ số records[i]")
  void shouldRejectMalformedOfflineBatches() throws Exception {
    assertThatThrownBy(
            () ->
                OfflineSyncBatch.from(
                    JSON.readTree("{\"batchId\":\" \",\"records\":[{\"seq\":1,\"recordedAt\":\"2027-01-02T05:00:00Z\",\"readings\":{\"PH\":7.0}}]}")))
        .isInstanceOf(IllegalArgumentException.class);

    assertThatThrownBy(
            () ->
                OfflineSyncBatch.from(
                    JSON.readTree("{\"batchId\":\"" + "b".repeat(129) + "\",\"records\":[{\"seq\":1,\"recordedAt\":\"2027-01-02T05:00:00Z\",\"readings\":{\"PH\":7.0}}]}")))
        .isInstanceOf(IllegalArgumentException.class);

    assertThatThrownBy(
            () -> OfflineSyncBatch.from(JSON.readTree("{\"batchId\":\"b1\",\"records\":[]}")))
        .isInstanceOf(IllegalArgumentException.class);

    assertThatThrownBy(
            () ->
                OfflineSyncBatch.from(
                    JSON.readTree(
                        "{\"batchId\":\"b1\",\"overflowed\":\"yes\",\"records\":[{\"seq\":1,\"recordedAt\":\"2027-01-02T05:00:00Z\",\"readings\":{\"PH\":7.0}}]}")))
        .isInstanceOf(IllegalArgumentException.class);

    assertThatThrownBy(
            () ->
                OfflineSyncBatch.from(
                    JSON.readTree(
                        "{\"batchId\":\"b1\",\"records\":["
                            + "{\"seq\":1,\"recordedAt\":\"2027-01-02T05:00:00Z\",\"readings\":{\"PH\":7.0}},"
                            + "{\"seq\":\"bad\",\"recordedAt\":\"2027-01-02T05:01:00Z\",\"readings\":{\"PH\":7.1}}"
                            + "]}")))
        .isInstanceOf(IllegalArgumentException.class)
        .hasMessageContaining("records[1]:");

    ObjectNode oversized = JSON.createObjectNode();
    oversized.put("batchId", "b-big");
    ArrayNode tooMany = oversized.putArray("records");
    for (int i = 0; i < OfflineSyncBatch.MAX_RECORDS_PER_BATCH + 1; i++) {
      tooMany
          .addObject()
          .put("seq", i)
          .put("recordedAt", "2027-01-02T05:00:00Z")
          .putObject("readings")
          .put("PH", 7.0);
    }
    assertThatThrownBy(() -> OfflineSyncBatch.from(oversized))
        .isInstanceOf(IllegalArgumentException.class);
  }

  @Test
  @DisplayName("UT-S4-1: offlineIdempotencyKey phân biệt recordedAt và chuẩn hóa micro-giây/múi giờ")
  void shouldBuildOfflineIdempotencyKeyWithEpochMicros() {
    TelemetryRecord r1 =
        new TelemetryRecord(
            5L,
            Instant.parse("2027-01-02T05:00:00.123456100Z"),
            Map.of(SensorChannel.PH, 7.1),
            0,
            Map.of());
    TelemetryRecord r1SameInstant =
        new TelemetryRecord(
            5L,
            Instant.parse("2027-01-02T05:00:00.123456900Z"),
            Map.of(SensorChannel.PH, 7.1),
            0,
            Map.of());
    TelemetryRecord r2 =
        new TelemetryRecord(
            5L,
            Instant.parse("2027-01-02T05:01:00.123456000Z"),
            Map.of(SensorChannel.PH, 7.1),
            0,
            Map.of());

    assertThat(r1.offlineIdempotencyKey(MAC, SensorChannel.PH))
        .isEqualTo(r1SameInstant.offlineIdempotencyKey(MAC, SensorChannel.PH));
    assertThat(r1.offlineIdempotencyKey(MAC, SensorChannel.PH))
        .isNotEqualTo(r2.offlineIdempotencyKey(MAC, SensorChannel.PH));
  }

  @Test
  @DisplayName("UT-S4-1: bỏ qua và không phát ACK khi MAC chưa gắn ao")
  void shouldSkipUnboundMacWithoutAck() {
    TelemetryRecord rec =
        new TelemetryRecord(1L, NOW.minusSeconds(60), Map.of(SensorChannel.PH, 7.0), 0, Map.of());
    OfflineSyncBatch batch = new OfflineSyncBatch("batch-unbound", false, List.of(rec), 0, 0);
    when(deviceRuntimeService.resolvePondId(MAC)).thenReturn(Optional.empty());

    Optional<OfflineSyncConfirmation> result = service.ingestBatch(MAC, batch);

    assertThat(result).isEmpty();
    verifyNoInteractions(telemetryLogRepository, batchRepository, outboxPublisher, ackPublisher);
  }

  @Test
  @DisplayName("UT-S4-1: lặp batchId không ghi thêm DB/outbox nhưng vẫn phát lại OFFLINE_SYNC_ACK")
  void shouldReplayAckWithoutRewritingWhenBatchIdAlreadyStored() {
    Instant previousConfirmed = NOW.minusSeconds(120);
    TelemetryRecord rec =
        new TelemetryRecord(1L, NOW.minusSeconds(180), Map.of(SensorChannel.PH, 7.0), 0, Map.of());
    OfflineSyncBatch batch = new OfflineSyncBatch("batch-dup", false, List.of(rec), 0, 1);

    when(deviceRuntimeService.resolvePondId(MAC)).thenReturn(Optional.of(POND_ID));
    when(batchRepository.findByMacAndBatchId(MAC, "batch-dup"))
        .thenReturn(
            Optional.of(
                new OfflineSyncBatchRepository.StoredBatch(
                    MAC, "batch-dup", POND_ID, 2, 1, false, previousConfirmed)));

    Optional<OfflineSyncConfirmation> result = service.ingestBatch(MAC, batch);

    assertThat(result).isPresent();
    assertThat(result.get().acceptedRecords()).isZero();
    assertThat(result.get().duplicateRecords()).isEqualTo(2);
    assertThat(result.get().confirmedAt()).isEqualTo(previousConfirmed);
    verifyNoInteractions(telemetryLogRepository, outboxPublisher);
    verify(ackPublisher).publishBatchConfirmed(MAC, result.get());
  }

  @Test
  @DisplayName("UT-S4-1: lô trùng một phần chỉ phát outbox isOfflineSynced=true cho dòng mới và ACK sau commit")
  @SuppressWarnings("unchecked")
  void shouldPersistOnlyNewRowsAndAckStrictlyAfterCommit() {
    Instant t1 = Instant.parse("2027-01-02T05:00:00Z");
    Instant t2 = Instant.parse("2027-01-02T05:01:00Z");
    TelemetryRecord r1 = new TelemetryRecord(1L, t1, Map.of(SensorChannel.PH, 7.0), 0, Map.of());
    TelemetryRecord r2 = new TelemetryRecord(2L, t2, Map.of(SensorChannel.PH, 7.4), 0, Map.of());
    OfflineSyncBatch batch = new OfflineSyncBatch("batch-partial", false, List.of(r1, r2), 1, 1);

    TelemetryLog insertedR2 =
        new TelemetryLog(
            20L,
            MAC,
            POND_ID,
            SensorChannel.PH,
            7.4,
            null,
            true,
            r2.offlineIdempotencyKey(MAC, SensorChannel.PH),
            OffsetDateTime.ofInstant(t2, ZoneOffset.UTC),
            OffsetDateTime.ofInstant(NOW, ZoneOffset.UTC));

    when(deviceRuntimeService.resolvePondId(MAC)).thenReturn(Optional.of(POND_ID));
    when(batchRepository.findByMacAndBatchId(MAC, "batch-partial")).thenReturn(Optional.empty());
    when(telemetryLogRepository.insertOfflineBatchIgnoringDuplicates(MAC, POND_ID, batch.records()))
        .thenReturn(List.of(insertedR2));
    doAnswer(
            inv -> {
              events.add("mqtt:ack");
              return null;
            })
        .when(ackPublisher)
        .publishBatchConfirmed(eq(MAC), any(OfflineSyncConfirmation.class));

    Optional<OfflineSyncConfirmation> result = service.ingestBatch(MAC, batch);

    assertThat(result).isPresent();
    assertThat(result.get().acceptedRecords()).isEqualTo(2); // 1 bản ghi mới + 1 feederOnly
    assertThat(result.get().duplicateRecords()).isEqualTo(2); // 1 trùng DB + 1 trùng nội bộ
    assertThat(events).containsExactly("tx:begin", "tx:commit", "mqtt:ack");

    ArgumentCaptor<List<TelemetryRecord>> outboxCaptor = ArgumentCaptor.forClass(List.class);
    verify(outboxPublisher)
        .appendTelemetryIngestedBatch(eq(POND_ID), eq(MAC), outboxCaptor.capture(), eq(true), eq(NOW));
    assertThat(outboxCaptor.getValue()).hasSize(1);
    assertThat(outboxCaptor.getValue().getFirst().seq()).isEqualTo(2L);
    verify(batchRepository).insertIfAbsent(MAC, "batch-partial", POND_ID, 4, 1, false, NOW);
  }

  @Test
  @DisplayName("UT-S4-1: không phát OFFLINE_SYNC_ACK khi giao dịch CSDL lỗi")
  void shouldNotPublishAckWhenTransactionFails() {
    TelemetryRecord rec =
        new TelemetryRecord(1L, NOW.minusSeconds(60), Map.of(SensorChannel.PH, 7.0), 0, Map.of());
    OfflineSyncBatch batch = new OfflineSyncBatch("batch-fail", false, List.of(rec), 0, 0);

    when(deviceRuntimeService.resolvePondId(MAC)).thenReturn(Optional.of(POND_ID));
    when(batchRepository.findByMacAndBatchId(MAC, "batch-fail")).thenReturn(Optional.empty());
    when(telemetryLogRepository.insertOfflineBatchIgnoringDuplicates(MAC, POND_ID, batch.records()))
        .thenThrow(new RuntimeException("db write error"));

    assertThatThrownBy(() -> service.ingestBatch(MAC, batch))
        .isInstanceOf(RuntimeException.class)
        .hasMessageContaining("db write error");
    assertThat(events).containsExactly("tx:begin", "tx:rollback");
    verify(ackPublisher, never()).publishBatchConfirmed(any(), any());
  }
}
