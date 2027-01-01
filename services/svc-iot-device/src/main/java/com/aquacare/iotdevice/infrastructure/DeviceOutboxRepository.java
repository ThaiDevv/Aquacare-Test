package com.aquacare.iotdevice.infrastructure;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Types;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.List;
import java.util.StringJoiner;
import java.util.UUID;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.SqlParameterValue;
import org.springframework.stereotype.Repository;

/**
 * JDBC repository for {@code iot_device_schema.outbox_events} with {@code FOR UPDATE SKIP LOCKED}
 * batch claiming.
 */
@Repository
public class DeviceOutboxRepository {

  private static final int BULK_INSERT_CHUNK_ROWS = 250;

  private static final String ALIASED_COLUMNS =
      "e.id, e.sequence_no, e.aggregate_type, e.aggregate_id, e.event_type, e.routing_key, "
          + "e.correlation_id, e.payload::text AS payload, e.status, e.retry_count, e.last_error, "
          + "e.next_retry_at, e.created_at, e.published_at";

  private static final RowMapper<DeviceOutboxEvent> ROW_MAPPER = DeviceOutboxRepository::mapRow;

  private final JdbcTemplate jdbc;

  public DeviceOutboxRepository(JdbcTemplate jdbc) {
    this.jdbc = jdbc;
  }

  public void insert(DeviceOutboxEvent event) {
    jdbc.update(
        "INSERT INTO iot_device_schema.outbox_events "
            + "(id, aggregate_type, aggregate_id, event_type, routing_key, correlation_id, "
            + "payload, status, retry_count, next_retry_at, created_at) "
            + "VALUES (?, ?, ?, ?, ?, ?, ?::jsonb, ?, ?, ?, ?)",
        event.id(),
        event.aggregateType(),
        event.aggregateId(),
        event.eventType(),
        event.routingKey(),
        event.correlationId(),
        event.payload(),
        event.status().name(),
        event.retryCount(),
        toUtc(event.nextRetryAt()),
        toUtc(event.createdAt()));
  }

  /** Chèn nhiều sự kiện outbox theo từng chunk multi-row trong một giao dịch để giảm round-trip. */
  public void insertBatch(List<DeviceOutboxEvent> events) {
    if (events == null || events.isEmpty()) {
      return;
    }
    for (int start = 0; start < events.size(); start += BULK_INSERT_CHUNK_ROWS) {
      int end = Math.min(start + BULK_INSERT_CHUNK_ROWS, events.size());
      List<DeviceOutboxEvent> chunk = events.subList(start, end);
      StringJoiner values = new StringJoiner(", ");
      List<Object> args = new ArrayList<>(chunk.size() * 11);
      for (DeviceOutboxEvent event : chunk) {
        values.add("(?, ?, ?, ?, ?, ?, ?::jsonb, ?, ?, ?, ?)");
        args.add(event.id());
        args.add(event.aggregateType());
        args.add(event.aggregateId());
        args.add(event.eventType());
        args.add(event.routingKey());
        args.add(event.correlationId());
        args.add(event.payload());
        args.add(event.status().name());
        args.add(event.retryCount());
        args.add(toUtc(event.nextRetryAt()));
        args.add(toUtc(event.createdAt()));
      }
      jdbc.update(
          "INSERT INTO iot_device_schema.outbox_events "
              + "(id, aggregate_type, aggregate_id, event_type, routing_key, correlation_id, "
              + "payload, status, retry_count, next_retry_at, created_at) VALUES "
              + values,
          args.toArray());
    }
  }

  public List<DeviceOutboxEvent> lockNextPendingBatch(Instant now, int limit) {
    return jdbc.query(
        "SELECT "
            + ALIASED_COLUMNS
            + " FROM iot_device_schema.outbox_events e "
            + "WHERE e.status = 'PENDING' "
            + "AND e.next_retry_at <= ? "
            + "AND e.sequence_no = ("
            + "SELECT min(earlier.sequence_no) FROM iot_device_schema.outbox_events earlier "
            + "WHERE earlier.aggregate_type = e.aggregate_type "
            + "AND earlier.aggregate_id = e.aggregate_id "
            + "AND earlier.status = 'PENDING'"
            + ") "
            + "ORDER BY e.sequence_no ASC "
            + "LIMIT ? "
            + "FOR UPDATE OF e SKIP LOCKED",
        ROW_MAPPER,
        toUtc(now),
        limit);
  }

  public void markPublished(UUID id, Instant publishedAt) {
    jdbc.update(
        "UPDATE iot_device_schema.outbox_events "
            + "SET status = 'PUBLISHED', published_at = ?, last_error = NULL "
            + "WHERE id = ?",
        toUtc(publishedAt),
        id);
  }

  public void recordFailure(
      UUID id, int retryCount, OutboxStatus status, String lastError, Instant nextRetryAt) {
    jdbc.update(
        "UPDATE iot_device_schema.outbox_events "
            + "SET retry_count = ?, status = ?, last_error = ?, next_retry_at = ? "
            + "WHERE id = ?",
        retryCount,
        status.name(),
        new SqlParameterValue(Types.VARCHAR, lastError),
        toUtc(nextRetryAt),
        id);
  }

  private static DeviceOutboxEvent mapRow(ResultSet rs, int rowNum) throws SQLException {
    return new DeviceOutboxEvent(
        rs.getObject("id", UUID.class),
        rs.getObject("sequence_no", Long.class),
        rs.getString("aggregate_type"),
        rs.getString("aggregate_id"),
        rs.getString("event_type"),
        rs.getString("routing_key"),
        rs.getString("correlation_id"),
        rs.getString("payload"),
        OutboxStatus.valueOf(rs.getString("status")),
        rs.getInt("retry_count"),
        rs.getString("last_error"),
        toInstant(rs.getObject("next_retry_at", OffsetDateTime.class)),
        toInstant(rs.getObject("created_at", OffsetDateTime.class)),
        toInstant(rs.getObject("published_at", OffsetDateTime.class)));
  }

  private static OffsetDateTime toUtc(Instant instant) {
    return instant == null ? null : OffsetDateTime.ofInstant(instant, ZoneOffset.UTC);
  }

  private static Instant toInstant(OffsetDateTime timestamp) {
    return timestamp == null ? null : timestamp.toInstant();
  }
}
