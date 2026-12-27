package com.aquacare.common.security;

import java.util.UUID;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.authentication.InsufficientAuthenticationException;
import org.springframework.security.oauth2.jwt.Jwt;

/**
 * Shared programmatic RBAC and resource-ownership guard for AquaCare Java microservices
 * (SRS FR-AUTH-001, NFR-SEC-002).
 */
public class AquaCareAuthorizationGuard {

  private final PondOwnershipClient pondOwnershipClient;

  public AquaCareAuthorizationGuard(PondOwnershipClient pondOwnershipClient) {
    this.pondOwnershipClient = pondOwnershipClient;
  }

  public AuthenticatedPrincipal requireAuthenticated(Jwt jwt) {
    if (jwt == null || jwt.getSubject() == null || jwt.getSubject().isBlank()) {
      throw new InsufficientAuthenticationException("Thiếu thông tin xác thực JWT.");
    }
    UUID userId;
    try {
      userId = UUID.fromString(jwt.getSubject().trim());
    } catch (IllegalArgumentException ex) {
      throw new InsufficientAuthenticationException("JWT chứa định danh người dùng không hợp lệ.");
    }
    AquaCareRole role =
        AquaCareRole.fromClaim(jwt.getClaimAsString("role"))
            .orElseThrow(
                () ->
                    new InsufficientAuthenticationException(
                        "JWT chứa vai trò người dùng không hợp lệ."));
    return new AuthenticatedPrincipal(userId, role, jwt);
  }

  public AuthenticatedPrincipal requireAnyRole(Jwt jwt, AquaCareRole... allowedRoles) {
    AuthenticatedPrincipal principal = requireAuthenticated(jwt);
    if (!principal.hasRole(allowedRoles)) {
      throw new AccessDeniedException("Vai trò hiện tại không được phép thực hiện thao tác này.");
    }
    return principal;
  }

  public AuthenticatedPrincipal requireOwner(Jwt jwt, UUID resourceOwnerUserId) {
    AuthenticatedPrincipal principal = requireAuthenticated(jwt);
    if (!principal.isOwnerOf(resourceOwnerUserId)) {
      throw new AccessDeniedException("Tài khoản không phải chủ sở hữu tài nguyên này.");
    }
    return principal;
  }

  public AuthenticatedPrincipal requirePondOwner(Jwt jwt, UUID pondId) {
    AuthenticatedPrincipal principal = requireAnyRole(jwt, AquaCareRole.CUSTOMER);
    if (pondId == null
        || !pondOwnershipClient.isOwner(pondId, principal.userId(), jwt.getTokenValue())) {
      throw new AccessDeniedException("Tài khoản không phải chủ sở hữu ao nuôi này.");
    }
    return principal;
  }
}
