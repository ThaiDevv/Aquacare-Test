package com.aquacare.iotdevice.application;

import com.aquacare.iotdevice.domain.CommandStatus;
import com.aquacare.iotdevice.domain.DeviceCommand;
import com.aquacare.iotdevice.domain.DeviceCommandType;
import com.aquacare.iotdevice.domain.DeviceRuntimeState;
import com.aquacare.iotdevice.domain.MaskSyncStatus;
import com.aquacare.iotdevice.domain.RelayCode;
import java.time.Instant;
import java.util.Map;
import java.util.UUID;

/**
 * Bản tin {@code WsCommandResult} ({@code type: "command_result"}) đẩy tới web qua WebSocket khi
 * gửi lệnh, nhận ACK hoặc quá hạn 3 giây (contracts/asyncapi.yaml v0.2.2, OOP-41).
 */
public record CommandResultEvent(
    String commandId,
    DeviceCommandType cmd,
    UUID pondId,
    String deviceMac,
    CommandStatus status,
    RelayCode relay,
    Boolean desiredOn,
    Boolean confirmedOn,
    int relayBitmap,
    Map<String, Boolean> relays,
    int activeAdcMask,
    int desiredAdcMask,
    MaskSyncStatus maskSyncStatus,
    String detail,
    Instant updatedAt) {

  public static CommandResultEvent from(
      DeviceCommand command, DeviceRuntimeState state, Instant updatedAt) {
    Boolean confirmedOn =
        command.relayCode() == null ? null : state.isRelayOn(command.relayCode());
    return new CommandResultEvent(
        command.commandId(),
        command.commandType(),
        command.logicalPondId(),
        command.colonMac(),
        command.status(),
        command.relayCode(),
        command.desiredOn(),
        confirmedOn,
        state.relayBitmap(),
        state.relaysMap(),
        state.activeAdcMask(),
        state.desiredAdcMask(),
        state.maskSyncStatus(),
        command.detail(),
        updatedAt);
  }
}
