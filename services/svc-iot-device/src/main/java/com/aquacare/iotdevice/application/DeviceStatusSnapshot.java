package com.aquacare.iotdevice.application;

import com.aquacare.iotdevice.domain.DeviceConnectionStatus;
import com.aquacare.iotdevice.domain.DeviceRuntimeState;
import java.time.Instant;
import java.util.UUID;

/** Ảnh chụp trạng thái kết nối thiết bị phục vụ REST API và WebSocket của web. */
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
    Instant updatedAt) {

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
        state.updatedAt());
  }

  public static DeviceStatusSnapshot unbound(UUID pondId, Instant now) {
    return new DeviceStatusSnapshot(
        null, pondId, DeviceConnectionStatus.UNBOUND, false, null, null, null, null, null, now);
  }
}
