package com.aquacare.identity.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.UUID;
import org.hibernate.annotations.Immutable;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

/**
 * Append-only audit log entry stored in identity_schema.audit_logs (NFR-SEC-004).
 */
@Entity
@Immutable
@Table(name = "audit_logs", schema = "identity_schema")
public class AuditLog {

  @Id
  @Column(name = "id", nullable = false, updatable = false)
  private UUID id;

  @Column(name = "event_id", unique = true, updatable = false)
  private UUID eventId;

  @Column(name = "user_id", updatable = false)
  private UUID userId;

  @Column(name = "action_code", nullable = false, length = 64, updatable = false)
  private String actionCode;

  @Column(name = "correlation_id", nullable = false, length = 128, updatable = false)
  private String correlationId;

  @JdbcTypeCode(SqlTypes.JSON)
  @Column(name = "detail", nullable = false, columnDefinition = "jsonb", updatable = false)
  private String detail;

  @Column(name = "logged_at", nullable = false, updatable = false)
  private Instant loggedAt;

  protected AuditLog() {
  }

  public AuditLog(
      UUID id,
      UUID eventId,
      UUID userId,
      String actionCode,
      String correlationId,
      String detail,
      Instant loggedAt) {
    this.id = id;
    this.eventId = eventId;
    this.userId = userId;
    this.actionCode = actionCode;
    this.correlationId = correlationId;
    this.detail = detail;
    this.loggedAt = loggedAt;
  }

  public UUID getId() {
    return id;
  }

  public UUID getEventId() {
    return eventId;
  }

  public UUID getUserId() {
    return userId;
  }

  public String getActionCode() {
    return actionCode;
  }

  public String getCorrelationId() {
    return correlationId;
  }

  public String getDetail() {
    return detail;
  }

  public Instant getLoggedAt() {
    return loggedAt;
  }
}
