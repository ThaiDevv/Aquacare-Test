package com.aquacare.iotdevice.api;

import com.fasterxml.jackson.annotation.JsonInclude;

/** Phản hồi lỗi nghiệp vụ theo schema Error của OpenAPI (SRS NFR-USA-002). */
@JsonInclude(JsonInclude.Include.NON_NULL)
public record ErrorResponse(String code, String message, String correlationId) {}
