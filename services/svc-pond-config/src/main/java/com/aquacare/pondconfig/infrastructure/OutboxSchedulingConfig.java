package com.aquacare.pondconfig.infrastructure;

import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Configuration;
import org.springframework.scheduling.annotation.EnableScheduling;

/**
 * Enables background outbox polling when aquacare.outbox.relay-enabled=true (default).
 */
@Configuration
@EnableScheduling
@ConditionalOnProperty(
    prefix = "aquacare.outbox",
    name = "relay-enabled",
    havingValue = "true",
    matchIfMissing = true)
public class OutboxSchedulingConfig {
}
