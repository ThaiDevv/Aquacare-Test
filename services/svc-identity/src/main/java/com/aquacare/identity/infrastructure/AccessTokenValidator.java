package com.aquacare.identity.infrastructure;

import java.util.Locale;
import java.util.UUID;
import org.springframework.security.oauth2.core.OAuth2Error;
import org.springframework.security.oauth2.core.OAuth2TokenValidator;
import org.springframework.security.oauth2.core.OAuth2TokenValidatorResult;
import org.springframework.security.oauth2.jwt.Jwt;

/**
 * Enforces access-token invariants: valid UUID subject and rejection of step-up/refresh tokens
 * (matches svc-pond-config OOP-28 validator contract).
 */
public class AccessTokenValidator implements OAuth2TokenValidator<Jwt> {

  private static final OAuth2Error INVALID_SUBJECT =
      new OAuth2Error("invalid_token", "JWT thiếu hoặc sai định dạng định danh người dùng.", null);
  private static final OAuth2Error INVALID_TOKEN_TYPE =
      new OAuth2Error("invalid_token", "Token không hợp lệ cho phiên truy cập API.", null);

  @Override
  public OAuth2TokenValidatorResult validate(Jwt jwt) {
    String subject = jwt.getSubject();
    if (subject == null || subject.isBlank() || !isValidUuid(subject)) {
      return OAuth2TokenValidatorResult.failure(INVALID_SUBJECT);
    }
    if (jwt.getClaim("purpose") != null) {
      return OAuth2TokenValidatorResult.failure(INVALID_TOKEN_TYPE);
    }
    if (!isAllowedTokenType(jwt.getClaim("token_type"))
        || !isAllowedTokenType(jwt.getClaim("type"))) {
      return OAuth2TokenValidatorResult.failure(INVALID_TOKEN_TYPE);
    }
    return OAuth2TokenValidatorResult.success();
  }

  private boolean isValidUuid(String value) {
    try {
      UUID.fromString(value);
      return true;
    } catch (IllegalArgumentException ex) {
      return false;
    }
  }

  private boolean isAllowedTokenType(Object rawClaim) {
    if (rawClaim == null) {
      return true;
    }
    if (!(rawClaim instanceof String tokenType)) {
      return false;
    }
    String normalized = tokenType.trim().toUpperCase(Locale.ROOT);
    return normalized.isEmpty() || "ACCESS".equals(normalized) || "ACCESS_TOKEN".equals(normalized);
  }
}
