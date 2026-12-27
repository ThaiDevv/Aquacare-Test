package com.aquacare.iotdevice.infrastructure;

import com.aquacare.iotdevice.IotProperties;
import org.eclipse.paho.client.mqttv3.MqttConnectOptions;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.integration.dsl.IntegrationFlow;
import org.springframework.integration.mqtt.core.DefaultMqttPahoClientFactory;
import org.springframework.integration.mqtt.core.MqttPahoClientFactory;
import org.springframework.integration.mqtt.inbound.MqttPahoMessageDrivenChannelAdapter;
import org.springframework.integration.mqtt.support.DefaultPahoMessageConverter;
import org.springframework.integration.mqtt.support.MqttHeaders;

@Configuration
public class MqttConfig {

  static final String TELEMETRY_TOPIC = "aquacare/nodes/+/telemetry";
  static final String HEARTBEAT_TOPIC = "aquacare/nodes/+/heartbeat";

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
  IntegrationFlow telemetryInboundFlow(
      MqttPahoClientFactory factory,
      IotProperties properties,
      MqttTelemetryListener telemetryListener,
      MqttHeartbeatListener heartbeatListener) {
    MqttPahoMessageDrivenChannelAdapter adapter =
        new MqttPahoMessageDrivenChannelAdapter(
            properties.mqtt().clientId(), factory, TELEMETRY_TOPIC, HEARTBEAT_TOPIC);
    // Telemetry dùng QoS 1 (không mất mẫu), Heartbeat dùng QoS 0 (contracts/asyncapi.yaml).
    adapter.setQos(1, 0);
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
              } else {
                telemetryListener.onMessage(headers, payload);
              }
              return null;
            })
        .get();
  }
}
