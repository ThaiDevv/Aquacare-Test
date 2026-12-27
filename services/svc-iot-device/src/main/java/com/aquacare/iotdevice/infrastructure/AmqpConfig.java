package com.aquacare.iotdevice.infrastructure;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.amqp.core.TopicExchange;
import org.springframework.amqp.support.converter.Jackson2JsonMessageConverter;
import org.springframework.amqp.support.converter.MessageConverter;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class AmqpConfig {

  /** Cùng thuộc tính với infra/rabbitmq/definitions.json (OOP-1): khai báo lại không đổi gì. */
  @Bean
  TopicExchange eventsExchange() {
    return new TopicExchange(TelemetryEventPublisher.EXCHANGE, true, false);
  }

  @Bean
  MessageConverter jsonMessageConverter(ObjectMapper json) {
    return new Jackson2JsonMessageConverter(json);
  }
}
