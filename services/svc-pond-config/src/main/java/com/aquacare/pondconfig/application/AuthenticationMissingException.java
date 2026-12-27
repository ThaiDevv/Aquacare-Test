package com.aquacare.pondconfig.application;

import org.springframework.http.HttpStatus;

/**
 * Thrown when JWT authentication context is missing or lacks a valid UUID subject (HTTP 401).
 */
public class AuthenticationMissingException extends PondException {

  public AuthenticationMissingException() {
    super(
        HttpStatus.UNAUTHORIZED,
        "UNAUTHORIZED",
        "Thiếu hoặc không hợp lệ thông tin xác thực JWT.");
  }
}
