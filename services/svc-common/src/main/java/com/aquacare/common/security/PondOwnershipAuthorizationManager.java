package com.aquacare.common.security;

import java.util.UUID;
import java.util.function.Supplier;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.springframework.security.authorization.AuthorizationDecision;
import org.springframework.security.authorization.AuthorizationManager;
import org.springframework.security.core.Authentication;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.web.access.intercept.RequestAuthorizationContext;

/**
 * Spring Security AuthorizationManager enforcing both CUSTOMER role and pond ownership on
 * /api/v1/ponds/{pondId}/... routes in services outside svc-pond-config.
 */
public class PondOwnershipAuthorizationManager
    implements AuthorizationManager<RequestAuthorizationContext> {

  private static final Pattern POND_PATH_PATTERN =
      Pattern.compile("^/api/v1/ponds/([^/]+)(?:/.*)?$");

  private final PondOwnershipClient pondOwnershipClient;

  public PondOwnershipAuthorizationManager(PondOwnershipClient pondOwnershipClient) {
    this.pondOwnershipClient = pondOwnershipClient;
  }

  @Override
  public AuthorizationDecision check(
      Supplier<Authentication> authenticationSupplier, RequestAuthorizationContext context) {
    Authentication authentication = authenticationSupplier.get();
    if (authentication == null
        || !authentication.isAuthenticated()
        || !(authentication.getPrincipal() instanceof Jwt jwt)) {
      return new AuthorizationDecision(false);
    }
    AquaCareRole role = AquaCareRole.fromClaim(jwt.getClaimAsString("role")).orElse(null);
    if (role != AquaCareRole.CUSTOMER) {
      return new AuthorizationDecision(false);
    }
    UUID userId = parseUuid(jwt.getSubject());
    UUID pondId = extractPondId(context);
    if (userId == null || pondId == null) {
      return new AuthorizationDecision(false);
    }
    boolean owner = pondOwnershipClient.isOwner(pondId, userId, jwt.getTokenValue());
    return new AuthorizationDecision(owner);
  }

  private UUID extractPondId(RequestAuthorizationContext context) {
    String pathVar = context.getVariables().get("pondId");
    if (pathVar != null && !pathVar.isBlank()) {
      return parseUuid(pathVar);
    }
    String uri = context.getRequest().getRequestURI();
    if (uri == null) {
      return null;
    }
    Matcher matcher = POND_PATH_PATTERN.matcher(uri);
    if (!matcher.matches()) {
      return null;
    }
    return parseUuid(matcher.group(1));
  }

  private UUID parseUuid(String raw) {
    if (raw == null || raw.isBlank()) {
      return null;
    }
    try {
      UUID parsed = UUID.fromString(raw.trim());
      return parsed.toString().equalsIgnoreCase(raw.trim()) ? parsed : null;
    } catch (IllegalArgumentException ex) {
      return null;
    }
  }
}
