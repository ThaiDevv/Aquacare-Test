package com.aquacare.iotdevice.application;

import org.springframework.http.HttpStatus;

/** Ngoại lệ nghiệp vụ có mã lỗi OpenAPI cho API điều khiển lệnh thiết bị (OOP-41). */
public class DeviceCommandException extends RuntimeException {

  private final HttpStatus status;
  private final String errorCode;

  public DeviceCommandException(HttpStatus status, String errorCode, String message) {
    super(message);
    this.status = status;
    this.errorCode = errorCode;
  }

  public HttpStatus getStatus() {
    return status;
  }

  public String getErrorCode() {
    return errorCode;
  }
}
