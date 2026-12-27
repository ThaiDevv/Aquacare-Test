package com.aquacare.pondconfig.api;

import com.fasterxml.jackson.annotation.JsonInclude;

/**
 * Standard business error payload matching OpenAPI Error schema (SRS NFR-USA-002).
 */
@JsonInclude(JsonInclude.Include.NON_NULL)
public record ErrorResponse(String code, String message, String correlationId) {}
