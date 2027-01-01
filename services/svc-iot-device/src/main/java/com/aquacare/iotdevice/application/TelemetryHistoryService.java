package com.aquacare.iotdevice.application;

import com.aquacare.iotdevice.domain.SensorChannel;
import com.aquacare.iotdevice.domain.TelemetryPoint;
import com.aquacare.iotdevice.infrastructure.TelemetryLogRepository;
import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.Objects;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * Truy vấn lịch sử số đo theo chính sách gộp mẫu của OOP-38 (FR-MON-001).
 *
 * <p>Biên thời gian là khoảng đóng {@code [from, to]}. Kiểm tra thứ tự, giới hạn 366 ngày và chọn
 * mức gộp chạy trên hai mốc gốc ({@code span}); trước khi đếm mẫu, tính số bucket và truy vấn, hai
 * biên được thu hẹp theo độ chính xác micro giây của PostgreSQL ({@code from} làm tròn lên, {@code
 * to} làm tròn xuống) để tránh driver JDBC làm tròn lệch biên nano giây. Mẫu thô được trả khi
 * khoảng tối đa 24 giờ có không quá 1000 mẫu; các khoảng lớn hơn luôn được gộp theo bucket cố định.
 */
@Service
public class TelemetryHistoryService {

  static final int RAW_THRESHOLD = 1000;
  static final long MAX_RANGE_DAYS = 366L;
  private static final Duration MAX_RANGE = Duration.ofDays(MAX_RANGE_DAYS);
  private static final Duration ONE_HOUR = Duration.ofHours(1);
  private static final Duration ONE_DAY = Duration.ofDays(1);
  private static final Duration SEVEN_DAYS = Duration.ofDays(7);
  private static final Duration THIRTY_DAYS = Duration.ofDays(30);
  private static final long MAX_POINTS = 360L;

  private final TelemetryLogRepository repository;

  public TelemetryHistoryService(TelemetryLogRepository repository) {
    this.repository = repository;
  }

  @Transactional(readOnly = true)
  public List<TelemetryPoint> getHistory(
      UUID pondId, SensorChannel channel, Instant from, Instant to) {
    Objects.requireNonNull(pondId, "pondId must not be null");
    if (channel == null) {
      throw new TelemetryValidationException(
          "VALIDATION_ERROR", "Tham số 'channel' phải là một trong: PH, TDS, TEMP, LEVEL.");
    }
    if (from == null || to == null) {
      throw new TelemetryValidationException(
          "VALIDATION_ERROR", "Thiếu tham số 'from' hoặc 'to'.");
    }
    if (!from.isBefore(to)) {
      throw new TelemetryValidationException(
          "INVALID_TIME_RANGE", "Tham số 'from' phải nhỏ hơn 'to'.");
    }
    Duration span = Duration.between(from, to);
    if (span.compareTo(MAX_RANGE) > 0) {
      throw new TelemetryValidationException(
          "TIME_RANGE_TOO_LARGE", "Khoảng thời gian truy vấn tối đa là 366 ngày.");
    }

    Instant queryFrom = ceilToMicros(from);
    Instant queryTo = floorToMicros(to);
    if (queryFrom.isAfter(queryTo)) {
      return List.of();
    }

    long bucketSeconds = resolveBucketSeconds(pondId, channel, queryFrom, queryTo, span);
    if (bucketSeconds == 0L) {
      return repository.findRaw(pondId, channel, queryFrom, queryTo);
    }
    return repository.findDownsampled(pondId, channel, queryFrom, queryTo, bucketSeconds);
  }

  private long resolveBucketSeconds(
      UUID pondId, SensorChannel channel, Instant from, Instant to, Duration span) {
    if (span.compareTo(ONE_HOUR) <= 0L) {
      if (countSamples(pondId, channel, from, to) <= RAW_THRESHOLD) {
        return 0L;
      }
      return Math.max(60L, bucketSecondsForMaxPoints(from, to, span, MAX_POINTS, 60L));
    }
    if (span.compareTo(ONE_DAY) <= 0L) {
      if (countSamples(pondId, channel, from, to) <= RAW_THRESHOLD) {
        return 0L;
      }
      return 300L;
    }
    if (span.compareTo(SEVEN_DAYS) <= 0L) {
      return 1800L;
    }
    if (span.compareTo(THIRTY_DAYS) <= 0L) {
      return 7200L;
    }
    return bucketSecondsForMaxPoints(from, to, span, MAX_POINTS, 3600L);
  }

  private long countSamples(UUID pondId, SensorChannel channel, Instant from, Instant to) {
    return repository.countUpToLimit(pondId, channel, from, to, RAW_THRESHOLD + 1);
  }

  private static long spanSeconds(Duration span) {
    long seconds = span.getSeconds();
    return span.getNano() > 0 ? seconds + 1 : seconds;
  }

  /**
   * Làm tròn lên bội số của {@code unitSeconds} sao cho tổng số bucket SQL trong khoảng đóng
   * {@code [from, to]} (tính cả hai đầu mút sau {@code floor(epoch / bucket)}) không vượt quá
   * {@code maxPoints}.
   */
  private static long bucketSecondsForMaxPoints(
      Instant from, Instant to, Duration span, long maxPoints, long unitSeconds) {
    long needed = Math.ceilDiv(spanSeconds(span), maxPoints);
    long bucketSeconds = Math.ceilDiv(needed, unitSeconds) * unitSeconds;
    while (bucketCount(from, to, bucketSeconds) > maxPoints) {
      bucketSeconds += unitSeconds;
    }
    return bucketSeconds;
  }

  private static long bucketCount(Instant from, Instant to, long bucketSeconds) {
    return Math.floorDiv(to.getEpochSecond(), bucketSeconds)
        - Math.floorDiv(from.getEpochSecond(), bucketSeconds)
        + 1L;
  }

  private static Instant ceilToMicros(Instant instant) {
    int subMicroNanos = instant.getNano() % 1_000;
    return subMicroNanos == 0 ? instant : instant.plusNanos(1_000 - subMicroNanos);
  }

  private static Instant floorToMicros(Instant instant) {
    int subMicroNanos = instant.getNano() % 1_000;
    return subMicroNanos == 0 ? instant : instant.minusNanos(subMicroNanos);
  }
}
