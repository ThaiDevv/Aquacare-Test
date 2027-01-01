package com.aquacare.iotdevice.domain;

import java.time.Duration;
import java.time.Instant;
import java.util.Map;
import java.util.UUID;

/**
 * Trạng thái vận hành của một bo mạch trong {@code iot_device_schema.device_runtime_states} (SRS
 * B.2, B.5.2, OOP-29, OOP-41).
 */
public record DeviceRuntimeState(
    String deviceMac,
    UUID logicalPondId,
    int activeAdcMask,
    int desiredAdcMask,
    MaskSyncStatus maskSyncStatus,
    Instant maskUpdatedAt,
    Instant phMaskUpdatedAt,
    Instant tdsMaskUpdatedAt,
    Instant tempMaskUpdatedAt,
    Instant levelMaskUpdatedAt,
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

  public boolean isRelayOn(RelayCode relay) {
    return relay.isOn(relayBitmap);
  }

  public Instant channelMaskUpdatedAt(SensorChannel channel) {
    return switch (channel) {
      case PH -> phMaskUpdatedAt;
      case TDS -> tdsMaskUpdatedAt;
      case TEMP -> tempMaskUpdatedAt;
      case LEVEL -> levelMaskUpdatedAt;
    };
  }

  public boolean isChannelDesiredEnabled(SensorChannel channel) {
    return (desiredAdcMask & channelBit(channel)) != 0;
  }

  public Map<String, Boolean> relaysMap() {
    return RelayCode.toMap(relayBitmap);
  }

  public static int channelBit(SensorChannel channel) {
    return switch (channel) {
      case PH -> 1;
      case TDS -> 2;
      case TEMP -> 4;
      case LEVEL -> 8;
    };
  }

  public static int applyChannelBit(int currentMask, SensorChannel channel, boolean enabled) {
    int bit = channelBit(channel);
    int sanitized = currentMask & 15;
    return enabled ? (sanitized | bit) : (sanitized & ~bit);
  }

  /**
   * Kiểm tra bản tin heartbeat có bị đến trễ hoặc đảo thứ tự hay không để chống nhấp nháy trạng
   * thái.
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
