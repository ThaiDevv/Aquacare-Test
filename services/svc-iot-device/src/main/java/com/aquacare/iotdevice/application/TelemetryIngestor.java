package com.aquacare.iotdevice.application;

import com.aquacare.iotdevice.domain.SensorChannel;
import com.aquacare.iotdevice.domain.TelemetryLog;
import com.aquacare.iotdevice.domain.TelemetryRecord;
import com.aquacare.iotdevice.infrastructure.DeviceOutboxPublisher;
import com.aquacare.iotdevice.infrastructure.TelemetryLogRepository;
import java.time.Clock;
import java.util.EnumMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

/**
 * Nhận một bản tin telemetry đã hợp lệ: tra ánh xạ MAC sang ao từ {@code device_runtime_states},
 * lưu số đo, ghi {@code TelemetryIngested} và kết quả đánh giá ngưỡng vào outbox trong cùng giao
 * dịch, rồi đẩy bản tin thời gian thực lên WebSocket sau khi commit.
 */
@Service
public class TelemetryIngestor {

  private static final Logger LOG = LoggerFactory.getLogger(TelemetryIngestor.class);

  private final DeviceRuntimeService deviceRuntimeService;
  private final TelemetryLogRepository repository;
  private final LiveTelemetryHub liveHub;
  private final DeviceOutboxPublisher outboxPublisher;
  private final ThresholdEvaluator thresholdEvaluator;
  private final Clock clock;

  public TelemetryIngestor(
      DeviceRuntimeService deviceRuntimeService,
      TelemetryLogRepository repository,
      LiveTelemetryHub liveHub,
      DeviceOutboxPublisher outboxPublisher,
      ThresholdEvaluator thresholdEvaluator,
      Clock clock) {
    this.deviceRuntimeService = deviceRuntimeService;
    this.repository = repository;
    this.liveHub = liveHub;
    this.outboxPublisher = outboxPublisher;
    this.thresholdEvaluator = thresholdEvaluator;
    this.clock = clock;
  }

  @Transactional
  public void onTelemetry(String mac, TelemetryRecord record) {
    Optional<UUID> pond = deviceRuntimeService.resolvePondId(mac);
    if (pond.isEmpty()) {
      LOG.warn("Bỏ telemetry seq={} từ MAC {}: MAC chưa gắn ao", record.seq(), mac);
      return;
    }
    UUID pondId = pond.get();
    if (record.ignoredChannels() > 0) {
      LOG.warn(
          "MAC {} seq={}: bỏ {} kênh không thuộc PH, TDS, TEMP, LEVEL",
          mac,
          record.seq(),
          record.ignoredChannels());
    }

    List<TelemetryLog> inserted = repository.insertIgnoringDuplicates(mac, pondId, record);
    if (inserted.isEmpty()) {
      LOG.info("Bỏ telemetry trùng: MAC {} seq={} đã được lưu", mac, record.seq());
      return;
    }

    Map<SensorChannel, Double> readings = new EnumMap<>(SensorChannel.class);
    Map<String, String> faults = new LinkedHashMap<>();
    for (TelemetryLog row : inserted) {
      if (row.faultCode() != null) {
        faults.put(row.channelCode().name(), row.faultCode());
      } else if (row.measuredValue() != null) {
        readings.put(row.channelCode(), row.measuredValue());
      }
    }
    TelemetryRecord saved = new TelemetryRecord(record.seq(), record.recordedAt(), readings, 0, Map.copyOf(faults));
    if (!saved.readings().isEmpty()) {
      outboxPublisher.appendTelemetryIngested(pondId, mac, saved, clock.instant());
      thresholdEvaluator.evaluate(pondId, saved.readings(), saved.recordedAt());
    }
    publishLiveAfterCommit(pondId, livePayload(pondId, mac, saved));
  }

  private void publishLiveAfterCommit(UUID pondId, Map<String, Object> payload) {
    if (TransactionSynchronizationManager.isSynchronizationActive()) {
      TransactionSynchronizationManager.registerSynchronization(
          new TransactionSynchronization() {
            @Override
            public void afterCommit() {
              liveHub.publish(pondId, payload);
            }
          });
    } else {
      liveHub.publish(pondId, payload);
    }
  }

  /**
   * Bản tin gửi xuống WebSocket /ws/v1/ponds/{pondId}/live theo WsTelemetry trong
   * contracts/asyncapi.yaml.
   */
  private static Map<String, Object> livePayload(UUID pondId, String mac, TelemetryRecord record) {
    Map<String, Object> payload = new LinkedHashMap<>();
    payload.put("type", "telemetry");
    payload.put("pondId", pondId);
    payload.put("deviceMac", mac);
    payload.put("seq", record.seq());
    payload.put("recordedAt", record.recordedAt());
    payload.put("isOfflineSynced", false);
    payload.put("readings", record.readings());
    if (!record.faults().isEmpty()) {
      payload.put("faults", record.faults());
    }
    return payload;
  }
}
