package com.aquacare.iotdevice.domain;

import java.time.Instant;

/**
 * Kết quả xác nhận lô đồng bộ bù theo {@code batchId} ({@code MqttOfflineSyncAck},
 * contracts/asyncapi.yaml v0.2.2, OOP-42).
 */
public record OfflineSyncConfirmation(
    String batchId, int acceptedRecords, int duplicateRecords, Instant confirmedAt) {}
