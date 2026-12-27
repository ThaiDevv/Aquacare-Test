package com.aquacare.pondconfig.api;

import com.aquacare.pondconfig.domain.SensorChannel;
import com.aquacare.pondconfig.domain.SyncStatus;
import com.fasterxml.jackson.annotation.JsonProperty;

/**
 * Sensor channel configuration payload matching OpenAPI SensorChannelConfig schema.
 */
public record SensorChannelConfigResponse(
    SensorChannel channel,
    @JsonProperty("isHidden") boolean isHidden,
    @JsonProperty("isSamplingEnabled") boolean isSamplingEnabled,
    SyncStatus syncStatus,
    ThresholdRuleResponse threshold) {}
