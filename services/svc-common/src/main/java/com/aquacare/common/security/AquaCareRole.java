package com.aquacare.common.security;

import java.util.Locale;
import java.util.Optional;

/**
 * The 6 RBAC roles defined in AquaCare SRS FR-AUTH-001 and contracts/openapi.yaml.
 */
public enum AquaCareRole {
  CUSTOMER,
  ADMIN,
  WAREHOUSE,
  DELIVERY,
  MAINTENANCE,
  SUPPORT;

  private static final String ROLE_PREFIX = "ROLE_";

  public String authority() {
    return ROLE_PREFIX + name();
  }

  public static Optional<AquaCareRole> fromClaim(String rawRole) {
    if (rawRole == null || rawRole.isBlank()) {
      return Optional.empty();
    }
    String normalized = rawRole.trim().toUpperCase(Locale.ROOT);
    if (normalized.startsWith(ROLE_PREFIX)) {
      normalized = normalized.substring(ROLE_PREFIX.length());
    }
    try {
      return Optional.of(AquaCareRole.valueOf(normalized));
    } catch (IllegalArgumentException ex) {
      return Optional.empty();
    }
  }
}
