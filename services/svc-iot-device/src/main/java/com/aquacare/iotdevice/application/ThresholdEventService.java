package com.aquacare.iotdevice.application;

import com.aquacare.iotdevice.domain.SensorMaskChangedEvent;
import com.aquacare.iotdevice.domain.ThresholdUpdatedEvent;
import com.aquacare.iotdevice.infrastructure.ProcessedEventRepository;
import com.aquacare.iotdevice.infrastructure.ThresholdProjectionRepository;
import java.time.Clock;
import java.time.Instant;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * Đồng bộ bản sao ngưỡng và trạng thái bật/tắt lấy mẫu từ {@code svc-pond-config} vào {@code
 * iot_device_schema.threshold_projection} với chống trùng lặp lũy đẳng theo {@code eventId}.
 */
@Service
public class ThresholdEventService {

  public static final String ROUTING_THRESHOLD_UPDATED = "pond.threshold.updated";
  public static final String ROUTING_SENSOR_MASK_CHANGED = "pond.sensor-mask.changed";

  private static final Logger LOG = LoggerFactory.getLogger(ThresholdEventService.class);

  private final ProcessedEventRepository processedEventRepository;
  private final ThresholdProjectionRepository projectionRepository;
  private final Clock clock;

  public ThresholdEventService(
      ProcessedEventRepository processedEventRepository,
      ThresholdProjectionRepository projectionRepository,
      Clock clock) {
    this.processedEventRepository = processedEventRepository;
    this.projectionRepository = projectionRepository;
    this.clock = clock;
  }

  @Transactional
  public void handleThresholdUpdated(ThresholdUpdatedEvent event) {
    Instant now = clock.instant();
    if (!processedEventRepository.markProcessedIfNew(
        event.eventId(), event.eventType(), ROUTING_THRESHOLD_UPDATED, now)) {
      LOG.info(
          "Bỏ sự kiện ThresholdUpdated trùng lặp eventId={} pondId={} channel={}",
          event.eventId(),
          event.pondId(),
          event.channel());
      return;
    }
    projectionRepository.upsertThreshold(
        event.pondId(),
        event.channel(),
        event.min(),
        event.max(),
        event.holdSeconds(),
        event.occurredAt(),
        now);
    LOG.info(
        "Đã cập nhật bản sao ngưỡng pondId={} channel={} min={} max={} holdSeconds={}",
        event.pondId(),
        event.channel(),
        event.min(),
        event.max(),
        event.holdSeconds());
  }

  @Transactional
  public void handleSensorMaskChanged(SensorMaskChangedEvent event) {
    Instant now = clock.instant();
    if (!processedEventRepository.markProcessedIfNew(
        event.eventId(), event.eventType(), ROUTING_SENSOR_MASK_CHANGED, now)) {
      LOG.info(
          "Bỏ sự kiện SensorMaskChanged trùng lặp eventId={} pondId={} channel={}",
          event.eventId(),
          event.pondId(),
          event.channel());
      return;
    }
    projectionRepository.upsertSampling(
        event.pondId(), event.channel(), event.samplingEnabled(), event.occurredAt(), now);
    LOG.info(
        "Đã cập nhật trạng thái lấy mẫu ngưỡng pondId={} channel={} samplingEnabled={}",
        event.pondId(),
        event.channel(),
        event.samplingEnabled());
  }
}
