package com.aquacare.iotdevice.infrastructure;

import com.aquacare.iotdevice.application.DeviceRuntimeService;
import com.aquacare.iotdevice.domain.HeartbeatRecord;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataAccessException;
import org.springframework.integration.mqtt.support.MqttHeaders;
import org.springframework.messaging.MessageHeaders;
import org.springframework.stereotype.Component;

/**
 * Tách MAC từ topic {@code aquacare/nodes/{mac}/heartbeat} và kiểm tra payload {@code
 * MqttHeartbeat} trước khi chuyển cho {@link DeviceRuntimeService}.
 */
@Component
public class MqttHeartbeatListener {

  private static final Logger LOG = LoggerFactory.getLogger(MqttHeartbeatListener.class);
  private static final Pattern TOPIC = Pattern.compile("aquacare/nodes/([0-9A-F]{12})/heartbeat");

  private final ObjectMapper json;
  private final DeviceRuntimeService deviceRuntimeService;

  public MqttHeartbeatListener(ObjectMapper json, DeviceRuntimeService deviceRuntimeService) {
    this.json = json;
    this.deviceRuntimeService = deviceRuntimeService;
  }

  /**
   * Heartbeat chạy trên QoS 0: bản tin sai định dạng bị bỏ qua kèm cảnh báo; lỗi CSDL được ghi log
   * để không làm gián đoạn luồng nhận telemetry trên cùng kết nối MQTT.
   */
  public void onMessage(MessageHeaders headers, byte[] payload) {
    String topic = headers.get(MqttHeaders.RECEIVED_TOPIC, String.class);
    Matcher matcher = TOPIC.matcher(topic == null ? "" : topic);
    if (!matcher.matches()) {
      LOG.warn("Bỏ heartbeat trên topic không hợp lệ: {}", topic);
      return;
    }
    String mac = matcher.group(1);
    HeartbeatRecord record;
    try {
      record =
          HeartbeatRecord.from(
              json.reader().with(DeserializationFeature.FAIL_ON_TRAILING_TOKENS).readTree(payload));
    } catch (IOException ex) {
      LOG.warn("Bỏ heartbeat sai định dạng từ MAC {}: payload không phải JSON hợp lệ", mac);
      return;
    } catch (IllegalArgumentException ex) {
      LOG.warn("Bỏ heartbeat sai định dạng từ MAC {}: {}", mac, ex.getMessage());
      return;
    }

    try {
      deviceRuntimeService.recordHeartbeat(mac, record);
    } catch (DataAccessException ex) {
      LOG.error("Không lưu được heartbeat cho MAC {}: {}", mac, ex.getMessage());
    }
  }
}
