package com.aquacare.iotdevice.domain;

import com.fasterxml.jackson.databind.JsonNode;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.format.DateTimeParseException;
import java.util.EnumMap;
import java.util.Iterator;
import java.util.Map;

/**
 * Một bản tin MqttTelemetry (contracts/asyncapi.yaml) đã kiểm tra hợp lệ.
 *
 * @param readings chỉ gồm các kênh trong {@link SensorChannel}; kênh lạ bị bỏ (xem {@link
 *     #ignoredChannels}).
 */
public record TelemetryRecord(
    long seq,
    Instant recordedAt,
    Map<SensorChannel, Double> readings,
    int ignoredChannels,
    Map<String, String> faults) {

  /**
   * Đọc và kiểm tra payload theo MqttTelemetry: {@code seq} số nguyên, {@code recordedAt} date-time
   * có múi giờ, {@code readings} là object các số hữu hạn. {@code faults} chứa mã lỗi cảm biến gửi
   * tới dashboard.
   *
   * @throws IllegalArgumentException khi payload sai định dạng, kèm lý do
   */
  public static TelemetryRecord from(JsonNode root) {
    if (root == null || !root.isObject()) {
      throw new IllegalArgumentException("payload không phải JSON object");
    }
    JsonNode seq = root.get("seq");
    if (seq == null || !seq.isIntegralNumber() || !seq.canConvertToLong()) {
      throw new IllegalArgumentException("seq phải là số nguyên");
    }
    JsonNode recordedAt = root.get("recordedAt");
    if (recordedAt == null || !recordedAt.isTextual()) {
      throw new IllegalArgumentException("thiếu recordedAt");
    }
    Instant at;
    try {
      OffsetDateTime timestamp = OffsetDateTime.parse(recordedAt.asText());
      if (timestamp.getYear() < 1970 || timestamp.getYear() > 9999) {
        throw new IllegalArgumentException("recordedAt phải thuộc các năm 1970 đến 9999");
      }
      at = timestamp.toInstant();
    } catch (DateTimeParseException e) {
      throw new IllegalArgumentException("recordedAt không đúng date-time: " + recordedAt.asText());
    }
    JsonNode readings = root.get("readings");
    if (readings == null || !readings.isObject()) {
      throw new IllegalArgumentException("readings phải là object");
    }
    Map<SensorChannel, Double> values = new EnumMap<>(SensorChannel.class);
    int ignored = 0;
    for (Iterator<Map.Entry<String, JsonNode>> it = readings.fields(); it.hasNext(); ) {
      Map.Entry<String, JsonNode> entry = it.next();
      JsonNode value = entry.getValue();
      if (!value.isNumber() || !Double.isFinite(value.asDouble())) {
        throw new IllegalArgumentException("readings." + entry.getKey() + " phải là số hữu hạn");
      }
      SensorChannel channel;
      try {
        channel = SensorChannel.valueOf(entry.getKey());
      } catch (IllegalArgumentException e) {
        ignored++;
        continue;
      }
      values.put(channel, value.asDouble());
    }
    if (values.isEmpty()) {
      throw new IllegalArgumentException("readings không có kênh nào trong PH, TDS, TEMP, LEVEL");
    }
    Map<String, String> faults = new java.util.LinkedHashMap<>();
    JsonNode errors = root.get("faults");
    if (errors != null) {
      if (!errors.isObject()) {
        throw new IllegalArgumentException("faults must be an object");
      }
      errors
          .fields()
          .forEachRemaining(
              entry -> {
                if (!entry.getValue().isTextual()) {
                  throw new IllegalArgumentException("faults must contain strings");
                }
                faults.put(entry.getKey(), entry.getValue().textValue());
              });
    }
    return new TelemetryRecord(seq.asLong(), at, values, ignored, Map.copyOf(faults));
  }

  /** Khóa lũy đẳng của một kênh: {mac}:{seq}:{channel_code}. */
  public String idempotencyKey(String mac, SensorChannel channel) {
    return mac + ":" + seq + ":" + channel;
  }
}
