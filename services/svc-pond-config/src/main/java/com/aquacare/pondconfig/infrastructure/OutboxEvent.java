package com.aquacare.pondconfig.infrastructure;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.Objects;
import java.util.UUID;
import org.hibernate.annotations.ColumnTransformer;

/**
 * Transactional Outbox entity stored atomically with domain mutations in pond_config_schema
 * (SRS 3.5.1, AsyncAPI 2.6).
 */
@Entity
@Table(name = "outbox_events", schema = "pond_config_schema")
public class OutboxEvent {

  private static final int MAX_ERROR_LENGTH = 1000;

  @Id
  @Column(name = "id", nullable = false, updatable = false)
  private UUID id;

  @Column(name = "sequence_no", insertable = false, updatable = false)
  private Long sequenceNo;

  @Column(name = "aggregate_type", nullable = false, updatable = false, length = 64)
  private String aggregateType;

  @Column(name = "aggregate_id", nullable = false, updatable = false)
  private UUID aggregateId;

  @Column(name = "event_type", nullable = false, updatable = false, length = 100)
  private String eventType;

  @Column(name = "routing_key", nullable = false, updatable = false, length = 150)
  private String routingKey;

  @Column(name = "correlation_id", nullable = false, updatable = false, length = 128)
  private String correlationId;

  @Column(name = "payload", nullable = false, updatable = false, columnDefinition = "jsonb")
  @ColumnTransformer(write = "?::jsonb")
  private String payload;

  @Enumerated(EnumType.STRING)
  @Column(name = "status", nullable = false, length = 16)
  private OutboxStatus status;

  @Column(name = "retry_count", nullable = false)
  private int retryCount;

  @Column(name = "last_error")
  private String lastError;

  @Column(name = "next_retry_at", nullable = false)
  private Instant nextRetryAt;

  @Column(name = "created_at", nullable = false, updatable = false)
  private Instant createdAt;

  @Column(name = "published_at")
  private Instant publishedAt;

  protected OutboxEvent() {
  }

  public OutboxEvent(
      UUID id,
      String aggregateType,
      UUID aggregateId,
      String eventType,
      String routingKey,
      String correlationId,
      String payload,
      Instant createdAt) {
    this.id = Objects.requireNonNull(id, "id must not be null");
    this.aggregateType = Objects.requireNonNull(aggregateType, "aggregateType must not be null");
    this.aggregateId = Objects.requireNonNull(aggregateId, "aggregateId must not be null");
    this.eventType = Objects.requireNonNull(eventType, "eventType must not be null");
    this.routingKey = Objects.requireNonNull(routingKey, "routingKey must not be null");
    this.correlationId = Objects.requireNonNull(correlationId, "correlationId must not be null");
    this.payload = Objects.requireNonNull(payload, "payload must not be null");
    this.status = OutboxStatus.PENDING;
    this.retryCount = 0;
    this.createdAt = Objects.requireNonNull(createdAt, "createdAt must not be null");
    this.nextRetryAt = createdAt;
  }

  public void markPublished(Instant now) {
    this.status = OutboxStatus.PUBLISHED;
    this.publishedAt = Objects.requireNonNull(now, "now must not be null");
    this.lastError = null;
  }

  public void recordFailure(String errorMessage, Instant retryAt, int maxRetries) {
    this.retryCount += 1;
    this.lastError = truncate(errorMessage);
    this.nextRetryAt = Objects.requireNonNull(retryAt, "retryAt must not be null");
    if (maxRetries > 0 && this.retryCount >= maxRetries) {
      this.status = OutboxStatus.FAILED;
    }
  }

  /** Records a transient broker outage without incrementing retryCount or failing the event. */
  public void recordBrokerFailure(String errorMessage, Instant retryAt) {
    this.lastError = truncate(errorMessage);
    this.nextRetryAt = Objects.requireNonNull(retryAt, "retryAt must not be null");
  }

  private static String truncate(String message) {
    if (message == null) {
      return "Unknown publish failure";
    }
    return message.length() <= MAX_ERROR_LENGTH
        ? message
        : message.substring(0, MAX_ERROR_LENGTH);
  }

  public UUID getId() {
    return id;
  }

  public Long getSequenceNo() {
    return sequenceNo;
  }

  public String getAggregateType() {
    return aggregateType;
  }

  public UUID getAggregateId() {
    return aggregateId;
  }

  public String getEventType() {
    return eventType;
  }

  public String getRoutingKey() {
    return routingKey;
  }

  public String getCorrelationId() {
    return correlationId;
  }

  public String getPayload() {
    return payload;
  }

  public OutboxStatus getStatus() {
    return status;
  }

  public int getRetryCount() {
    return retryCount;
  }

  public String getLastError() {
    return lastError;
  }

  public Instant getNextRetryAt() {
    return nextRetryAt;
  }

  public Instant getCreatedAt() {
    return createdAt;
  }

  public Instant getPublishedAt() {
    return publishedAt;
  }
}
