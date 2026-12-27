package com.aquacare.iotdevice.domain;

import com.fasterxml.jackson.databind.JsonNode;

/**
 * Một bản tin {@code MqttHeartbeat} (contracts/asyncapi.yaml) đã kiểm tra hợp lệ.
 *
 * @param uptimeSec thời gian hoạt động của bo mạch tính bằng giây ({@code >= 0})
 * @param fwVersion phiên bản firmware đang chạy (không rỗng, tối đa 64 ký tự)
 * @param rssi cường độ tín hiệu WiFi (tùy chọn)
 */
public record HeartbeatRecord(long uptimeSec, String fwVersion, Integer rssi) {

  public static final int MAX_FW_VERSION_LENGTH = 64;

  public HeartbeatRecord {
    if (uptimeSec < 0L) {
      throw new IllegalArgumentException("uptimeSec phải >= 0");
    }
    if (fwVersion == null || fwVersion.isBlank()) {
      throw new IllegalArgumentException("fwVersion không được rỗng");
    }
    fwVersion = fwVersion.trim();
    if (fwVersion.length() > MAX_FW_VERSION_LENGTH) {
      throw new IllegalArgumentException("fwVersion không được vượt quá 64 ký tự");
    }
  }

  /**
   * Đọc và kiểm tra payload theo schema {@code MqttHeartbeat}: {@code uptimeSec} số nguyên không
   * âm, {@code fwVersion} chuỗi không rỗng, {@code rssi} số nguyên tùy chọn.
   *
   * @throws IllegalArgumentException khi payload sai định dạng
   */
  public static HeartbeatRecord from(JsonNode root) {
    if (root == null || !root.isObject()) {
      throw new IllegalArgumentException("payload không phải JSON object");
    }
    JsonNode uptimeNode = root.get("uptimeSec");
    if (uptimeNode == null || !uptimeNode.isIntegralNumber() || !uptimeNode.canConvertToLong()) {
      throw new IllegalArgumentException("uptimeSec phải là số nguyên");
    }
    long uptimeSec = uptimeNode.asLong();
    if (uptimeSec < 0L) {
      throw new IllegalArgumentException("uptimeSec phải >= 0");
    }

    JsonNode fwNode = root.get("fwVersion");
    if (fwNode == null || !fwNode.isTextual()) {
      throw new IllegalArgumentException("thiếu hoặc sai kiểu fwVersion");
    }
    String fwVersion = fwNode.asText().trim();
    if (fwVersion.isEmpty() || fwVersion.length() > MAX_FW_VERSION_LENGTH) {
      throw new IllegalArgumentException("fwVersion phải có từ 1 đến 64 ký tự");
    }

    Integer rssi = null;
    JsonNode rssiNode = root.get("rssi");
    if (rssiNode != null && !rssiNode.isNull()) {
      if (!rssiNode.isIntegralNumber() || !rssiNode.canConvertToInt()) {
        throw new IllegalArgumentException("rssi phải là số nguyên");
      }
      rssi = rssiNode.asInt();
    }

    return new HeartbeatRecord(uptimeSec, fwVersion, rssi);
  }
}
