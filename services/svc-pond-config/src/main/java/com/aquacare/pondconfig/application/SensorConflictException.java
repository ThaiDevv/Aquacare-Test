package com.aquacare.pondconfig.application;

import org.springframework.http.HttpStatus;

/** The requested transition needs confirmation or a bound device. */
public class SensorConflictException extends PondException {

  public SensorConflictException(String code, String message) {
    super(HttpStatus.CONFLICT, code, message);
  }
}
