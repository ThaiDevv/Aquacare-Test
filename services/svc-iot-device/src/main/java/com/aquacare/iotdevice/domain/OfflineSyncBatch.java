package com.aquacare.iotdevice.domain;

import com.fasterxml.jackson.databind.JsonNode;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * Lô bản ghi gửi bù {@code MqttOfflineBatch} nhận từ topic {@code
 * aquacare/nodes/{mac}/offline-sync} (contracts/asyncapi.yaml v0.2.2, OOP-42).
 *
 * @param batchId định danh lũy đẳng của lô (1..128 ký tự)
 * @param overflowed cờ báo bộ đệm vòng trên bo đã từng ghi đè mẫu cũ
 * @param records danh sách bản ghi cảm biến hợp lệ đã khử trùng nội bộ theo {@code (seq,
 *     recordedAtMicros)}
 * @param feederOnlyRecords số bản ghi hợp lệ chỉ chứa {@code feederEvent} (không có số đo/lỗi cảm
 *     biến; không làm rớt lô)
 * @param intraBatchDuplicates số bản ghi trùng lặp ngay bên trong lô
 */
public record OfflineSyncBatch(
    String batchId,
    boolean overflowed,
    List<TelemetryRecord> records,
    int feederOnlyRecords,
    int intraBatchDuplicates) {

  public static final int MAX_BATCH_ID_LENGTH = 128;
  public static final int MAX_RECORDS_PER_BATCH = 5_000;

  private record RecordKey(long seq, long recordedAtEpochMicros) {}

  public static OfflineSyncBatch from(JsonNode root) {
    if (root == null || !root.isObject()) {
      throw new IllegalArgumentException("payload offline-sync không phải JSON object");
    }
    JsonNode batchIdNode = root.get("batchId");
    if (batchIdNode == null || !batchIdNode.isTextual()) {
      throw new IllegalArgumentException("thiếu hoặc sai kiểu batchId");
    }
    String batchId = batchIdNode.asText().trim();
    if (batchId.isEmpty() || batchId.length() > MAX_BATCH_ID_LENGTH) {
      throw new IllegalArgumentException(
          "batchId phải có từ 1 đến " + MAX_BATCH_ID_LENGTH + " ký tự");
    }

    boolean overflowed = false;
    JsonNode overflowNode = root.get("overflowed");
    if (overflowNode != null && !overflowNode.isNull()) {
      if (!overflowNode.isBoolean()) {
        throw new IllegalArgumentException("overflowed phải là boolean");
      }
      overflowed = overflowNode.asBoolean();
    }

    JsonNode recordsNode = root.get("records");
    if (recordsNode == null || !recordsNode.isArray() || recordsNode.isEmpty()) {
      throw new IllegalArgumentException("records phải là mảng JSON không rỗng");
    }
    if (recordsNode.size() > MAX_RECORDS_PER_BATCH) {
      throw new IllegalArgumentException(
          "số bản ghi trong một lô không được vượt quá " + MAX_RECORDS_PER_BATCH);
    }

    List<TelemetryRecord> uniqueRecords = new ArrayList<>(recordsNode.size());
    Set<RecordKey> seen = new HashSet<>(recordsNode.size());
    int feederOnly = 0;
    int intraDuplicates = 0;
    for (int i = 0; i < recordsNode.size(); i++) {
      TelemetryRecord.OfflineEntry entry;
      try {
        entry = TelemetryRecord.fromOfflineItem(recordsNode.get(i));
      } catch (IllegalArgumentException ex) {
        throw new IllegalArgumentException("records[" + i + "]: " + ex.getMessage(), ex);
      }
      RecordKey key =
          new RecordKey(entry.seq(), TelemetryRecord.toEpochMicros(entry.recordedAt()));
      if (!seen.add(key)) {
        intraDuplicates++;
        continue;
      }
      if (entry.telemetry() != null) {
        uniqueRecords.add(entry.telemetry());
      } else if (entry.hasFeederEvent()) {
        feederOnly++;
      }
    }
    return new OfflineSyncBatch(
        batchId, overflowed, List.copyOf(uniqueRecords), feederOnly, intraDuplicates);
  }

  public int totalRecordCount() {
    return records.size() + feederOnlyRecords + intraBatchDuplicates;
  }
}
