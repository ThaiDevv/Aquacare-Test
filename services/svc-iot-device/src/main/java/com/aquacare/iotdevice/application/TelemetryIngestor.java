package com.aquacare.iotdevice.application;

import com.aquacare.iotdevice.domain.SensorChannel;
import com.aquacare.iotdevice.domain.TelemetryLog;
import com.aquacare.iotdevice.domain.TelemetryRecord;
import com.aquacare.iotdevice.infrastructure.TelemetryEventPublisher;
import com.aquacare.iotdevice.infrastructure.TelemetryLogRepository;
import java.util.EnumMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

/**
 * Nhận một bản tin telemetry đã hợp lệ: tra ánh xạ MAC sang ao từ {@code device_runtime_states},
 * lưu, đẩy tới client đang xem ao, rồi phát {@code TelemetryIngested}.
 */
@Service
public class TelemetryIngestor {

  private static final Logger LOG = LoggerFactory.getLogger(TelemetryIngestor.class);

  private final DeviceRuntimeService deviceRuntimeService;
  private final TelemetryLogRepository repository;
  private final LiveTelemetryHub liveHub;
  private final TelemetryEventPublisher events;

  public TelemetryIngestor(
      DeviceRuntimeService deviceRuntimeService,
      TelemetryLogRepository repository,
      LiveTelemetryHub liveHub,
      TelemetryEventPublisher events) {
    this.deviceRuntimeService = deviceRuntimeService;
    this.repository = repository;
    this.liveHub = liveHub;
    this.events = events;
  }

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
    inserted.forEach(row -> readings.put(row.channelCode(), row.measuredValue()));
    TelemetryRecord saved =
        new TelemetryRecord(record.seq(), record.recordedAt(), readings, 0, record.faults());
    liveHub.publish(pondId, livePayload(pondId, mac, saved));
    events.telemetryIngested(pondId, mac, saved);
  }

  /**
   * Bản tin gửi xuống WebSocket /ws/v1/ponds/{pondId}/live (định dạng ghi trong README của
   * service).
   */
  private static Map<String, Object> livePayload(UUID pondId, String mac, TelemetryRecord record) {
    Map<String, Object> payload = new LinkedHashMap<>();
    payload.put("type", "telemetry");
    payload.put("pondId", pondId);
    payload.put("deviceMac", mac);
    payload.put("seq", record.seq());
    payload.put("recordedAt", record.recordedAt());
    payload.put("readings", record.readings());
    if (!record.faults().isEmpty()) {
      payload.put("faults", record.faults());
    }
    return payload;
  }
}
