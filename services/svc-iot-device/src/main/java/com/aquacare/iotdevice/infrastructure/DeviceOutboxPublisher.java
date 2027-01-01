package com.aquacare.iotdevice.infrastructure;

import com.aquacare.common.web.CorrelationIdContext;
import com.aquacare.iotdevice.domain.DeviceRuntimeState;
import com.aquacare.iotdevice.domain.SensorChannel;
import com.aquacare.iotdevice.domain.TelemetryRecord;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

/**
 * Ghi các sự kiện miền của {@code svc-iot-device} vào {@code iot_device_schema.outbox_events}
 * trong cùng giao dịch nghiệp vụ (Transactional Outbox, AsyncAPI 2.6, TON-01-03, OOP-41, OOP-42, OOP-43).
 */
@Component
public class DeviceOutboxPublisher {

  public static final String EVENTS_EXCHANGE = "aquacare.events";

  public static final String AGGREGATE_TYPE_DEVICE = "DEVICE";
  public static final String ROUTING_DEVICE_OFFLINE = "device.offline";
  public static final String EVENT_DEVICE_OFFLINE = "DeviceOffline";
  public static final String ROUTING_SENSOR_MASK_APPLIED = "device.sensor-mask.applied";
  public static final String EVENT_SENSOR_MASK_APPLIED = "SensorMaskApplied";

  public static final String AGGREGATE_TYPE_TELEMETRY = "TELEMETRY";
  public static final String ROUTING_TELEMETRY_INGESTED = "device.telemetry.ingested";
  public static final String EVENT_TELEMETRY_INGESTED = "TelemetryIngested";

  public static final String AGGREGATE_TYPE_THRESHOLD = "THRESHOLD";
  public static final String ROUTING_THRESHOLD_BREACHED = "device.threshold.breached";
  public static final String EVENT_THRESHOLD_BREACHED = "ThresholdBreached";
  public static final String ROUTING_THRESHOLD_RECOVERED = "device.threshold.recovered";
  public static final String EVENT_THRESHOLD_RECOVERED = "ThresholdRecovered";

  private final DeviceOutboxRepository outboxRepository;
  private final DeviceOutboxRelay outboxRelay;
  private final ObjectMapper objectMapper;

  public DeviceOutboxPublisher(
      DeviceOutboxRepository outboxRepository,
      DeviceOutboxRelay outboxRelay,
      ObjectMapper objectMapper) {
    this.outboxRepository = outboxRepository;
    this.outboxRelay = outboxRelay;
    this.objectMapper = objectMapper;
  }

  public UUID appendDeviceOffline(DeviceRuntimeState state, Instant occurredAt) {
    Map<String, Object> body = new LinkedHashMap<>();
    body.put("deviceMac", state.colonMac());
    if (state.logicalPondId() != null) {
      body.put("pondId", state.logicalPondId().toString());
    }
    body.put("lastHeartbeatAt", state.lastHeartbeatAt().toString());
    return appendEvent(
        AGGREGATE_TYPE_DEVICE,
        state.deviceMac(),
        EVENT_DEVICE_OFFLINE,
        ROUTING_DEVICE_OFFLINE,
        occurredAt,
        body);
  }

  /**
   * Ghi sự kiện {@code SensorMaskApplied} ({@code device.sensor-mask.applied}) qua Outbox khi bo
   * xác nhận ACK cho lệnh {@code SET_MASK} (OOP-41, contracts/asyncapi.yaml v0.2.2).
   */
  public UUID appendSensorMaskApplied(
      DeviceRuntimeState state, String commandId, int adcMask, Instant appliedAt) {
    Map<String, Object> body = new LinkedHashMap<>();
    body.put("pondId", state.logicalPondId().toString());
    body.put("deviceMac", state.colonMac());
    body.put("adcMask", adcMask);
    body.put("commandId", commandId);
    body.put("appliedAt", appliedAt.toString());
    return appendEvent(
        AGGREGATE_TYPE_DEVICE,
        state.deviceMac(),
        EVENT_SENSOR_MASK_APPLIED,
        ROUTING_SENSOR_MASK_APPLIED,
        appliedAt,
        body);
  }

  /**
   * Ghi {@code TelemetryIngested} cùng giao dịch lưu số đo để tránh mất sự kiện khi RabbitMQ lỗi.
   */
  public UUID appendTelemetryIngested(
      UUID pondId, String compactMac, TelemetryRecord record, Instant occurredAt) {
    return appendEvent(
        AGGREGATE_TYPE_TELEMETRY,
        compactMac,
        EVENT_TELEMETRY_INGESTED,
        ROUTING_TELEMETRY_INGESTED,
        occurredAt,
        telemetryIngestedBody(pondId, compactMac, record, false));
  }

  /**
   * Ghi hàng loạt {@code TelemetryIngested} (kèm {@code isOfflineSynced} và giữ nguyên {@code
   * correlationId} từ MDC như {@code batchId}) vào {@code outbox_events} trong cùng giao dịch lưu
   * lô đồng bộ bù (OOP-42).
   */
  public void appendTelemetryIngestedBatch(
      UUID pondId,
      String compactMac,
      List<TelemetryRecord> records,
      boolean isOfflineSynced,
      Instant occurredAt) {
    if (records == null || records.isEmpty()) {
      return;
    }
    String mdcCorrelationId = CorrelationIdContext.current().orElse(null);
    List<DeviceOutboxEvent> batch = new ArrayList<>(records.size());
    for (TelemetryRecord record : records) {
      if (record.readings().isEmpty()) {
        continue;
      }
      UUID eventId = UUID.randomUUID();
      String correlationId = mdcCorrelationId != null ? mdcCorrelationId : eventId.toString();
      Map<String, Object> payload = new LinkedHashMap<>();
      payload.put("eventId", eventId.toString());
      payload.put("eventType", EVENT_TELEMETRY_INGESTED);
      payload.put("occurredAt", occurredAt.toString());
      payload.put("correlationId", correlationId);
      payload.putAll(telemetryIngestedBody(pondId, compactMac, record, isOfflineSynced));
      batch.add(
          new DeviceOutboxEvent(
              eventId,
              null,
              AGGREGATE_TYPE_TELEMETRY,
              compactMac,
              EVENT_TELEMETRY_INGESTED,
              ROUTING_TELEMETRY_INGESTED,
              correlationId,
              serializeJson(payload),
              OutboxStatus.PENDING,
              0,
              null,
              occurredAt,
              occurredAt,
              null));
    }
    if (batch.isEmpty()) {
      return;
    }
    outboxRepository.insertBatch(batch);
    scheduleRelayAfterCommit();
  }

  /** Ghi {@code ThresholdBreached} vào outbox theo khóa tổng hợp {@code pondId:channel}. */
  public UUID appendThresholdBreached(
      UUID pondId,
      SensorChannel channel,
      double value,
      double min,
      double max,
      Instant occurredAt) {
    Map<String, Object> body = new LinkedHashMap<>();
    body.put("pondId", pondId.toString());
    body.put("channel", channel.name());
    body.put("value", value);
    body.put("min", min);
    body.put("max", max);
    return appendEvent(
        AGGREGATE_TYPE_THRESHOLD,
        thresholdAggregateId(pondId, channel),
        EVENT_THRESHOLD_BREACHED,
        ROUTING_THRESHOLD_BREACHED,
        occurredAt,
        body);
  }

  /** Ghi {@code ThresholdRecovered} vào outbox theo khóa tổng hợp {@code pondId:channel}. */
  public UUID appendThresholdRecovered(
      UUID pondId, SensorChannel channel, double value, Instant occurredAt) {
    Map<String, Object> body = new LinkedHashMap<>();
    body.put("pondId", pondId.toString());
    body.put("channel", channel.name());
    body.put("value", value);
    return appendEvent(
        AGGREGATE_TYPE_THRESHOLD,
        thresholdAggregateId(pondId, channel),
        EVENT_THRESHOLD_RECOVERED,
        ROUTING_THRESHOLD_RECOVERED,
        occurredAt,
        body);
  }

  private static Map<String, Object> telemetryIngestedBody(
      UUID pondId, String compactMac, TelemetryRecord record, boolean isOfflineSynced) {
    Map<String, Object> body = new LinkedHashMap<>();
    body.put("pondId", pondId.toString());
    body.put("deviceMac", compactMac);
    body.put("recordedAt", record.recordedAt().toString());
    body.put("isOfflineSynced", isOfflineSynced);
    body.put("readings", record.readings());
    return body;
  }

  private UUID appendEvent(
      String aggregateType,
      String aggregateId,
      String eventType,
      String routingKey,
      Instant occurredAt,
      Map<String, Object> body) {
    UUID eventId = UUID.randomUUID();
    String correlationId = CorrelationIdContext.current().orElseGet(eventId::toString);

    Map<String, Object> payload = new LinkedHashMap<>();
    payload.put("eventId", eventId.toString());
    payload.put("eventType", eventType);
    payload.put("occurredAt", occurredAt.toString());
    payload.put("correlationId", correlationId);
    payload.putAll(body);

    DeviceOutboxEvent record =
        new DeviceOutboxEvent(
            eventId,
            null,
            aggregateType,
            aggregateId,
            eventType,
            routingKey,
            correlationId,
            serializeJson(payload),
            OutboxStatus.PENDING,
            0,
            null,
            occurredAt,
            occurredAt,
            null);
    outboxRepository.insert(record);
    scheduleRelayAfterCommit();
    return eventId;
  }

  private static String thresholdAggregateId(UUID pondId, SensorChannel channel) {
    return pondId + ":" + channel.name();
  }

  private void scheduleRelayAfterCommit() {
    if (TransactionSynchronizationManager.isSynchronizationActive()) {
      TransactionSynchronizationManager.registerSynchronization(
          new TransactionSynchronization() {
            @Override
            public void afterCommit() {
              outboxRelay.triggerAsync();
            }
          });
    } else {
      outboxRelay.triggerAsync();
    }
  }

  private String serializeJson(Map<String, Object> payload) {
    try {
      return objectMapper.writeValueAsString(payload);
    } catch (JsonProcessingException ex) {
      throw new IllegalStateException("Không thể tuần tự hóa payload sự kiện outbox", ex);
    }
  }
}
