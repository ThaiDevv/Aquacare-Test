package com.aquacare.iotdevice.application;

import com.aquacare.iotdevice.domain.DeviceConnectionStatus;
import com.aquacare.iotdevice.domain.DeviceRuntimeState;
import com.aquacare.iotdevice.domain.MaskSyncStatus;
import com.aquacare.iotdevice.domain.RelayCode;
import java.time.Instant;
import java.util.Map;
import java.util.UUID;

/** Ảnh chụp trạng thái kết nối, rơ-le và mặt nạ thiết bị phục vụ WebSocket của web. */
public record DeviceStatusSnapshot(
    String deviceMac,
    UUID pondId,
    DeviceConnectionStatus status,
    boolean online,
    Instant lastHeartbeatAt,
    String fwVersion,
    Integer rssi,
    Long uptimeSec,
    Instant statusChangedAt,
    Instant updatedAt,
    int activeAdcMask,
    int desiredAdcMask,
    MaskSyncStatus maskSyncStatus,
    int relayBitmap,
    Map<String, Boolean> relays) {

  public static DeviceStatusSnapshot from(DeviceRuntimeState state) {
    return new DeviceStatusSnapshot(
        state.colonMac(),
        state.logicalPondId(),
        state.connectionStatus(),
        state.online(),
        state.lastHeartbeatAt(),
        state.currentFwVersion(),
        state.lastRssi(),
        state.lastUptimeSec(),
        state.statusChangedAt(),
        state.updatedAt(),
        state.activeAdcMask(),
        state.desiredAdcMask(),
        state.maskSyncStatus(),
        state.relayBitmap(),
        state.relaysMap());
  }

  public static DeviceStatusSnapshot unbound(UUID pondId, Instant now) {
    return new DeviceStatusSnapshot(
        null,
        pondId,
        DeviceConnectionStatus.UNBOUND,
        false,
        null,
        null,
        null,
        null,
        null,
        now,
        DeviceRuntimeState.DEFAULT_ADC_MASK,
        DeviceRuntimeState.DEFAULT_ADC_MASK,
        MaskSyncStatus.SYNCED,
        DeviceRuntimeState.DEFAULT_RELAY_BITMAP,
        RelayCode.toMap(DeviceRuntimeState.DEFAULT_RELAY_BITMAP));
  }
}
