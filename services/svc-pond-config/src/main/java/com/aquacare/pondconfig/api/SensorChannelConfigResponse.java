package com.aquacare.pondconfig.api;

import com.aquacare.pondconfig.domain.NotifyChannel;
import com.aquacare.pondconfig.domain.SensorChannel;
import com.aquacare.pondconfig.domain.SyncStatus;
import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;

/**
 * Sensor channel configuration payload matching OpenAPI SensorChannelConfig
 * schema.
 */
public record SensorChannelConfigResponse(
    SensorChannel channel,
    @JsonProperty("isHidden") boolean isHidden,
    @JsonProperty("isSamplingEnabled") boolean isSamplingEnabled,
    SyncStatus syncStatus,
    ThresholdRuleResponse threshold,
    @JsonInclude(JsonInclude.Include.NON_NULL) List<NotifyChannel> notifyChannels) {}
