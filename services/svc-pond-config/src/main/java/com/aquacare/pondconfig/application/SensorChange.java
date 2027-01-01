package com.aquacare.pondconfig.application;

import com.aquacare.pondconfig.domain.NotifyChannel;
import com.aquacare.pondconfig.domain.SensorChannel;
import com.fasterxml.jackson.annotation.JsonInclude;
import java.util.List;

/** Null fields mean unchanged. New fields omit nulls to stay compatible with V4 idempotency rows. */
public record SensorChange(
    SensorChannel channel,
    Boolean hidden,
    Boolean enabled,
    boolean confirmed,
    @JsonInclude(JsonInclude.Include.NON_NULL) ThresholdPatch threshold,
    @JsonInclude(JsonInclude.Include.NON_NULL) List<NotifyChannel> notifyChannels) {

  public boolean affectsSafety() {
    return channel == SensorChannel.PH || channel == SensorChannel.TEMP;
  }

  /** Normalized threshold patch payload; {@code holdSeconds == null} preserves the stored value. */
  public record ThresholdPatch(
      double min,
      double max,
      @JsonInclude(JsonInclude.Include.NON_NULL) Integer holdSeconds) {

    public ThresholdPatch {
      min = min == 0.0 ? 0.0 : min;
      max = max == 0.0 ? 0.0 : max;
    }
  }
}
