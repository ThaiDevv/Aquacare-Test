package com.aquacare.iotdevice.infrastructure;

import com.aquacare.iotdevice.domain.SensorChannel;
import com.aquacare.iotdevice.domain.ThresholdProjection;
import com.aquacare.iotdevice.domain.ThresholdProjection.BreachState;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Types;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.SqlParameterValue;
import org.springframework.stereotype.Repository;

/** Kho lưu trữ {@code iot_device_schema.threshold_projection} (SRS B.2, OOP-43). */
@Repository
public class ThresholdProjectionRepository {

  private static final RowMapper<ThresholdProjection> ROW_MAPPER =
      ThresholdProjectionRepository::mapRow;

  private final JdbcTemplate jdbc;

  public ThresholdProjectionRepository(JdbcTemplate jdbc) {
    this.jdbc = jdbc;
  }

  public Optional<ThresholdProjection> findForUpdate(UUID pondId, SensorChannel channel) {
    List<ThresholdProjection> rows =
        jdbc.query(
            "SELECT logical_pond_id, channel_code, min_threshold, max_threshold, hold_seconds,"
                + " is_sampling_enabled, threshold_updated_at, sampling_updated_at, breach_state,"
                + " pending_since, last_evaluated_at, updated_at"
                + " FROM iot_device_schema.threshold_projection"
                + " WHERE logical_pond_id = ? AND channel_code = ? FOR UPDATE",
            ROW_MAPPER,
            pondId,
            channel.name());
    return rows.stream().findFirst();
  }

  /**
   * Cập nhật ngưỡng mới nếu {@code occurredAt} không cũ hơn mốc đã lưu; giữ nguyên {@code
   * is_sampling_enabled} và chỉ xóa {@code pending_since} khi ngưỡng hoặc {@code holdSeconds} thay
   * đổi thực sự.
   */
  public void upsertThreshold(
      UUID pondId,
      SensorChannel channel,
      double min,
      double max,
      int holdSeconds,
      Instant occurredAt,
      Instant now) {
    jdbc.update(
        "INSERT INTO iot_device_schema.threshold_projection"
            + " (logical_pond_id, channel_code, min_threshold, max_threshold, hold_seconds,"
            + " is_sampling_enabled, threshold_updated_at, breach_state, updated_at)"
            + " VALUES (?, ?, ?, ?, ?, TRUE, ?, 'NORMAL', ?)"
            + " ON CONFLICT (logical_pond_id, channel_code) DO UPDATE SET"
            + " pending_since = CASE"
            + " WHEN iot_device_schema.threshold_projection.min_threshold"
            + " IS DISTINCT FROM EXCLUDED.min_threshold"
            + " OR iot_device_schema.threshold_projection.max_threshold"
            + " IS DISTINCT FROM EXCLUDED.max_threshold"
            + " OR iot_device_schema.threshold_projection.hold_seconds"
            + " IS DISTINCT FROM EXCLUDED.hold_seconds"
            + " THEN NULL"
            + " ELSE iot_device_schema.threshold_projection.pending_since"
            + " END,"
            + " min_threshold = EXCLUDED.min_threshold,"
            + " max_threshold = EXCLUDED.max_threshold,"
            + " hold_seconds = EXCLUDED.hold_seconds,"
            + " threshold_updated_at = EXCLUDED.threshold_updated_at,"
            + " updated_at = EXCLUDED.updated_at"
            + " WHERE iot_device_schema.threshold_projection.threshold_updated_at IS NULL"
            + " OR EXCLUDED.threshold_updated_at"
            + " >= iot_device_schema.threshold_projection.threshold_updated_at",
        pondId,
        channel.name(),
        min,
        max,
        holdSeconds,
        toUtc(occurredAt),
        toUtc(now));
  }

  /**
   * Cập nhật cờ lấy mẫu nếu {@code occurredAt} không cũ hơn mốc đã lưu; khi tắt ({@code false}) sẽ
   * đặt lại {@code breach_state = NORMAL} và xóa {@code pending_since}.
   */
  public void upsertSampling(
      UUID pondId,
      SensorChannel channel,
      boolean samplingEnabled,
      Instant occurredAt,
      Instant now) {
    jdbc.update(
        "INSERT INTO iot_device_schema.threshold_projection"
            + " (logical_pond_id, channel_code, is_sampling_enabled, sampling_updated_at,"
            + " breach_state, updated_at)"
            + " VALUES (?, ?, ?, ?, 'NORMAL', ?)"
            + " ON CONFLICT (logical_pond_id, channel_code) DO UPDATE SET"
            + " is_sampling_enabled = EXCLUDED.is_sampling_enabled,"
            + " sampling_updated_at = EXCLUDED.sampling_updated_at,"
            + " breach_state = CASE"
            + " WHEN EXCLUDED.is_sampling_enabled = FALSE THEN 'NORMAL'"
            + " ELSE iot_device_schema.threshold_projection.breach_state"
            + " END,"
            + " pending_since = CASE"
            + " WHEN EXCLUDED.is_sampling_enabled = FALSE THEN NULL"
            + " ELSE iot_device_schema.threshold_projection.pending_since"
            + " END,"
            + " updated_at = EXCLUDED.updated_at"
            + " WHERE iot_device_schema.threshold_projection.sampling_updated_at IS NULL"
            + " OR EXCLUDED.sampling_updated_at"
            + " >= iot_device_schema.threshold_projection.sampling_updated_at",
        pondId,
        channel.name(),
        samplingEnabled,
        toUtc(occurredAt),
        toUtc(now));
  }

  public void updateEvaluationState(
      UUID pondId,
      SensorChannel channel,
      BreachState breachState,
      Instant pendingSince,
      Instant lastEvaluatedAt,
      Instant now) {
    jdbc.update(
        "UPDATE iot_device_schema.threshold_projection"
            + " SET breach_state = ?, pending_since = ?, last_evaluated_at = ?, updated_at = ?"
            + " WHERE logical_pond_id = ? AND channel_code = ?",
        breachState.name(),
        new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(pendingSince)),
        toUtc(lastEvaluatedAt),
        toUtc(now),
        pondId,
        channel.name());
  }

  private static ThresholdProjection mapRow(ResultSet rs, int rowNum) throws SQLException {
    return new ThresholdProjection(
        rs.getObject("logical_pond_id", UUID.class),
        SensorChannel.valueOf(rs.getString("channel_code")),
        rs.getObject("min_threshold", Double.class),
        rs.getObject("max_threshold", Double.class),
        rs.getObject("hold_seconds", Integer.class),
        rs.getBoolean("is_sampling_enabled"),
        toInstant(rs.getObject("threshold_updated_at", OffsetDateTime.class)),
        toInstant(rs.getObject("sampling_updated_at", OffsetDateTime.class)),
        BreachState.valueOf(rs.getString("breach_state")),
        toInstant(rs.getObject("pending_since", OffsetDateTime.class)),
        toInstant(rs.getObject("last_evaluated_at", OffsetDateTime.class)),
        toInstant(rs.getObject("updated_at", OffsetDateTime.class)));
  }

  private static OffsetDateTime toUtc(Instant instant) {
    return instant == null ? null : OffsetDateTime.ofInstant(instant, ZoneOffset.UTC);
  }

  private static Instant toInstant(OffsetDateTime timestamp) {
    return timestamp == null ? null : timestamp.toInstant();
  }
}
