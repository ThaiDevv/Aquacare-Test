package com.aquacare.iotdevice.domain;

import java.time.Instant;
import java.util.UUID;

/** Bản ghi theo dõi một lệnh RELAY hoặc SET_MASK trong {@code iot_device_schema.device_commands}. */
public record DeviceCommand(
    String commandId,
    String deviceMac,
    UUID logicalPondId,
    DeviceCommandType commandType,
    RelayCode relayCode,
    Boolean desiredOn,
    Integer desiredMask,
    CommandStatus status,
    String detail,
    UUID idempotencyKey,
    UUID actorUserId,
    String correlationId,
    Instant createdAt,
    Instant expiresAt,
    Instant completedAt) {

  public String colonMac() {
    return DeviceMac.parseCompactFormat(deviceMac).colonSeparated();
  }
}
