package com.aquacare.common.security;

import java.util.List;
import org.springframework.core.convert.converter.Converter;
import org.springframework.security.authentication.AbstractAuthenticationToken;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;

/**
 * Converts the AquaCare JWT 'role' claim into a Spring Security ROLE_* GrantedAuthority.
 */
public class AquaCareJwtAuthenticationConverter
    implements Converter<Jwt, AbstractAuthenticationToken> {

  @Override
  public AbstractAuthenticationToken convert(Jwt jwt) {
    List<GrantedAuthority> authorities =
        AquaCareRole.fromClaim(jwt.getClaimAsString("role"))
            .map(role -> List.<GrantedAuthority>of(new SimpleGrantedAuthority(role.authority())))
            .orElseGet(List::of);
    return new JwtAuthenticationToken(jwt, authorities, jwt.getSubject());
  }
}
