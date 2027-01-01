package com.aquacare.pondconfig.infrastructure;

import com.aquacare.pondconfig.domain.Pond;
import com.aquacare.pondconfig.domain.PondRepository;
import com.aquacare.pondconfig.domain.SensorChannelConfig;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicBoolean;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.AmqpException;
import org.springframework.amqp.core.AmqpAdmin;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

/**
 * Emits a one-time outbox backfill of thresholds and disabled sampling flags for ponds created
 * before OOP-43, only after {@code svc-iot-device} has declared its consumer queues.
 */
@Component
@ConditionalOnProperty(
    prefix = "aquacare.threshold-sync",
    name = "enabled",
    havingValue = "true",
    matchIfMissing = true)
public class ThresholdProjectionBackfill {

  public static final String SYNC_NAME = "iot_threshold_projection_v1";

  private static final Logger LOGGER = LoggerFactory.getLogger(ThresholdProjectionBackfill.class);
  private static final Comparator<SensorChannelConfig> SENSOR_ORDER =
      Comparator.comparing(SensorChannelConfig::getPondId)
          .thenComparingInt(s -> s.getChannelCode().ordinal());

  private final JdbcTemplate jdbc;
  private final TransactionTemplate transactionTemplate;
  private final AmqpAdmin amqpAdmin;
  private final PondRepository pondRepository;
  private final SensorChannelConfigRepository sensorConfigRepository;
  private final OutboxPublisher outboxPublisher;
  private final String thresholdQueue;
  private final String sensorMaskQueue;
  private final AtomicBoolean completed = new AtomicBoolean(false);
  private final AtomicBoolean waitingLogged = new AtomicBoolean(false);

  public ThresholdProjectionBackfill(
      JdbcTemplate jdbc,
      TransactionTemplate transactionTemplate,
      AmqpAdmin amqpAdmin,
      PondRepository pondRepository,
      SensorChannelConfigRepository sensorConfigRepository,
      OutboxPublisher outboxPublisher,
      @Value("${aquacare.threshold-sync.threshold-queue:svc-iot-device.pond.threshold.updated}")
          String thresholdQueue,
      @Value("${aquacare.threshold-sync.sensor-mask-queue:svc-iot-device.pond.sensor-mask.changed}")
          String sensorMaskQueue) {
    this.jdbc = jdbc;
    this.transactionTemplate = transactionTemplate;
    this.amqpAdmin = amqpAdmin;
    this.pondRepository = pondRepository;
    this.sensorConfigRepository = sensorConfigRepository;
    this.outboxPublisher = outboxPublisher;
    this.thresholdQueue = thresholdQueue;
    this.sensorMaskQueue = sensorMaskQueue;
  }

  @Scheduled(
      initialDelayString = "${aquacare.threshold-sync.initial-delay-ms:0}",
      fixedDelayString = "${aquacare.threshold-sync.poll-delay-ms:5000}")
  public void syncOnceIfPending() {
    if (completed.get()) {
      return;
    }
    try {
      if (isAlreadyCompleted()) {
        completed.set(true);
        return;
      }
      if (!consumerQueuesReady()) {
        return;
      }
      Boolean finished = transactionTemplate.execute(status -> runLockedBackfill());
      if (Boolean.TRUE.equals(finished)) {
        completed.set(true);
      }
    } catch (RuntimeException ex) {
      LOGGER.warn("Legacy threshold projection backfill attempt failed: {}", ex.getMessage());
    }
  }

  private boolean isAlreadyCompleted() {
    List<Boolean> done =
        jdbc.query(
            "SELECT completed_at IS NOT NULL FROM pond_config_schema.projection_sync_state"
                + " WHERE sync_name = ?",
            (rs, rowNum) -> rs.getBoolean(1),
            SYNC_NAME);
    return !done.isEmpty() && Boolean.TRUE.equals(done.getFirst());
  }

  private boolean consumerQueuesReady() {
    try {
      boolean hasThreshold = amqpAdmin.getQueueProperties(thresholdQueue) != null;
      boolean hasMask = amqpAdmin.getQueueProperties(sensorMaskQueue) != null;
      if (hasThreshold && hasMask) {
        waitingLogged.set(false);
        return true;
      }
      if (waitingLogged.compareAndSet(false, true)) {
        LOGGER.info(
            "Waiting for consumer queues ({}, {}) before backfilling legacy pond thresholds",
            thresholdQueue,
            sensorMaskQueue);
      }
      return false;
    } catch (AmqpException ex) {
      if (waitingLogged.compareAndSet(false, true)) {
        LOGGER.info(
            "RabbitMQ unavailable while checking consumer queues for legacy backfill: {}",
            ex.getMessage());
      }
      return false;
    }
  }

  private boolean runLockedBackfill() {
    List<String> locked =
        jdbc.query(
            "SELECT sync_name FROM pond_config_schema.projection_sync_state"
                + " WHERE sync_name = ? AND completed_at IS NULL FOR UPDATE SKIP LOCKED",
            (rs, rowNum) -> rs.getString(1),
            SYNC_NAME);
    if (locked.isEmpty()) {
      return isAlreadyCompleted();
    }

    Instant now = Instant.now();
    Map<UUID, String> macByPond = new HashMap<>();
    for (Pond pond : pondRepository.findAll()) {
      if (pond.getDeviceMac() != null) {
        macByPond.put(pond.getId(), pond.getDeviceMac());
      }
    }
    List<SensorChannelConfig> sensors =
        sensorConfigRepository.findAll().stream().sorted(SENSOR_ORDER).toList();
    int thresholdCount = 0;
    int disabledMaskCount = 0;
    for (SensorChannelConfig sensor : sensors) {
      Instant snapshotAt = sensor.getUpdatedAt().isAfter(now) ? now : sensor.getUpdatedAt();
      if (!sensor.isSamplingEnabled()) {
        String mac = macByPond.get(sensor.getPondId());
        if (mac != null) {
          outboxPublisher.appendSensorMaskSnapshot(
              sensor.getPondId(), mac, sensor.getChannelCode(), false, snapshotAt, now);
          disabledMaskCount++;
        } else {
          LOGGER.info(
              "Deferred SensorMaskChanged(false) backfill for unbound pondId={} channel={} until a"
                  + " device is bound",
              sensor.getPondId(),
              sensor.getChannelCode());
        }
      }
      outboxPublisher.appendThresholdSnapshot(
          sensor.getPondId(), sensor.getChannelCode(), sensor.getThreshold(), snapshotAt, now);
      thresholdCount++;
    }

    jdbc.update(
        "UPDATE pond_config_schema.projection_sync_state SET completed_at = ?"
            + " WHERE sync_name = ?",
        OffsetDateTime.ofInstant(now, ZoneOffset.UTC),
        SYNC_NAME);
    if (thresholdCount > 0 || disabledMaskCount > 0) {
      outboxPublisher.triggerRelayAfterCommit();
    }
    LOGGER.info(
        "Completed legacy backfill {}: queued {} ThresholdUpdated and {} disabled"
            + " SensorMaskChanged snapshot(s)",
        SYNC_NAME,
        thresholdCount,
        disabledMaskCount);
    return true;
  }
}
