package com.aquacare.pondconfig.api;

import com.aquacare.pondconfig.application.AuthenticationMissingException;
import java.util.UUID;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.stereotype.Component;

/**
 * Resolves the authenticated user UUID from the verified JWT subject claim.
 */
@Component
public class AuthenticatedUserResolver {

  public UUID requireUserId(Jwt jwt) {
    if (jwt == null || jwt.getSubject() == null || jwt.getSubject().isBlank()) {
      throw new AuthenticationMissingException();
    }
    try {
      return UUID.fromString(jwt.getSubject());
    } catch (IllegalArgumentException ex) {
      throw new AuthenticationMissingException();
    }
  }
}
