package com.aquacare.pondconfig.infrastructure;

import org.springframework.amqp.core.TopicExchange;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * RabbitMQ exchange declaration aligned with infra/rabbitmq/definitions.json (aquacare.events).
 */
@Configuration
@EnableConfigurationProperties(OutboxProperties.class)
public class AmqpConfig {

  @Bean
  TopicExchange aquacareEventsExchange(OutboxProperties properties) {
    return new TopicExchange(properties.exchange(), true, false);
  }
}
