package com.aquacare.iotdevice.infrastructure;

import com.aquacare.iotdevice.IotProperties;
import com.aquacare.iotdevice.application.LiveTelemetryHub;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/**
 * Giữ kết nối WebSocket sống qua Kong ({@code read_timeout: 60000}) bằng RFC 6455 Ping định kỳ,
 * kể cả khi bo mạch Offline không gửi telemetry (OOP-38 / TON-02-07).
 */
@Component
public class WsKeepaliveScheduler {

  private static final Logger LOG = LoggerFactory.getLogger(WsKeepaliveScheduler.class);

  private final LiveTelemetryHub liveHub;
  private final IotProperties properties;

  public WsKeepaliveScheduler(LiveTelemetryHub liveHub, IotProperties properties) {
    this.liveHub = liveHub;
    this.properties = properties;
  }

  @Scheduled(fixedDelayString = "${aquacare.ws.keepalive-check-interval-ms:5000}")
  public void sendKeepalivePings() {
    try {
      liveHub.sendKeepalivePings(properties.ws().keepaliveInterval());
    } catch (RuntimeException ex) {
      LOG.warn("Lỗi khi gửi WebSocket keepalive; sẽ thử lại ở chu kỳ sau: {}", ex.getMessage());
    }
  }
}
