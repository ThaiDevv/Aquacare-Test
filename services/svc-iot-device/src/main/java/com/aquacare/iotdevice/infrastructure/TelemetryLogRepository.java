package com.aquacare.iotdevice.infrastructure;

import com.aquacare.iotdevice.domain.SensorChannel;
import com.aquacare.iotdevice.domain.TelemetryLog;
import com.aquacare.iotdevice.domain.TelemetryPoint;
import com.aquacare.iotdevice.domain.TelemetryRecord;
import java.sql.Types;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.EnumSet;
import java.util.List;
import java.util.StringJoiner;
import java.util.UUID;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.SqlParameterValue;
import org.springframework.stereotype.Repository;

/** Bảng iot_device_schema.telemetry_logs (OOP-3, OOP-38, OOP-42). */
@Repository
public class TelemetryLogRepository {

  /** 250 dòng x 9 tham số = 2.250 bind params/câu SQL, an toàn xa dưới giới hạn PostgreSQL. */
  private static final int BULK_INSERT_CHUNK_ROWS = 250;

  private static final RowMapper<TelemetryLog> LOG_MAPPER =
      (rs, rowNum) ->
          new TelemetryLog(
              rs.getLong("id"),
              rs.getString("device_mac"),
              rs.getObject("logical_pond_id", UUID.class),
              SensorChannel.valueOf(rs.getString("channel_code")),
              rs.getObject("measured_value", Double.class),
              rs.getString("fault_code"),
              rs.getBoolean("is_offline_synced"),
              rs.getString("idempotency_key"),
              rs.getObject("recorded_at", OffsetDateTime.class),
              rs.getObject("ingested_at", OffsetDateTime.class));

  private static final RowMapper<TelemetryPoint> RAW_POINT_MAPPER =
      (rs, rowNum) ->
          new TelemetryPoint(
              rs.getObject("recorded_at", OffsetDateTime.class).toInstant(),
              rs.getObject("measured_value", Double.class),
              rs.getBoolean("is_offline_synced"),
              rs.getString("fault_code"));

  private static final RowMapper<TelemetryPoint> DOWNSAMPLED_POINT_MAPPER =
      (rs, rowNum) ->
          new TelemetryPoint(
              rs.getObject("bucket_at", OffsetDateTime.class).toInstant(),
              rs.getObject("avg_value", Double.class),
              rs.getBoolean("any_offline_synced"),
              rs.getString("latest_fault_code"));

  private final JdbcTemplate jdbc;

  public TelemetryLogRepository(JdbcTemplate jdbc) {
    this.jdbc = jdbc;
  }

  private record PendingRow(
      SensorChannel channel,
      Double measuredValue,
      String faultCode,
      String idempotencyKey,
      OffsetDateTime recordedAt,
      long recordSeq) {}

  /**
   * Lưu mỗi kênh của bản tin live thành một dòng trong một câu lệnh. Khử trùng nguyên tử hai chiều
   * bằng cả {@code uq_telemetry_logs_idempotency_key} ({@code {mac}:{seq}:{channel}}) lẫn {@code
   * uq_telemetry_logs_mac_channel_recorded_at_seq} ({@code (mac, channel, recorded_at,
   * record_seq)}) qua {@code ON CONFLICT DO NOTHING}.
   *
   * @return chỉ các dòng mới để không phát lại kênh trùng
   */
  public List<TelemetryLog> insertIgnoringDuplicates(
      String mac, UUID pondId, TelemetryRecord record) {
    List<PendingRow> pending = flattenRecords(mac, List.of(record), false);
    if (pending.isEmpty()) {
      return List.of();
    }
    return executeChunkedInsert(mac, pondId, pending, false);
  }

  /**
   * Lưu lô đồng bộ bù theo từng chunk multi-row {@code INSERT ... VALUES ... ON CONFLICT DO NOTHING
   * RETURNING *} với {@code is_offline_synced = true} và giữ nguyên {@code recorded_at} (chuẩn hóa
   * micro-giây khớp {@code TIMESTAMPTZ}). Khử trùng nguyên tử hai chiều với cả luồng live lẫn các
   * lô bù khác ở cấp UNIQUE index của PostgreSQL.
   *
   * @return danh sách các dòng mới được ghi thành công vào CSDL
   */
  public List<TelemetryLog> insertOfflineBatchIgnoringDuplicates(
      String mac, UUID pondId, List<TelemetryRecord> records) {
    if (records == null || records.isEmpty()) {
      return List.of();
    }
    List<PendingRow> pending = flattenRecords(mac, records, true);
    if (pending.isEmpty()) {
      return List.of();
    }
    return executeChunkedInsert(mac, pondId, pending, true);
  }

  private List<PendingRow> flattenRecords(
      String mac, List<TelemetryRecord> records, boolean offline) {
    List<PendingRow> pending = new ArrayList<>(records.size() * 4);
    for (TelemetryRecord record : records) {
      EnumSet<SensorChannel> channels = record.channels();
      OffsetDateTime recordedAt = utc(TelemetryRecord.truncateToMicros(record.recordedAt()));
      for (SensorChannel channel : channels) {
        String faultCode = record.faults().get(channel.name());
        Double measuredValue = faultCode == null ? record.readings().get(channel) : null;
        if (faultCode == null && measuredValue == null) {
          continue;
        }
        String key =
            offline ? record.offlineIdempotencyKey(mac, channel) : record.idempotencyKey(mac, channel);
        pending.add(
            new PendingRow(channel, measuredValue, faultCode, key, recordedAt, record.seq()));
      }
    }
    return pending;
  }

  private List<TelemetryLog> executeChunkedInsert(
      String mac, UUID pondId, List<PendingRow> pending, boolean isOfflineSynced) {
    List<TelemetryLog> insertedAll = new ArrayList<>(pending.size());
    for (int start = 0; start < pending.size(); start += BULK_INSERT_CHUNK_ROWS) {
      int end = Math.min(start + BULK_INSERT_CHUNK_ROWS, pending.size());
      List<PendingRow> chunk = pending.subList(start, end);
      StringJoiner values = new StringJoiner(", ");
      List<Object> args = new ArrayList<>(chunk.size() * 9);
      for (PendingRow row : chunk) {
        values.add("(?, ?, ?, ?, ?, ?, ?, ?, ?)");
        args.add(mac);
        args.add(pondId);
        args.add(row.channel().name());
        args.add(new SqlParameterValue(Types.DOUBLE, row.measuredValue()));
        args.add(new SqlParameterValue(Types.VARCHAR, row.faultCode()));
        args.add(isOfflineSynced);
        args.add(row.idempotencyKey());
        args.add(row.recordedAt());
        args.add(row.recordSeq());
      }
      String sql =
          "INSERT INTO iot_device_schema.telemetry_logs (device_mac, logical_pond_id, channel_code,"
              + " measured_value, fault_code, is_offline_synced, idempotency_key, recorded_at,"
              + " record_seq) VALUES "
              + values
              + " ON CONFLICT DO NOTHING RETURNING *";
      insertedAll.addAll(jdbc.query(sql, LOG_MAPPER, args.toArray()));
    }
    return insertedAll;
  }

  /** Đếm số mẫu nhưng dừng ở {@code limit} để tránh quét toàn bộ khoảng thời gian lớn. */
  public long countUpToLimit(
      UUID pondId, SensorChannel channel, Instant from, Instant to, int limit) {
    String sql =
        "SELECT COUNT(*) FROM ("
            + "SELECT 1 FROM iot_device_schema.telemetry_logs"
            + " WHERE logical_pond_id = ? AND channel_code = ?"
            + " AND recorded_at >= ? AND recorded_at <= ?"
            + " LIMIT ?"
            + ") sub";
    Long count =
        jdbc.queryForObject(
            sql, Long.class, pondId, channel.name(), utc(from), utc(to), limit);
    return count == null ? 0L : count;
  }

  /** Trả mẫu thô trong khoảng đóng {@code [from, to]} theo thứ tự thời gian tăng dần. */
  public List<TelemetryPoint> findRaw(
      UUID pondId, SensorChannel channel, Instant from, Instant to) {
    String sql =
        "SELECT recorded_at, measured_value, is_offline_synced, fault_code"
            + " FROM iot_device_schema.telemetry_logs"
            + " WHERE logical_pond_id = ? AND channel_code = ?"
            + " AND recorded_at >= ? AND recorded_at <= ?"
            + " ORDER BY recorded_at ASC";
    return jdbc.query(sql, RAW_POINT_MAPPER, pondId, channel.name(), utc(from), utc(to));
  }

  /**
   * Gộp mẫu theo bucket thời gian cố định trong khoảng đóng {@code [from, to]}. Giá trị là trung
   * bình các mẫu không lỗi; {@code isOfflineSynced} là OR của bucket và {@code faultCode} là mã lỗi
   * mới nhất.
   */
  public List<TelemetryPoint> findDownsampled(
      UUID pondId,
      SensorChannel channel,
      Instant from,
      Instant to,
      long bucketSeconds) {
    String sql =
        "SELECT to_timestamp(floor(extract(epoch FROM recorded_at) / ?) * ?) AS bucket_at,"
            + " AVG(measured_value) FILTER (WHERE fault_code IS NULL) AS avg_value,"
            + " BOOL_OR(is_offline_synced) AS any_offline_synced,"
            + " (ARRAY_AGG(fault_code ORDER BY recorded_at DESC)"
            + " FILTER (WHERE fault_code IS NOT NULL))[1] AS latest_fault_code"
            + " FROM iot_device_schema.telemetry_logs"
            + " WHERE logical_pond_id = ? AND channel_code = ?"
            + " AND recorded_at >= ? AND recorded_at <= ?"
            + " GROUP BY bucket_at"
            + " ORDER BY bucket_at ASC";
    return jdbc.query(
        sql,
        DOWNSAMPLED_POINT_MAPPER,
        bucketSeconds,
        bucketSeconds,
        pondId,
        channel.name(),
        utc(from),
        utc(to));
  }

  private static OffsetDateTime utc(Instant instant) {
    return OffsetDateTime.ofInstant(instant, ZoneOffset.UTC);
  }
}
