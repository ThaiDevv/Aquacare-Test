package com.aquacare.identity.infrastructure;

import com.aquacare.identity.application.AuditWriter;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.time.Instant;
import java.time.format.DateTimeParseException;
import java.util.Map;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

/**
 * Idempotent consumer for SensitiveActionPerformed events on aquacare.events (SRS B.5.2,
 * NFR-SEC-004). Invalid messages fail retries and route to the dedicated DLQ.
 */
@Component
@ConditionalOnProperty(
    name = "aquacare.audit.consumer.enabled",
    havingValue = "true",
    matchIfMissing = true)
public class AuditEventConsumer {

  private static final Logger LOGGER = LoggerFactory.getLogger(AuditEventConsumer.class);
  private static final String EXPECTED_EVENT_TYPE = "SensitiveActionPerformed";
  private static final TypeReference<Map<String, Object>> MAP_TYPE = new TypeReference<>() {};

  private final AuditWriter auditWriter;
  private final ObjectMapper objectMapper;

  public AuditEventConsumer(AuditWriter auditWriter, ObjectMapper objectMapper) {
    this.auditWriter = auditWriter;
    this.objectMapper = objectMapper;
  }

  @RabbitListener(queues = "${aquacare.audit.consumer.queue}")
  public void onSensitiveActionPerformed(Message message) {
    JsonNode root = parseJson(message.getBody());
    if (!root.isObject()) {
      throw new IllegalArgumentException("Audit event payload must be a JSON object");
    }

    UUID eventId = requireUuid(root, "eventId");
    String eventType = requireNonBlankText(root, "eventType");
    if (!EXPECTED_EVENT_TYPE.equals(eventType)) {
      throw new IllegalArgumentException("Unexpected eventType: " + eventType);
    }
    Instant occurredAt = requireInstant(root, "occurredAt");
    String correlationId = requireNonBlankText(root, "correlationId");
    UUID actorUserId = requireUuid(root, "actorUserId");
    String actionCode = requireNonBlankText(root, "actionCode");

    JsonNode detailNode = root.get("detail");
    if (detailNode == null || !detailNode.isObject()) {
      throw new IllegalArgumentException("Audit event field 'detail' must be a JSON object");
    }
    Map<String, Object> detail = objectMapper.convertValue(detailNode, MAP_TYPE);

    boolean inserted =
        auditWriter.recordEventAudit(
            eventId, actorUserId, actionCode, correlationId, detail, occurredAt);
    if (inserted) {
      LOGGER.info(
          "Recorded audit event eventId={} actionCode={} correlationId={}",
          eventId,
          actionCode,
          correlationId);
    } else {
      LOGGER.debug("Ignored duplicate audit event eventId={}", eventId);
    }
  }

  private JsonNode parseJson(byte[] body) {
    try {
      return objectMapper.readTree(body);
    } catch (IOException ex) {
      throw new IllegalArgumentException("Invalid JSON in audit event message", ex);
    }
  }

  private String requireNonBlankText(JsonNode root, String field) {
    JsonNode node = root.get(field);
    if (node == null || !node.isTextual() || node.asText().isBlank()) {
      throw new IllegalArgumentException("Missing or blank audit event field: " + field);
    }
    return node.asText().trim();
  }

  private UUID requireUuid(JsonNode root, String field) {
    String value = requireNonBlankText(root, field);
    try {
      return UUID.fromString(value);
    } catch (IllegalArgumentException ex) {
      throw new IllegalArgumentException("Invalid UUID in audit event field: " + field, ex);
    }
  }

  private Instant requireInstant(JsonNode root, String field) {
    String value = requireNonBlankText(root, field);
    try {
      return Instant.parse(value);
    } catch (DateTimeParseException ex) {
      throw new IllegalArgumentException("Invalid ISO-8601 timestamp in field: " + field, ex);
    }
  }
}
