package com.aquacare.iotdevice.infrastructure;

import com.aquacare.iotdevice.application.DeviceRuntimeService;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.amqp.core.Binding;
import org.springframework.amqp.core.BindingBuilder;
import org.springframework.amqp.core.DirectExchange;
import org.springframework.amqp.core.Queue;
import org.springframework.amqp.core.QueueBuilder;
import org.springframework.amqp.core.TopicExchange;
import org.springframework.amqp.support.converter.Jackson2JsonMessageConverter;
import org.springframework.amqp.support.converter.MessageConverter;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * Khai báo exchange, queue và DLQ trên RabbitMQ theo chuẩn AsyncAPI 2.6 ({@code
 * <service>.<event>.dlq}).
 */
@Configuration
public class AmqpConfig {

  public static final String DEAD_LETTER_EXCHANGE = "aquacare.dlx";
  public static final String MAC_BOUND_QUEUE = "svc-iot-device.pond.mac.bound";
  public static final String MAC_BOUND_DLQ = "svc-iot-device.pond.mac.bound.dlq";
  public static final String MAC_UNBOUND_QUEUE = "svc-iot-device.pond.mac.unbound";
  public static final String MAC_UNBOUND_DLQ = "svc-iot-device.pond.mac.unbound.dlq";

  /** Cùng thuộc tính với infra/rabbitmq/definitions.json (OOP-1): khai báo lại không đổi gì. */
  @Bean
  TopicExchange eventsExchange() {
    return new TopicExchange(TelemetryEventPublisher.EXCHANGE, true, false);
  }

  @Bean
  DirectExchange deadLetterExchange() {
    return new DirectExchange(DEAD_LETTER_EXCHANGE, true, false);
  }

  @Bean
  Queue macBoundQueue() {
    return QueueBuilder.durable(MAC_BOUND_QUEUE)
        .withArgument("x-dead-letter-exchange", DEAD_LETTER_EXCHANGE)
        .withArgument("x-dead-letter-routing-key", MAC_BOUND_DLQ)
        .build();
  }

  @Bean
  Queue macBoundDlq() {
    return QueueBuilder.durable(MAC_BOUND_DLQ).build();
  }

  @Bean
  Binding macBoundBinding(Queue macBoundQueue, TopicExchange eventsExchange) {
    return BindingBuilder.bind(macBoundQueue)
        .to(eventsExchange)
        .with(DeviceRuntimeService.ROUTING_MAC_BOUND);
  }

  @Bean
  Binding macBoundDlqBinding(Queue macBoundDlq, DirectExchange deadLetterExchange) {
    return BindingBuilder.bind(macBoundDlq).to(deadLetterExchange).with(MAC_BOUND_DLQ);
  }

  @Bean
  Queue macUnboundQueue() {
    return QueueBuilder.durable(MAC_UNBOUND_QUEUE)
        .withArgument("x-dead-letter-exchange", DEAD_LETTER_EXCHANGE)
        .withArgument("x-dead-letter-routing-key", MAC_UNBOUND_DLQ)
        .build();
  }

  @Bean
  Queue macUnboundDlq() {
    return QueueBuilder.durable(MAC_UNBOUND_DLQ).build();
  }

  @Bean
  Binding macUnboundBinding(Queue macUnboundQueue, TopicExchange eventsExchange) {
    return BindingBuilder.bind(macUnboundQueue)
        .to(eventsExchange)
        .with(DeviceRuntimeService.ROUTING_MAC_UNBOUND);
  }

  @Bean
  Binding macUnboundDlqBinding(Queue macUnboundDlq, DirectExchange deadLetterExchange) {
    return BindingBuilder.bind(macUnboundDlq).to(deadLetterExchange).with(MAC_UNBOUND_DLQ);
  }

  @Bean
  MessageConverter jsonMessageConverter(ObjectMapper json) {
    return new Jackson2JsonMessageConverter(json);
  }
}
