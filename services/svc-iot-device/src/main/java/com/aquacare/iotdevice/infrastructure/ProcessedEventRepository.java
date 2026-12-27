package com.aquacare.iotdevice.infrastructure;

import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.UUID;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

/**
 * Theo dõi các {@code eventId} đã tiêu thụ trên {@code iot_device_schema.processed_events} để bảo
 * đảm xử lý lũy đẳng (NFR-REL-004, AsyncAPI 2.6).
 */
@Repository
public class ProcessedEventRepository {

  private final JdbcTemplate jdbc;

  public ProcessedEventRepository(JdbcTemplate jdbc) {
    this.jdbc = jdbc;
  }

  /**
   * Đánh dấu {@code eventId} đã được xử lý nếu chưa tồn tại.
   *
   * @return {@code true} nếu là sự kiện mới cần xử lý, {@code false} nếu là bản sao trùng lặp
   */
  public boolean markProcessedIfNew(
      UUID eventId, String eventType, String routingKey, Instant processedAt) {
    int inserted =
        jdbc.update(
            "INSERT INTO iot_device_schema.processed_events "
                + "(event_id, event_type, routing_key, processed_at) "
                + "VALUES (?, ?, ?, ?) ON CONFLICT (event_id) DO NOTHING",
            eventId,
            eventType,
            routingKey,
            OffsetDateTime.ofInstant(processedAt, ZoneOffset.UTC));
    return inserted == 1;
  }
}
