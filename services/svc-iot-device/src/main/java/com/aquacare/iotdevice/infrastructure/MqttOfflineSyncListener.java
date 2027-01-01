package com.aquacare.iotdevice.infrastructure;

import com.aquacare.common.web.CorrelationIdContext;
import com.aquacare.iotdevice.application.OfflineSyncService;
import com.aquacare.iotdevice.domain.OfflineSyncBatch;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.sql.SQLException;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.dao.DataAccessException;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.integration.mqtt.support.MqttHeaders;
import org.springframework.messaging.MessageHeaders;
import org.springframework.stereotype.Component;

/**
 * Consumer MQTT lắng nghe {@code aquacare/nodes/{mac}/offline-sync} (QoS 1), kiểm tra chặt payload
 * {@code MqttOfflineBatch} và chuyển cho {@link OfflineSyncService} (OOP-42).
 *
 * <p>Lô sai định dạng chỉ ghi cảnh báo và bỏ qua (không làm mất lô tiếp theo, không phát xác nhận).
 * Lỗi hạ tầng CSDL được ném tiếp và tuyệt đối không xác nhận lô.
 */
@Component
public class MqttOfflineSyncListener {

  private static final Logger LOG = LoggerFactory.getLogger(MqttOfflineSyncListener.class);
  private static final Pattern TOPIC =
      Pattern.compile("aquacare/nodes/([0-9A-F]{12})/offline-sync");

  private final ObjectMapper json;
  private final OfflineSyncService offlineSyncService;

  public MqttOfflineSyncListener(ObjectMapper json, OfflineSyncService offlineSyncService) {
    this.json = json;
    this.offlineSyncService = offlineSyncService;
  }

  public void onMessage(MessageHeaders headers, byte[] payload) {
    String topic = headers.get(MqttHeaders.RECEIVED_TOPIC, String.class);
    Matcher matcher = TOPIC.matcher(topic == null ? "" : topic);
    if (!matcher.matches()) {
      LOG.warn("Bỏ lô offline-sync trên topic không hợp lệ: {}", topic);
      return;
    }
    String mac = matcher.group(1);
    OfflineSyncBatch batch;
    try {
      batch =
          OfflineSyncBatch.from(
              json.reader().with(DeserializationFeature.FAIL_ON_TRAILING_TOKENS).readTree(payload));
    } catch (IOException ex) {
      LOG.warn("Bỏ lô offline-sync sai định dạng từ MAC {}: payload không phải JSON hợp lệ", mac);
      return;
    } catch (IllegalArgumentException ex) {
      LOG.warn("Bỏ lô offline-sync sai định dạng từ MAC {}: {}", mac, ex.getMessage());
      return;
    }

    String previous = MDC.get(CorrelationIdContext.MDC_KEY);
    MDC.put(CorrelationIdContext.MDC_KEY, batch.batchId());
    try {
      offlineSyncService.ingestBatch(mac, batch);
    } catch (DataAccessException ex) {
      Throwable cause = ex.getMostSpecificCause();
      String state = cause instanceof SQLException sql ? sql.getSQLState() : null;
      if (!(ex instanceof DataIntegrityViolationException)
          && (state == null || !state.startsWith("22"))) {
        LOG.error(
            "Lỗi CSDL khi lưu lô offline-sync batchId={} từ MAC {}, không xác nhận lô: {}",
            batch.batchId(),
            mac,
            ex.getMessage());
        throw ex;
      }
      LOG.warn(
          "Bỏ lô offline-sync chứa dữ liệu không hợp lệ từ MAC {} batchId={} SQLState={}",
          mac,
          batch.batchId(),
          state);
    } finally {
      if (previous == null) {
        MDC.remove(CorrelationIdContext.MDC_KEY);
      } else {
        MDC.put(CorrelationIdContext.MDC_KEY, previous);
      }
    }
  }
}
