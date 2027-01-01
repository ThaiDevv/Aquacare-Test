package com.aquacare.iotdevice.domain;

import com.fasterxml.jackson.databind.JsonNode;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.format.DateTimeParseException;
import java.time.temporal.ChronoUnit;
import java.util.UUID;

/** Shared envelope validation helpers for incoming domain events (AsyncAPI 2.6). */
final class EventJsonReader {

  private static final int MAX_CORRELATION_ID_LENGTH = 128;

  private EventJsonReader() {}

  record Envelope(UUID eventId, String eventType, Instant occurredAt, String correlationId) {}

  static Envelope readEnvelope(JsonNode root, String expectedEventType) {
    if (root == null || !root.isObject()) {
      throw new IllegalArgumentException("payload sự kiện phải là JSON object");
    }
    UUID eventId = requireUuid(root, "eventId");
    String eventType = requireText(root, "eventType");
    if (!expectedEventType.equals(eventType)) {
      throw new IllegalArgumentException(
          "eventType không khớp: mong đợi " + expectedEventType + " nhưng nhận " + eventType);
    }
    Instant occurredAt = requireTimestamp(root, "occurredAt");
    String correlationId = requireText(root, "correlationId");
    if (correlationId.length() > MAX_CORRELATION_ID_LENGTH) {
      throw new IllegalArgumentException("correlationId vượt quá 128 ký tự");
    }
    return new Envelope(eventId, eventType, occurredAt, correlationId);
  }

  static String requireText(JsonNode root, String field) {
    JsonNode node = root.get(field);
    if (node == null || !node.isTextual() || node.asText().isBlank()) {
      throw new IllegalArgumentException("thiếu hoặc rỗng trường " + field);
    }
    return node.asText().trim();
  }

  static UUID requireUuid(JsonNode root, String field) {
    String raw = requireText(root, field);
    try {
      UUID parsed = UUID.fromString(raw);
      if (!parsed.toString().equalsIgnoreCase(raw)) {
        throw new IllegalArgumentException(field + " không đúng định dạng UUID");
      }
      return parsed;
    } catch (IllegalArgumentException ex) {
      throw new IllegalArgumentException(field + " không đúng định dạng UUID", ex);
    }
  }

  static SensorChannel requireChannel(JsonNode root, String field) {
    String raw = requireText(root, field);
    try {
      return SensorChannel.valueOf(raw);
    } catch (IllegalArgumentException ex) {
      throw new IllegalArgumentException(field + " không phải kênh hợp lệ: " + raw, ex);
    }
  }

  static double requireFiniteNumber(JsonNode root, String field) {
    JsonNode node = root.get(field);
    if (node == null || !node.isNumber()) {
      throw new IllegalArgumentException(field + " phải là số hữu hạn");
    }
    double value = node.doubleValue();
    if (!Double.isFinite(value)) {
      throw new IllegalArgumentException(field + " phải là số hữu hạn");
    }
    return value == 0.0 ? 0.0 : value;
  }

  static boolean requireBoolean(JsonNode root, String field) {
    JsonNode node = root.get(field);
    if (node == null || !node.isBoolean()) {
      throw new IllegalArgumentException(field + " phải là kiểu boolean");
    }
    return node.booleanValue();
  }

  static int optionalNonNegativeInt(JsonNode root, String field, int defaultValue) {
    if (!root.has(field)) {
      return defaultValue;
    }
    JsonNode node = root.get(field);
    if (node == null
        || !node.isIntegralNumber()
        || !node.canConvertToInt()
        || node.intValue() < 0) {
      throw new IllegalArgumentException(field + " phải là số nguyên không âm");
    }
    return node.intValue();
  }

  private static Instant requireTimestamp(JsonNode root, String field) {
    String raw = requireText(root, field);
    try {
      OffsetDateTime parsed = OffsetDateTime.parse(raw);
      if (parsed.getYear() < 1970 || parsed.getYear() > 9999) {
        throw new IllegalArgumentException(field + " phải thuộc các năm 1970 đến 9999");
      }
      return parsed.toInstant().truncatedTo(ChronoUnit.MICROS);
    } catch (DateTimeParseException ex) {
      throw new IllegalArgumentException(field + " không đúng định dạng date-time ISO-8601", ex);
    }
  }
}
