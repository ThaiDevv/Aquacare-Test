package com.aquacare.iotdevice.domain;

import com.fasterxml.jackson.databind.JsonNode;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.format.DateTimeParseException;
import java.time.temporal.ChronoUnit;
import java.util.UUID;

/**
 * Sự kiện gắn hoặc gỡ MAC từ {@code svc-pond-config} ({@code MacBound} / {@code MacUnbound},
 * contracts/asyncapi.yaml OOP-25).
 */
public record PondMacEvent(
    UUID eventId,
    String eventType,
    Instant occurredAt,
    String correlationId,
    UUID pondId,
    DeviceMac deviceMac) {

  public static final String EVENT_MAC_BOUND = "MacBound";
  public static final String EVENT_MAC_UNBOUND = "MacUnbound";
  private static final int MAX_CORRELATION_ID_LENGTH = 128;

  public static PondMacEvent from(JsonNode root, String expectedEventType) {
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
    UUID pondId = requireUuid(root, "pondId");
    String rawMac = requireText(root, "deviceMac");
    DeviceMac deviceMac = DeviceMac.parseColonFormat(rawMac);
    return new PondMacEvent(eventId, eventType, occurredAt, correlationId, pondId, deviceMac);
  }

  private static String requireText(JsonNode root, String field) {
    JsonNode node = root.get(field);
    if (node == null || !node.isTextual() || node.asText().isBlank()) {
      throw new IllegalArgumentException("thiếu hoặc rỗng trường " + field);
    }
    return node.asText().trim();
  }

  private static UUID requireUuid(JsonNode root, String field) {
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
