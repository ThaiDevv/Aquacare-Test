package com.aquacare.iotdevice.domain;

import java.time.Instant;

/**
 * Một điểm lịch sử số đo trả cho API {@code GET /api/v1/ponds/{pondId}/telemetry}.
 *
 * @param value giá trị đo hoặc trung bình bucket; {@code null} khi điểm chỉ báo lỗi đầu dò
 * @param faultCode mã lỗi đầu dò (mới nhất trong bucket nếu đã gộp mẫu); {@code null} nếu bình
 *     thường
 */
public record TelemetryPoint(
    Instant recordedAt, Double value, boolean isOfflineSynced, String faultCode) {}
