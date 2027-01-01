package com.aquacare.iotdevice.infrastructure;

import com.aquacare.iotdevice.domain.CommandStatus;
import com.aquacare.iotdevice.domain.DeviceCommand;
import com.aquacare.iotdevice.domain.DeviceCommandType;
import com.aquacare.iotdevice.domain.DeviceMac;
import com.aquacare.iotdevice.domain.RelayCode;
import com.aquacare.iotdevice.domain.SensorChannel;
import com.aquacare.iotdevice.domain.SensorMaskChangedEvent;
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
 * Kho lưu trữ lệnh gửi xuống bo mạch trên bảng {@code iot_device_schema.device_commands} và khóa
 * lũy đẳng {@code iot_device_schema.command_processed_events} (OOP-41).
 */
@Repository
public class DeviceCommandRepository {

  private static final String COLUMNS =
      "command_id, device_mac, logical_pond_id, command_type, relay_code, desired_on, "
          + "desired_mask, status, detail, idempotency_key, actor_user_id, correlation_id, "
          + "created_at, expires_at, completed_at";

  private static final RowMapper<DeviceCommand> ROW_MAPPER = DeviceCommandRepository::mapRow;

  private static final RowMapper<SensorMaskChangedEvent> PENDING_MASK_MAPPER =
      DeviceCommandRepository::mapPendingMaskRow;

  private final JdbcTemplate jdbc;

  public DeviceCommandRepository(JdbcTemplate jdbc) {
    this.jdbc = jdbc;
  }

  public void insert(DeviceCommand command) {
    jdbc.update(
        "INSERT INTO iot_device_schema.device_commands ("
            + COLUMNS
            + ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        command.commandId(),
        command.deviceMac(),
        new SqlParameterValue(Types.OTHER, command.logicalPondId()),
        command.commandType().name(),
        new SqlParameterValue(
            Types.VARCHAR, command.relayCode() == null ? null : command.relayCode().name()),
        new SqlParameterValue(Types.BOOLEAN, command.desiredOn()),
        new SqlParameterValue(Types.SMALLINT, command.desiredMask()),
        command.status().name(),
        new SqlParameterValue(Types.VARCHAR, command.detail()),
        new SqlParameterValue(Types.OTHER, command.idempotencyKey()),
        new SqlParameterValue(Types.OTHER, command.actorUserId()),
        command.correlationId(),
        new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(command.createdAt())),
        new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(command.expiresAt())),
        new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(command.completedAt())));
  }

  public Optional<DeviceCommand> findByRelayIdempotencyKey(
      UUID pondId, RelayCode relayCode, UUID idempotencyKey) {
    List<DeviceCommand> rows =
        jdbc.query(
            "SELECT "
                + COLUMNS
                + " FROM iot_device_schema.device_commands "
                + "WHERE logical_pond_id = ? AND relay_code = ? AND idempotency_key = ? "
                + "AND command_type = 'RELAY'",
            ROW_MAPPER,
            new SqlParameterValue(Types.OTHER, pondId),
            relayCode.name(),
            new SqlParameterValue(Types.OTHER, idempotencyKey));
    return rows.stream().findFirst();
  }

  public Optional<DeviceCommand> findByMacAndCommandIdForUpdate(
      String compactMac, String commandId) {
    List<DeviceCommand> rows =
        jdbc.query(
            "SELECT "
                + COLUMNS
                + " FROM iot_device_schema.device_commands "
                + "WHERE device_mac = ? AND command_id = ? FOR UPDATE",
            ROW_MAPPER,
            compactMac,
            commandId);
    return rows.stream().findFirst();
  }

  public int supersedePendingRelayCommands(String compactMac, RelayCode relayCode, Instant now) {
    return jdbc.update(
        "UPDATE iot_device_schema.device_commands "
            + "SET status = 'SUPERSEDED', detail = 'Bị thay thế bởi lệnh mới hơn', completed_at = ? "
            + "WHERE device_mac = ? AND command_type = 'RELAY' AND relay_code = ? "
            + "AND status = 'PENDING'",
        new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(now)),
        compactMac,
        relayCode.name());
  }

  public int supersedePendingMaskCommands(String compactMac, Instant now) {
    return jdbc.update(
        "UPDATE iot_device_schema.device_commands "
            + "SET status = 'SUPERSEDED', detail = 'Bị thay thế bởi mặt nạ mới hơn', "
            + "    completed_at = ? "
            + "WHERE device_mac = ? AND command_type = 'SET_MASK' AND status = 'PENDING'",
        new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(now)),
        compactMac);
  }

  public int supersedeAllPendingCommands(String compactMac, Instant now) {
    return jdbc.update(
        "UPDATE iot_device_schema.device_commands "
            + "SET status = 'SUPERSEDED', detail = 'Bị hủy do đổi hoặc gỡ liên kết bo mạch', "
            + "    completed_at = ? "
            + "WHERE device_mac = ? AND status = 'PENDING'",
        new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(now)),
        compactMac);
  }

  public boolean hasActivePendingMaskCommand(String compactMac, int desiredMask, Instant now) {
    Integer count =
        jdbc.queryForObject(
            "SELECT COUNT(*) FROM iot_device_schema.device_commands "
                + "WHERE device_mac = ? AND command_type = 'SET_MASK' "
                + "AND desired_mask = ? AND status = 'PENDING' AND expires_at > ?",
            Integer.class,
            compactMac,
            desiredMask,
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(now)));
    return count != null && count > 0;
  }

  /**
   * Kiểm tra đã có lệnh mới hơn cùng loại (và cùng {@code relay_code} nếu là {@code RELAY}) được
   * tạo sau hoặc cùng thời điểm {@code createdAt} của lệnh {@code excludeCommandId} hay chưa.
   */
  public boolean existsNewerCommand(
      String compactMac,
      DeviceCommandType commandType,
      RelayCode relayCode,
      Instant createdAt,
      String excludeCommandId) {
    String sql =
        commandType == DeviceCommandType.RELAY
            ? "SELECT COUNT(*) FROM iot_device_schema.device_commands "
                + "WHERE device_mac = ? AND command_type = 'RELAY' AND relay_code = ? "
                + "AND command_id <> ? AND created_at >= ?"
            : "SELECT COUNT(*) FROM iot_device_schema.device_commands "
                + "WHERE device_mac = ? AND command_type = ? "
                + "AND command_id <> ? AND created_at >= ?";
    Integer count =
        commandType == DeviceCommandType.RELAY
            ? jdbc.queryForObject(
                sql,
                Integer.class,
                compactMac,
                relayCode.name(),
                excludeCommandId,
                new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(createdAt)))
            : jdbc.queryForObject(
                sql,
                Integer.class,
                compactMac,
                commandType.name(),
                excludeCommandId,
                new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(createdAt)));
    return count != null && count > 0;
  }

  public DeviceCommand completeCommand(
      String commandId, CommandStatus status, String detail, Instant completedAt) {
    List<DeviceCommand> rows =
        jdbc.query(
            "UPDATE iot_device_schema.device_commands "
                + "SET status = ?, detail = ?, completed_at = ? "
                + "WHERE command_id = ? RETURNING "
                + COLUMNS,
            ROW_MAPPER,
            status.name(),
            new SqlParameterValue(Types.VARCHAR, detail),
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(completedAt)),
            commandId);
    if (rows.isEmpty()) {
      throw new IllegalStateException("Không tìm thấy lệnh " + commandId);
    }
    return rows.getFirst();
  }

  /** Đánh dấu nguyên tử các lệnh PENDING quá hạn 3 giây sang TIMEOUT. */
  public List<DeviceCommand> markTimedOutCommands(Instant now, String detail) {
    OffsetDateTime nowUtc = toUtc(now);
    return jdbc.query(
        "UPDATE iot_device_schema.device_commands "
            + "SET status = 'TIMEOUT', detail = ?, completed_at = ? "
            + "WHERE status = 'PENDING' AND expires_at <= ? "
            + "RETURNING "
            + COLUMNS,
        ROW_MAPPER,
        detail,
        nowUtc,
        nowUtc);
  }

  public boolean isMaskEventProcessed(UUID eventId) {
    Integer count =
        jdbc.queryForObject(
            "SELECT COUNT(*) FROM iot_device_schema.command_processed_events "
                + "WHERE event_id = ?",
            Integer.class,
            new SqlParameterValue(Types.OTHER, eventId));
    return count != null && count > 0;
  }

  public boolean markMaskEventProcessedIfNew(UUID eventId, String eventType, Instant now) {
    int inserted =
        jdbc.update(
            "INSERT INTO iot_device_schema.command_processed_events "
                + "(event_id, event_type, processed_at) "
                + "VALUES (?, ?, ?) ON CONFLICT (event_id) DO NOTHING",
            new SqlParameterValue(Types.OTHER, eventId),
            eventType,
            new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(now)));
    return inserted > 0;
  }

  public void savePendingMaskEvent(SensorMaskChangedEvent event, Instant receivedAt) {
    jdbc.update(
        "INSERT INTO iot_device_schema.pending_mask_events "
            + "(event_id, logical_pond_id, device_mac, channel_code, sampling_enabled, "
            + "correlation_id, occurred_at, received_at) "
            + "VALUES (?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT (event_id) DO NOTHING",
        new SqlParameterValue(Types.OTHER, event.eventId()),
        new SqlParameterValue(Types.OTHER, event.pondId()),
        event.deviceMac().compact(),
        event.channel().name(),
        event.samplingEnabled(),
        event.correlationId(),
        new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(event.occurredAt())),
        new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(receivedAt)));
  }

  public List<SensorMaskChangedEvent> findPendingMaskEventsForUpdate(
      String compactMac, UUID pondId) {
    return jdbc.query(
        "SELECT event_id, logical_pond_id, device_mac, channel_code, sampling_enabled, "
            + "correlation_id, occurred_at "
            + "FROM iot_device_schema.pending_mask_events "
            + "WHERE device_mac = ? AND logical_pond_id = ? "
            + "ORDER BY occurred_at ASC FOR UPDATE",
        PENDING_MASK_MAPPER,
        compactMac,
        new SqlParameterValue(Types.OTHER, pondId));
  }

  public List<SensorMaskChangedEvent> findObsoletePendingMaskEventsForOtherPondsForUpdate(
      String compactMac, UUID boundPondId, Instant boundAt) {
    return jdbc.query(
        "SELECT event_id, logical_pond_id, device_mac, channel_code, sampling_enabled, "
            + "correlation_id, occurred_at "
            + "FROM iot_device_schema.pending_mask_events "
            + "WHERE device_mac = ? AND logical_pond_id <> ? AND occurred_at <= ? "
            + "ORDER BY occurred_at ASC FOR UPDATE",
        PENDING_MASK_MAPPER,
        compactMac,
        new SqlParameterValue(Types.OTHER, boundPondId),
        new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(boundAt)));
  }

  public List<SensorMaskChangedEvent> findObsoletePendingMaskEventsForUnboundForUpdate(
      String compactMac, UUID unboundPondId, Instant unboundAt) {
    return jdbc.query(
        "SELECT event_id, logical_pond_id, device_mac, channel_code, sampling_enabled, "
            + "correlation_id, occurred_at "
            + "FROM iot_device_schema.pending_mask_events "
            + "WHERE device_mac = ? AND logical_pond_id = ? AND occurred_at <= ? "
            + "ORDER BY occurred_at ASC FOR UPDATE",
        PENDING_MASK_MAPPER,
        compactMac,
        new SqlParameterValue(Types.OTHER, unboundPondId),
        new SqlParameterValue(Types.TIMESTAMP_WITH_TIMEZONE, toUtc(unboundAt)));
  }

  public void deletePendingMaskEvent(UUID eventId) {
    jdbc.update(
        "DELETE FROM iot_device_schema.pending_mask_events WHERE event_id = ?",
        new SqlParameterValue(Types.OTHER, eventId));
  }

  private static SensorMaskChangedEvent mapPendingMaskRow(ResultSet rs, int rowNum)
      throws SQLException {
    return new SensorMaskChangedEvent(
        rs.getObject("event_id", UUID.class),
        SensorMaskChangedEvent.EVENT_TYPE,
        toInstant(rs.getObject("occurred_at", OffsetDateTime.class)),
        rs.getString("correlation_id"),
        rs.getObject("logical_pond_id", UUID.class),
        DeviceMac.parseCompactFormat(rs.getString("device_mac")),
        SensorChannel.valueOf(rs.getString("channel_code")),
        rs.getBoolean("sampling_enabled"));
  }

  private static DeviceCommand mapRow(ResultSet rs, int rowNum) throws SQLException {
    String rawRelay = rs.getString("relay_code");
    RelayCode relay = rawRelay == null ? null : RelayCode.valueOf(rawRelay);
    Boolean desiredOn = rs.getObject("desired_on", Boolean.class);
    Integer desiredMask = rs.getObject("desired_mask", Integer.class);
    return new DeviceCommand(
        rs.getString("command_id"),
        rs.getString("device_mac"),
        rs.getObject("logical_pond_id", UUID.class),
        DeviceCommandType.valueOf(rs.getString("command_type")),
        relay,
        desiredOn,
        desiredMask,
        CommandStatus.valueOf(rs.getString("status")),
        rs.getString("detail"),
        rs.getObject("idempotency_key", UUID.class),
        rs.getObject("actor_user_id", UUID.class),
        rs.getString("correlation_id"),
        toInstant(rs.getObject("created_at", OffsetDateTime.class)),
        toInstant(rs.getObject("expires_at", OffsetDateTime.class)),
        toInstant(rs.getObject("completed_at", OffsetDateTime.class)));
  }

  private static OffsetDateTime toUtc(Instant instant) {
    return instant == null ? null : OffsetDateTime.ofInstant(instant, ZoneOffset.UTC);
  }

  private static Instant toInstant(OffsetDateTime timestamp) {
    return timestamp == null ? null : timestamp.toInstant();
  }
}
