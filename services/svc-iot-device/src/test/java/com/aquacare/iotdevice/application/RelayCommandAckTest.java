package com.aquacare.iotdevice.application;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyBoolean;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.inOrder;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.aquacare.iotdevice.IotProperties;
import com.aquacare.iotdevice.domain.AckPayload;
import com.aquacare.iotdevice.domain.CommandStatus;
import com.aquacare.iotdevice.domain.DeviceCommand;
import com.aquacare.iotdevice.domain.DeviceCommandType;
import com.aquacare.iotdevice.domain.DeviceRuntimeState;
import com.aquacare.iotdevice.domain.MaskSyncStatus;
import com.aquacare.iotdevice.domain.RelayCode;
import com.aquacare.iotdevice.infrastructure.DeviceCommandRepository;
import com.aquacare.iotdevice.infrastructure.DeviceOutboxPublisher;
import com.aquacare.iotdevice.infrastructure.DeviceRuntimeStateRepository;
import com.aquacare.iotdevice.infrastructure.MqttCommandPublisher;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.stream.Stream;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import org.mockito.ArgumentCaptor;
import org.mockito.InOrder;
import org.springframework.http.HttpStatus;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.TransactionStatus;
import org.springframework.transaction.support.SimpleTransactionStatus;
import org.springframework.transaction.support.TransactionTemplate;

/**
 * Unit tests for relay command creation and ACK matching (UT-S3-3, FR-DEV-001, NFR-PERF-001,
 * OOP-41).
 */
class RelayCommandAckTest {

  private static final ObjectMapper JSON = new ObjectMapper();
  private static final String MAC = "A1B2C3D4E5F6";
  private static final UUID POND_ID = UUID.fromString("88888888-8888-4888-8888-888888888888");
  private static final UUID ACTOR_ID = UUID.fromString("99999999-9999-4999-8999-999999999999");
  private static final UUID IDEM_KEY = UUID.fromString("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa");
  private static final Instant NOW = Instant.parse("2027-01-02T05:10:00Z");

  private DeviceRuntimeStateRepository stateRepository;
  private DeviceCommandRepository commandRepository;
  private DeviceOutboxPublisher outboxPublisher;
  private MqttCommandPublisher mqttCommandPublisher;
  private LiveTelemetryHub liveHub;
  private DeviceCommandService service;

  private static TransactionTemplate syncTxTemplate() {
    return new TransactionTemplate(
        new PlatformTransactionManager() {
          @Override
          public TransactionStatus getTransaction(TransactionDefinition definition) {
            return new SimpleTransactionStatus();
          }

          @Override
          public void commit(TransactionStatus status) {}

          @Override
          public void rollback(TransactionStatus status) {}
        });
  }

  private static DeviceRuntimeState runtimeState(boolean online, int relayBitmap) {
    return new DeviceRuntimeState(
        MAC,
        POND_ID,
        15,
        15,
        MaskSyncStatus.SYNCED,
        null,
        null,
        null,
        null,
        null,
        relayBitmap,
        "v1.0.0",
        100L,
        -60,
        online,
        NOW.minusSeconds(10),
        null,
        NOW.minusSeconds(60),
        NOW.minusSeconds(120),
        NOW.minusSeconds(120),
        NOW);
  }

  private static DeviceCommand pendingRelayCommand(
      String commandId, RelayCode relay, boolean desiredOn, Instant createdAt, Instant expiresAt) {
    return new DeviceCommand(
        commandId,
        MAC,
        POND_ID,
        DeviceCommandType.RELAY,
        relay,
        desiredOn,
        null,
        CommandStatus.PENDING,
        null,
        IDEM_KEY,
        ACTOR_ID,
        "corr-s3-3",
        createdAt,
        expiresAt,
        null);
  }

  private static Stream<Arguments> invalidAckPayloads() {
    return Stream.of(
        Arguments.of("thiếu commandId", "{\"status\":\"APPLIED\"}"),
        Arguments.of("commandId rỗng", "{\"commandId\":\"   \",\"status\":\"APPLIED\"}"),
        Arguments.of(
            "commandId dài 65 ký tự",
            "{\"commandId\":\"" + "c".repeat(65) + "\",\"status\":\"APPLIED\"}"),
        Arguments.of("status lạ", "{\"commandId\":\"cmd-1\",\"status\":\"UNKNOWN\"}"),
        Arguments.of("relayBitmap = -1", "{\"commandId\":\"cmd-1\",\"status\":\"APPLIED\",\"relayBitmap\":-1}"),
        Arguments.of("relayBitmap = 256", "{\"commandId\":\"cmd-1\",\"status\":\"APPLIED\",\"relayBitmap\":256}"),
        Arguments.of("adcMask = -1", "{\"commandId\":\"cmd-1\",\"status\":\"APPLIED\",\"adcMask\":-1}"),
        Arguments.of("adcMask = 16", "{\"commandId\":\"cmd-1\",\"status\":\"APPLIED\",\"adcMask\":16}"));
  }

  @BeforeEach
  void setUp() {
    stateRepository = mock(DeviceRuntimeStateRepository.class);
    commandRepository = mock(DeviceCommandRepository.class);
    outboxPublisher = mock(DeviceOutboxPublisher.class);
    mqttCommandPublisher = mock(MqttCommandPublisher.class);
    liveHub = mock(LiveTelemetryHub.class);
    IotProperties properties =
        new IotProperties(
            new IotProperties.Mqtt("tcp://invalid:1883", "user", "pass", "test-client"),
            null,
            null,
            null,
            null);
    service =
        new DeviceCommandService(
            stateRepository,
            commandRepository,
            outboxPublisher,
            mqttCommandPublisher,
            liveHub,
            properties,
            syncTxTemplate(),
            Clock.fixed(NOW, ZoneOffset.UTC));
  }

  @Test
  @DisplayName("UT-S3-3: AckPayload.from chấp nhận APPLIED, REJECTED_LOCAL, DUPLICATE hợp lệ")
  void shouldParseValidAckPayloads() throws Exception {
    AckPayload applied =
        AckPayload.from(
            JSON.readTree(
                "{\"commandId\":\"cmd-1\",\"status\":\"APPLIED\",\"relayBitmap\":1,\"adcMask\":15}"));
    AckPayload rejected =
        AckPayload.from(
            JSON.readTree(
                "{\"commandId\":\"cmd-2\",\"status\":\"REJECTED_LOCAL\",\"detail\":\"blocked\"}"));
    AckPayload duplicate =
        AckPayload.from(JSON.readTree("{\"commandId\":\"cmd-3\",\"status\":\"DUPLICATE\"}"));

    assertThat(applied.status()).isEqualTo(CommandStatus.APPLIED);
    assertThat(applied.relayBitmap()).isEqualTo(1);
    assertThat(applied.adcMask()).isEqualTo(15);
    assertThat(rejected.status()).isEqualTo(CommandStatus.REJECTED_LOCAL);
    assertThat(rejected.detail()).isEqualTo("blocked");
    assertThat(duplicate.status()).isEqualTo(CommandStatus.DUPLICATE);
    assertThat(duplicate.relayBitmap()).isNull();
  }

  @ParameterizedTest(name = "từ chối ACK: {0}")
  @MethodSource("invalidAckPayloads")
  @DisplayName("UT-S3-3: AckPayload.from từ chối ACK sai commandId, status hoặc ngoài biên")
  void shouldRejectInvalidAckPayloads(String scenario, String raw) throws Exception {
    assertThatThrownBy(() -> AckPayload.from(JSON.readTree(raw)))
        .as(scenario)
        .isInstanceOf(IllegalArgumentException.class)
        .satisfies(ex -> assertThat(ex.getMessage()).isNotBlank());
  }

  @Test
  @DisplayName("UT-S3-3: tạo lệnh RELAY lưu PENDING (hạn 3000ms) trước khi publish MQTT và đẩy WS")
  void shouldPersistPendingRelayCommandBeforePublishingMqtt() {
    DeviceRuntimeState online = runtimeState(true, 0);
    when(stateRepository.findByPondIdForUpdate(POND_ID)).thenReturn(Optional.of(online));
    when(commandRepository.findByRelayIdempotencyKey(POND_ID, RelayCode.PUMP, IDEM_KEY))
        .thenReturn(Optional.empty());

    DeviceCommandService.RelayDispatchResult result =
        service.sendRelayCommand(POND_ID, RelayCode.PUMP, true, IDEM_KEY, ACTOR_ID);

    assertThat(result.replayed()).isFalse();
    DeviceCommand command = result.command();
    assertThat(command.status()).isEqualTo(CommandStatus.PENDING);
    assertThat(command.expiresAt()).isEqualTo(NOW.plusMillis(3_000));
    assertThat(command.commandId()).isNotBlank();

    InOrder order = inOrder(commandRepository, mqttCommandPublisher, liveHub);
    order.verify(commandRepository).supersedePendingRelayCommands(MAC, RelayCode.PUMP, NOW);
    order.verify(commandRepository).insert(command);
    order
        .verify(mqttCommandPublisher)
        .publishRelayCommand(MAC, command.commandId(), RelayCode.PUMP, true);
    order.verify(liveHub).publishCommandResult(eq(POND_ID), any(CommandResultEvent.class));
  }

  @Test
  @DisplayName("UT-S3-3: lặp Idempotency-Key cùng trạng thái trả lệnh cũ, khác trạng thái báo 409")
  void shouldHandleRelayIdempotencyReplayAndConflict() {
    DeviceRuntimeState online = runtimeState(true, 0);
    DeviceCommand prev =
        pendingRelayCommand("cmd-existing", RelayCode.PUMP, true, NOW, NOW.plusSeconds(3));
    when(stateRepository.findByPondIdForUpdate(POND_ID)).thenReturn(Optional.of(online));
    when(commandRepository.findByRelayIdempotencyKey(POND_ID, RelayCode.PUMP, IDEM_KEY))
        .thenReturn(Optional.of(prev));

    DeviceCommandService.RelayDispatchResult replay =
        service.sendRelayCommand(POND_ID, RelayCode.PUMP, true, IDEM_KEY, ACTOR_ID);
    assertThat(replay.replayed()).isTrue();
    assertThat(replay.command().commandId()).isEqualTo("cmd-existing");
    verifyNoInteractions(mqttCommandPublisher, liveHub);

    assertThatThrownBy(
            () -> service.sendRelayCommand(POND_ID, RelayCode.PUMP, false, IDEM_KEY, ACTOR_ID))
        .isInstanceOf(DeviceCommandException.class)
        .satisfies(
            ex -> {
              DeviceCommandException cmdEx = (DeviceCommandException) ex;
              assertThat(cmdEx.getStatus()).isEqualTo(HttpStatus.CONFLICT);
              assertThat(cmdEx.getErrorCode()).isEqualTo("IDEMPOTENCY_KEY_REUSED");
            });
    verifyNoInteractions(mqttCommandPublisher);
  }

  @Test
  @DisplayName("UT-S3-3: từ chối 409 khi ao chưa gắn bo hoặc thiết bị offline, 0 lệnh MQTT")
  void shouldRejectUnboundOrOfflineDevice() {
    when(stateRepository.findByPondIdForUpdate(POND_ID)).thenReturn(Optional.empty());
    assertThatThrownBy(
            () -> service.sendRelayCommand(POND_ID, RelayCode.PUMP, true, IDEM_KEY, ACTOR_ID))
        .isInstanceOf(DeviceCommandException.class)
        .satisfies(
            ex -> assertThat(((DeviceCommandException) ex).getErrorCode()).isEqualTo("NO_BOUND_DEVICE"));

    when(stateRepository.findByPondIdForUpdate(POND_ID))
        .thenReturn(Optional.of(runtimeState(false, 0)));
    assertThatThrownBy(
            () -> service.sendRelayCommand(POND_ID, RelayCode.AERATOR, true, IDEM_KEY, ACTOR_ID))
        .isInstanceOf(DeviceCommandException.class)
        .satisfies(
            ex -> assertThat(((DeviceCommandException) ex).getErrorCode()).isEqualTo("DEVICE_OFFLINE"));
    verifyNoInteractions(mqttCommandPublisher);
  }

  @Test
  @DisplayName("UT-S3-3: lỗi publish MQTT đánh dấu lệnh TIMEOUT và trả 503 MQTT_UNAVAILABLE")
  void shouldMarkTimeoutAndThrow503WhenMqttPublishFails() {
    when(stateRepository.findByPondIdForUpdate(POND_ID))
        .thenReturn(Optional.of(runtimeState(true, 0)));
    when(commandRepository.findByRelayIdempotencyKey(POND_ID, RelayCode.PUMP, IDEM_KEY))
        .thenReturn(Optional.empty());
    doThrow(new RuntimeException("broker down"))
        .when(mqttCommandPublisher)
        .publishRelayCommand(anyString(), anyString(), eq(RelayCode.PUMP), anyBoolean());

    assertThatThrownBy(
            () -> service.sendRelayCommand(POND_ID, RelayCode.PUMP, true, IDEM_KEY, ACTOR_ID))
        .isInstanceOf(DeviceCommandException.class)
        .satisfies(
            ex -> {
              DeviceCommandException cmdEx = (DeviceCommandException) ex;
              assertThat(cmdEx.getStatus()).isEqualTo(HttpStatus.SERVICE_UNAVAILABLE);
              assertThat(cmdEx.getErrorCode()).isEqualTo("MQTT_UNAVAILABLE");
            });
    verify(commandRepository)
        .completeCommand(anyString(), eq(CommandStatus.TIMEOUT), anyString(), eq(NOW));
    verifyNoInteractions(liveHub);
  }

  @Test
  @DisplayName("UT-S3-3: ACK APPLIED và DUPLICATE đúng hạn cập nhật relayBitmap và phát WS")
  void shouldMatchTimelyAppliedAndDuplicateAck() {
    DeviceRuntimeState before = runtimeState(true, 0);
    DeviceRuntimeState after = runtimeState(true, 1);
    DeviceCommand pending =
        pendingRelayCommand("cmd-apply", RelayCode.PUMP, true, NOW.minusSeconds(1), NOW.plusSeconds(2));
    DeviceCommand appliedCmd =
        new DeviceCommand(
            "cmd-apply",
            MAC,
            POND_ID,
            DeviceCommandType.RELAY,
            RelayCode.PUMP,
            true,
            null,
            CommandStatus.APPLIED,
            null,
            IDEM_KEY,
            ACTOR_ID,
            "corr-s3-3",
            NOW.minusSeconds(1),
            NOW.plusSeconds(2),
            NOW);

    when(stateRepository.findByMacForUpdate(MAC)).thenReturn(Optional.of(before));
    when(commandRepository.findByMacAndCommandIdForUpdate(MAC, "cmd-apply"))
        .thenReturn(Optional.of(pending));
    when(stateRepository.updateRelayBitmap(MAC, 1, NOW)).thenReturn(after);
    when(commandRepository.completeCommand("cmd-apply", CommandStatus.APPLIED, null, NOW))
        .thenReturn(appliedCmd);

    service.handleAck(MAC, new AckPayload("cmd-apply", CommandStatus.APPLIED, null, 1, null));

    verify(stateRepository).updateRelayBitmap(MAC, 1, NOW);
    verify(liveHub).publishCommandResult(eq(POND_ID), any(CommandResultEvent.class));
    verify(liveHub).publishDeviceStatus(eq(POND_ID), any(DeviceStatusSnapshot.class));
  }

  @Test
  @DisplayName("UT-S3-3: ACK DUPLICATE đúng hạn cũng đối soát relayBitmap")
  void shouldReconcileRelayBitmapOnTimelyDuplicateAck() {
    DeviceRuntimeState before = runtimeState(true, 0);
    DeviceRuntimeState after = runtimeState(true, 2);
    DeviceCommand pending =
        pendingRelayCommand("cmd-dup", RelayCode.AERATOR, true, NOW.minusSeconds(1), NOW.plusSeconds(2));
    DeviceCommand dupCmd =
        new DeviceCommand(
            "cmd-dup",
            MAC,
            POND_ID,
            DeviceCommandType.RELAY,
            RelayCode.AERATOR,
            true,
            null,
            CommandStatus.DUPLICATE,
            null,
            IDEM_KEY,
            ACTOR_ID,
            "corr-s3-3",
            NOW.minusSeconds(1),
            NOW.plusSeconds(2),
            NOW);

    when(stateRepository.findByMacForUpdate(MAC)).thenReturn(Optional.of(before));
    when(commandRepository.findByMacAndCommandIdForUpdate(MAC, "cmd-dup"))
        .thenReturn(Optional.of(pending));
    when(stateRepository.updateRelayBitmap(MAC, 2, NOW)).thenReturn(after);
    when(commandRepository.completeCommand("cmd-dup", CommandStatus.DUPLICATE, null, NOW))
        .thenReturn(dupCmd);

    service.handleAck(MAC, new AckPayload("cmd-dup", CommandStatus.DUPLICATE, null, 2, null));

    verify(stateRepository).updateRelayBitmap(MAC, 2, NOW);
    verify(liveHub).publishCommandResult(eq(POND_ID), any(CommandResultEvent.class));
  }

  @Test
  @DisplayName("UT-S3-3: ACK REJECTED_LOCAL không đổi relayBitmap")
  void shouldNotMutateRelayBitmapOnRejectedLocalAck() {
    DeviceRuntimeState before = runtimeState(true, 0);
    DeviceCommand pending =
        pendingRelayCommand("cmd-rej", RelayCode.PUMP, true, NOW.minusSeconds(1), NOW.plusSeconds(2));
    DeviceCommand rejected =
        new DeviceCommand(
            "cmd-rej",
            MAC,
            POND_ID,
            DeviceCommandType.RELAY,
            RelayCode.PUMP,
            true,
            null,
            CommandStatus.REJECTED_LOCAL,
            "interlock",
            IDEM_KEY,
            ACTOR_ID,
            "corr-s3-3",
            NOW.minusSeconds(1),
            NOW.plusSeconds(2),
            NOW);

    when(stateRepository.findByMacForUpdate(MAC)).thenReturn(Optional.of(before));
    when(commandRepository.findByMacAndCommandIdForUpdate(MAC, "cmd-rej"))
        .thenReturn(Optional.of(pending));
    when(commandRepository.completeCommand("cmd-rej", CommandStatus.REJECTED_LOCAL, "interlock", NOW))
        .thenReturn(rejected);

    service.handleAck(MAC, new AckPayload("cmd-rej", CommandStatus.REJECTED_LOCAL, "interlock", 1, null));

    verify(stateRepository, never()).updateRelayBitmap(anyString(), any(Integer.class), any());
    verify(liveHub).publishCommandResult(eq(POND_ID), any(CommandResultEvent.class));
  }

  @Test
  @DisplayName("UT-S3-3: bỏ qua ACK từ MAC lạ, commandId không khớp hoặc lệnh đã SUPERSEDED")
  void shouldIgnoreUnmatchedOrSupersededAck() {
    when(stateRepository.findByMacForUpdate("UNKNOWN00001")).thenReturn(Optional.empty());
    service.handleAck("UNKNOWN00001", new AckPayload("cmd-x", CommandStatus.APPLIED, null, 1, null));

    DeviceRuntimeState state = runtimeState(true, 0);
    when(stateRepository.findByMacForUpdate(MAC)).thenReturn(Optional.of(state));
    when(commandRepository.findByMacAndCommandIdForUpdate(MAC, "cmd-missing"))
        .thenReturn(Optional.empty());
    service.handleAck(MAC, new AckPayload("cmd-missing", CommandStatus.APPLIED, null, 1, null));

    DeviceCommand superseded =
        new DeviceCommand(
            "cmd-old",
            MAC,
            POND_ID,
            DeviceCommandType.RELAY,
            RelayCode.PUMP,
            true,
            null,
            CommandStatus.SUPERSEDED,
            "replaced",
            IDEM_KEY,
            ACTOR_ID,
            "corr-s3-3",
            NOW.minusSeconds(5),
            NOW.minusSeconds(2),
            NOW.minusSeconds(4));
    when(commandRepository.findByMacAndCommandIdForUpdate(MAC, "cmd-old"))
        .thenReturn(Optional.of(superseded));
    service.handleAck(MAC, new AckPayload("cmd-old", CommandStatus.APPLIED, null, 1, null));

    verify(stateRepository, never()).updateRelayBitmap(anyString(), any(Integer.class), any());
    verifyNoInteractions(liveHub);
  }

  @Test
  @DisplayName("UT-S3-3: ACK đến trễ quá expiresAt giữ TIMEOUT và chỉ đối soát khi chưa có lệnh mới hơn")
  @SuppressWarnings("unchecked")
  void shouldReconcileLateAckOnlyWhenNoNewerCommandExists() {
    DeviceRuntimeState before = runtimeState(true, 0);
    DeviceRuntimeState after = runtimeState(true, 1);
    DeviceCommand expiredPending =
        pendingRelayCommand("cmd-late", RelayCode.PUMP, true, NOW.minusSeconds(5), NOW.minusSeconds(2));
    DeviceCommand timedOut =
        new DeviceCommand(
            "cmd-late",
            MAC,
            POND_ID,
            DeviceCommandType.RELAY,
            RelayCode.PUMP,
            true,
            null,
            CommandStatus.TIMEOUT,
            DeviceCommandService.TIMEOUT_DETAIL,
            IDEM_KEY,
            ACTOR_ID,
            "corr-s3-3",
            NOW.minusSeconds(5),
            NOW.minusSeconds(2),
            NOW);

    when(stateRepository.findByMacForUpdate(MAC)).thenReturn(Optional.of(before));
    when(commandRepository.findByMacAndCommandIdForUpdate(MAC, "cmd-late"))
        .thenReturn(Optional.of(expiredPending));
    when(commandRepository.existsNewerCommand(
            MAC, DeviceCommandType.RELAY, RelayCode.PUMP, NOW.minusSeconds(5), "cmd-late"))
        .thenReturn(false);
    when(stateRepository.updateRelayBitmap(MAC, 1, NOW)).thenReturn(after);
    when(commandRepository.completeCommand(
            "cmd-late", CommandStatus.TIMEOUT, DeviceCommandService.TIMEOUT_DETAIL, NOW))
        .thenReturn(timedOut);

    service.handleAck(MAC, new AckPayload("cmd-late", CommandStatus.APPLIED, null, 1, null));

    ArgumentCaptor<Map<String, Object>> payloadCaptor = ArgumentCaptor.forClass(Map.class);
    verify(stateRepository).updateRelayBitmap(MAC, 1, NOW);
    verify(liveHub).publish(eq(POND_ID), payloadCaptor.capture());
    assertThat(payloadCaptor.getValue()).containsKey("reconciledRelayAck");

    // Khi đã có lệnh mới hơn sau TIMEOUT -> bỏ qua hoàn toàn.
    DeviceCommand alreadyTimedOut = timedOut;
    when(commandRepository.findByMacAndCommandIdForUpdate(MAC, "cmd-late-stale"))
        .thenReturn(Optional.of(alreadyTimedOut));
    when(commandRepository.existsNewerCommand(
            MAC, DeviceCommandType.RELAY, RelayCode.PUMP, NOW.minusSeconds(5), "cmd-late"))
        .thenReturn(true);

    service.handleAck(MAC, new AckPayload("cmd-late-stale", CommandStatus.APPLIED, null, 0, null));

    verify(stateRepository, never()).updateRelayBitmap(MAC, 0, NOW);
  }
}
