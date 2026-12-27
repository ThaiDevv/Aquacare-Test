package com.aquacare.identity.infrastructure;

import jakarta.validation.constraints.Positive;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.validation.annotation.Validated;

/**
 * Argon2id hashing and concurrency guard properties (tuned for -Xmx256m containers).
 */
@Validated
@ConfigurationProperties(prefix = "aquacare.security.argon2")
public record Argon2Properties(
    @Positive int saltLength,
    @Positive int hashLength,
    @Positive int parallelism,
    @Positive int memoryKb,
    @Positive int iterations,
    @Positive int maxConcurrentHashes) {}
