package com.aquacare.iotdevice.application;

import com.aquacare.iotdevice.IotProperties;
import com.aquacare.iotdevice.domain.SensorChannel;
import com.aquacare.iotdevice.domain.ThresholdProjection;
import com.aquacare.iotdevice.domain.ThresholdProjection.BreachState;
import com.aquacare.iotdevice.infrastructure.DeviceOutboxPublisher;
import com.aquacare.iotdevice.infrastructure.ThresholdProjectionRepository;
import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

/**
 * Đánh giá số đo với bản sao ngưỡng trong {@code threshold_projection} theo chống dao động đối xứng
 * hai chiều ({@code hold_seconds}) và ghi {@code ThresholdBreached} / {@code ThresholdRecovered}
 * vào outbox trong cùng giao dịch lưu telemetry (FR-MON-002, OOP-43).
 */
@Service
public class ThresholdEvaluator {

  private static final Logger LOG = LoggerFactory.getLogger(ThresholdEvaluator.class);

  private final ThresholdProjectionRepository repository;
  private final DeviceOutboxPublisher outboxPublisher;
  private final IotProperties properties;
  private final Clock clock;

  public ThresholdEvaluator(
      ThresholdProjectionRepository repository,
      DeviceOutboxPublisher outboxPublisher,
      IotProperties properties,
      Clock clock) {
    this.repository = repository;
    this.outboxPublisher = outboxPublisher;
    this.properties = properties;
    this.clock = clock;
  }

  /**
   * Phải được gọi trong giao dịch hiện hành của {@link TelemetryIngestor}. Duyệt kênh theo thứ tự
   * enum cố định để tránh deadlock khi khóa dòng {@code FOR UPDATE}.
   */
  public void evaluate(UUID pondId, Map<SensorChannel, Double> readings, Instant recordedAt) {
    if (readings.isEmpty()) {
      return;
    }
    Instant now = clock.instant();
    Duration maxFutureSkew = properties.threshold().maxFutureSkew();
    for (SensorChannel channel : SensorChannel.values()) {
      Double value = readings.get(channel);
      if (value == null) {
        continue;
      }
      Optional<ThresholdProjection> maybeProjection = repository.findForUpdate(pondId, channel);
      if (maybeProjection.isEmpty()) {
        continue;
      }
      ThresholdProjection projection = maybeProjection.get();
      EvaluationResult result =
          evaluateTransition(projection, value, recordedAt, now, maxFutureSkew);
      if (result.skipReason() == SkipReason.FUTURE_TIMESTAMP) {
        LOG.warn(
            "Bỏ đánh giá ngưỡng cho pondId={} channel={}: recordedAt={} vượt quá giờ máy chủ"
                + " ({}) + {}s",
            pondId,
            channel,
            recordedAt,
            now,
            maxFutureSkew.toSeconds());
      } else if (result.skipReason() == SkipReason.STALE_SAMPLE) {
        LOG.warn(
            "Bỏ đánh giá ngưỡng cho pondId={} channel={}: mẫu đến trễ recordedAt={} <"
                + " lastEvaluatedAt={}",
            pondId,
            channel,
            recordedAt,
            projection.lastEvaluatedAt());
      } else if (result.recoveredFromFuture()) {
        LOG.warn(
            "Tự phục hồi mốc lastEvaluatedAt tương lai cho pondId={} channel={}: stored={} ->"
                + " evaluating recordedAt={}",
            pondId,
            channel,
            projection.lastEvaluatedAt(),
            result.evaluatedAt());
      }
      if (!result.updated()) {
        continue;
      }
      repository.updateEvaluationState(
          pondId,
          channel,
          result.nextState(),
          result.nextPendingSince(),
          result.evaluatedAt(),
          now);
      if (result.transition() == Transition.BREACHED) {
        outboxPublisher.appendThresholdBreached(
            pondId,
            channel,
            value,
            projection.minThreshold(),
            projection.maxThreshold(),
            now);
      } else if (result.transition() == Transition.RECOVERED) {
        outboxPublisher.appendThresholdRecovered(pondId, channel, value, now);
      }
    }
  }

  /** Tính chuyển trạng thái thuần để tái dùng và kiểm chứng độc lập với CSDL. */
  static EvaluationResult evaluateTransition(
      ThresholdProjection projection,
      double value,
      Instant recordedAt,
      Instant now,
      Duration maxFutureSkew) {
    if (!projection.canEvaluate()) {
      return EvaluationResult.ignored(SkipReason.CANNOT_EVALUATE);
    }
    // Khớp độ chính xác micro giây của TIMESTAMPTZ trong PostgreSQL khi so sánh mốc thời gian.
    Instant at = recordedAt.truncatedTo(ChronoUnit.MICROS);
    Instant maxAllowed = now.truncatedTo(ChronoUnit.MICROS).plus(maxFutureSkew);
    if (at.isAfter(maxAllowed)) {
      return EvaluationResult.ignored(SkipReason.FUTURE_TIMESTAMP);
    }

    Instant storedLast = projection.lastEvaluatedAt();
    boolean futurePoisoned = storedLast != null && storedLast.isAfter(maxAllowed);
    if (!futurePoisoned && storedLast != null && at.isBefore(storedLast)) {
      return EvaluationResult.ignored(SkipReason.STALE_SAMPLE);
    }

    boolean outOfRange = value < projection.minThreshold() || value > projection.maxThreshold();
    boolean currentlyBreached = projection.breachState() == BreachState.BREACHED;
    if (outOfRange == currentlyBreached) {
      return new EvaluationResult(
          true, projection.breachState(), null, at, Transition.NONE, SkipReason.NONE,
          futurePoisoned);
    }

    Instant storedPending = projection.pendingSince();
    boolean validPending =
        !futurePoisoned && storedPending != null && !storedPending.isAfter(maxAllowed);
    Instant pendingSince = validPending ? storedPending : at;
    Instant triggerAt = pendingSince.plusSeconds(projection.holdSeconds());
    if (at.isBefore(triggerAt)) {
      return new EvaluationResult(
          true, projection.breachState(), pendingSince, at, Transition.NONE, SkipReason.NONE,
          futurePoisoned);
    }
    return outOfRange
        ? new EvaluationResult(
            true, BreachState.BREACHED, null, at, Transition.BREACHED, SkipReason.NONE,
            futurePoisoned)
        : new EvaluationResult(
            true, BreachState.NORMAL, null, at, Transition.RECOVERED, SkipReason.NONE,
            futurePoisoned);
  }

  enum Transition {
    NONE,
    BREACHED,
    RECOVERED
  }

  enum SkipReason {
    NONE,
    CANNOT_EVALUATE,
    FUTURE_TIMESTAMP,
    STALE_SAMPLE
  }

  record EvaluationResult(
      boolean updated,
      BreachState nextState,
      Instant nextPendingSince,
      Instant evaluatedAt,
      Transition transition,
      SkipReason skipReason,
      boolean recoveredFromFuture) {

    static EvaluationResult ignored(SkipReason reason) {
      return new EvaluationResult(
          false, BreachState.NORMAL, null, null, Transition.NONE, reason, false);
    }
  }
}
