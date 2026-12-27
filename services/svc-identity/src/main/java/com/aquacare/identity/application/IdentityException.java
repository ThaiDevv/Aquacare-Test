package com.aquacare.identity.application;

import org.springframework.http.HttpStatus;

/**
 * Business exception carrying an HTTP status and safe business error code (never leaks internals).
 */
public class IdentityException extends RuntimeException {

  private final HttpStatus status;
  private final String code;
  private final Long retryAfterSeconds;

  private IdentityException(
      HttpStatus status, String code, String message, Long retryAfterSeconds) {
    super(message);
    this.status = status;
    this.code = code;
    this.retryAfterSeconds = retryAfterSeconds;
  }

  public static IdentityException emailAlreadyExists() {
    return new IdentityException(
        HttpStatus.CONFLICT,
        "EMAIL_ALREADY_EXISTS",
        "Email này đã được đăng ký.",
        null);
  }

  public static IdentityException invalidCredentials() {
    return new IdentityException(
        HttpStatus.UNAUTHORIZED,
        "INVALID_CREDENTIALS",
        "Email hoặc mật khẩu không đúng.",
        null);
  }

  public static IdentityException accountLocked() {
    return new IdentityException(
        HttpStatus.UNAUTHORIZED,
        "ACCOUNT_LOCKED",
        "Tài khoản hiện đang bị khóa. Vui lòng liên hệ hỗ trợ.",
        null);
  }

  public static IdentityException tooManyAttempts(long retryAfterSeconds) {
    return new IdentityException(
        HttpStatus.TOO_MANY_REQUESTS,
        "TOO_MANY_ATTEMPTS",
        "Bạn đã thử sai quá nhiều lần. Vui lòng thử lại sau.",
        Math.max(1L, retryAfterSeconds));
  }

  public static IdentityException invalidToken(String message) {
    return new IdentityException(
        HttpStatus.UNAUTHORIZED,
        "INVALID_TOKEN",
        message,
        null);
  }

  public static IdentityException forbidden(String message) {
    return new IdentityException(
        HttpStatus.FORBIDDEN,
        "FORBIDDEN",
        message,
        null);
  }

  public static IdentityException validationError(String message) {
    return new IdentityException(
        HttpStatus.UNPROCESSABLE_ENTITY,
        "VALIDATION_ERROR",
        message,
        null);
  }

  public HttpStatus getStatus() {
    return status;
  }

  public String getCode() {
    return code;
  }

  public Long getRetryAfterSeconds() {
    return retryAfterSeconds;
  }
}
