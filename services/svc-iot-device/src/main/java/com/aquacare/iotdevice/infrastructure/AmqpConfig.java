package com.aquacare.iotdevice.infrastructure;

import com.aquacare.iotdevice.application.DeviceRuntimeService;
import com.aquacare.iotdevice.application.ThresholdEventService;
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
 * <service>.<event>.dlq}). Queue {@code svc-iot-device.pond.sensor-mask.changed} dùng chung cho cả
 * {@code threshold_projection} (OOP-43) và lệnh MQTT {@code SET_MASK} (OOP-41).
 */
@Configuration
public class AmqpConfig {

  public static final String DEAD_LETTER_EXCHANGE = "aquacare.dlx";
  public static final String MAC_BOUND_QUEUE = "svc-iot-device.pond.mac.bound";
  public static final String MAC_BOUND_DLQ = "svc-iot-device.pond.mac.bound.dlq";
  public static final String MAC_UNBOUND_QUEUE = "svc-iot-device.pond.mac.unbound";
  public static final String MAC_UNBOUND_DLQ = "svc-iot-device.pond.mac.unbound.dlq";
  public static final String THRESHOLD_UPDATED_QUEUE = "svc-iot-device.pond.threshold.updated";
  public static final String THRESHOLD_UPDATED_DLQ = "svc-iot-device.pond.threshold.updated.dlq";
  public static final String SENSOR_MASK_CHANGED_QUEUE = "svc-iot-device.pond.sensor-mask.changed";
  public static final String SENSOR_MASK_CHANGED_DLQ =
      "svc-iot-device.pond.sensor-mask.changed.dlq";

  /**
   * Cùng thuộc tính với infra/rabbitmq/definitions.json (OOP-1): khai báo lại
   * không đổi gì.
   */
  @Bean
  TopicExchange eventsExchange() {
    return new TopicExchange(DeviceOutboxPublisher.EVENTS_EXCHANGE, true, false);
  }

  @Bean
  DirectExchange deadLetterExchange() {
    return new DirectExchange(DEAD_LETTER_EXCHANGE, true, false);
  }

  @Bean
  Queue macBoundQueue() {
    return durableQueueWithDlq(MAC_BOUND_QUEUE, MAC_BOUND_DLQ);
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
    return durableQueueWithDlq(MAC_UNBOUND_QUEUE, MAC_UNBOUND_DLQ);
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
  Queue thresholdUpdatedQueue() {
    return durableQueueWithDlq(THRESHOLD_UPDATED_QUEUE, THRESHOLD_UPDATED_DLQ);
  }

  @Bean
  Queue thresholdUpdatedDlq() {
    return QueueBuilder.durable(THRESHOLD_UPDATED_DLQ).build();
  }

  @Bean
  Binding thresholdUpdatedBinding(Queue thresholdUpdatedQueue, TopicExchange eventsExchange) {
    return BindingBuilder.bind(thresholdUpdatedQueue)
        .to(eventsExchange)
        .with(ThresholdEventService.ROUTING_THRESHOLD_UPDATED);
  }

  @Bean
  Binding thresholdUpdatedDlqBinding(
      Queue thresholdUpdatedDlq, DirectExchange deadLetterExchange) {
    return BindingBuilder.bind(thresholdUpdatedDlq)
        .to(deadLetterExchange)
        .with(THRESHOLD_UPDATED_DLQ);
  }

  @Bean
  Queue sensorMaskChangedQueue() {
    return durableQueueWithDlq(SENSOR_MASK_CHANGED_QUEUE, SENSOR_MASK_CHANGED_DLQ);
  }

  @Bean
  Queue sensorMaskChangedDlq() {
    return QueueBuilder.durable(SENSOR_MASK_CHANGED_DLQ).build();
  }

  @Bean
  Binding sensorMaskChangedBinding(Queue sensorMaskChangedQueue, TopicExchange eventsExchange) {
    return BindingBuilder.bind(sensorMaskChangedQueue)
        .to(eventsExchange)
        .with(ThresholdEventService.ROUTING_SENSOR_MASK_CHANGED);
  }

  @Bean
  Binding sensorMaskChangedDlqBinding(
      Queue sensorMaskChangedDlq, DirectExchange deadLetterExchange) {
    return BindingBuilder.bind(sensorMaskChangedDlq)
        .to(deadLetterExchange)
        .with(SENSOR_MASK_CHANGED_DLQ);
  }

  private static Queue durableQueueWithDlq(String queueName, String dlqName) {
    return QueueBuilder.durable(queueName)
        .withArgument("x-dead-letter-exchange", DEAD_LETTER_EXCHANGE)
        .withArgument("x-dead-letter-routing-key", dlqName)
        .build();
  }

  @Bean
  MessageConverter jsonMessageConverter(ObjectMapper json) {
    return new Jackson2JsonMessageConverter(json);
  }
}
