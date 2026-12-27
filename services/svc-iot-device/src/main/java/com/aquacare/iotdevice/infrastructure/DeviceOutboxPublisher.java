package com.aquacare.iotdevice.infrastructure;

import com.aquacare.common.web.CorrelationIdContext;
import com.aquacare.iotdevice.domain.DeviceRuntimeState;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

/**
 * Ghi sự kiện {@code DeviceOffline} vào {@code iot_device_schema.outbox_events} trong cùng giao
 * dịch chuyển trạng thái Offline (Transactional Outbox, AsyncAPI 2.6).
 */
@Component
public class DeviceOutboxPublisher {

  public static final String AGGREGATE_TYPE_DEVICE = "DEVICE";
  public static final String ROUTING_DEVICE_OFFLINE = "device.offline";
  public static final String EVENT_DEVICE_OFFLINE = "DeviceOffline";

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
    UUID eventId = UUID.randomUUID();
    String correlationId =
        CorrelationIdContext.current().orElseGet(eventId::toString);

    Map<String, Object> payload = new LinkedHashMap<>();
    payload.put("eventId", eventId.toString());
    payload.put("eventType", EVENT_DEVICE_OFFLINE);
    payload.put("occurredAt", occurredAt.toString());
    payload.put("correlationId", correlationId);
    payload.put("deviceMac", state.colonMac());
    if (state.logicalPondId() != null) {
      payload.put("pondId", state.logicalPondId().toString());
    }
    payload.put("lastHeartbeatAt", state.lastHeartbeatAt().toString());

    DeviceOutboxEvent record =
        new DeviceOutboxEvent(
            eventId,
            null,
            AGGREGATE_TYPE_DEVICE,
            state.deviceMac(),
            EVENT_DEVICE_OFFLINE,
            ROUTING_DEVICE_OFFLINE,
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
