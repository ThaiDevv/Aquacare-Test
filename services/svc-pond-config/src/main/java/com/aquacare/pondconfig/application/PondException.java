package com.aquacare.pondconfig.application;

import org.springframework.http.HttpStatus;

/**
 * Base business exception carrying an HTTP status and machine-readable error code.
 */
public abstract class PondException extends RuntimeException {

  private final HttpStatus status;
  private final String errorCode;

  protected PondException(HttpStatus status, String errorCode, String message) {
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
