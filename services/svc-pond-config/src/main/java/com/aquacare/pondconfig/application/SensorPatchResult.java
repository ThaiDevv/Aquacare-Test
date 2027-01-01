package com.aquacare.pondconfig.application;

import com.aquacare.pondconfig.domain.NotifyChannel;
import com.aquacare.pondconfig.domain.SensorChannel;
import com.aquacare.pondconfig.domain.SensorChannelConfig;
import com.aquacare.pondconfig.domain.SyncStatus;
import com.aquacare.pondconfig.domain.ThresholdRule;
import com.fasterxml.jackson.annotation.JsonInclude;
import java.util.List;

/**
 * Immutable result at the time of the original PATCH. {@code notifyChannels} omits null so rows
 * stored before OOP-43 deserialize safely.
 */
public record SensorPatchResult(
    SensorChannel channel,
    boolean hidden,
    boolean enabled,
    SyncStatus status,
    double min,
    double max,
    int holdSeconds,
    @JsonInclude(JsonInclude.Include.NON_NULL) List<NotifyChannel> notifyChannels) {

  public static SensorPatchResult from(
      SensorChannelConfig sensor, List<NotifyChannel> notifyChannels) {
    ThresholdRule rule = sensor.getThreshold();
    return new SensorPatchResult(
        sensor.getChannelCode(),
        sensor.isHidden(),
        sensor.isSamplingEnabled(),
        sensor.getSyncStatus(),
        rule.getMin(),
        rule.getMax(),
        rule.getHoldSeconds(),
        List.copyOf(notifyChannels));
  }
}
