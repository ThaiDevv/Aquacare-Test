package com.aquacare.iotdevice.infrastructure;

import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.util.Assert;

/** Configuration properties for transactional outbox publishing to RabbitMQ. */
@ConfigurationProperties(prefix = "aquacare.outbox")
public record DeviceOutboxProperties(
    String exchange,
    long pollDelayMs,
    int batchSize,
    int maxRetries,
    long baseRetryDelaySeconds,
    long maxRetryDelaySeconds,
    long publishConfirmTimeoutMs,
    boolean relayEnabled) {

  public DeviceOutboxProperties {
    Assert.hasText(exchange, "aquacare.outbox.exchange must not be blank");
    Assert.isTrue(pollDelayMs > 0L, "aquacare.outbox.poll-delay-ms must be > 0");
    Assert.isTrue(batchSize > 0, "aquacare.outbox.batch-size must be > 0");
    Assert.isTrue(maxRetries >= 0, "aquacare.outbox.max-retries must be >= 0");
    Assert.isTrue(
        baseRetryDelaySeconds > 0L,
        "aquacare.outbox.base-retry-delay-seconds must be > 0");
    Assert.isTrue(
        maxRetryDelaySeconds >= baseRetryDelaySeconds,
        "aquacare.outbox.max-retry-delay-seconds must be >= base-retry-delay-seconds");
    Assert.isTrue(
        publishConfirmTimeoutMs > 0L,
        "aquacare.outbox.publish-confirm-timeout-ms must be > 0");
  }
}
