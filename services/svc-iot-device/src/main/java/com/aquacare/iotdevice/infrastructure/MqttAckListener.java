package com.aquacare.iotdevice.infrastructure;

import com.aquacare.common.web.CorrelationIdContext;
import com.aquacare.iotdevice.application.DeviceCommandService;
import com.aquacare.iotdevice.domain.AckPayload;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.dao.DataAccessException;
import org.springframework.integration.mqtt.support.MqttHeaders;
import org.springframework.messaging.MessageHeaders;
import org.springframework.stereotype.Component;

/**
 * Consumer MQTT lắng nghe {@code aquacare/nodes/{mac}/ack} (QoS 1), kiểm tra payload {@code
 * MqttAck} và chuyển cho {@link DeviceCommandService} (OOP-41).
 */
@Component
public class MqttAckListener {

  private static final Logger LOG = LoggerFactory.getLogger(MqttAckListener.class);
  private static final Pattern TOPIC = Pattern.compile("aquacare/nodes/([0-9A-F]{12})/ack");

  private final ObjectMapper json;
  private final DeviceCommandService commandService;

  public MqttAckListener(ObjectMapper json, DeviceCommandService commandService) {
    this.json = json;
    this.commandService = commandService;
  }

  public void onMessage(MessageHeaders headers, byte[] payload) {
    String topic = headers.get(MqttHeaders.RECEIVED_TOPIC, String.class);
    Matcher matcher = TOPIC.matcher(topic == null ? "" : topic);
    if (!matcher.matches()) {
      LOG.warn("Bỏ ACK trên topic không hợp lệ: {}", topic);
      return;
    }
    String mac = matcher.group(1);
    AckPayload ack;
    try {
      ack =
          AckPayload.from(
              json.reader().with(DeserializationFeature.FAIL_ON_TRAILING_TOKENS).readTree(payload));
    } catch (IOException ex) {
      LOG.warn("Bỏ ACK sai định dạng từ MAC {}: payload không phải JSON hợp lệ", mac);
      return;
    } catch (IllegalArgumentException ex) {
      LOG.warn("Bỏ ACK sai định dạng từ MAC {}: {}", mac, ex.getMessage());
      return;
    }

    String previous = MDC.get(CorrelationIdContext.MDC_KEY);
    MDC.put(CorrelationIdContext.MDC_KEY, ack.commandId());
    try {
      commandService.handleAck(mac, ack);
    } catch (DataAccessException ex) {
      LOG.error("Lỗi CSDL khi xử lý ACK commandId={} từ MAC {}: {}", ack.commandId(), mac,
          ex.getMessage());
      throw ex;
    } finally {
      if (previous == null) {
        MDC.remove(CorrelationIdContext.MDC_KEY);
      } else {
        MDC.put(CorrelationIdContext.MDC_KEY, previous);
      }
    }
  }
}
