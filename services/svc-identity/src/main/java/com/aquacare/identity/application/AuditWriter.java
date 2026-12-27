package com.aquacare.identity.application;

import com.aquacare.common.web.CorrelationIdContext;
import com.aquacare.identity.infrastructure.AuditLogRepository;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.time.Instant;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

/**
 * Appends immutable audit log records matching the AsyncAPI SensitiveActionPerformed enum.
 */
@Service
public class AuditWriter {

  public static final Set<String> ALLOWED_ACTION_CODES =
      Set.of(
          "LOGIN",
          "MAC_BOUND",
          "MAC_UNBOUND",
          "SENSOR_DISABLED",
          "OTA_RELEASED",
          "OTA_TRIGGERED",
          "SERIAL_PACKED",
          "ORDER_APPROVED",
          "EMERGENCY_FEED",
          "SAFETY_PROFILE_CHANGED");

  private static final int MAX_CORRELATION_ID_LENGTH = 128;

  private final AuditLogRepository auditLogRepository;
  private final ObjectMapper objectMapper;

  public AuditWriter(AuditLogRepository auditLogRepository, ObjectMapper objectMapper) {
    this.auditLogRepository = auditLogRepository;
    this.objectMapper = objectMapper;
  }

  @Transactional(propagation = Propagation.REQUIRES_NEW)
  public void recordLoginAuditInNewTx(UUID userId, Map<String, Object> detail, Instant occurredAt) {
    recordLoginAudit(userId, detail, occurredAt);
  }

  public void recordLoginAudit(UUID userId, Map<String, Object> detail, Instant occurredAt) {
    String correlationId = resolveCorrelationId(null);
    auditLogRepository.insertIdempotent(
        UUID.randomUUID(),
        null,
        userId,
        "LOGIN",
        correlationId,
        serializeDetail(detail),
        occurredAt);
  }

  /**
   * Inserts an event-bus audit record idempotently using eventId as deduplication key.
   *
   * @return true when a new row was inserted, false when eventId was already recorded
   */
  @Transactional
  public boolean recordEventAudit(
      UUID eventId,
      UUID actorUserId,
      String actionCode,
      String correlationId,
      Map<String, Object> detail,
      Instant occurredAt) {
    if (!ALLOWED_ACTION_CODES.contains(actionCode)) {
      throw new IllegalArgumentException("Unsupported audit actionCode: " + actionCode);
    }
    int inserted =
        auditLogRepository.insertIdempotent(
            UUID.randomUUID(),
            eventId,
            actorUserId,
            actionCode,
            resolveCorrelationId(correlationId),
            serializeDetail(detail),
            occurredAt);
    return inserted > 0;
  }

  private String resolveCorrelationId(String candidate) {
    String value = candidate;
    if (value == null || value.isBlank()) {
      value = CorrelationIdContext.current().orElseGet(() -> UUID.randomUUID().toString());
    }
    String trimmed = value.trim();
    if (trimmed.length() > MAX_CORRELATION_ID_LENGTH) {
      return trimmed.substring(0, MAX_CORRELATION_ID_LENGTH);
    }
    return trimmed;
  }

  private String serializeDetail(Map<String, Object> detail) {
    try {
      return objectMapper.writeValueAsString(detail == null ? Map.of() : detail);
    } catch (JsonProcessingException ex) {
      throw new IllegalStateException("Failed to serialize audit log detail JSON", ex);
    }
  }
}
