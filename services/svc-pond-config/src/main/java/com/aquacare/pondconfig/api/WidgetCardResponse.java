package com.aquacare.pondconfig.api;

import com.fasterxml.jackson.annotation.JsonInclude;
import java.util.UUID;

/**
 * Dashboard widget card payload matching OpenAPI WidgetCard schema.
 */
@JsonInclude(JsonInclude.Include.NON_NULL)
public record WidgetCardResponse(
    UUID id, String widgetType, String targetCode, int x, int y, int w, int h) {}
