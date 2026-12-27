package com.aquacare.iotdevice.infrastructure;

import java.time.Instant;
import java.util.UUID;

/** Một dòng trong bảng {@code iot_device_schema.outbox_events}. */
public record DeviceOutboxEvent(
    UUID id,
    Long sequenceNo,
    String aggregateType,
    String aggregateId,
    String eventType,
    String routingKey,
    String correlationId,
    String payload,
    OutboxStatus status,
    int retryCount,
    String lastError,
    Instant nextRetryAt,
    Instant createdAt,
    Instant publishedAt) {}
