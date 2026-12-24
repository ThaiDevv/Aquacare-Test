package com.aquacare.iotdevice;

import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.util.Assert;

/**
 * Cấu hình của svc-iot-device (tiền tố {@code aquacare}).
 *
 * @param pondByMac ánh xạ MAC → logical_pond_id. shortcut: cấu hình tạm của Sprint 1; Sprint 2 lấy
 *     từ svc-pond-config (sự kiện MAC_BOUND).
 */
@ConfigurationProperties("aquacare")
public record IotProperties(Mqtt mqtt, Ws ws, Map<String, UUID> pondByMac) {

  public record Mqtt(String url, String username, String password, String clientId) {
    public Mqtt {
      Assert.hasText(url, "MQTT_URL must not be blank");
      Assert.hasText(username, "MQTT_USERNAME must not be blank");
      Assert.hasText(password, "MQTT_PASSWORD must not be blank");
      Assert.hasText(clientId, "MQTT_CLIENT_ID must not be blank");
    }
  }

  public record Ws(List<String> allowedOriginPatterns) {}

  public IotProperties {
    // Khóa map có thể bị hạ chữ thường khi lấy từ biến môi trường, nên chuẩn hóa về chữ hoa như MAC
    // trên topic.
    Map<String, UUID> normalized = new HashMap<>();
    if (pondByMac != null) {
      pondByMac.forEach((mac, pond) -> normalized.put(mac.toUpperCase(Locale.ROOT), pond));
    }
    pondByMac = Map.copyOf(normalized);
  }

  public Optional<UUID> pondOf(String mac) {
    return Optional.ofNullable(pondByMac.get(mac));
  }
}
