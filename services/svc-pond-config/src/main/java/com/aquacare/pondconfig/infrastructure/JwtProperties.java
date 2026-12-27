package com.aquacare.pondconfig.infrastructure;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * JWT RS256 verification properties (public key PEM, key location, JWK Set URI, optional issuer).
 */
@ConfigurationProperties(prefix = "aquacare.security.jwt")
public record JwtProperties(
    String publicKey,
    String publicKeyLocation,
    String jwkSetUri,
    String issuer) {}
