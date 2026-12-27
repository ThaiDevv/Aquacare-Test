package com.aquacare.iotdevice.infrastructure;

import com.aquacare.iotdevice.domain.DeviceRuntimeState;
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

/**
 * Kho lưu trữ trạng thái vận hành thiết bị trên bảng {@code
 * iot_device_schema.device_runtime_states} (SRS B.2, OOP-29).
 */
@Repository
public class DeviceRuntimeStateRepository {

  private static final String COLUMNS =
      "device_mac, logical_pond_id, active_adc_mask, relay_bitmap, current_fw_version, "
          + "last_uptime_sec, last_rssi, is_online, last_heartbeat_at, offline_notified_at, "
          + "status_changed_at, binding_updated_at, created_at, updated_at";

  private static final RowMapper<DeviceRuntimeState> ROW_MAPPER =
      DeviceRuntimeStateRepository::mapRow;

  private final JdbcTemplate jdbc;

  public DeviceRuntimeStateRepository(JdbcTemplate jdbc) {
    this.jdbc = jdbc;
  }

  public Optional<DeviceRuntimeState> findByMac(String compactMac) {
    List<DeviceRuntimeState> rows =
        jdbc.query(
            "SELECT "
                + COLUMNS
                + " FROM iot_device_schema.device_runtime_states WHERE device_mac = ?",
            ROW_MAPPER,
            compactMac);
    return rows.stream().findFirst();
  }

  public Optional<DeviceRuntimeState> findByMacForUpdate(String compactMac) {
    List<DeviceRuntimeState> rows =
        jdbc.query(
            "SELECT "
                + COLUMNS
                + " FROM iot_device_schema.device_runtime_states WHERE device_mac = ? FOR UPDATE",
            ROW_MAPPER,
            compactMac);
    return rows.stream().findFirst();
  }

  public Optional<DeviceRuntimeState> findByPondId(UUID pondId) {
    List<DeviceRuntimeState> rows =
        jdbc.query(
            "SELECT "
                + COLUMNS
                + " FROM iot_device_schema.device_runtime_states WHERE logical_pond_id = ?",
            ROW_MAPPER,
            new SqlParameterValue(Types.OTHER, pondId));
    return rows.stream().findFirst();
  }

  public Optional<UUID> findPondIdByMac(String compactMac) {
    List<UUID> rows =
        jdbc.query(
            "SELECT logical_pond_id FROM iot_device_schema.device_runtime_states "
                + "WHERE device_mac = ? AND logical_pond_id IS NOT NULL",
            (rs, rowNum) -> rs.getObject("logical_pond_id", UUID.class),
            compactMac);
    return rows.stream().findFirst();
  }

  public void insertIfAbsent(String compactMac, Instant now) {
    OffsetDateTime timestamp = toUtc(now);
    jdbc.update(
        "INSERT INTO iot_device_schema.device_runtime_states (device_mac, created_at, updated_at) "
            + "VALUES (?, ?, ?) ON CONFLICT (device_mac) DO NOTHING",
        compactMac,
        timestamp,
        timestamp);
  }

  public DeviceRuntimeState updateBinding(
      String compactMac, UUID logicalPondId, Instant bindingUpdatedAt, Instant updatedAt) {
    List<DeviceRuntimeState> rows =
        jdbc.query(
            "UPDATE iot_device_schema.device_runtime_states "
                + "SET logical_pond_id = ?, binding_updated_at = ?, updated_at = ? "
                + "WHERE device_mac = ? RETURNING "
                + COLUMNS,
            ROW_MAPPER,
            new SqlParameterValue(Types.OTHER, logicalPondId),
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(bindingUpdatedAt)),
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(updatedAt)),
            compactMac);
    if (rows.isEmpty()) {
      throw new IllegalStateException("Không tìm thấy trạng thái thiết bị cho MAC " + compactMac);
    }
    return rows.getFirst();
  }

  public DeviceRuntimeState updateHeartbeat(
      String compactMac,
      String fwVersion,
      long uptimeSec,
      Integer rssi,
      Instant receivedAt,
      Instant statusChangedAt) {
    List<DeviceRuntimeState> rows =
        jdbc.query(
            "UPDATE iot_device_schema.device_runtime_states "
                + "SET current_fw_version = ?, "
                + "    last_uptime_sec = ?, "
                + "    last_rssi = ?, "
                + "    is_online = TRUE, "
                + "    last_heartbeat_at = ?, "
                + "    offline_notified_at = NULL, "
                + "    status_changed_at = ?, "
                + "    updated_at = ? "
                + "WHERE device_mac = ? RETURNING "
                + COLUMNS,
            ROW_MAPPER,
            new SqlParameterValue(Types.VARCHAR, fwVersion),
            uptimeSec,
            new SqlParameterValue(Types.INTEGER, rssi),
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(receivedAt)),
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(statusChangedAt)),
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(receivedAt)),
            compactMac);
    if (rows.isEmpty()) {
      throw new IllegalStateException("Không tìm thấy trạng thái thiết bị cho MAC " + compactMac);
    }
    return rows.getFirst();
  }

  /**
   * Chuyển nguyên tử toàn bộ thiết bị đang Online quá hạn heartbeat ({@code last_heartbeat_at <
   * cutoff}) sang Offline. Chỉ một giao dịch duy nhất nhận được mỗi dòng chuyển trạng thái, bảo đảm
   * sự kiện {@code DeviceOffline} chỉ phát đúng một lần cho mỗi lần mất kết nối.
   */
  public List<DeviceRuntimeState> markExpiredDevicesOffline(Instant cutoff, Instant now) {
    OffsetDateTime nowUtc = toUtc(now);
    OffsetDateTime cutoffUtc = toUtc(cutoff);
    return jdbc.query(
        "UPDATE iot_device_schema.device_runtime_states "
            + "SET is_online = FALSE, "
            + "    offline_notified_at = ?, "
            + "    status_changed_at = ?, "
            + "    updated_at = ? "
            + "WHERE is_online = TRUE "
            + "  AND last_heartbeat_at IS NOT NULL "
            + "  AND last_heartbeat_at < ? "
            + "RETURNING "
            + COLUMNS,
        ROW_MAPPER,
        nowUtc,
        nowUtc,
        nowUtc,
        cutoffUtc);
  }

  private static DeviceRuntimeState mapRow(ResultSet rs, int rowNum) throws SQLException {
    Long uptime = rs.getObject("last_uptime_sec", Long.class);
    Integer rssi = rs.getObject("last_rssi", Integer.class);
    return new DeviceRuntimeState(
        rs.getString("device_mac"),
        rs.getObject("logical_pond_id", UUID.class),
        rs.getInt("active_adc_mask"),
        rs.getInt("relay_bitmap"),
        rs.getString("current_fw_version"),
        uptime,
        rssi,
        rs.getBoolean("is_online"),
        toInstant(rs.getObject("last_heartbeat_at", OffsetDateTime.class)),
        toInstant(rs.getObject("offline_notified_at", OffsetDateTime.class)),
        toInstant(rs.getObject("status_changed_at", OffsetDateTime.class)),
        toInstant(rs.getObject("binding_updated_at", OffsetDateTime.class)),
        toInstant(rs.getObject("created_at", OffsetDateTime.class)),
        toInstant(rs.getObject("updated_at", OffsetDateTime.class)));
  }

  private static OffsetDateTime toUtc(Instant instant) {
    return instant == null ? null : OffsetDateTime.ofInstant(instant, ZoneOffset.UTC);
  }

  private static Instant toInstant(OffsetDateTime timestamp) {
    return timestamp == null ? null : timestamp.toInstant();
  }
}
