package com.aquacare.iotdevice.application;

import org.springframework.http.HttpStatus;

/** Lỗi nghiệp vụ của API lịch sử số đo, luôn ánh xạ thành HTTP 422. */
public class TelemetryValidationException extends RuntimeException {

  private final HttpStatus status;
  private final String errorCode;

  public TelemetryValidationException(String errorCode, String message) {
    super(message);
    this.status = HttpStatus.UNPROCESSABLE_ENTITY;
    this.errorCode = errorCode;
  }

  public HttpStatus getStatus() {
    return status;
  }

  public String getErrorCode() {
    return errorCode;
  }
}
