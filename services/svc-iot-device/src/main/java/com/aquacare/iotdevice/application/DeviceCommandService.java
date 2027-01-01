package com.aquacare.iotdevice.application;

import com.aquacare.common.web.CorrelationIdContext;
import com.aquacare.iotdevice.IotProperties;
import com.aquacare.iotdevice.domain.AckPayload;
import com.aquacare.iotdevice.domain.CommandStatus;
import com.aquacare.iotdevice.domain.DeviceCommand;
import com.aquacare.iotdevice.domain.DeviceCommandType;
import com.aquacare.iotdevice.domain.DeviceMac;
import com.aquacare.iotdevice.domain.DeviceRuntimeState;
import com.aquacare.iotdevice.domain.MaskSyncStatus;
import com.aquacare.iotdevice.domain.RelayCode;
import com.aquacare.iotdevice.domain.SensorChannel;
import com.aquacare.iotdevice.domain.SensorMaskChangedEvent;
import com.aquacare.iotdevice.infrastructure.DeviceCommandRepository;
import com.aquacare.iotdevice.infrastructure.DeviceOutboxPublisher;
import com.aquacare.iotdevice.infrastructure.DeviceRuntimeStateRepository;
import com.aquacare.iotdevice.infrastructure.MqttCommandPublisher;
import java.time.Clock;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

/**
 * Điều phối lệnh rơ-le thủ công ({@code RELAY}), chuyển đổi {@code SensorMaskChanged} sang lệnh
 * {@code SET_MASK} (Pending Sync khi offline), theo dõi ACK từ bo mạch và hoàn trả trạng thái xác
 * nhận gần nhất sau timeout 3 giây (SRS FR-DEV-001, FR-POND-003, NFR-PERF-001, OOP-41).
 */
@Service
public class DeviceCommandService {

  public static final String TIMEOUT_DETAIL = "Thiết bị không phản hồi lệnh";
  private static final String MQTT_PUBLISH_ERROR_DETAIL =
      "Không thể gửi lệnh xuống broker MQTT";

  private static final Logger LOG = LoggerFactory.getLogger(DeviceCommandService.class);

  private final DeviceRuntimeStateRepository stateRepository;
  private final DeviceCommandRepository commandRepository;
  private final DeviceOutboxPublisher outboxPublisher;
  private final MqttCommandPublisher mqttCommandPublisher;
  private final LiveTelemetryHub liveHub;
  private final IotProperties properties;
  private final TransactionTemplate transactionTemplate;
  private final Clock clock;

  public DeviceCommandService(
      DeviceRuntimeStateRepository stateRepository,
      DeviceCommandRepository commandRepository,
      DeviceOutboxPublisher outboxPublisher,
      MqttCommandPublisher mqttCommandPublisher,
      LiveTelemetryHub liveHub,
      IotProperties properties,
      TransactionTemplate transactionTemplate,
      Clock clock) {
    this.stateRepository = stateRepository;
    this.commandRepository = commandRepository;
    this.outboxPublisher = outboxPublisher;
    this.mqttCommandPublisher = mqttCommandPublisher;
    this.liveHub = liveHub;
    this.properties = properties;
    this.transactionTemplate = transactionTemplate;
    this.clock = clock;
  }

  public record RelayDispatchResult(
      DeviceCommand command, DeviceRuntimeState runtimeState, boolean replayed) {}

  private record MaskDispatchPlan(
      DeviceCommand command, DeviceRuntimeState runtimeState, boolean shouldPublish) {}

  private record AckOutcome(
      DeviceCommand command,
      DeviceRuntimeState runtimeState,
      boolean broadcastCommandResult,
      CommandStatus lateAckStatus) {}

  /**
   * Gửi lệnh bật/tắt rơ-le thủ công ({@code PUMP}/{@code AERATOR}). Lưu lệnh {@code PENDING} và
   * commit CSDL trước khi publish MQTT QoS 1 để tránh race condition khi bo phản hồi ACK ngay lập
   * tức.
   */
  public RelayDispatchResult sendRelayCommand(
      UUID pondId, RelayCode relay, boolean desiredOn, UUID idempotencyKey, UUID actorUserId) {
    RelayDispatchResult prepared =
        transactionTemplate.execute(
            status -> prepareRelayCommandTx(pondId, relay, desiredOn, idempotencyKey, actorUserId));
    if (prepared == null) {
      throw new IllegalStateException("Không khởi tạo được lệnh rơ-le");
    }
    if (prepared.replayed()) {
      return prepared;
    }

    DeviceCommand command = prepared.command();
    try {
      mqttCommandPublisher.publishRelayCommand(
          command.deviceMac(), command.commandId(), relay, desiredOn);
    } catch (RuntimeException ex) {
      LOG.error(
          "Không thể gửi lệnh RELAY commandId={} tới MAC {}: {}",
          command.commandId(),
          command.colonMac(),
          ex.getMessage());
      markCommandPublishFailed(command.commandId());
      throw new DeviceCommandException(
          HttpStatus.SERVICE_UNAVAILABLE,
          "MQTT_UNAVAILABLE",
          "Không thể gửi lệnh tới thiết bị lúc này. Vui lòng thử lại.");
    }

    liveHub.publishCommandResult(
        pondId, CommandResultEvent.from(command, prepared.runtimeState(), command.createdAt()));
    return prepared;
  }

  private RelayDispatchResult prepareRelayCommandTx(
      UUID pondId, RelayCode relay, boolean desiredOn, UUID idempotencyKey, UUID actorUserId) {
    DeviceRuntimeState state =
        stateRepository
            .findByPondIdForUpdate(pondId)
            .orElseThrow(
                () ->
                    new DeviceCommandException(
                        HttpStatus.CONFLICT,
                        "NO_BOUND_DEVICE",
                        "Ao chưa gắn bo mạch, không thể điều khiển rơ-le."));

    if (idempotencyKey != null) {
      Optional<DeviceCommand> existing =
          commandRepository.findByRelayIdempotencyKey(pondId, relay, idempotencyKey);
      if (existing.isPresent()) {
        DeviceCommand prev = existing.get();
        if (!Boolean.valueOf(desiredOn).equals(prev.desiredOn())) {
          throw new DeviceCommandException(
              HttpStatus.CONFLICT,
              "IDEMPOTENCY_KEY_REUSED",
              "Idempotency-Key đã được dùng cho trạng thái rơ-le khác.");
        }
        return new RelayDispatchResult(prev, state, true);
      }
    }

    if (!state.online()) {
      throw new DeviceCommandException(
          HttpStatus.CONFLICT,
          "DEVICE_OFFLINE",
          "Thiết bị đang ngoại tuyến, không thể điều khiển rơ-le.");
    }

    Instant now = clock.instant();
    commandRepository.supersedePendingRelayCommands(state.deviceMac(), relay, now);

    String commandId = UUID.randomUUID().toString();
    String correlationId = CorrelationIdContext.current().orElse(commandId);
    Instant expiresAt = now.plus(properties.command().ackTimeout());
    DeviceCommand command =
        new DeviceCommand(
            commandId,
            state.deviceMac(),
            pondId,
            DeviceCommandType.RELAY,
            relay,
            desiredOn,
            null,
            CommandStatus.PENDING,
            null,
            idempotencyKey,
            actorUserId,
            correlationId,
            now,
            expiresAt,
            null);
    try {
      commandRepository.insert(command);
    } catch (DataIntegrityViolationException ex) {
      if (idempotencyKey != null) {
        Optional<DeviceCommand> existing =
            commandRepository.findByRelayIdempotencyKey(pondId, relay, idempotencyKey);
        if (existing.isPresent()) {
          DeviceCommand prev = existing.get();
          if (!Boolean.valueOf(desiredOn).equals(prev.desiredOn())) {
            throw new DeviceCommandException(
                HttpStatus.CONFLICT,
                "IDEMPOTENCY_KEY_REUSED",
                "Idempotency-Key đã được dùng cho trạng thái rơ-le khác.");
          }
          return new RelayDispatchResult(prev, state, true);
        }
      }
      throw ex;
    }
    return new RelayDispatchResult(command, state, false);
  }

  /**
   * Nhận sự kiện {@code SensorMaskChanged} từ {@code svc-pond-config}, cập nhật mặt nạ mong muốn
   * sang {@code PENDING_SYNC}, gửi ngay {@code SET_MASK} nếu bo online hoặc giữ lại chờ bo online.
   *
   * <p>Chỉ ghi dấu {@code command_processed_events} sau khi đã xác nhận trạng thái MAC khớp {@code
   * pondId} và đã áp dụng; nếu sự kiện tới trước {@code MacBound}, lưu bền vững vào {@code
   * pending_mask_events} để {@link #applyPendingMasksOnMacBoundTx} xả ngay khi {@code MacBound}
   * tới mà không bị rơi vào DLQ.
   */
  public void handleSensorMaskChanged(SensorMaskChangedEvent event) {
    MaskDispatchPlan plan =
        transactionTemplate.execute(status -> prepareSensorMaskChangeTx(event));
    if (plan == null) {
      return;
    }
    executeMaskDispatchPlan(plan);
  }

  private MaskDispatchPlan prepareSensorMaskChangeTx(SensorMaskChangedEvent event) {
    if (commandRepository.isMaskEventProcessed(event.eventId())) {
      LOG.info("Bỏ sự kiện SensorMaskChanged trùng lặp eventId={}", event.eventId());
      return null;
    }

    Instant now = clock.instant();
    String compactMac = event.deviceMac().compact();
    // Tạo dòng trạng thái (nếu chưa có) và khóa FOR UPDATE để tuần tự hóa tuyệt đối với
    // handleMacBound/handleMacUnbound, tránh race condition mất sự kiện chờ.
    stateRepository.insertIfAbsent(compactMac, now);
    DeviceRuntimeState state = stateRepository.findByMacForUpdate(compactMac).orElseThrow();

    if (!event.pondId().equals(state.logicalPondId())) {
      boolean definitivelyObsolete =
          state.bindingUpdatedAt() != null
              && (state.logicalPondId() != null
                  ? !event.occurredAt().isAfter(state.bindingUpdatedAt())
                  : event.occurredAt().isBefore(state.bindingUpdatedAt()));
      if (definitivelyObsolete) {
        commandRepository.markMaskEventProcessedIfNew(event.eventId(), event.eventType(), now);
        commandRepository.deletePendingMaskEvent(event.eventId());
        LOG.info(
            "Bỏ SensorMaskChanged cũ eventId={} vì MAC {} đã đổi/gỡ liên kết tại {} (không còn"
                + " gắn pondId={})",
            event.eventId(),
            event.deviceMac().colonSeparated(),
            state.bindingUpdatedAt(),
            event.pondId());
        return null;
      }
      commandRepository.savePendingMaskEvent(event, now);
      LOG.info(
          "Lưu chờ SensorMaskChanged eventId={} cho MAC {} (pondId={}, channel={},"
              + " samplingEnabled={}) vào pending_mask_events vì MacBound chưa tới",
          event.eventId(),
          event.deviceMac().colonSeparated(),
          event.pondId(),
          event.channel(),
          event.samplingEnabled());
      return null;
    }

    Instant occurredAt = event.occurredAt().truncatedTo(ChronoUnit.MICROS);
    Instant channelMaskUpdatedAt = state.channelMaskUpdatedAt(event.channel());
    if (channelMaskUpdatedAt != null && occurredAt.isBefore(channelMaskUpdatedAt)) {
      commandRepository.markMaskEventProcessedIfNew(event.eventId(), event.eventType(), now);
      commandRepository.deletePendingMaskEvent(event.eventId());
      LOG.info(
          "Bỏ SensorMaskChanged cũ hơn mốc hiện tại của kênh {} eventId={} mac={}",
          event.channel(),
          event.eventId(),
          event.deviceMac().colonSeparated());
      return null;
    }

    int nextMask =
        DeviceRuntimeState.applyChannelBit(
            state.desiredAdcMask(), event.channel(), event.samplingEnabled());
    DeviceRuntimeState updated =
        stateRepository.updateDesiredMask(
            compactMac,
            event.channel(),
            nextMask,
            MaskSyncStatus.PENDING_SYNC,
            occurredAt,
            now);

    if (!updated.online()) {
      commandRepository.markMaskEventProcessedIfNew(event.eventId(), event.eventType(), now);
      commandRepository.deletePendingMaskEvent(event.eventId());
      LOG.info(
          "Bo {} đang offline: giữ SET_MASK (desiredAdcMask={}) ở trạng thái PENDING_SYNC",
          updated.colonMac(),
          nextMask);
      return new MaskDispatchPlan(null, updated, false);
    }

    commandRepository.supersedePendingMaskCommands(compactMac, now);
    String commandId = UUID.randomUUID().toString();
    DeviceCommand command =
        new DeviceCommand(
            commandId,
            compactMac,
            event.pondId(),
            DeviceCommandType.SET_MASK,
            null,
            null,
            nextMask,
            CommandStatus.PENDING,
            null,
            null,
            null,
            event.correlationId(),
            now,
            now.plus(properties.command().ackTimeout()),
            null);
    commandRepository.insert(command);
    commandRepository.markMaskEventProcessedIfNew(event.eventId(), event.eventType(), now);
    commandRepository.deletePendingMaskEvent(event.eventId());
    return new MaskDispatchPlan(command, updated, true);
  }

  /**
   * Hủy (chuyển sang {@code SUPERSEDED}) mọi lệnh {@code PENDING} cũ của MAC khi bo bị gỡ hoặc đổi
   * sang ao khác để ACK trễ của ao cũ không ghi đè trạng thái ao mới.
   */
  public void resetPendingCommandsForBindingChangeTx(String compactMac, Instant now) {
    commandRepository.supersedeAllPendingCommands(compactMac, now);
  }

  /**
   * Xả toàn bộ {@code pending_mask_events} khớp {@code (device_mac, pond_id)} trong cùng giao dịch
   * {@code handleMacBound}, đồng thời loại bỏ các sự kiện chờ đã lỗi thời của ao cũ.
   */
  public DeviceRuntimeState applyPendingMasksOnMacBoundTx(
      DeviceRuntimeState boundState, Instant now) {
    String compactMac = boundState.deviceMac();
    UUID pondId = boundState.logicalPondId();
    if (pondId == null) {
      return boundState;
    }

    if (boundState.bindingUpdatedAt() != null) {
      List<SensorMaskChangedEvent> obsolete =
          commandRepository.findObsoletePendingMaskEventsForOtherPondsForUpdate(
              compactMac, pondId, boundState.bindingUpdatedAt());
      for (SensorMaskChangedEvent stale : obsolete) {
        commandRepository.markMaskEventProcessedIfNew(stale.eventId(), stale.eventType(), now);
        commandRepository.deletePendingMaskEvent(stale.eventId());
      }
    }

    List<SensorMaskChangedEvent> pending =
        commandRepository.findPendingMaskEventsForUpdate(compactMac, pondId);
    if (pending.isEmpty()) {
      return boundState;
    }

    DeviceRuntimeState current = boundState;
    int appliedCount = 0;
    for (SensorMaskChangedEvent evt : pending) {
      if (commandRepository.isMaskEventProcessed(evt.eventId())) {
        commandRepository.deletePendingMaskEvent(evt.eventId());
        continue;
      }
      Instant evtOccurredAt = evt.occurredAt().truncatedTo(ChronoUnit.MICROS);
      Instant channelUpdatedAt = current.channelMaskUpdatedAt(evt.channel());
      if (channelUpdatedAt != null && evtOccurredAt.isBefore(channelUpdatedAt)) {
        commandRepository.markMaskEventProcessedIfNew(evt.eventId(), evt.eventType(), now);
        commandRepository.deletePendingMaskEvent(evt.eventId());
        continue;
      }
      int nextMask =
          DeviceRuntimeState.applyChannelBit(
              current.desiredAdcMask(), evt.channel(), evt.samplingEnabled());
      current =
          stateRepository.updateDesiredMask(
              compactMac,
              evt.channel(),
              nextMask,
              MaskSyncStatus.PENDING_SYNC,
              evtOccurredAt,
              now);
      commandRepository.markMaskEventProcessedIfNew(evt.eventId(), evt.eventType(), now);
      commandRepository.deletePendingMaskEvent(evt.eventId());
      appliedCount++;
    }

    if (appliedCount > 0) {
      LOG.info(
          "Đã áp dụng {} sự kiện SensorMaskChanged chờ sẵn cho MAC {} (pondId={},"
              + " desiredAdcMask={}, maskSyncStatus={})",
          appliedCount,
          current.colonMac(),
          pondId,
          current.desiredAdcMask(),
          current.maskSyncStatus());
    }
    return current;
  }

  /**
   * Bảo toàn các trạng thái mặt nạ kênh mới hơn thời điểm {@code unboundAt} vào {@code
   * pending_mask_events} trước khi {@code handleMacUnbound} đặt lại mặt nạ về 15 (xử lý trường hợp
   * {@code SensorMaskChanged} của lần gắn mới đến trước {@code MacUnbound} của lần gỡ cũ trên ba
   * queue riêng).
   */
  public void preserveNewerChannelMasksBeforeUnbindTx(
      DeviceRuntimeState state, UUID pondId, Instant unboundAt, Instant now) {
    DeviceMac mac = DeviceMac.parseCompactFormat(state.deviceMac());
    for (SensorChannel channel : SensorChannel.values()) {
      Instant channelUpdatedAt = state.channelMaskUpdatedAt(channel);
      if (channelUpdatedAt != null && channelUpdatedAt.isAfter(unboundAt)) {
        UUID syntheticId = UUID.randomUUID();
        SensorMaskChangedEvent preserved =
            new SensorMaskChangedEvent(
                syntheticId,
                SensorMaskChangedEvent.EVENT_TYPE,
                channelUpdatedAt.truncatedTo(ChronoUnit.MICROS),
                CorrelationIdContext.current().orElse(syntheticId.toString()),
                pondId,
                mac,
                channel,
                state.isChannelDesiredEnabled(channel));
        commandRepository.savePendingMaskEvent(preserved, now);
        LOG.info(
            "Bảo toàn mặt nạ kênh {} (samplingEnabled={}, occurredAt={}) mới hơn MacUnbound ({})"
                + " cho MAC {} vào pending_mask_events",
            channel,
            preserved.samplingEnabled(),
            channelUpdatedAt,
            unboundAt,
            state.colonMac());
      }
    }
  }

  /**
   * Loại bỏ các {@code pending_mask_events} của cặp {@code (device_mac, pond_id)} cũ hơn hoặc bằng
   * thời điểm gỡ bo {@code MacUnbound} trong cùng giao dịch.
   */
  public void discardObsoletePendingMasksOnUnboundTx(
      String compactMac, UUID pondId, Instant unboundAt, Instant now) {
    List<SensorMaskChangedEvent> obsolete =
        commandRepository.findObsoletePendingMaskEventsForUnboundForUpdate(
            compactMac, pondId, unboundAt);
    for (SensorMaskChangedEvent stale : obsolete) {
      commandRepository.markMaskEventProcessedIfNew(stale.eventId(), stale.eventType(), now);
      commandRepository.deletePendingMaskEvent(stale.eventId());
    }
  }

  /**
   * Tự động gửi lệnh {@code SET_MASK} đang ở trạng thái {@code PENDING_SYNC} ngay khi bo online trở
   * lại (hoặc sau khi lần gửi trước bị mất ACK).
   */
  public void dispatchPendingMaskIfNeeded(String compactMac) {
    MaskDispatchPlan plan =
        transactionTemplate.execute(status -> preparePendingMaskSyncTx(compactMac));
    if (plan == null || !plan.shouldPublish()) {
      return;
    }
    executeMaskDispatchPlan(plan);
  }

  private MaskDispatchPlan preparePendingMaskSyncTx(String compactMac) {
    Optional<DeviceRuntimeState> stateOpt = stateRepository.findByMacForUpdate(compactMac);
    if (stateOpt.isEmpty()) {
      return null;
    }
    DeviceRuntimeState state = stateOpt.get();
    if (!state.online()
        || state.logicalPondId() == null
        || state.maskSyncStatus() != MaskSyncStatus.PENDING_SYNC) {
      return null;
    }

    Instant now = clock.instant();
    if (commandRepository.hasActivePendingMaskCommand(compactMac, state.desiredAdcMask(), now)) {
      return null;
    }

    commandRepository.supersedePendingMaskCommands(compactMac, now);
    String commandId = UUID.randomUUID().toString();
    String correlationId = CorrelationIdContext.current().orElse(commandId);
    DeviceCommand command =
        new DeviceCommand(
            commandId,
            compactMac,
            state.logicalPondId(),
            DeviceCommandType.SET_MASK,
            null,
            null,
            state.desiredAdcMask(),
            CommandStatus.PENDING,
            null,
            null,
            null,
            correlationId,
            now,
            now.plus(properties.command().ackTimeout()),
            null);
    commandRepository.insert(command);
    return new MaskDispatchPlan(command, state, true);
  }

  private void executeMaskDispatchPlan(MaskDispatchPlan plan) {
    DeviceRuntimeState state = plan.runtimeState();
    UUID pondId = state.logicalPondId();
    if (!plan.shouldPublish() || plan.command() == null) {
      if (pondId != null) {
        liveHub.publishDeviceStatus(pondId, DeviceStatusSnapshot.from(state));
      }
      return;
    }

    DeviceCommand command = plan.command();
    try {
      mqttCommandPublisher.publishSetMaskCommand(
          command.deviceMac(), command.commandId(), command.desiredMask());
    } catch (RuntimeException ex) {
      LOG.warn(
          "Chưa gửi được SET_MASK commandId={} tới MAC {} (giữ PENDING_SYNC để thử lại): {}",
          command.commandId(),
          command.colonMac(),
          ex.getMessage());
      markCommandPublishFailed(command.commandId());
      if (pondId != null) {
        liveHub.publishDeviceStatus(pondId, DeviceStatusSnapshot.from(state));
      }
      return;
    }

    if (pondId != null) {
      liveHub.publishCommandResult(
          pondId, CommandResultEvent.from(command, state, command.createdAt()));
      liveHub.publishDeviceStatus(pondId, DeviceStatusSnapshot.from(state));
    }
  }

  /**
   * Xử lý bản tin ACK từ {@code aquacare/nodes/{mac}/ack}. Khóa thứ tự cố định
   * ({@code device_runtime_states} -> {@code device_commands}) để tránh deadlock; bỏ qua ACK của
   * lệnh cũ. ACK muộn hợp lệ chỉ đối soát trạng thái bo, giữ nguyên kết quả TIMEOUT.
   */
  public void handleAck(String compactMac, AckPayload ack) {
    AckOutcome outcome = transactionTemplate.execute(status -> handleAckTx(compactMac, ack));
    if (outcome == null) {
      return;
    }
    DeviceRuntimeState state = outcome.runtimeState();
    DeviceCommand command = outcome.command();
    Instant now = command.completedAt() != null ? command.completedAt() : clock.instant();
    if (outcome.broadcastCommandResult()) {
      liveHub.publishCommandResult(
          command.logicalPondId(), CommandResultEvent.from(command, state, now));
    }
    if (state.logicalPondId() != null) {
      DeviceStatusSnapshot snapshot = DeviceStatusSnapshot.from(state);
      if (outcome.lateAckStatus() != null && command.commandType() == DeviceCommandType.RELAY) {
        // Only this event carries evidence of a late ACK. Never persist it on heartbeats.
        Map<String, Object> payload = LiveTelemetryHub.deviceStatusPayload(snapshot);
        payload.put(
            "reconciledRelayAck",
            Map.of(
                "commandId", command.commandId(),
                "relay", command.relayCode().name(),
                "status", outcome.lateAckStatus().name()));
        liveHub.publish(state.logicalPondId(), payload);
      } else {
        liveHub.publishDeviceStatus(state.logicalPondId(), snapshot);
      }
    }
  }

  private AckOutcome handleAckTx(String compactMac, AckPayload ack) {
    Optional<DeviceRuntimeState> stateOpt = stateRepository.findByMacForUpdate(compactMac);
    if (stateOpt.isEmpty()) {
      LOG.warn("Bỏ ACK commandId={} từ MAC chưa đăng ký {}", ack.commandId(), compactMac);
      return null;
    }
    DeviceRuntimeState state = stateOpt.get();

    Optional<DeviceCommand> cmdOpt =
        commandRepository.findByMacAndCommandIdForUpdate(compactMac, ack.commandId());
    if (cmdOpt.isEmpty()) {
      LOG.warn("Bỏ ACK không khớp lệnh đang theo dõi commandId={} mac={}", ack.commandId(),
          state.colonMac());
      return null;
    }
    DeviceCommand command = cmdOpt.get();
    Instant now = clock.instant();

    if (command.status() == CommandStatus.TIMEOUT) {
      if (canReconcileLateAck(compactMac, state, command, ack)) {
        DeviceRuntimeState reconciled =
            reconcileConfirmedStateTx(compactMac, state, command, ack, now);
        LOG.info(
            "Đối soát ACK đến muộn sau TIMEOUT cho commandId={} cmd={} mac={} relayBitmap={}"
                + " activeAdcMask={}",
            command.commandId(),
            command.commandType(),
            reconciled.colonMac(),
            reconciled.relayBitmap(),
            reconciled.activeAdcMask());
        return new AckOutcome(command, reconciled, false, ack.status());
      }
      LOG.info(
          "Bỏ ACK đến muộn sau TIMEOUT (đã có lệnh mới hơn hoặc khác trạng thái) commandId={}"
              + " ackStatus={} mac={}",
          command.commandId(),
          ack.status(),
          state.colonMac());
      return null;
    }

    if (command.status().isTerminal()) {
      LOG.info(
          "Bỏ ACK của lệnh đã kết thúc/bị thay thế commandId={} statusHienTai={} ackStatus={}"
              + " mac={}",
          command.commandId(),
          command.status(),
          ack.status(),
          state.colonMac());
      return null;
    }

    if (now.isAfter(command.expiresAt())) {
      DeviceRuntimeState updatedState = state;
      boolean reconcile = canReconcileLateAck(compactMac, state, command, ack);
      if (reconcile) {
        updatedState = reconcileConfirmedStateTx(compactMac, state, command, ack, now);
      }
      DeviceCommand timedOut =
          commandRepository.completeCommand(
              command.commandId(), CommandStatus.TIMEOUT, TIMEOUT_DETAIL, now);
      LOG.warn(
          "ACK đến trễ quá hạn 3s cho commandId={} (expiresAt={}, receivedAt={}); báo TIMEOUT và"
              + " đồng bộ trạng thái thực tế relayBitmap={} activeAdcMask={}",
          command.commandId(),
          command.expiresAt(),
          now,
          updatedState.relayBitmap(),
          updatedState.activeAdcMask());
      return new AckOutcome(timedOut, updatedState, true, reconcile ? ack.status() : null);
    }

    DeviceRuntimeState updatedState = state;
    if (ack.status() == CommandStatus.APPLIED || ack.status() == CommandStatus.DUPLICATE) {
      updatedState = reconcileConfirmedStateTx(compactMac, state, command, ack, now);
    }

    DeviceCommand completed =
        commandRepository.completeCommand(command.commandId(), ack.status(), ack.detail(), now);
    LOG.info(
        "Đã xử lý ACK commandId={} cmd={} status={} mac={} relayBitmap={} activeAdcMask={}",
        completed.commandId(),
        completed.commandType(),
        completed.status(),
        updatedState.colonMac(),
        updatedState.relayBitmap(),
        updatedState.activeAdcMask());
    return new AckOutcome(completed, updatedState, true, null);
  }

  private boolean canReconcileLateAck(
      String compactMac, DeviceRuntimeState state, DeviceCommand command, AckPayload ack) {
    if (ack.status() != CommandStatus.APPLIED && ack.status() != CommandStatus.DUPLICATE) {
      return false;
    }
    if (!Objects.equals(command.logicalPondId(), state.logicalPondId())) {
      return false;
    }
    return !commandRepository.existsNewerCommand(
        compactMac,
        command.commandType(),
        command.relayCode(),
        command.createdAt(),
        command.commandId());
  }

  private DeviceRuntimeState reconcileConfirmedStateTx(
      String compactMac,
      DeviceRuntimeState state,
      DeviceCommand command,
      AckPayload ack,
      Instant now) {
    if (command.commandType() == DeviceCommandType.RELAY) {
      int nextBitmap =
          ack.relayBitmap() != null
              ? ack.relayBitmap()
              : command.relayCode().applyTo(state.relayBitmap(), command.desiredOn());
      return stateRepository.updateRelayBitmap(compactMac, nextBitmap, now);
    }
    if (command.commandType() == DeviceCommandType.SET_MASK) {
      int confirmedMask = ack.adcMask() != null ? ack.adcMask() : command.desiredMask();
      MaskSyncStatus nextSyncStatus =
          confirmedMask == state.desiredAdcMask()
              ? MaskSyncStatus.SYNCED
              : MaskSyncStatus.PENDING_SYNC;
      DeviceRuntimeState updated =
          stateRepository.applyConfirmedMask(compactMac, confirmedMask, nextSyncStatus, now);
      if (updated.logicalPondId() != null) {
        outboxPublisher.appendSensorMaskApplied(updated, command.commandId(), confirmedMask, now);
      }
      return updated;
    }
    return state;
  }

  /**
   * Quét định kỳ các lệnh quá hạn 3 giây không nhận ACK, đánh dấu {@code TIMEOUT}, giữ nguyên trạng
   * thái đã xác nhận gần nhất và đẩy kết quả lỗi tới WebSocket.
   */
  public int processTimedOutCommands() {
    List<AckOutcome> timedOut =
        transactionTemplate.execute(
            status -> {
              Instant now = clock.instant();
              List<DeviceCommand> expired =
                  commandRepository.markTimedOutCommands(now, TIMEOUT_DETAIL);
              return expired.stream()
                  .map(
                      cmd -> {
                        DeviceRuntimeState state =
                            stateRepository.findByMac(cmd.deviceMac()).orElse(null);
                        return state == null ? null : new AckOutcome(cmd, state, true, null);
                      })
                  .filter(item -> item != null)
                  .toList();
            });
    if (timedOut == null || timedOut.isEmpty()) {
      return 0;
    }
    for (AckOutcome outcome : timedOut) {
      DeviceCommand cmd = outcome.command();
      DeviceRuntimeState state = outcome.runtimeState();
      LOG.warn(
          "Lệnh {} (commandId={}) quá hạn 3s không có ACK từ MAC {}, giữ trạng thái xác nhận gần"
              + " nhất (relayBitmap={}, activeAdcMask={})",
          cmd.commandType(),
          cmd.commandId(),
          state.colonMac(),
          state.relayBitmap(),
          state.activeAdcMask());
      liveHub.publishCommandResult(
          cmd.logicalPondId(), CommandResultEvent.from(cmd, state, cmd.completedAt()));
      if (state.logicalPondId() != null) {
        liveHub.publishDeviceStatus(state.logicalPondId(), DeviceStatusSnapshot.from(state));
      }
    }
    return timedOut.size();
  }

  private void markCommandPublishFailed(String commandId) {
    transactionTemplate.executeWithoutResult(
        status ->
            commandRepository.completeCommand(
                commandId, CommandStatus.TIMEOUT, MQTT_PUBLISH_ERROR_DETAIL, clock.instant()));
  }
}
