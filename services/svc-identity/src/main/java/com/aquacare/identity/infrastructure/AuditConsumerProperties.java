package com.aquacare.identity.infrastructure;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * RabbitMQ consumer configuration for audit.sensitive-action.performed.
 */
@ConfigurationProperties(prefix = "aquacare.audit.consumer")
public record AuditConsumerProperties(
    boolean enabled,
    String exchange,
    String routingKey,
    String queue,
    String dlq) {}
