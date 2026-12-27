package com.aquacare.pondconfig.api;

import com.aquacare.pondconfig.application.PondDetails;
import com.aquacare.pondconfig.domain.Pond;
import com.aquacare.pondconfig.domain.SensorChannelConfig;
import com.aquacare.pondconfig.domain.ThresholdRule;
import java.util.List;
import org.springframework.stereotype.Component;

/**
 * Maps internal pond details to OpenAPI PondResponse DTOs (OOP-25).
 *
 * <p>Deferred placeholders (owned by subsequent sprint tasks):
 * <ul>
 *   <li>Dashboard widget {@code layout}: returns empty placeholder until Sprint 3 FR-POND-002
 *       ({@code PUT /api/v1/ponds/{pondId}/layout}).
 *   <li>Relay schedules ({@code actuator_configs}): persisted with defaults here; exposed via
 *       {@code GET/PUT /api/v1/ponds/{pondId}/relay-schedules/{relay}} in Sprint 3/4.
 *   <li>Raw {@code cameraStreamUrl}: intentionally omitted per OOP-25; short-lived viewing tokens
 *       are issued via {@code POST /api/v1/ponds/{pondId}/camera/token} in a dedicated task.
 * </ul>
 */
@Component
public class PondMapper {

  private static final List<WidgetCardResponse> EMPTY_WIDGET_LAYOUT_PLACEHOLDER = List.of();

  public PondResponse toResponse(PondDetails details) {
    Pond pond = details.pond();
    List<SensorChannelConfigResponse> sensors =
        details.sensors().stream().map(this::toSensorResponse).toList();
    return new PondResponse(
        pond.getId(),
        pond.getPondName(),
        pond.getPondType(),
        pond.getDeviceMac(),
        sensors,
        EMPTY_WIDGET_LAYOUT_PLACEHOLDER);
  }

  private SensorChannelConfigResponse toSensorResponse(SensorChannelConfig config) {
    ThresholdRule rule = config.getThreshold();
    return new SensorChannelConfigResponse(
        config.getChannelCode(),
        config.isHidden(),
        config.isSamplingEnabled(),
        config.getSyncStatus(),
        new ThresholdRuleResponse(rule.getMin(), rule.getMax(), rule.getHoldSeconds()));
  }
}
