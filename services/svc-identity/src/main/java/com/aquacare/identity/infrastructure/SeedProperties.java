package com.aquacare.identity.infrastructure;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Optional dev seed account properties (passwords must come from environment variables).
 */
@ConfigurationProperties(prefix = "aquacare.security.seed")
public record SeedProperties(boolean enabled, String password) {}
