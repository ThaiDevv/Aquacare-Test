package com.aquacare.iotdevice.infrastructure;

import com.aquacare.iotdevice.IotProperties;
import com.aquacare.iotdevice.application.DeviceRuntimeService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/**
 * Quét định kỳ các thiết bị quá hạn heartbeat (mặc định 90 giây theo NFR-REL-003) để chuyển sang
 * Offline và phát sự kiện {@code DeviceOffline}.
 */
@Component
public class OfflineDetectionScheduler {

  private static final Logger LOG = LoggerFactory.getLogger(OfflineDetectionScheduler.class);

  private final DeviceRuntimeService deviceRuntimeService;
  private final IotProperties properties;

  public OfflineDetectionScheduler(
      DeviceRuntimeService deviceRuntimeService, IotProperties properties) {
    this.deviceRuntimeService = deviceRuntimeService;
    this.properties = properties;
  }

  @Scheduled(fixedDelayString = "${aquacare.heartbeat.offline-check-interval-ms:5000}")
  public void sweepExpiredDevices() {
    if (!properties.heartbeat().detectorEnabled()) {
      return;
    }
    try {
      deviceRuntimeService.detectAndMarkOfflineDevices();
    } catch (RuntimeException ex) {
      LOG.warn("Lỗi khi quét thiết bị quá hạn heartbeat; sẽ thử lại ở chu kỳ sau: {}",
          ex.getMessage());
    }
  }
}
