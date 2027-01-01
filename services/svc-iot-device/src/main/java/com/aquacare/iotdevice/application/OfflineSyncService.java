package com.aquacare.iotdevice.application;

import com.aquacare.iotdevice.domain.OfflineSyncBatch;
import com.aquacare.iotdevice.domain.OfflineSyncConfirmation;
import com.aquacare.iotdevice.domain.SensorChannel;
import com.aquacare.iotdevice.domain.TelemetryLog;
import com.aquacare.iotdevice.domain.TelemetryRecord;
import com.aquacare.iotdevice.infrastructure.DeviceOutboxPublisher;
import com.aquacare.iotdevice.infrastructure.MqttOfflineSyncAckPublisher;
import com.aquacare.iotdevice.infrastructure.OfflineSyncBatchRepository;
import com.aquacare.iotdevice.infrastructure.TelemetryLogRepository;
import java.time.Clock;
import java.time.Instant;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

/**
 * Xử lý lô đồng bộ bù ngoại tuyến ({@code aquacare/nodes/{mac}/offline-sync}): khử trùng hai chiều
 * theo {@code (MAC, recordedAt, seq)} và {@code batchId}, lưu với {@code is_offline_synced = true}
 * và giữ nguyên {@code recordedAt}, ghi {@code TelemetryIngested(isOfflineSynced=true)} vào
 * Transactional Outbox trong cùng giao dịch, chỉ phát {@code OFFLINE_SYNC_ACK} sau khi giao dịch
 * CSDL commit thành công, và tuyệt đối không chạy đánh giá vượt ngưỡng cho số đo cũ (SRS
 * FR-DEV-002, NFR-REL-002, NFR-REL-004, OOP-42).
 */
@Service
public class OfflineSyncService {

  private static final Logger LOG = LoggerFactory.getLogger(OfflineSyncService.class);

  private final DeviceRuntimeService deviceRuntimeService;
  private final TelemetryLogRepository telemetryLogRepository;
  private final OfflineSyncBatchRepository batchRepository;
  private final MqttOfflineSyncAckPublisher ackPublisher;
  private final DeviceOutboxPublisher outboxPublisher;
  private final TransactionTemplate transactionTemplate;
  private final Clock clock;

  public OfflineSyncService(
      DeviceRuntimeService deviceRuntimeService,
      TelemetryLogRepository telemetryLogRepository,
      OfflineSyncBatchRepository batchRepository,
      MqttOfflineSyncAckPublisher ackPublisher,
      DeviceOutboxPublisher outboxPublisher,
      TransactionTemplate transactionTemplate,
      Clock clock) {
    this.deviceRuntimeService = deviceRuntimeService;
    this.telemetryLogRepository = telemetryLogRepository;
    this.batchRepository = batchRepository;
    this.ackPublisher = ackPublisher;
    this.outboxPublisher = outboxPublisher;
    this.transactionTemplate = transactionTemplate;
    this.clock = clock;
  }

  /**
   * Lưu toàn bộ lô, metadata {@code offline_sync_batches} và sự kiện {@code
   * TelemetryIngested(isOfflineSynced=true)} vào {@code outbox_events} trong cùng một giao dịch
   * CSDL; chỉ phát {@code OFFLINE_SYNC_ACK} theo {@code batchId} sau khi giao dịch đã commit.
   */
  public Optional<OfflineSyncConfirmation> ingestBatch(String compactMac, OfflineSyncBatch batch) {
    if (batch.overflowed()) {
      LOG.warn(
          "Lô offline-sync batchId={} từ MAC {} báo overflowed=true (bộ đệm Flash đã ghi đè mẫu"
              + " cũ)",
          batch.batchId(),
          compactMac);
    }

    OfflineSyncConfirmation confirmation =
        transactionTemplate.execute(status -> persistBatchTx(compactMac, batch));
    if (confirmation == null) {
      return Optional.empty();
    }

    // Chỉ xác nhận lô sau khi giao dịch lưu CSDL (gồm cả outbox_events) đã commit thành công.
    ackPublisher.publishBatchConfirmed(compactMac, confirmation);
    return Optional.of(confirmation);
  }

  private OfflineSyncConfirmation persistBatchTx(String compactMac, OfflineSyncBatch batch) {
    Optional<UUID> pondOpt = deviceRuntimeService.resolvePondId(compactMac);
    if (pondOpt.isEmpty()) {
      LOG.warn(
          "Bỏ lô offline-sync batchId={} từ MAC {}: MAC chưa gắn ao (không xác nhận lô)",
          batch.batchId(),
          compactMac);
      return null;
    }
    UUID pondId = pondOpt.get();

    Optional<OfflineSyncBatchRepository.StoredBatch> existing =
        batchRepository.findByMacAndBatchId(compactMac, batch.batchId());
    if (existing.isPresent()) {
      LOG.info(
          "Lô offline-sync trùng lặp batchId={} từ MAC {} đã lưu trước đó: không ghi thêm và phát"
              + " lại xác nhận",
          batch.batchId(),
          compactMac);
      return new OfflineSyncConfirmation(
          batch.batchId(), 0, batch.totalRecordCount(), existing.get().confirmedAt());
    }

    List<TelemetryLog> insertedRows =
        telemetryLogRepository.insertOfflineBatchIgnoringDuplicates(
            compactMac, pondId, batch.records());
    Instant confirmedAt = clock.instant();

    Map<String, List<TelemetryLog>> rowsByRecordKey = groupInsertedRowsByRecord(insertedRows);
    List<TelemetryRecord> newlySavedRecords =
        rebuildSavedRecords(compactMac, batch.records(), rowsByRecordKey);

    if (batch.feederOnlyRecords() > 0) {
      LOG.info(
          "Lô offline-sync batchId={} từ MAC {} chứa {} bản ghi chỉ có feederEvent (chấp nhận an"
              + " toàn, chưa lưu xung cho ăn ở Sprint 3)",
          batch.batchId(),
          compactMac,
          batch.feederOnlyRecords());
    }

    int acceptedRecords = newlySavedRecords.size() + batch.feederOnlyRecords();
    int duplicateRecords = Math.max(0, batch.totalRecordCount() - acceptedRecords);

    batchRepository.insertIfAbsent(
        compactMac,
        batch.batchId(),
        pondId,
        batch.totalRecordCount(),
        insertedRows.size(),
        batch.overflowed(),
        confirmedAt);

    // Ghi TelemetryIngested(isOfflineSynced=true) vào outbox trong cùng giao dịch trước khi ACK
    // (giữ nguyên correlationId = batchId từ MDC; không chạy ThresholdEvaluator cho số đo cũ).
    if (!newlySavedRecords.isEmpty()) {
      outboxPublisher.appendTelemetryIngestedBatch(
          pondId, compactMac, newlySavedRecords, true, confirmedAt);
    }

    LOG.info(
        "Đã lưu lô offline-sync batchId={} MAC={} pondId={} acceptedRecords={} duplicateRecords={}"
            + " insertedRows={}",
        batch.batchId(),
        compactMac,
        pondId,
        acceptedRecords,
        duplicateRecords,
        insertedRows.size());
    return new OfflineSyncConfirmation(
        batch.batchId(), acceptedRecords, duplicateRecords, confirmedAt);
  }

  private static Map<String, List<TelemetryLog>> groupInsertedRowsByRecord(
      List<TelemetryLog> rows) {
    Map<String, List<TelemetryLog>> grouped = new LinkedHashMap<>();
    for (TelemetryLog row : rows) {
      String key = stripChannelSuffix(row.idempotencyKey());
      grouped.computeIfAbsent(key, ignored -> new ArrayList<>()).add(row);
    }
    return grouped;
  }

  private static String stripChannelSuffix(String idempotencyKey) {
    int lastColon = idempotencyKey.lastIndexOf(':');
    return lastColon > 0 ? idempotencyKey.substring(0, lastColon) : idempotencyKey;
  }

  private static List<TelemetryRecord> rebuildSavedRecords(
      String compactMac,
      List<TelemetryRecord> batchRecords,
      Map<String, List<TelemetryLog>> rowsByRecordKey) {
    List<TelemetryRecord> saved = new ArrayList<>();
    for (TelemetryRecord record : batchRecords) {
      String prefix =
          compactMac
              + ":"
              + record.seq()
              + ":"
              + TelemetryRecord.toEpochMicros(record.recordedAt());
      List<TelemetryLog> rows = rowsByRecordKey.remove(prefix);
      if (rows == null || rows.isEmpty()) {
        continue;
      }
      Map<SensorChannel, Double> readings = new EnumMap<>(SensorChannel.class);
      Map<String, String> faults = new LinkedHashMap<>();
      for (TelemetryLog row : rows) {
        if (row.faultCode() != null) {
          faults.put(row.channelCode().name(), row.faultCode());
        } else if (row.measuredValue() != null) {
          readings.put(row.channelCode(), row.measuredValue());
        }
      }
      saved.add(
          new TelemetryRecord(record.seq(), record.recordedAt(), readings, 0, Map.copyOf(faults)));
    }
    return saved;
  }
}
