package com.aquacare.common.security;

import java.util.Arrays;
import java.util.UUID;
import org.springframework.security.oauth2.jwt.Jwt;

/**
 * Verified authenticated AquaCare caller extracted from an RS256 access JWT.
 */
public record AuthenticatedPrincipal(UUID userId, AquaCareRole role, Jwt jwt) {

  public boolean hasRole(AquaCareRole... allowedRoles) {
    if (allowedRoles == null || allowedRoles.length == 0) {
      return false;
    }
    return Arrays.asList(allowedRoles).contains(role);
  }

  public boolean isOwnerOf(UUID ownerUserId) {
    return ownerUserId != null && ownerUserId.equals(userId);
  }
}
