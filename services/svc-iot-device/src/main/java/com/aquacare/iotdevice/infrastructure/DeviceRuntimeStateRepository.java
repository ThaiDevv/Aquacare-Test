package com.aquacare.iotdevice.infrastructure;

import com.aquacare.iotdevice.domain.DeviceRuntimeState;
import com.aquacare.iotdevice.domain.MaskSyncStatus;
import com.aquacare.iotdevice.domain.SensorChannel;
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
 * iot_device_schema.device_runtime_states} (SRS B.2, OOP-29, OOP-41).
 */
@Repository
public class DeviceRuntimeStateRepository {

  private static final String COLUMNS =
      "device_mac, logical_pond_id, active_adc_mask, desired_adc_mask, mask_sync_status, "
          + "mask_updated_at, ph_mask_updated_at, tds_mask_updated_at, temp_mask_updated_at, "
          + "level_mask_updated_at, relay_bitmap, current_fw_version, last_uptime_sec, "
          + "last_rssi, is_online, last_heartbeat_at, offline_notified_at, status_changed_at, "
          + "binding_updated_at, created_at, updated_at";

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

  public Optional<DeviceRuntimeState> findByPondIdForUpdate(UUID pondId) {
    List<DeviceRuntimeState> rows =
        jdbc.query(
            "SELECT "
                + COLUMNS
                + " FROM iot_device_schema.device_runtime_states "
                + "WHERE logical_pond_id = ? FOR UPDATE",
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

  /**
   * Cập nhật liên kết MAC sang ao mới (hoặc gỡ về {@code NULL}) đồng thời reset {@code
   * desired_adc_mask}, {@code mask_sync_status} và {@code mask_updated_at = NULL} để không mang
   * mặt nạ hay trạng thái đồng bộ của ao cũ sang ao mới (FR-POND-003, OOP-41).
   */
  public DeviceRuntimeState updateBindingResettingMask(
      String compactMac,
      UUID logicalPondId,
      Instant bindingUpdatedAt,
      int desiredAdcMask,
      MaskSyncStatus maskSyncStatus,
      Instant updatedAt) {
    List<DeviceRuntimeState> rows =
        jdbc.query(
            "UPDATE iot_device_schema.device_runtime_states "
                + "SET logical_pond_id = ?, "
                + "    binding_updated_at = ?, "
                + "    desired_adc_mask = ?, "
                + "    mask_sync_status = ?, "
                + "    mask_updated_at = NULL, "
                + "    ph_mask_updated_at = NULL, "
                + "    tds_mask_updated_at = NULL, "
                + "    temp_mask_updated_at = NULL, "
                + "    level_mask_updated_at = NULL, "
                + "    updated_at = ? "
                + "WHERE device_mac = ? RETURNING "
                + COLUMNS,
            ROW_MAPPER,
            new SqlParameterValue(Types.OTHER, logicalPondId),
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(bindingUpdatedAt)),
            desiredAdcMask,
            maskSyncStatus.name(),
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
      Integer relayBitmap,
      Integer adcMask,
      Instant receivedAt,
      Instant statusChangedAt) {
    List<DeviceRuntimeState> rows =
        jdbc.query(
            "UPDATE iot_device_schema.device_runtime_states "
                + "SET current_fw_version = ?, "
                + "    last_uptime_sec = ?, "
                + "    last_rssi = ?, "
                + "    relay_bitmap = COALESCE(?, relay_bitmap), "
                + "    active_adc_mask = COALESCE(?, active_adc_mask), "
                + "    mask_sync_status = CASE "
                + "      WHEN COALESCE(?, active_adc_mask) <> desired_adc_mask THEN 'PENDING_SYNC' "
                + "      ELSE mask_sync_status "
                + "    END, "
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
            new SqlParameterValue(Types.SMALLINT, relayBitmap),
            new SqlParameterValue(Types.SMALLINT, adcMask),
            new SqlParameterValue(Types.SMALLINT, adcMask),
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(receivedAt)),
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(statusChangedAt)),
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(receivedAt)),
            compactMac);
    if (rows.isEmpty()) {
      throw new IllegalStateException("Không tìm thấy trạng thái thiết bị cho MAC " + compactMac);
    }
    return rows.getFirst();
  }

  public DeviceRuntimeState updateRelayBitmap(
      String compactMac, int relayBitmap, Instant updatedAt) {
    List<DeviceRuntimeState> rows =
        jdbc.query(
            "UPDATE iot_device_schema.device_runtime_states "
                + "SET relay_bitmap = ?, updated_at = ? "
                + "WHERE device_mac = ? RETURNING "
                + COLUMNS,
            ROW_MAPPER,
            relayBitmap,
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(updatedAt)),
            compactMac);
    if (rows.isEmpty()) {
      throw new IllegalStateException("Không tìm thấy trạng thái thiết bị cho MAC " + compactMac);
    }
    return rows.getFirst();
  }

  public DeviceRuntimeState updateDesiredMask(
      String compactMac,
      SensorChannel channel,
      int desiredAdcMask,
      MaskSyncStatus syncStatus,
      Instant maskUpdatedAt,
      Instant updatedAt) {
    String channelColumn = channelTimestampColumn(channel);
    OffsetDateTime maskTs = toUtc(maskUpdatedAt);
    List<DeviceRuntimeState> rows =
        jdbc.query(
            "UPDATE iot_device_schema.device_runtime_states "
                + "SET desired_adc_mask = ?, mask_sync_status = ?, "
                + "    mask_updated_at = GREATEST(COALESCE(mask_updated_at, ?), ?), "
                + "    "
                + channelColumn
                + " = ?, "
                + "    updated_at = ? "
                + "WHERE device_mac = ? RETURNING "
                + COLUMNS,
            ROW_MAPPER,
            desiredAdcMask,
            syncStatus.name(),
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, maskTs),
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, maskTs),
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, maskTs),
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(updatedAt)),
            compactMac);
    if (rows.isEmpty()) {
      throw new IllegalStateException("Không tìm thấy trạng thái thiết bị cho MAC " + compactMac);
    }
    return rows.getFirst();
  }

  public DeviceRuntimeState applyConfirmedMask(
      String compactMac, int activeAdcMask, MaskSyncStatus syncStatus, Instant updatedAt) {
    List<DeviceRuntimeState> rows =
        jdbc.query(
            "UPDATE iot_device_schema.device_runtime_states "
                + "SET active_adc_mask = ?, mask_sync_status = ?, updated_at = ? "
                + "WHERE device_mac = ? RETURNING "
                + COLUMNS,
            ROW_MAPPER,
            activeAdcMask,
            syncStatus.name(),
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(updatedAt)),
            compactMac);
    if (rows.isEmpty()) {
      throw new IllegalStateException("Không tìm thấy trạng thái thiết bị cho MAC " + compactMac);
    }
    return rows.getFirst();
  }

  /**
   * Chuyển nguyên tử toàn bộ thiết bị đang Online quá hạn heartbeat ({@code last_heartbeat_at <
   * cutoff}) sang Offline.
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
    String rawSyncStatus = rs.getString("mask_sync_status");
    MaskSyncStatus syncStatus =
        rawSyncStatus == null ? MaskSyncStatus.SYNCED : MaskSyncStatus.valueOf(rawSyncStatus);
    return new DeviceRuntimeState(
        rs.getString("device_mac"),
        rs.getObject("logical_pond_id", UUID.class),
        rs.getInt("active_adc_mask"),
        rs.getInt("desired_adc_mask"),
        syncStatus,
        toInstant(rs.getObject("mask_updated_at", OffsetDateTime.class)),
        toInstant(rs.getObject("ph_mask_updated_at", OffsetDateTime.class)),
        toInstant(rs.getObject("tds_mask_updated_at", OffsetDateTime.class)),
        toInstant(rs.getObject("temp_mask_updated_at", OffsetDateTime.class)),
        toInstant(rs.getObject("level_mask_updated_at", OffsetDateTime.class)),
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

  private static String channelTimestampColumn(SensorChannel channel) {
    return switch (channel) {
      case PH -> "ph_mask_updated_at";
      case TDS -> "tds_mask_updated_at";
      case TEMP -> "temp_mask_updated_at";
      case LEVEL -> "level_mask_updated_at";
    };
  }

  private static OffsetDateTime toUtc(Instant instant) {
    return instant == null ? null : OffsetDateTime.ofInstant(instant, ZoneOffset.UTC);
  }

  private static Instant toInstant(OffsetDateTime timestamp) {
    return timestamp == null ? null : timestamp.toInstant();
  }
}
