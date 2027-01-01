package com.aquacare.pondconfig.infrastructure;

import com.aquacare.common.web.CorrelationIdContext;
import com.rabbitmq.client.ShutdownSignalException;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicInteger;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.amqp.AmqpConnectException;
import org.springframework.amqp.AmqpException;
import org.springframework.amqp.AmqpIOException;
import org.springframework.amqp.AmqpResourceNotAvailableException;
import org.springframework.amqp.AmqpTimeoutException;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageDeliveryMode;
import org.springframework.amqp.core.MessageProperties;
import org.springframework.amqp.rabbit.connection.ConnectionFactory;
import org.springframework.amqp.rabbit.connection.CorrelationData;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

/**
 * Claims head-of-line pending outbox rows per aggregate with FOR UPDATE SKIP LOCKED and publishes
 * them to RabbitMQ with Publisher Confirms.
 */
@Component
public class OutboxRelayProcessor {

  private static final Logger LOGGER = LoggerFactory.getLogger(OutboxRelayProcessor.class);
  private static final int MAX_BACKOFF_SHIFT = 10;

  private final OutboxEventRepository outboxEventRepository;
  private final RabbitTemplate rabbitTemplate;
  private final OutboxProperties properties;
  private final AtomicInteger consecutiveBrokerFailures = new AtomicInteger(0);

  public OutboxRelayProcessor(
      OutboxEventRepository outboxEventRepository,
      RabbitTemplate rabbitTemplate,
      OutboxProperties properties) {
    this.outboxEventRepository = outboxEventRepository;
    this.rabbitTemplate = rabbitTemplate;
    this.properties = properties;
  }

  /**
   * Claims and processes up to {@code batchSize} head-of-line pending outbox rows.
   *
   * @return batch processing summary indicating whether more ready rows may be drained immediately
   */
  @Transactional
  public BatchResult processBatch() {
    Instant batchStartedAt = Instant.now();
    List<OutboxEvent> batch =
        outboxEventRepository.lockNextPendingBatch(
            OffsetDateTime.ofInstant(batchStartedAt, ZoneOffset.UTC), properties.batchSize());
    if (batch.isEmpty()) {
      return BatchResult.empty();
    }

    List<OutboxEvent> processed = new ArrayList<>(batch.size());
    int progressedCount = 0;
    boolean brokerUnavailable = false;
    for (OutboxEvent event : batch) {
      PublishOutcome outcome = publishSingle(event);
      processed.add(event);
      if (outcome == PublishOutcome.PUBLISHED || event.getStatus() != OutboxStatus.PENDING) {
        progressedCount++;
      }
      if (outcome == PublishOutcome.BROKER_UNAVAILABLE) {
        brokerUnavailable = true;
        int remaining = batch.size() - processed.size();
        if (remaining > 0) {
          LOGGER.warn(
              "Stopping outbox batch early with {} remaining event(s) due to broker connection failure",
              remaining);
        }
        break;
      }
    }
    outboxEventRepository.saveAll(processed);
    return new BatchResult(batch.size(), progressedCount, brokerUnavailable);
  }

  private PublishOutcome publishSingle(OutboxEvent event) {
    String previousCorrelationId = MDC.get(CorrelationIdContext.MDC_KEY);
    MDC.put(CorrelationIdContext.MDC_KEY, event.getCorrelationId());
    try {
      ensurePublisherConfirmsEnabled();

      MessageProperties messageProperties = new MessageProperties();
      messageProperties.setContentType(MessageProperties.CONTENT_TYPE_JSON);
      messageProperties.setContentEncoding(StandardCharsets.UTF_8.name());
      messageProperties.setDeliveryMode(MessageDeliveryMode.PERSISTENT);
      messageProperties.setMessageId(event.getId().toString());
      messageProperties.setCorrelationId(event.getCorrelationId());
      messageProperties.setType(event.getEventType());

      Message message =
          new Message(event.getPayload().getBytes(StandardCharsets.UTF_8), messageProperties);
      CorrelationData correlationData = new CorrelationData(event.getId().toString());
      rabbitTemplate.send(properties.exchange(), event.getRoutingKey(), message, correlationData);
      awaitBrokerConfirm(correlationData);

      event.markPublished(Instant.now());
      consecutiveBrokerFailures.set(0);
      LOGGER.info(
          "Published outbox event id={} type={} routingKey={}",
          event.getId(),
          event.getEventType(),
          event.getRoutingKey());
      return PublishOutcome.PUBLISHED;
    } catch (RuntimeException ex) {
      Instant failedAt = Instant.now();
      boolean brokerUnavailable = isBrokerConnectionFailure(ex);
      String errorMessage = extractErrorMessage(ex);
      long delaySeconds;
      if (brokerUnavailable) {
        // Broker outages must not consume maxRetries, otherwise config events stick in FAILED.
        int attempt =
            consecutiveBrokerFailures.updateAndGet(v -> Math.min(v + 1, MAX_BACKOFF_SHIFT + 1)) - 1;
        delaySeconds = computeBackoffSeconds(attempt);
        event.recordBrokerFailure(errorMessage, failedAt.plusSeconds(delaySeconds));
      } else {
        consecutiveBrokerFailures.set(0);
        delaySeconds = computeBackoffSeconds(event.getRetryCount());
        event.recordFailure(
            errorMessage, failedAt.plusSeconds(delaySeconds), properties.maxRetries());
      }
      LOGGER.warn(
          "Failed to publish outbox event id={} type={} routingKey={} retryCount={} status={}"
              + " brokerUnavailable={}: {}",
          event.getId(),
          event.getEventType(),
          event.getRoutingKey(),
          event.getRetryCount(),
          event.getStatus(),
          brokerUnavailable,
          errorMessage);
      return brokerUnavailable ? PublishOutcome.BROKER_UNAVAILABLE : PublishOutcome.FAILED;
    } finally {
      if (previousCorrelationId == null) {
        MDC.remove(CorrelationIdContext.MDC_KEY);
      } else {
        MDC.put(CorrelationIdContext.MDC_KEY, previousCorrelationId);
      }
    }
  }

  private void ensurePublisherConfirmsEnabled() {
    ConnectionFactory connectionFactory = rabbitTemplate.getConnectionFactory();
    if (connectionFactory != null && !connectionFactory.isPublisherConfirms()) {
      throw new IllegalStateException(
          "RabbitMQ publisher confirms must be enabled for outbox publishing");
    }
  }

  private void awaitBrokerConfirm(CorrelationData correlationData) {
    try {
      CorrelationData.Confirm confirm =
          correlationData
              .getFuture()
              .get(properties.publishConfirmTimeoutMs(), TimeUnit.MILLISECONDS);
      if (confirm == null) {
        throw new AmqpException("RabbitMQ returned an empty publisher confirm");
      }
      if (!confirm.isAck()) {
        String reason = confirm.getReason();
        String detail =
            (reason == null || reason.isBlank()) ? "broker rejected message (nack)" : reason;
        throw new AmqpException("RabbitMQ publisher confirm failed: " + detail);
      }
    } catch (InterruptedException ex) {
      Thread.currentThread().interrupt();
      throw new AmqpException("Interrupted while waiting for RabbitMQ publisher confirm", ex);
    } catch (TimeoutException ex) {
      throw new AmqpTimeoutException(
          "Timed out waiting for RabbitMQ publisher confirm after "
              + properties.publishConfirmTimeoutMs()
              + "ms");
    } catch (ExecutionException ex) {
      Throwable cause = ex.getCause();
      if (cause instanceof RuntimeException runtimeEx) {
        throw runtimeEx;
      }
      throw new AmqpException(
          "Failed while awaiting RabbitMQ publisher confirm", cause != null ? cause : ex);
    }
  }

  private boolean isBrokerConnectionFailure(Throwable ex) {
    Throwable current = ex;
    while (current != null) {
      if (current instanceof AmqpConnectException
          || current instanceof AmqpIOException
          || current instanceof AmqpResourceNotAvailableException
          || current instanceof AmqpTimeoutException
          || (current instanceof ShutdownSignalException sse && sse.isHardError())
          || current instanceof IOException
          || current instanceof TimeoutException
          || current instanceof InterruptedException) {
        return true;
      }
      current = current.getCause();
    }
    return false;
  }

  private String extractErrorMessage(Throwable ex) {
    if (ex.getMessage() != null && !ex.getMessage().isBlank()) {
      return ex.getMessage();
    }
    return ex.getClass().getSimpleName();
  }

  private long computeBackoffSeconds(int currentRetries) {
    int shift = Math.min(Math.max(currentRetries, 0), MAX_BACKOFF_SHIFT);
    long base = properties.baseRetryDelaySeconds();
    long cap = properties.maxRetryDelaySeconds();
    long factor = 1L << shift;
    if (base > cap / factor) {
      return cap;
    }
    return Math.min(cap, base * factor);
  }

  private enum PublishOutcome {
    PUBLISHED,
    FAILED,
    BROKER_UNAVAILABLE
  }

  /**
   * Outcome of a single outbox relay batch transaction.
   */
  public record BatchResult(int claimedCount, int progressedCount, boolean brokerUnavailable) {

    public static BatchResult empty() {
      return new BatchResult(0, 0, false);
    }

    public boolean shouldContinue() {
      return !brokerUnavailable && progressedCount > 0;
    }
  }
}
