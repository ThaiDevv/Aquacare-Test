package com.aquacare.identity.infrastructure;

import org.springframework.amqp.core.Binding;
import org.springframework.amqp.core.BindingBuilder;
import org.springframework.amqp.core.Queue;
import org.springframework.amqp.core.QueueBuilder;
import org.springframework.amqp.core.TopicExchange;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * RabbitMQ topology for consuming audit.sensitive-action.performed with dedicated DLQ.
 */
@Configuration
@ConditionalOnProperty(
    name = "aquacare.audit.consumer.enabled",
    havingValue = "true",
    matchIfMissing = true)
public class AmqpConfig {

  @Bean
  TopicExchange aquacareEventsExchange(AuditConsumerProperties properties) {
    return new TopicExchange(properties.exchange(), true, false);
  }

  @Bean
  Queue auditDeadLetterQueue(AuditConsumerProperties properties) {
    return QueueBuilder.durable(properties.dlq()).build();
  }

  @Bean
  Queue auditEventsQueue(AuditConsumerProperties properties) {
    return QueueBuilder.durable(properties.queue())
        .withArgument("x-dead-letter-exchange", "")
        .withArgument("x-dead-letter-routing-key", properties.dlq())
        .build();
  }

  @Bean
  Binding auditEventsBinding(
      Queue auditEventsQueue,
      TopicExchange aquacareEventsExchange,
      AuditConsumerProperties properties) {
    return BindingBuilder.bind(auditEventsQueue)
        .to(aquacareEventsExchange)
        .with(properties.routingKey());
  }
}
