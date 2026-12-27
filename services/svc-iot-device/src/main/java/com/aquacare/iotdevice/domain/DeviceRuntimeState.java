package com.aquacare.iotdevice.domain;

import java.time.Duration;
import java.time.Instant;
import java.util.UUID;

/**
 * Trạng thái vận hành của một bo mạch trong {@code iot_device_schema.device_runtime_states} (SRS
 * B.2, B.5.2).
 */
public record DeviceRuntimeState(
    String deviceMac,
    UUID logicalPondId,
    int activeAdcMask,
    int relayBitmap,
    String currentFwVersion,
    Long lastUptimeSec,
    Integer lastRssi,
    boolean online,
    Instant lastHeartbeatAt,
    Instant offlineNotifiedAt,
    Instant statusChangedAt,
    Instant bindingUpdatedAt,
    Instant createdAt,
    Instant updatedAt) {

  public static final int DEFAULT_ADC_MASK = 15;
  public static final int DEFAULT_RELAY_BITMAP = 0;

  public String colonMac() {
    return DeviceMac.parseCompactFormat(deviceMac).colonSeparated();
  }

  public DeviceConnectionStatus connectionStatus() {
    return online ? DeviceConnectionStatus.ONLINE : DeviceConnectionStatus.OFFLINE;
  }

  /**
   * Kiểm tra bản tin heartbeat có bị đến trễ hoặc đảo thứ tự hay không để chống nhấp nháy trạng
   * thái.
   *
   * <p>Một bản tin bị coi là cũ khi:
   *
   * <ul>
   *   <li>thời điểm nhận cũ hơn {@code lastHeartbeatAt} đã lưu; hoặc
   *   <li>{@code uptimeSec <= lastUptimeSec} nhưng lớn hơn thời gian đã trôi qua cộng sai số (không
   *       thể là khởi động lại bo mạch, mà là gói tin cũ hoặc bản sao đến trễ).
   * </ul>
   */
  public boolean isStaleHeartbeat(
      HeartbeatRecord incoming, Instant receivedAt, Duration rebootTolerance) {
    if (lastHeartbeatAt == null) {
      return false;
    }
    if (receivedAt.isBefore(lastHeartbeatAt)) {
      return true;
    }
    if (lastUptimeSec == null) {
      return false;
    }
    long elapsedSeconds = Math.max(0L, Duration.between(lastHeartbeatAt, receivedAt).getSeconds());
    long maxPlausibleRebootUptime =
        elapsedSeconds + Math.max(0L, rebootTolerance.getSeconds());
    if (incoming.uptimeSec() <= lastUptimeSec) {
      return incoming.uptimeSec() > maxPlausibleRebootUptime;
    }
    return false;
  }
}
