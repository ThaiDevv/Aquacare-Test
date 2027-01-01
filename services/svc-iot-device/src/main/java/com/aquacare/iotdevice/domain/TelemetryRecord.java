package com.aquacare.iotdevice.domain;

import com.fasterxml.jackson.databind.JsonNode;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.format.DateTimeParseException;
import java.time.temporal.ChronoUnit;
import java.util.EnumMap;
import java.util.EnumSet;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Một bản tin MqttTelemetry (contracts/asyncapi.yaml) đã kiểm tra hợp lệ.
 *
 * @param readings chỉ gồm các kênh trong {@link SensorChannel}; kênh lạ bị bỏ (xem {@link
 *     #ignoredChannels}); kênh có lỗi trong {@code faults} bị loại khỏi đây.
 * @param faults chỉ gồm các kênh trong {@link SensorChannel}, mã lỗi đã cắt khoảng trắng và không
 *     vượt quá 64 ký tự.
 */
public record TelemetryRecord(
    long seq,
    Instant recordedAt,
    Map<SensorChannel, Double> readings,
    int ignoredChannels,
    Map<String, String> faults) {

  private static final int MAX_FAULT_CODE_LENGTH = 64;

  /**
   * Kết quả phân tích một phần tử trong {@code MqttOfflineBatch.records}: theo {@code
   * contracts/asyncapi.yaml}, chỉ {@code [seq, recordedAt]} là bắt buộc; {@code readings}, {@code
   * faults} và {@code feederEvent} đều là tùy chọn.
   *
   * @param telemetry bản ghi cảm biến (có thể {@code null} nếu phần tử chỉ chứa {@code
   *     feederEvent})
   * @param seq số thứ tự của phần tử
   * @param recordedAt thời điểm đo đã chuẩn hóa theo micro-giây (khớp PostgreSQL TIMESTAMPTZ)
   * @param hasFeederEvent {@code true} nếu phần tử có {@code feederEvent} hợp lệ
   */
  public record OfflineEntry(
      TelemetryRecord telemetry, long seq, Instant recordedAt, boolean hasFeederEvent) {}

  /**
   * Đọc và kiểm tra payload theo MqttTelemetry: {@code seq} số nguyên, {@code recordedAt} date-time
   * có múi giờ, {@code readings} là object các số hữu hạn (riêng kênh có mã lỗi trong {@code faults}
   * được phép mang giá trị {@code null}). {@code faults} chứa mã lỗi cảm biến gửi tới dashboard;
   * kênh có lỗi sẽ ghi đè số đo tương ứng. Bản tin chỉ có {@code faults} hợp lệ (không có số đo)
   * vẫn được chấp nhận.
   *
   * @throws IllegalArgumentException khi payload sai định dạng, kèm lý do
   */
  public static TelemetryRecord from(JsonNode root) {
    OfflineEntry entry = parse(root, true);
    return entry.telemetry();
  }

  /**
   * Đọc và kiểm tra một phần tử trong {@code MqttOfflineBatch.records} (contracts/asyncapi.yaml):
   * chấp nhận bản ghi chỉ có {@code faults} không có {@code readings}, và chấp nhận an toàn bản ghi
   * chỉ có {@code feederEvent} mà không làm rớt cả lô.
   *
   * @throws IllegalArgumentException khi phần tử sai định dạng
   */
  public static OfflineEntry fromOfflineItem(JsonNode root) {
    return parse(root, false);
  }

  private static OfflineEntry parse(JsonNode root, boolean requireReadingsField) {
    if (root == null || !root.isObject()) {
      throw new IllegalArgumentException("payload không phải JSON object");
    }
    JsonNode seqNode = root.get("seq");
    if (seqNode == null || !seqNode.isIntegralNumber() || !seqNode.canConvertToLong()) {
      throw new IllegalArgumentException("seq phải là số nguyên");
    }
    long seq = seqNode.asLong();

    JsonNode recordedAtNode = root.get("recordedAt");
    if (recordedAtNode == null || !recordedAtNode.isTextual()) {
      throw new IllegalArgumentException("thiếu recordedAt");
    }
    Instant at;
    try {
      OffsetDateTime timestamp = OffsetDateTime.parse(recordedAtNode.asText());
      if (timestamp.getYear() < 1970 || timestamp.getYear() > 9999) {
        throw new IllegalArgumentException("recordedAt phải thuộc các năm 1970 đến 9999");
      }
      at = truncateToMicros(timestamp.toInstant());
    } catch (DateTimeParseException e) {
      throw new IllegalArgumentException(
          "recordedAt không đúng date-time: " + recordedAtNode.asText());
    }

    JsonNode readingsNode = root.get("readings");
    Map<SensorChannel, Double> values = new EnumMap<>(SensorChannel.class);
    EnumSet<SensorChannel> nullReadings = EnumSet.noneOf(SensorChannel.class);
    int ignored = 0;

    if (readingsNode == null || readingsNode.isNull()) {
      if (requireReadingsField) {
        throw new IllegalArgumentException("readings phải là object");
      }
    } else {
      if (!readingsNode.isObject()) {
        throw new IllegalArgumentException("readings phải là object");
      }
      for (Iterator<Map.Entry<String, JsonNode>> it = readingsNode.fields(); it.hasNext(); ) {
        Map.Entry<String, JsonNode> entry = it.next();
        JsonNode value = entry.getValue();
        if (!value.isNull() && (!value.isNumber() || !Double.isFinite(value.asDouble()))) {
          throw new IllegalArgumentException("readings." + entry.getKey() + " phải là số hữu hạn");
        }
        SensorChannel channel;
        try {
          channel = SensorChannel.valueOf(entry.getKey());
        } catch (IllegalArgumentException e) {
          ignored++;
          continue;
        }
        if (value.isNull()) {
          nullReadings.add(channel);
          continue;
        }
        values.put(channel, value.asDouble());
      }
    }

    Map<String, String> faults = new LinkedHashMap<>();
    JsonNode errors = root.get("faults");
    if (errors != null && !errors.isNull()) {
      if (!errors.isObject()) {
        throw new IllegalArgumentException("faults must be an object");
      }
      for (Iterator<Map.Entry<String, JsonNode>> it = errors.fields(); it.hasNext(); ) {
        Map.Entry<String, JsonNode> entry = it.next();
        JsonNode errorValue = entry.getValue();
        if (!errorValue.isTextual()) {
          throw new IllegalArgumentException("faults must contain strings");
        }
        SensorChannel channel;
        try {
          channel = SensorChannel.valueOf(entry.getKey());
        } catch (IllegalArgumentException e) {
          ignored++;
          continue;
        }
        String faultCode = errorValue.textValue().trim();
        if (faultCode.isEmpty() || faultCode.length() > MAX_FAULT_CODE_LENGTH) {
          throw new IllegalArgumentException(
              "faults."
                  + entry.getKey()
                  + " phải là chuỗi không rỗng, tối đa "
                  + MAX_FAULT_CODE_LENGTH
                  + " ký tự");
        }
        faults.put(channel.name(), faultCode);
      }
    }

    boolean hasFeederEvent = false;
    if (!requireReadingsField) {
      JsonNode feederEventNode = root.get("feederEvent");
      if (feederEventNode != null && !feederEventNode.isNull()) {
        validateFeederEvent(feederEventNode);
        hasFeederEvent = true;
      }
    }

    // Mã lỗi đầu dò thắng số đo: loại kênh bị lỗi khỏi readings để không lưu/vẽ giá trị nhiễu.
    faults.keySet().forEach(key -> values.remove(SensorChannel.valueOf(key)));
    // Chấp nhận readings.<kênh> = null khi chính kênh đó đã có mã lỗi; null đơn lẻ vẫn bị từ chối.
    for (SensorChannel channel : nullReadings) {
      if (!faults.containsKey(channel.name())) {
        throw new IllegalArgumentException("readings." + channel.name() + " phải là số hữu hạn");
      }
    }

    if (values.isEmpty() && faults.isEmpty()) {
      if (hasFeederEvent) {
        return new OfflineEntry(null, seq, at, true);
      }
      throw new IllegalArgumentException(
          "readings/faults không có kênh nào trong PH, TDS, TEMP, LEVEL");
    }

    TelemetryRecord telemetry = new TelemetryRecord(seq, at, values, ignored, Map.copyOf(faults));
    return new OfflineEntry(telemetry, seq, at, hasFeederEvent);
  }

  private static void validateFeederEvent(JsonNode node) {
    if (!node.isObject()) {
      throw new IllegalArgumentException("feederEvent phải là object");
    }
    JsonNode status = node.get("status");
    if (status != null && !status.isNull() && !status.isTextual()) {
      throw new IllegalArgumentException("feederEvent.status phải là chuỗi");
    }
    JsonNode pulses = node.get("pulses");
    if (pulses != null && !pulses.isNull() && !pulses.isIntegralNumber()) {
      throw new IllegalArgumentException("feederEvent.pulses phải là số nguyên");
    }
    JsonNode localMinterm = node.get("localMinterm");
    if (localMinterm != null && !localMinterm.isNull() && !localMinterm.isIntegralNumber()) {
      throw new IllegalArgumentException("feederEvent.localMinterm phải là số nguyên");
    }
  }

  /** Chuẩn hóa Instant về độ chính xác micro-giây khớp kiểu TIMESTAMPTZ của PostgreSQL. */
  public static Instant truncateToMicros(Instant instant) {
    return instant.truncatedTo(ChronoUnit.MICROS);
  }

  /** Trả số micro-giây tính từ Unix epoch (đồng nhất giữa RecordKey, DB TIMESTAMPTZ và khóa). */
  public static long toEpochMicros(Instant instant) {
    Instant truncated = truncateToMicros(instant);
    return Math.multiplyExact(truncated.getEpochSecond(), 1_000_000L)
        + (truncated.getNano() / 1_000L);
  }

  /**
   * Hợp nhất các kênh cần ghi xuống DB từ {@code readings} và {@code faults}.
   *
   * @return tập kênh theo thứ tự enum, không rỗng với bản tin hợp lệ
   */
  public EnumSet<SensorChannel> channels() {
    EnumSet<SensorChannel> channels = EnumSet.noneOf(SensorChannel.class);
    channels.addAll(readings.keySet());
    for (SensorChannel channel : SensorChannel.values()) {
      if (faults.containsKey(channel.name())) {
        channels.add(channel);
      }
    }
    return channels;
  }

  /** Khóa lũy đẳng của một kênh: {mac}:{seq}:{channel_code}. */
  public String idempotencyKey(String mac, SensorChannel channel) {
    return mac + ":" + seq + ":" + channel;
  }

  /**
   * Khóa lũy đẳng cho đồng bộ bù theo (MAC, recordedAt micro-giây, seq, channel):
   * {@code {mac}:{seq}:{recordedAtEpochMicros}:{channel_code}} (OOP-42, FR-DEV-002).
   */
  public String offlineIdempotencyKey(String mac, SensorChannel channel) {
    return mac + ":" + seq + ":" + toEpochMicros(recordedAt) + ":" + channel;
  }
}
