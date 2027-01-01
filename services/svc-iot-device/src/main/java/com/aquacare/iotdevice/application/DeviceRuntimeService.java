package com.aquacare.iotdevice.application;

import com.aquacare.iotdevice.IotProperties;
import com.aquacare.iotdevice.domain.DeviceMac;
import com.aquacare.iotdevice.domain.DeviceRuntimeState;
import com.aquacare.iotdevice.domain.HeartbeatRecord;
import com.aquacare.iotdevice.domain.MaskSyncStatus;
import com.aquacare.iotdevice.domain.PondMacEvent;
import com.aquacare.iotdevice.infrastructure.DeviceOutboxPublisher;
import com.aquacare.iotdevice.infrastructure.DeviceRuntimeStateRepository;
import com.aquacare.iotdevice.infrastructure.ProcessedEventRepository;
import java.time.Clock;
import java.time.Instant;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

/**
 * Quản lý ánh xạ MAC sang ao, xử lý heartbeat và phát hiện thiết bị Offline quá 90 giây (FR-MON-001,
 * FR-DEV-002, NFR-REL-003, OOP-29).
 */
@Service
public class DeviceRuntimeService {

  public static final String ROUTING_MAC_BOUND = "pond.mac.bound";
  public static final String ROUTING_MAC_UNBOUND = "pond.mac.unbound";

  private static final Logger LOG = LoggerFactory.getLogger(DeviceRuntimeService.class);

  private final DeviceRuntimeStateRepository stateRepository;
  private final ProcessedEventRepository processedEventRepository;
  private final DeviceOutboxPublisher outboxPublisher;
  private final LiveTelemetryHub liveHub;
  private final DeviceCommandService deviceCommandService;
  private final IotProperties properties;
  private final Clock clock;

  public DeviceRuntimeService(
      DeviceRuntimeStateRepository stateRepository,
      ProcessedEventRepository processedEventRepository,
      DeviceOutboxPublisher outboxPublisher,
      LiveTelemetryHub liveHub,
      DeviceCommandService deviceCommandService,
      IotProperties properties,
      Clock clock) {
    this.stateRepository = stateRepository;
    this.processedEventRepository = processedEventRepository;
    this.outboxPublisher = outboxPublisher;
    this.liveHub = liveHub;
    this.deviceCommandService = deviceCommandService;
    this.properties = properties;
    this.clock = clock;
  }

  @Transactional(readOnly = true)
  public Optional<UUID> resolvePondId(String compactMac) {
    if (!DeviceMac.isValidCompactFormat(compactMac)) {
      return Optional.empty();
    }
    return stateRepository.findPondIdByMac(compactMac);
  }

  @Transactional
  public void handleMacBound(PondMacEvent event) {
    Instant now = clock.instant();
    if (!processedEventRepository.markProcessedIfNew(
        event.eventId(), event.eventType(), ROUTING_MAC_BOUND, now)) {
      LOG.info(
          "Bỏ sự kiện MacBound trùng lặp eventId={} pondId={} mac={}",
          event.eventId(),
          event.pondId(),
          event.deviceMac().colonSeparated());
      return;
    }

    String targetMac = event.deviceMac().compact();
    stateRepository.insertIfAbsent(targetMac, now);

    Optional<DeviceRuntimeState> currentPondHolder = stateRepository.findByPondId(event.pondId());
    DeviceRuntimeState target;
    DeviceRuntimeState otherHolder = null;

    if (currentPondHolder.isPresent()
        && !currentPondHolder.get().deviceMac().equals(targetMac)) {
      String otherMac = currentPondHolder.get().deviceMac();
      if (otherMac.compareTo(targetMac) < 0) {
        otherHolder = stateRepository.findByMacForUpdate(otherMac).orElse(null);
        target = stateRepository.findByMacForUpdate(targetMac).orElseThrow();
      } else {
        target = stateRepository.findByMacForUpdate(targetMac).orElseThrow();
        otherHolder = stateRepository.findByMacForUpdate(otherMac).orElse(null);
      }
      if (otherHolder != null && !event.pondId().equals(otherHolder.logicalPondId())) {
        otherHolder = null;
      }
    } else {
      target = stateRepository.findByMacForUpdate(targetMac).orElseThrow();
    }

    if (target.bindingUpdatedAt() != null
        && event.occurredAt().isBefore(target.bindingUpdatedAt())) {
      LOG.info(
          "Bỏ sự kiện MacBound cũ hơn trạng thái hiện tại eventId={} mac={}",
          event.eventId(),
          event.deviceMac().colonSeparated());
      return;
    }

    if (otherHolder != null) {
      if (otherHolder.bindingUpdatedAt() != null
          && event.occurredAt().isBefore(otherHolder.bindingUpdatedAt())) {
        LOG.info(
            "Bỏ sự kiện MacBound cũ hơn liên kết hiện tại của ao pondId={} eventId={}",
            event.pondId(),
            event.eventId());
        return;
      }
      stateRepository.updateBindingResettingMask(
          otherHolder.deviceMac(),
          null,
          event.occurredAt(),
          DeviceRuntimeState.DEFAULT_ADC_MASK,
          MaskSyncStatus.SYNCED,
          now);
      deviceCommandService.resetPendingCommandsForBindingChangeTx(otherHolder.deviceMac(), now);
      deviceCommandService.discardObsoletePendingMasksOnUnboundTx(
          otherHolder.deviceMac(), event.pondId(), event.occurredAt(), now);
    }

    UUID previousPondId = target.logicalPondId();
    if (event.pondId().equals(previousPondId)) {
      DeviceRuntimeState current = target;
      if (target.bindingUpdatedAt() == null
          || event.occurredAt().isAfter(target.bindingUpdatedAt())) {
        current =
            stateRepository.updateBinding(targetMac, event.pondId(), event.occurredAt(), now);
      }
      DeviceRuntimeState synced = deviceCommandService.applyPendingMasksOnMacBoundTx(current, now);
      if (synced.maskSyncStatus() == MaskSyncStatus.PENDING_SYNC) {
        publishStatusAfterCommit(event.pondId(), DeviceStatusSnapshot.from(synced));
        if (synced.online()) {
          dispatchPendingMaskAfterCommit(targetMac);
        }
      }
      return;
    }

    // Khi gắn MAC sang ao mới, reset desired_adc_mask về mặc định 15 (đủ 4 kênh bật) và xóa
    // mask_updated_at của ao cũ. Nếu mặt nạ vật lý active_adc_mask hiện khác 15 (do ao cũ từng tắt
    // kênh), đặt PENDING_SYNC để tự gửi SET_MASK(15) bật lại đủ kênh cho ao mới (FR-POND-003).
    MaskSyncStatus initialMaskSyncStatus =
        target.activeAdcMask() == DeviceRuntimeState.DEFAULT_ADC_MASK
            ? MaskSyncStatus.SYNCED
            : MaskSyncStatus.PENDING_SYNC;
    DeviceRuntimeState updated =
        stateRepository.updateBindingResettingMask(
            targetMac,
            event.pondId(),
            event.occurredAt(),
            DeviceRuntimeState.DEFAULT_ADC_MASK,
            initialMaskSyncStatus,
            now);
    deviceCommandService.resetPendingCommandsForBindingChangeTx(targetMac, now);
    updated = deviceCommandService.applyPendingMasksOnMacBoundTx(updated, now);

    if (previousPondId != null) {
      publishStatusAfterCommit(previousPondId, DeviceStatusSnapshot.unbound(previousPondId, now));
    }
    publishStatusAfterCommit(event.pondId(), DeviceStatusSnapshot.from(updated));
    if (updated.online() && updated.maskSyncStatus() == MaskSyncStatus.PENDING_SYNC) {
      dispatchPendingMaskAfterCommit(targetMac);
    }
    LOG.info(
        "Đã cập nhật ánh xạ MAC {} -> pondId={} (eventId={})",
        event.deviceMac().colonSeparated(),
        event.pondId(),
        event.eventId());
  }

  @Transactional
  public void handleMacUnbound(PondMacEvent event) {
    Instant now = clock.instant();
    if (!processedEventRepository.markProcessedIfNew(
        event.eventId(), event.eventType(), ROUTING_MAC_UNBOUND, now)) {
      LOG.info(
          "Bỏ sự kiện MacUnbound trùng lặp eventId={} pondId={} mac={}",
          event.eventId(),
          event.pondId(),
          event.deviceMac().colonSeparated());
      return;
    }

    String targetMac = event.deviceMac().compact();
    stateRepository.insertIfAbsent(targetMac, now);
    DeviceRuntimeState existing = stateRepository.findByMacForUpdate(targetMac).orElseThrow();

    if (existing.bindingUpdatedAt() != null
        && event.occurredAt().isBefore(existing.bindingUpdatedAt())) {
      LOG.info(
          "Bỏ sự kiện MacUnbound cũ hơn trạng thái hiện tại eventId={} mac={}",
          event.eventId(),
          event.deviceMac().colonSeparated());
      return;
    }

    if (existing.logicalPondId() == null) {
      if (existing.bindingUpdatedAt() == null
          || event.occurredAt().isAfter(existing.bindingUpdatedAt())) {
        stateRepository.updateBinding(targetMac, null, event.occurredAt(), now);
        deviceCommandService.discardObsoletePendingMasksOnUnboundTx(
            targetMac, event.pondId(), event.occurredAt(), now);
        LOG.info(
            "Ghi nhận mốc gỡ ánh xạ MacUnbound cho MAC {} (chưa gắn ao) tại occurredAt={}"
                + " (eventId={})",
            event.deviceMac().colonSeparated(),
            event.occurredAt(),
            event.eventId());
      }
      return;
    }

    if (!event.pondId().equals(existing.logicalPondId())) {
      LOG.info(
          "Bỏ sự kiện MacUnbound vì cặp (pondId={}, mac={}) không khớp ao hiện tại ({})",
          event.pondId(),
          event.deviceMac().colonSeparated(),
          existing.logicalPondId());
      return;
    }

    deviceCommandService.preserveNewerChannelMasksBeforeUnbindTx(
        existing, event.pondId(), event.occurredAt(), now);
    stateRepository.updateBindingResettingMask(
        targetMac,
        null,
        event.occurredAt(),
        DeviceRuntimeState.DEFAULT_ADC_MASK,
        MaskSyncStatus.SYNCED,
        now);
    deviceCommandService.resetPendingCommandsForBindingChangeTx(targetMac, now);
    deviceCommandService.discardObsoletePendingMasksOnUnboundTx(
        targetMac, event.pondId(), event.occurredAt(), now);
    publishStatusAfterCommit(event.pondId(), DeviceStatusSnapshot.unbound(event.pondId(), now));
    LOG.info(
        "Đã gỡ ánh xạ MAC {} khỏi pondId={} (eventId={})",
        event.deviceMac().colonSeparated(),
        event.pondId(),
        event.eventId());
  }

  @Transactional
  public DeviceRuntimeState recordHeartbeat(String compactMac, HeartbeatRecord heartbeat) {
    return recordHeartbeat(compactMac, heartbeat, clock.instant());
  }

  @Transactional
  public DeviceRuntimeState recordHeartbeat(
      String compactMac, HeartbeatRecord heartbeat, Instant receivedAt) {
    DeviceMac mac = DeviceMac.parseCompactFormat(compactMac);
    stateRepository.insertIfAbsent(mac.compact(), receivedAt);
    DeviceRuntimeState existing = stateRepository.findByMacForUpdate(mac.compact()).orElseThrow();

    if (existing.isStaleHeartbeat(heartbeat, receivedAt, properties.heartbeat().rebootTolerance())) {
      LOG.warn(
          "Bỏ heartbeat đến trễ/đảo thứ tự cho MAC {}: incomingUptime={} lastUptime={}"
              + " receivedAt={} lastHeartbeatAt={}",
          mac.colonSeparated(),
          heartbeat.uptimeSec(),
          existing.lastUptimeSec(),
          receivedAt,
          existing.lastHeartbeatAt());
      return existing;
    }

    boolean transitionedOnline = !existing.online();
    Instant statusChangedAt =
        transitionedOnline || existing.statusChangedAt() == null
            ? receivedAt
            : existing.statusChangedAt();
    Integer effectiveRssi = heartbeat.rssi() != null ? heartbeat.rssi() : existing.lastRssi();

    DeviceRuntimeState updated =
        stateRepository.updateHeartbeat(
            mac.compact(),
            heartbeat.fwVersion(),
            heartbeat.uptimeSec(),
            effectiveRssi,
            heartbeat.relayBitmap(),
            heartbeat.adcMask(),
            receivedAt,
            statusChangedAt);

    if (transitionedOnline) {
      LOG.info(
          "Thiết bị {} chuyển sang ONLINE (pondId={}, fwVersion={})",
          mac.colonSeparated(),
          updated.logicalPondId(),
          updated.currentFwVersion());
    }
    if (updated.logicalPondId() != null) {
      publishStatusAfterCommit(updated.logicalPondId(), DeviceStatusSnapshot.from(updated));
      if (updated.maskSyncStatus() == MaskSyncStatus.PENDING_SYNC) {
        dispatchPendingMaskAfterCommit(mac.compact());
      }
    }
    return updated;
  }

  @Transactional
  public List<DeviceRuntimeState> detectAndMarkOfflineDevices() {
    return detectAndMarkOfflineDevices(clock.instant());
  }

  @Transactional
  public List<DeviceRuntimeState> detectAndMarkOfflineDevices(Instant now) {
    Instant cutoff = now.minus(properties.heartbeat().offlineTimeout());
    List<DeviceRuntimeState> newlyOffline = stateRepository.markExpiredDevicesOffline(cutoff, now);
    for (DeviceRuntimeState state : newlyOffline) {
      outboxPublisher.appendDeviceOffline(state, now);
      if (state.logicalPondId() != null) {
        publishStatusAfterCommit(state.logicalPondId(), DeviceStatusSnapshot.from(state));
      }
      LOG.warn(
          "Thiết bị {} chuyển sang OFFLINE do quá {} giây không nhận heartbeat (pondId={},"
              + " lastHeartbeatAt={})",
          state.colonMac(),
          properties.heartbeat().offlineTimeoutSeconds(),
          state.logicalPondId(),
          state.lastHeartbeatAt());
    }
    return newlyOffline;
  }

  @Transactional(readOnly = true)
  public DeviceStatusSnapshot getStatusByPondId(UUID pondId) {
    Objects.requireNonNull(pondId, "pondId must not be null");
    return stateRepository
        .findByPondId(pondId)
        .map(DeviceStatusSnapshot::from)
        .orElseGet(() -> DeviceStatusSnapshot.unbound(pondId, clock.instant()));
  }

  private void publishStatusAfterCommit(UUID pondId, DeviceStatusSnapshot snapshot) {
    if (TransactionSynchronizationManager.isSynchronizationActive()) {
      TransactionSynchronizationManager.registerSynchronization(
          new TransactionSynchronization() {
            @Override
            public void afterCommit() {
              liveHub.publishDeviceStatus(pondId, snapshot);
            }
          });
    } else {
      liveHub.publishDeviceStatus(pondId, snapshot);
    }
  }

  private void dispatchPendingMaskAfterCommit(String compactMac) {
    if (TransactionSynchronizationManager.isSynchronizationActive()) {
      TransactionSynchronizationManager.registerSynchronization(
          new TransactionSynchronization() {
            @Override
            public void afterCommit() {
              deviceCommandService.dispatchPendingMaskIfNeeded(compactMac);
            }
          });
    } else {
      deviceCommandService.dispatchPendingMaskIfNeeded(compactMac);
    }
  }
}
