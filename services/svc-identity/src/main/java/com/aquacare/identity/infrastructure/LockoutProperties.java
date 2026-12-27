package com.aquacare.identity.infrastructure;

import jakarta.validation.constraints.Positive;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.validation.annotation.Validated;

/**
 * Brute-force protection thresholds for repeated failed password attempts.
 */
@Validated
@ConfigurationProperties(prefix = "aquacare.security.lockout")
public record LockoutProperties(
    @Positive int maxFailedAttempts,
    @Positive long lockoutSeconds) {}
