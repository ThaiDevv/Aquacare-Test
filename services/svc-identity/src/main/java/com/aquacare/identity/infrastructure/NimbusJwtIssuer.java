package com.aquacare.identity.infrastructure;

import com.aquacare.identity.domain.JwtIssuer;
import com.aquacare.identity.domain.StepUpPurpose;
import com.aquacare.identity.domain.User;
import com.aquacare.identity.infrastructure.RsaKeyLoader.RsaKeyMaterial;
import java.time.Instant;
import java.util.UUID;
import org.springframework.security.oauth2.jose.jws.SignatureAlgorithm;
import org.springframework.security.oauth2.jwt.JwsHeader;
import org.springframework.security.oauth2.jwt.JwtClaimsSet;
import org.springframework.security.oauth2.jwt.JwtEncoder;
import org.springframework.security.oauth2.jwt.JwtEncoderParameters;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;

/**
 * RS256 JwtIssuer implementation using NimbusJwtEncoder, aligned with OOP-28/OOP-29 validators.
 */
@Component
public class NimbusJwtIssuer implements JwtIssuer {

  private final JwtEncoder jwtEncoder;
  private final JwtProperties jwtProperties;
  private final RsaKeyMaterial keyMaterial;

  public NimbusJwtIssuer(
      JwtEncoder jwtEncoder, JwtProperties jwtProperties, RsaKeyMaterial keyMaterial) {
    this.jwtEncoder = jwtEncoder;
    this.jwtProperties = jwtProperties;
    this.keyMaterial = keyMaterial;
  }

  @Override
  public String issueAccess(User user) {
    Instant now = Instant.now();
    JwtClaimsSet.Builder claims =
        baseClaims(user, now, jwtProperties.accessTokenTtlSeconds())
            .claim("token_type", "ACCESS");
    return sign(claims.build());
  }

  @Override
  public String issueStepUp(User user, StepUpPurpose purpose, int ttlSeconds) {
    Instant now = Instant.now();
    JwtClaimsSet.Builder claims =
        baseClaims(user, now, ttlSeconds)
            .claim("token_type", "STEP_UP")
            .claim("purpose", purpose.name());
    return sign(claims.build());
  }

  private JwtClaimsSet.Builder baseClaims(User user, Instant now, int ttlSeconds) {
    JwtClaimsSet.Builder builder =
        JwtClaimsSet.builder()
            .id(UUID.randomUUID().toString())
            .subject(user.getId().toString())
            .issuedAt(now)
            .expiresAt(now.plusSeconds(ttlSeconds))
            .claim("role", user.getRole().name());
    if (StringUtils.hasText(jwtProperties.issuer())) {
      builder.issuer(jwtProperties.issuer().trim());
    }
    return builder;
  }

  private String sign(JwtClaimsSet claims) {
    JwsHeader header =
        JwsHeader.with(SignatureAlgorithm.RS256)
            .keyId(keyMaterial.keyId())
            .build();
    return jwtEncoder.encode(JwtEncoderParameters.from(header, claims)).getTokenValue();
  }
}
