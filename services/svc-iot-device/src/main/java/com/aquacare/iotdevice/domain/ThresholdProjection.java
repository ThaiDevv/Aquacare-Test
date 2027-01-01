package com.aquacare.iotdevice.domain;

import java.time.Instant;
import java.util.UUID;

/** Bản sao cục bộ ngưỡng và trạng thái chống dao động của một kênh cảm biến trong ao. */
public record ThresholdProjection(
    UUID pondId,
    SensorChannel channel,
    Double minThreshold,
    Double maxThreshold,
    Integer holdSeconds,
    boolean samplingEnabled,
    Instant thresholdUpdatedAt,
    Instant samplingUpdatedAt,
    BreachState breachState,
    Instant pendingSince,
    Instant lastEvaluatedAt,
    Instant updatedAt) {

  public enum BreachState {
    NORMAL,
    BREACHED
  }

  public boolean hasRule() {
    return minThreshold != null && maxThreshold != null && holdSeconds != null;
  }

  public boolean canEvaluate() {
    return samplingEnabled && hasRule();
  }
}
