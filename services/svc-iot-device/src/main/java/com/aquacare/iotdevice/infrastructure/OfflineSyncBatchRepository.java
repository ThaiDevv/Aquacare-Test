package com.aquacare.iotdevice.infrastructure;

import java.sql.Types;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.SqlParameterValue;
import org.springframework.stereotype.Repository;

/**
 * Kho lưu trữ các lô đồng bộ bù đã commit trên {@code iot_device_schema.offline_sync_batches}
 * (OOP-42, FR-DEV-002, NFR-REL-002).
 */
@Repository
public class OfflineSyncBatchRepository {

  public record StoredBatch(
      String deviceMac,
      String batchId,
      UUID logicalPondId,
      int recordCount,
      int insertedRows,
      boolean overflowed,
      Instant confirmedAt) {}

  private final JdbcTemplate jdbc;

  public OfflineSyncBatchRepository(JdbcTemplate jdbc) {
    this.jdbc = jdbc;
  }

  public Optional<StoredBatch> findByMacAndBatchId(String compactMac, String batchId) {
    List<StoredBatch> rows =
        jdbc.query(
            "SELECT device_mac, batch_id, logical_pond_id, record_count, inserted_rows,"
                + " overflowed, confirmed_at"
                + " FROM iot_device_schema.offline_sync_batches"
                + " WHERE device_mac = ? AND batch_id = ?",
            (rs, rowNum) ->
                new StoredBatch(
                    rs.getString("device_mac"),
                    rs.getString("batch_id"),
                    rs.getObject("logical_pond_id", UUID.class),
                    rs.getInt("record_count"),
                    rs.getInt("inserted_rows"),
                    rs.getBoolean("overflowed"),
                    rs.getObject("confirmed_at", OffsetDateTime.class).toInstant()),
            compactMac,
            batchId);
    return rows.stream().findFirst();
  }

  public boolean insertIfAbsent(
      String compactMac,
      String batchId,
      UUID pondId,
      int recordCount,
      int insertedRows,
      boolean overflowed,
      Instant confirmedAt) {
    int inserted =
        jdbc.update(
            "INSERT INTO iot_device_schema.offline_sync_batches ("
                + "device_mac, batch_id, logical_pond_id, record_count, inserted_rows,"
                + " overflowed, confirmed_at"
                + ") VALUES (?, ?, ?, ?, ?, ?, ?)"
                + " ON CONFLICT (device_mac, batch_id) DO NOTHING",
            compactMac,
            batchId,
            new SqlParameterValue(Types.OTHER, pondId),
            recordCount,
            insertedRows,
            overflowed,
            OffsetDateTime.ofInstant(confirmedAt, ZoneOffset.UTC));
    return inserted > 0;
  }
}
