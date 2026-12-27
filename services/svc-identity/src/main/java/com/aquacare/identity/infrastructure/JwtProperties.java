package com.aquacare.identity.infrastructure;

import jakarta.validation.constraints.Positive;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.validation.annotation.Validated;

/**
 * RS256 JWT signing, verification, and token TTL configuration.
 */
@Validated
@ConfigurationProperties(prefix = "aquacare.security.jwt")
public record JwtProperties(
    String privateKey,
    String privateKeyLocation,
    String publicKey,
    String publicKeyLocation,
    String issuer,
    String keyId,
    boolean allowEphemeralKey,
    @Positive int accessTokenTtlSeconds,
    @Positive int refreshTokenTtlSeconds,
    @Positive int stepUpTokenTtlSeconds) {}
