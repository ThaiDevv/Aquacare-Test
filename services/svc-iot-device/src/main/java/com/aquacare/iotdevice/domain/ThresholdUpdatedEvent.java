package com.aquacare.iotdevice.domain;

import com.fasterxml.jackson.databind.JsonNode;
import java.time.Instant;
import java.util.UUID;

/**
 * Sự kiện {@code ThresholdUpdated} từ {@code svc-pond-config} (contracts/asyncapi.yaml, OOP-43).
 */
public record ThresholdUpdatedEvent(
    UUID eventId,
    String eventType,
    Instant occurredAt,
    String correlationId,
    UUID pondId,
    SensorChannel channel,
    double min,
    double max,
    int holdSeconds) {

  public static final String EVENT_TYPE = "ThresholdUpdated";
  public static final int DEFAULT_HOLD_SECONDS = 60;

  public static ThresholdUpdatedEvent from(JsonNode root) {
    EventJsonReader.Envelope envelope = EventJsonReader.readEnvelope(root, EVENT_TYPE);
    UUID pondId = EventJsonReader.requireUuid(root, "pondId");
    SensorChannel channel = EventJsonReader.requireChannel(root, "channel");
    double min = EventJsonReader.requireFiniteNumber(root, "min");
    double max = EventJsonReader.requireFiniteNumber(root, "max");
    if (min >= max) {
      throw new IllegalArgumentException("min phải nhỏ hơn max");
    }
    int holdSeconds =
        EventJsonReader.optionalNonNegativeInt(root, "holdSeconds", DEFAULT_HOLD_SECONDS);
    return new ThresholdUpdatedEvent(
        envelope.eventId(),
        envelope.eventType(),
        envelope.occurredAt(),
        envelope.correlationId(),
        pondId,
        channel,
        min,
        max,
        holdSeconds);
  }
}
