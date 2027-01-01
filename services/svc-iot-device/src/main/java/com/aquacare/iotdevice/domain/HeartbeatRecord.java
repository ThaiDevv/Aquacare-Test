package com.aquacare.iotdevice.domain;

import com.fasterxml.jackson.databind.JsonNode;

/**
 * Một bản tin {@code MqttHeartbeat} (contracts/asyncapi.yaml v0.2.2) đã kiểm tra hợp lệ.
 *
 * @param uptimeSec thời gian hoạt động của bo mạch tính bằng giây ({@code >= 0})
 * @param fwVersion phiên bản firmware đang chạy (không rỗng, tối đa 64 ký tự)
 * @param rssi cường độ tín hiệu WiFi (tùy chọn)
 * @param relayBitmap bitmap trạng thái rơ-le thực tế trên bo (0..255, tùy chọn)
 * @param adcMask mặt nạ ADC thực tế trên bo (0..15, tùy chọn)
 */
public record HeartbeatRecord(
    long uptimeSec, String fwVersion, Integer rssi, Integer relayBitmap, Integer adcMask) {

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
    if (relayBitmap != null && (relayBitmap < 0 || relayBitmap > 255)) {
      throw new IllegalArgumentException("relayBitmap phải nằm trong [0, 255]");
    }
    if (adcMask != null && (adcMask < 0 || adcMask > 15)) {
      throw new IllegalArgumentException("adcMask phải nằm trong [0, 15]");
    }
  }

  public HeartbeatRecord(long uptimeSec, String fwVersion, Integer rssi) {
    this(uptimeSec, fwVersion, rssi, null, null);
  }

  /**
   * Đọc và kiểm tra payload theo schema {@code MqttHeartbeat}: {@code uptimeSec} số nguyên không
   * âm, {@code fwVersion} chuỗi không rỗng, {@code rssi}/{@code relayBitmap}/{@code adcMask} tùy
   * chọn.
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

    Integer rssi = parseOptionalInt(root, "rssi");
    Integer relayBitmap = parseOptionalInt(root, "relayBitmap");
    Integer adcMask = parseOptionalInt(root, "adcMask");

    return new HeartbeatRecord(uptimeSec, fwVersion, rssi, relayBitmap, adcMask);
  }

  private static Integer parseOptionalInt(JsonNode root, String field) {
    JsonNode node = root.get(field);
    if (node == null || node.isNull()) {
      return null;
    }
    if (!node.isIntegralNumber() || !node.canConvertToInt()) {
      throw new IllegalArgumentException(field + " phải là số nguyên");
    }
    return node.asInt();
  }
}
