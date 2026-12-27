package com.aquacare.pondconfig.api;

import com.aquacare.pondconfig.domain.PondType;
import com.fasterxml.jackson.annotation.JsonInclude;
import java.util.List;
import java.util.UUID;

/**
 * Pond profile payload matching OpenAPI Pond schema (OOP-25). Omits deviceMac when unbound.
 */
public record PondResponse(
    UUID id,
    String pondName,
    PondType pondType,
    @JsonInclude(JsonInclude.Include.NON_NULL) String deviceMac,
    List<SensorChannelConfigResponse> sensors,
    List<WidgetCardResponse> layout) {}
