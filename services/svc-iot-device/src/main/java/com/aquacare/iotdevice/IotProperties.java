package com.aquacare.iotdevice;

import java.time.Duration;
import java.util.List;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.util.Assert;

/**
 * Cấu hình của svc-iot-device (tiền tố {@code aquacare}).
 *
 * <p>Ánh xạ MAC sang ao được quản lý động qua bảng {@code iot_device_schema.device_runtime_states}
 * cập nhật từ sự kiện RabbitMQ {@code pond.mac.bound} và {@code pond.mac.unbound} (OOP-29).
 */
@ConfigurationProperties("aquacare")
public record IotProperties(Mqtt mqtt, Ws ws, Heartbeat heartbeat) {

  public record Mqtt(String url, String username, String password, String clientId) {
    public Mqtt {
      Assert.hasText(url, "MQTT_URL must not be blank");
      Assert.hasText(username, "MQTT_USERNAME must not be blank");
      Assert.hasText(password, "MQTT_PASSWORD must not be blank");
      Assert.hasText(clientId, "MQTT_CLIENT_ID must not be blank");
    }
  }

  public record Ws(List<String> allowedOriginPatterns) {
    public Ws {
      allowedOriginPatterns =
          allowedOriginPatterns == null ? List.of() : List.copyOf(allowedOriginPatterns);
    }
  }

  public record Heartbeat(
      long offlineTimeoutSeconds,
      long offlineCheckIntervalMs,
      long rebootToleranceSeconds,
      boolean detectorEnabled) {

    public static final long DEFAULT_OFFLINE_TIMEOUT_SECONDS = 90L;
    public static final long DEFAULT_CHECK_INTERVAL_MS = 5000L;
    public static final long DEFAULT_REBOOT_TOLERANCE_SECONDS = 5L;

    public Heartbeat {
      Assert.isTrue(
          offlineTimeoutSeconds > 0L,
          "aquacare.heartbeat.offline-timeout-seconds must be > 0");
      Assert.isTrue(
          offlineCheckIntervalMs > 0L,
          "aquacare.heartbeat.offline-check-interval-ms must be > 0");
      Assert.isTrue(
          rebootToleranceSeconds >= 0L,
          "aquacare.heartbeat.reboot-tolerance-seconds must be >= 0");
    }

    public Duration offlineTimeout() {
      return Duration.ofSeconds(offlineTimeoutSeconds);
    }

    public Duration rebootTolerance() {
      return Duration.ofSeconds(rebootToleranceSeconds);
    }
  }

  public IotProperties {
    if (ws == null) {
      ws = new Ws(List.of());
    }
    if (heartbeat == null) {
      heartbeat =
          new Heartbeat(
              Heartbeat.DEFAULT_OFFLINE_TIMEOUT_SECONDS,
              Heartbeat.DEFAULT_CHECK_INTERVAL_MS,
              Heartbeat.DEFAULT_REBOOT_TOLERANCE_SECONDS,
              true);
    }
  }
}
