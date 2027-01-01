package com.aquacare.iotdevice.infrastructure;

import com.aquacare.iotdevice.IotProperties;
import org.eclipse.paho.client.mqttv3.MqttConnectOptions;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.integration.dsl.IntegrationFlow;
import org.springframework.integration.mqtt.core.DefaultMqttPahoClientFactory;
import org.springframework.integration.mqtt.core.MqttPahoClientFactory;
import org.springframework.integration.mqtt.inbound.MqttPahoMessageDrivenChannelAdapter;
import org.springframework.integration.mqtt.outbound.MqttPahoMessageHandler;
import org.springframework.integration.mqtt.support.DefaultPahoMessageConverter;
import org.springframework.integration.mqtt.support.MqttHeaders;

@Configuration
public class MqttConfig {

  static final String TELEMETRY_TOPIC = "aquacare/nodes/+/telemetry";
  static final String HEARTBEAT_TOPIC = "aquacare/nodes/+/heartbeat";
  static final String OFFLINE_SYNC_TOPIC = "aquacare/nodes/+/offline-sync";
  static final String ACK_TOPIC = "aquacare/nodes/+/ack";

  @Bean
  MqttPahoClientFactory mqttClientFactory(IotProperties properties) {
    MqttConnectOptions options = new MqttConnectOptions();
    options.setServerURIs(new String[] {properties.mqtt().url()});
    options.setUserName(properties.mqtt().username());
    options.setPassword(properties.mqtt().password().toCharArray());
    // Giữ phiên trên broker: bản tin QoS 1 chưa xử lý xong (ví dụ lúc DB lỗi) được gửi lại sau khi
    // kết nối lại.
    options.setCleanSession(false);
    options.setAutomaticReconnect(
        true); // mất kết nối broker thì Paho tự kết nối lại, adapter đăng ký lại topic
    options.setMaxReconnectDelay(5_000); // broker lên lại thì tối đa 5 giây sau đã nhận tiếp
    DefaultMqttPahoClientFactory factory = new DefaultMqttPahoClientFactory();
    factory.setConnectionOptions(options);
    return factory;
  }

  @Bean
  MqttPahoMessageHandler mqttCommandOutboundHandler(
      MqttPahoClientFactory factory, IotProperties properties) {
    // Dùng clientId riêng (-cmd) để tránh xung đột phiên MQTT với adapter inbound.
    MqttPahoMessageHandler handler =
        new MqttPahoMessageHandler(properties.mqtt().clientId() + "-cmd", factory);
    handler.setAsync(false);
    handler.setDefaultQos(1);
    handler.setDefaultRetained(false);
    handler.setCompletionTimeout(properties.command().mqttPublishTimeoutMs());
    return handler;
  }

  @Bean
  MqttPahoMessageHandler mqttOfflineSyncOutboundHandler(
      MqttPahoClientFactory factory, IotProperties properties) {
    // Dùng clientId riêng (-sync-ack) để không xung đột phiên MQTT với inbound adapter và -cmd.
    MqttPahoMessageHandler handler =
        new MqttPahoMessageHandler(properties.mqtt().clientId() + "-sync-ack", factory);
    handler.setAsync(false);
    handler.setDefaultQos(1);
    handler.setDefaultRetained(false);
    handler.setCompletionTimeout(2_000L);
    return handler;
  }

  @Bean
  IntegrationFlow telemetryInboundFlow(
      MqttPahoClientFactory factory,
      IotProperties properties,
      MqttTelemetryListener telemetryListener,
      MqttHeartbeatListener heartbeatListener,
      MqttOfflineSyncListener offlineSyncListener,
      MqttAckListener ackListener) {
    MqttPahoMessageDrivenChannelAdapter adapter =
        new MqttPahoMessageDrivenChannelAdapter(
            properties.mqtt().clientId(),
            factory,
            TELEMETRY_TOPIC,
            HEARTBEAT_TOPIC,
            OFFLINE_SYNC_TOPIC,
            ACK_TOPIC);
    // Telemetry QoS 1, Heartbeat QoS 0, Offline-sync QoS 1, ACK QoS 1 (contracts/asyncapi.yaml).
    adapter.setQos(1, 0, 1, 1);
    DefaultPahoMessageConverter converter = new DefaultPahoMessageConverter();
    converter.setPayloadAsBytes(true);
    adapter.setConverter(converter);
    return IntegrationFlow.from(adapter)
        .handle(
            byte[].class,
            (payload, headers) -> {
              String topic = headers.get(MqttHeaders.RECEIVED_TOPIC, String.class);
              if (topic != null && topic.endsWith("/heartbeat")) {
                heartbeatListener.onMessage(headers, payload);
              } else if (topic != null && topic.endsWith("/offline-sync")) {
                offlineSyncListener.onMessage(headers, payload);
              } else if (topic != null && topic.endsWith("/ack")) {
                ackListener.onMessage(headers, payload);
              } else {
                telemetryListener.onMessage(headers, payload);
              }
              return null;
            })
        .get();
  }
}
