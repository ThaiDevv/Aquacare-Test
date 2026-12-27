package com.aquacare.iotdevice.infrastructure;

import com.aquacare.common.web.CorrelationIdContext;
import com.aquacare.iotdevice.application.DeviceRuntimeService;
import com.aquacare.iotdevice.domain.PondMacEvent;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.amqp.AmqpRejectAndDontRequeueException;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.stereotype.Component;

/**
 * Consumer RabbitMQ nhận sự kiện {@code pond.mac.bound} ({@code MacBound}) và {@code
 * pond.mac.unbound} ({@code MacUnbound}) từ {@code svc-pond-config} (OOP-25, OOP-29).
 */
@Component
public class PondMacEventListener {

  private static final Logger LOG = LoggerFactory.getLogger(PondMacEventListener.class);

  private final ObjectMapper json;
  private final DeviceRuntimeService deviceRuntimeService;

  public PondMacEventListener(ObjectMapper json, DeviceRuntimeService deviceRuntimeService) {
    this.json = json;
    this.deviceRuntimeService = deviceRuntimeService;
  }

  @RabbitListener(queues = AmqpConfig.MAC_BOUND_QUEUE)
  public void onMacBound(Message message) {
    PondMacEvent event = parseEvent(message, PondMacEvent.EVENT_MAC_BOUND);
    withCorrelationId(event.correlationId(), () -> deviceRuntimeService.handleMacBound(event));
  }

  @RabbitListener(queues = AmqpConfig.MAC_UNBOUND_QUEUE)
  public void onMacUnbound(Message message) {
    PondMacEvent event = parseEvent(message, PondMacEvent.EVENT_MAC_UNBOUND);
    withCorrelationId(event.correlationId(), () -> deviceRuntimeService.handleMacUnbound(event));
  }

  private PondMacEvent parseEvent(Message message, String expectedEventType) {
    byte[] body = message == null ? null : message.getBody();
    if (body == null || body.length == 0) {
      LOG.warn("Từ chối sự kiện {} rỗng và chuyển vào DLQ", expectedEventType);
      throw new AmqpRejectAndDontRequeueException("Payload sự kiện rỗng");
    }
    try {
      JsonNode root =
          json.reader().with(DeserializationFeature.FAIL_ON_TRAILING_TOKENS).readTree(body);
      return PondMacEvent.from(root, expectedEventType);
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
  }

  private static void withCorrelationId(String correlationId, Runnable action) {
    String previous = MDC.get(CorrelationIdContext.MDC_KEY);
    MDC.put(CorrelationIdContext.MDC_KEY, correlationId);
    try {
      action.run();
    } finally {
      if (previous == null) {
        MDC.remove(CorrelationIdContext.MDC_KEY);
      } else {
        MDC.put(CorrelationIdContext.MDC_KEY, previous);
      }
    }
  }
}
