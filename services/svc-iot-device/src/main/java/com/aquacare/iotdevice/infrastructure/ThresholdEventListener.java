package com.aquacare.iotdevice.infrastructure;

import com.aquacare.common.web.CorrelationIdContext;
import com.aquacare.iotdevice.application.DeviceCommandService;
import com.aquacare.iotdevice.application.ThresholdEventService;
import com.aquacare.iotdevice.domain.SensorMaskChangedEvent;
import com.aquacare.iotdevice.domain.ThresholdUpdatedEvent;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.util.function.Consumer;
import java.util.function.Function;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.amqp.AmqpRejectAndDontRequeueException;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.stereotype.Component;

/**
 * Consumer RabbitMQ nhận {@code pond.threshold.updated} và {@code pond.sensor-mask.changed} từ
 * {@code svc-pond-config}. Queue {@code svc-iot-device.pond.sensor-mask.changed} dùng chung để đồng
 * bộ {@code threshold_projection} (OOP-43) và gửi lệnh {@code SET_MASK} xuống bo mạch (OOP-41).
 */
@Component
public class ThresholdEventListener {

  private static final Logger LOG = LoggerFactory.getLogger(ThresholdEventListener.class);

  private final ObjectMapper json;
  private final ThresholdEventService thresholdEventService;
  private final DeviceCommandService deviceCommandService;

  public ThresholdEventListener(
      ObjectMapper json,
      ThresholdEventService thresholdEventService,
      DeviceCommandService deviceCommandService) {
    this.json = json;
    this.thresholdEventService = thresholdEventService;
    this.deviceCommandService = deviceCommandService;
  }

  @RabbitListener(queues = AmqpConfig.THRESHOLD_UPDATED_QUEUE)
  public void onThresholdUpdated(Message message) {
    handle(
        message,
        ThresholdUpdatedEvent.EVENT_TYPE,
        ThresholdUpdatedEvent::from,
        ThresholdUpdatedEvent::correlationId,
        thresholdEventService::handleThresholdUpdated);
  }

  @RabbitListener(queues = AmqpConfig.SENSOR_MASK_CHANGED_QUEUE)
  public void onSensorMaskChanged(Message message) {
    handle(
        message,
        SensorMaskChangedEvent.EVENT_TYPE,
        SensorMaskChangedEvent::from,
        SensorMaskChangedEvent::correlationId,
        event -> {
          thresholdEventService.handleSensorMaskChanged(event);
          deviceCommandService.handleSensorMaskChanged(event);
        });
  }

  private <T> void handle(
      Message message,
      String expectedEventType,
      Function<JsonNode, T> parser,
      Function<T, String> correlationExtractor,
      Consumer<T> consumer) {
    byte[] body = message == null ? null : message.getBody();
    if (body == null || body.length == 0) {
      LOG.warn("Từ chối sự kiện {} rỗng và chuyển vào DLQ", expectedEventType);
      throw new AmqpRejectAndDontRequeueException("Payload sự kiện rỗng");
    }
    T event;
    try {
      JsonNode root =
          json.reader().with(DeserializationFeature.FAIL_ON_TRAILING_TOKENS).readTree(body);
      event = parser.apply(root);
    } catch (IOException ex) {
      LOG.warn("Từ chối sự kiện {} không phải JSON hợp lệ và chuyển vào DLQ", expectedEventType);
      throw new AmqpRejectAndDontRequeueException("Payload không phải JSON hợp lệ", ex);
    } catch (IllegalArgumentException ex) {
      LOG.warn(
          "Từ chối sự kiện {} sai lược đồ ({}) và chuyển vào DLQ",
          expectedEventType,
          ex.getMessage());
      throw new AmqpRejectAndDontRequeueException(ex.getMessage(), ex);
    }
    String previous = MDC.get(CorrelationIdContext.MDC_KEY);
    MDC.put(CorrelationIdContext.MDC_KEY, correlationExtractor.apply(event));
    try {
      consumer.accept(event);
    } finally {
      if (previous == null) {
        MDC.remove(CorrelationIdContext.MDC_KEY);
      } else {
        MDC.put(CorrelationIdContext.MDC_KEY, previous);
      }
    }
  }
}
