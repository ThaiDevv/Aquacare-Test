package com.aquacare.iotdevice.infrastructure;

import com.aquacare.iotdevice.domain.OfflineSyncConfirmation;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.LinkedHashMap;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.integration.mqtt.outbound.MqttPahoMessageHandler;
import org.springframework.integration.mqtt.support.MqttHeaders;
import org.springframework.messaging.Message;
import org.springframework.messaging.support.MessageBuilder;
import org.springframework.stereotype.Component;

/**
 * Publisher MQTT QoS 1 phát bản tin {@code MqttOfflineSyncAck} ({@code cmd: OFFLINE_SYNC_ACK})
 * theo {@code batchId} tới {@code aquacare/nodes/{mac}/commands} sau khi đã lưu CSDL thành công
 * (OOP-42, contracts/asyncapi.yaml v0.2.2).
 */
@Component
public class MqttOfflineSyncAckPublisher {

  private static final Logger LOG = LoggerFactory.getLogger(MqttOfflineSyncAckPublisher.class);

  private final MqttPahoMessageHandler outboundHandler;
  private final ObjectMapper json;

  public MqttOfflineSyncAckPublisher(
      @Qualifier("mqttOfflineSyncOutboundHandler") MqttPahoMessageHandler outboundHandler,
      ObjectMapper json) {
    this.outboundHandler = outboundHandler;
    this.json = json;
  }

  public void publishBatchConfirmed(String compactMac, OfflineSyncConfirmation confirmation) {
    String topic = "aquacare/nodes/" + compactMac + "/commands";
    Map<String, Object> payload = new LinkedHashMap<>();
    payload.put("cmd", "OFFLINE_SYNC_ACK");
    payload.put("batchId", confirmation.batchId());
    payload.put("status", "CONFIRMED");
    payload.put("acceptedRecords", confirmation.acceptedRecords());
    payload.put("duplicateRecords", confirmation.duplicateRecords());
    payload.put("confirmedAt", confirmation.confirmedAt());

    String body;
    try {
      body = json.writeValueAsString(payload);
    } catch (JsonProcessingException ex) {
      throw new IllegalStateException("Không tuần tự hóa được payload OFFLINE_SYNC_ACK", ex);
    }
    Message<String> message =
        MessageBuilder.withPayload(body)
            .setHeader(MqttHeaders.TOPIC, topic)
            .setHeader(MqttHeaders.QOS, 1)
            .setHeader(MqttHeaders.RETAINED, false)
            .build();
    outboundHandler.handleMessage(message);
    LOG.info(
        "Đã xác nhận lô offline-sync batchId={} tới {} (accepted={}, duplicate={})",
        confirmation.batchId(),
        topic,
        confirmation.acceptedRecords(),
        confirmation.duplicateRecords());
  }
}
