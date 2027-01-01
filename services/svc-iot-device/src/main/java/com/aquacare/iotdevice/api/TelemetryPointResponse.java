package com.aquacare.iotdevice.api;

import com.aquacare.iotdevice.domain.TelemetryPoint;
import com.fasterxml.jackson.annotation.JsonProperty;
import java.time.Instant;

/**
 * Một phần tử của phản hồi {@code GET /api/v1/ponds/{pondId}/telemetry} (TelemetryPoint trong
 * contracts/openapi.yaml). Luôn serialize đủ 4 khóa, kể cả {@code value}/{@code faultCode} null.
 */
public record TelemetryPointResponse(
    Instant recordedAt,
    Double value,
    @JsonProperty("isOfflineSynced") boolean isOfflineSynced,
    String faultCode) {

  public static TelemetryPointResponse from(TelemetryPoint point) {
    return new TelemetryPointResponse(
        point.recordedAt(), point.value(), point.isOfflineSynced(), point.faultCode());
  }
}
