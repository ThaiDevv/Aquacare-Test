package com.aquacare.iotdevice.domain;

import java.time.OffsetDateTime;
import java.util.UUID;

/** Một dòng telemetry_logs do PostgreSQL trả về sau khi ghi thành công. */
public record TelemetryLog(
    long id,
    String deviceMac,
    UUID logicalPondId,
    SensorChannel channelCode,
    Double measuredValue,
    String faultCode,
    boolean isOfflineSynced,
    String idempotencyKey,
    OffsetDateTime recordedAt,
    OffsetDateTime ingestedAt) {}
