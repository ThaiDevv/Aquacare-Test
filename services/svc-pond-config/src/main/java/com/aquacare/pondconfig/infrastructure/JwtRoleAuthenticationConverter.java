package com.aquacare.pondconfig.infrastructure;

import java.util.List;
import java.util.Locale;
import java.util.Set;
import org.springframework.core.convert.converter.Converter;
import org.springframework.security.authentication.AbstractAuthenticationToken;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;

/**
 * Extracts the AquaCare RBAC role claim from RS256 JWTs into Spring Security authorities.
 */
public class JwtRoleAuthenticationConverter implements Converter<Jwt, AbstractAuthenticationToken> {

  private static final Set<String> VALID_ROLES =
      Set.of("CUSTOMER", "ADMIN", "WAREHOUSE", "DELIVERY", "MAINTENANCE", "SUPPORT");
  private static final String ROLE_PREFIX = "ROLE_";

  @Override
  public AbstractAuthenticationToken convert(Jwt jwt) {
    List<GrantedAuthority> authorities = extractAuthorities(jwt);
    return new JwtAuthenticationToken(jwt, authorities, jwt.getSubject());
  }

  private List<GrantedAuthority> extractAuthorities(Jwt jwt) {
    String rawRole = jwt.getClaimAsString("role");
    if (rawRole == null || rawRole.isBlank()) {
      return List.of();
    }
    String normalized = rawRole.trim().toUpperCase(Locale.ROOT);
    if (normalized.startsWith(ROLE_PREFIX)) {
      normalized = normalized.substring(ROLE_PREFIX.length());
    }
    if (!VALID_ROLES.contains(normalized)) {
      return List.of();
    }
    return List.of(new SimpleGrantedAuthority(ROLE_PREFIX + normalized));
  }
}
