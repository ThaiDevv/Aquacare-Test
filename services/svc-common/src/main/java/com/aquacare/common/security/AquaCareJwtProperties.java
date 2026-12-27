package com.aquacare.common.security;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Shared RS256 JWT verification and pond ownership configuration (aligned with OOP-26 & OOP-28).
 */
@ConfigurationProperties(prefix = "aquacare.security")
public record AquaCareJwtProperties(JwtConfig jwt, String pondConfigBaseUrl) {

  public JwtConfig jwtOrEmpty() {
    return jwt != null ? jwt : new JwtConfig("", "", "", "");
  }

  public String resolvedPondConfigBaseUrl() {
    if (pondConfigBaseUrl == null || pondConfigBaseUrl.isBlank()) {
      return "http://svc-pond-config:8082";
    }
    String trimmed = pondConfigBaseUrl.trim();
    return trimmed.endsWith("/") ? trimmed.substring(0, trimmed.length() - 1) : trimmed;
  }

  public record JwtConfig(
      String publicKey, String publicKeyLocation, String jwkSetUri, String issuer) {}
}
