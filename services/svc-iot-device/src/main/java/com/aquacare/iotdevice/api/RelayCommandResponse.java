package com.aquacare.iotdevice.api;

import com.aquacare.iotdevice.application.DeviceCommandService;
import com.aquacare.iotdevice.domain.DeviceCommand;
import com.aquacare.iotdevice.domain.DeviceRuntimeState;
import java.time.Instant;
import java.util.Map;
import java.util.UUID;

/** Phản hồi HTTP 202 cho {@code POST /api/v1/ponds/{pondId}/relays/{relay}} (OOP-41). */
public record RelayCommandResponse(
    String commandId,
    UUID pondId,
    String deviceMac,
    String relay,
    boolean desiredOn,
    boolean confirmedOn,
    int relayBitmap,
    Map<String, Boolean> relays,
    String status,
    String detail,
    Instant requestedAt,
    Instant timeoutAt) {

  public static RelayCommandResponse from(DeviceCommandService.RelayDispatchResult result) {
    DeviceCommand command = result.command();
    DeviceRuntimeState state = result.runtimeState();
    return new RelayCommandResponse(
        command.commandId(),
        command.logicalPondId(),
        command.colonMac(),
        command.relayCode().name(),
        Boolean.TRUE.equals(command.desiredOn()),
        state.isRelayOn(command.relayCode()),
        state.relayBitmap(),
        state.relaysMap(),
        command.status().name(),
        command.detail(),
        command.createdAt(),
        command.expiresAt());
  }
}
