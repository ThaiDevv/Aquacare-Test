package com.aquacare.iotdevice.domain;

import com.fasterxml.jackson.databind.JsonNode;
import java.time.Instant;
import java.util.UUID;

/**
 * Sự kiện {@code SensorMaskChanged} từ {@code svc-pond-config} (contracts/asyncapi.yaml, OOP-37,
 * OOP-43).
 */
public record SensorMaskChangedEvent(
    UUID eventId,
    String eventType,
    Instant occurredAt,
    String correlationId,
    UUID pondId,
    DeviceMac deviceMac,
    SensorChannel channel,
    boolean samplingEnabled) {

  public static final String EVENT_TYPE = "SensorMaskChanged";

  public static SensorMaskChangedEvent from(JsonNode root) {
    EventJsonReader.Envelope envelope = EventJsonReader.readEnvelope(root, EVENT_TYPE);
    UUID pondId = EventJsonReader.requireUuid(root, "pondId");
    DeviceMac deviceMac = DeviceMac.parseColonFormat(EventJsonReader.requireText(root, "deviceMac"));
    SensorChannel channel = EventJsonReader.requireChannel(root, "channel");
    boolean samplingEnabled = EventJsonReader.requireBoolean(root, "samplingEnabled");
    return new SensorMaskChangedEvent(
        envelope.eventId(),
        envelope.eventType(),
        envelope.occurredAt(),
        envelope.correlationId(),
        pondId,
        deviceMac,
        channel,
        samplingEnabled);
  }
}
