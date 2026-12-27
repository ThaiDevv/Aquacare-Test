package com.aquacare.pondconfig.application;

import org.springframework.http.HttpStatus;

/**
 * Thrown when request fields fail OpenAPI / business validation rules (HTTP 422).
 */
public class PondValidationException extends PondException {

  public PondValidationException(String message) {
    super(HttpStatus.UNPROCESSABLE_ENTITY, "VALIDATION_ERROR", message);
  }
}
