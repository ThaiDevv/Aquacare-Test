package com.aquacare.pondconfig.application;

import com.aquacare.pondconfig.domain.DashboardLayout;
import com.aquacare.pondconfig.domain.MacAddress;
import com.aquacare.pondconfig.domain.NotifyChannel;
import com.aquacare.pondconfig.domain.Pond;
import com.aquacare.pondconfig.domain.PondProfileFactory;
import com.aquacare.pondconfig.domain.PondProvisioningBundle;
import com.aquacare.pondconfig.domain.PondRepository;
import com.aquacare.pondconfig.domain.SensorChannelConfig;
import com.aquacare.pondconfig.domain.ThresholdRule;
import com.aquacare.pondconfig.domain.WidgetCard;
import com.aquacare.pondconfig.infrastructure.ActuatorConfigRepository;
import com.aquacare.pondconfig.infrastructure.DashboardRepository;
import com.aquacare.pondconfig.infrastructure.MacProjection;
import com.aquacare.pondconfig.infrastructure.MacProjectionRepository;
import com.aquacare.pondconfig.infrastructure.OutboxPublisher;
import com.aquacare.pondconfig.infrastructure.SensorChannelConfigRepository;
import com.aquacare.pondconfig.infrastructure.SensorPatchRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.time.Instant;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Collectors;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * Application service orchestrating pond lifecycle, 1-1 MAC binding/unbinding, default hardware
 * configuration generation, and transactional outbox / audit publishing (FR-POND-001, NFR-SEC-004).
 */
@Service
public class PondService {

  private static final Comparator<SensorChannelConfig> CHANNEL_ORDER =
      Comparator.comparingInt(config -> config.getChannelCode().ordinal());

  private final PondRepository pondRepository;
  private final SensorChannelConfigRepository sensorConfigRepository;
  private final ActuatorConfigRepository actuatorConfigRepository;
  private final MacProjectionRepository macProjectionRepository;
  private final PondProfileFactory pondProfileFactory;
  private final OutboxPublisher outboxPublisher;

  private final DashboardRepository dashboards;

  private final SensorPatchRepository patches;

  private final ObjectMapper objectMapper;

  public PondService(
      SensorPatchRepository patches,
      DashboardRepository dashboards,
      PondRepository pondRepository,
      SensorChannelConfigRepository sensorConfigRepository,
      ActuatorConfigRepository actuatorConfigRepository,
      MacProjectionRepository macProjectionRepository,
      PondProfileFactory pondProfileFactory,
      OutboxPublisher outboxPublisher,
      ObjectMapper objectMapper) {
    this.patches = patches;
    this.dashboards = dashboards;
    this.pondRepository = pondRepository;
    this.sensorConfigRepository = sensorConfigRepository;
    this.actuatorConfigRepository = actuatorConfigRepository;
    this.macProjectionRepository = macProjectionRepository;
    this.pondProfileFactory = pondProfileFactory;
    this.outboxPublisher = outboxPublisher;
    this.objectMapper = objectMapper;
  }

  @Transactional(readOnly = true)
  public List<PondDetails> listPonds(UUID ownerUserId) {
    List<Pond> ponds = pondRepository.findByOwnerUserIdOrderByCreatedAtAscIdAsc(ownerUserId);
    if (ponds.isEmpty()) {
      return List.of();
    }
    List<UUID> pondIds = ponds.stream().map(Pond::getId).toList();
    Map<UUID, List<SensorChannelConfig>> sensorsByPond =
        sensorConfigRepository.findByPondIdIn(pondIds).stream()
            .collect(Collectors.groupingBy(SensorChannelConfig::getPondId));

    Map<UUID, List<WidgetCard>> layouts =
        dashboards.findAllById(pondIds).stream()
            .collect(Collectors.toMap(DashboardLayout::getPondId, DashboardLayout::getCards));
    return ponds.stream()
        .map(
            pond ->
                new PondDetails(
                    pond, sortSensors(sensorsByPond.getOrDefault(pond.getId(), List.of())),
                    layouts.getOrDefault(pond.getId(), List.of())))
        .toList();
  }

  @Transactional(readOnly = true)
  public PondDetails getPond(UUID pondId, UUID ownerUserId) {
    Pond pond = requireOwnedPondReadOnly(pondId, ownerUserId);
    return new PondDetails(pond, loadSortedSensors(pond.getId()), layout(pondId));
  }

  @Transactional
  public PondDetails createPond(UUID ownerUserId, CreatePondCommand command) {
    String deviceMac = requireValidMacFormat(command.deviceMac());
    requireProvisionedMacForUser(deviceMac, ownerUserId);

    if (pondRepository.existsByDeviceMac(deviceMac)) {
      throw MacConflictException.macAlreadyBound();
    }

    Instant now = Instant.now();
    PondProvisioningBundle bundle =
        pondProfileFactory.create(
            ownerUserId,
            command.pondName(),
            command.pondType(),
            deviceMac,
            command.cameraStreamUrl(),
            now);

    // Flush ponds first so DB unique constraint uq_ponds_device_mac fails fast on concurrent races.
    Pond savedPond = savePondAndFlush(bundle.pond());
    sensorConfigRepository.saveAll(bundle.sensors());
    actuatorConfigRepository.saveAll(bundle.actuators());
    outboxPublisher.appendMacBound(savedPond.getId(), deviceMac, ownerUserId, "POND_CREATED", now);
    for (SensorChannelConfig sensor : sortSensors(bundle.sensors())) {
      outboxPublisher.appendThresholdUpdated(
          savedPond.getId(), sensor.getChannelCode(), sensor.getThreshold(), now);
    }

    return new PondDetails(savedPond, sortSensors(bundle.sensors()), List.of());
  }

  @Transactional
  public PondDetails updatePond(UUID pondId, UUID ownerUserId, UpdatePondCommand command) {
    Pond pond = requireOwnedPondForUpdate(pondId, ownerUserId);
    pond.updateProfile(
        command.pondName(),
        command.pondType(),
        command.updateCameraStreamUrl(),
        command.cameraStreamUrl(),
        Instant.now());
    Pond savedPond = pondRepository.saveAndFlush(pond);
    return new PondDetails(savedPond, loadSortedSensors(savedPond.getId()), layout(pondId));
  }

  @Transactional
  public void deletePond(UUID pondId, UUID ownerUserId) {
    Pond pond = requireOwnedPondForUpdate(pondId, ownerUserId);
    String boundMac = pond.getDeviceMac();
    if (boundMac != null) {
      outboxPublisher.appendMacUnbound(
          pond.getId(), boundMac, ownerUserId, "POND_DELETED", Instant.now());
    }
    pondRepository.delete(pond);
    pondRepository.flush();
  }

  @Transactional
  public void bindMac(UUID pondId, UUID ownerUserId, String rawDeviceMac) {
    String deviceMac = requireValidMacFormat(rawDeviceMac);
    Pond pond = requireOwnedPondForUpdate(pondId, ownerUserId);
    requireProvisionedMacForUser(deviceMac, ownerUserId);

    if (deviceMac.equals(pond.getDeviceMac())) {
      // Idempotent re-bind of the exact same (pond, MAC) pair: 204 without duplicate events.
      return;
    }
    if (pond.hasDeviceBound()) {
      throw MacConflictException.pondAlreadyHasMac();
    }
    if (pondRepository.existsByDeviceMac(deviceMac)) {
      throw MacConflictException.macAlreadyBound();
    }

    Instant now = Instant.now();
    pond.bindDevice(deviceMac, now);
    // Flush immediately so DB unique constraint uq_ponds_device_mac guards concurrent bindings.
    savePondAndFlush(pond);
    outboxPublisher.appendMacBound(pond.getId(), deviceMac, ownerUserId, "MAC_BOUND", now);
    for (SensorChannelConfig sensor : loadSortedSensors(pond.getId())) {
      if (!sensor.isSamplingEnabled()) {
        outboxPublisher.appendSensorMaskSnapshot(
            pond.getId(), deviceMac, sensor.getChannelCode(), false, now, now);
      }
    }
  }

  @Transactional
  public void unbindMac(UUID pondId, UUID ownerUserId) {
    removeBinding(requireOwnedPondForUpdate(pondId, ownerUserId), ownerUserId);
  }

  @Transactional
  public void unbindConfirmedMac(UUID pondId, UUID ownerUserId, String expectedMac) {
    Pond pond = requireOwnedPondForUpdate(pondId, ownerUserId);
    if (!requireValidMacFormat(expectedMac).equals(pond.getDeviceMac())) {
      throw MacConflictException.bindingChanged();
    }
    removeBinding(pond, ownerUserId);
  }

  private void removeBinding(Pond pond, UUID ownerUserId) {
    Instant now = Instant.now();
    String previousMac = pond.unbindDevice(now);
    if (previousMac == null) {
      // Idempotent unbind on an already-unbound pond: 204 without emitting MacUnbound.
      return;
    }
    pondRepository.saveAndFlush(pond);
    outboxPublisher.appendMacUnbound(pond.getId(), previousMac, ownerUserId, "MAC_UNBOUND", now);
  }

  private Pond requireOwnedPondReadOnly(UUID pondId, UUID ownerUserId) {
    Pond pond =
        pondRepository.findById(pondId).orElseThrow(() -> new PondNotFoundException(pondId));
    if (!pond.isOwnedBy(ownerUserId)) {
      throw PondAccessDeniedException.notPondOwner();
    }
    return pond;
  }

  private Pond requireOwnedPondForUpdate(UUID pondId, UUID ownerUserId) {
    Pond pond =
        pondRepository
            .findByIdForUpdate(pondId)
            .orElseThrow(() -> new PondNotFoundException(pondId));
    if (!pond.isOwnedBy(ownerUserId)) {
      throw PondAccessDeniedException.notPondOwner();
    }
    return pond;
  }

  private String requireValidMacFormat(String rawMac) {
    if (!MacAddress.isValid(rawMac)) {
      throw InvalidMacException.invalidFormat();
    }
    return rawMac;
  }

  private void requireProvisionedMacForUser(String deviceMac, UUID ownerUserId) {
    MacProjection projection =
        macProjectionRepository
            .findById(deviceMac)
            .orElseThrow(InvalidMacException::notProvisioned);
    if (!projection.isOwnedOrUnassigned(ownerUserId)) {
      throw PondAccessDeniedException.deviceOwnedByAnotherAccount();
    }
    if (!projection.isBindable()) {
      throw InvalidMacException.notReadyForBinding();
    }
  }

  private Pond savePondAndFlush(Pond pond) {
    try {
      return pondRepository.saveAndFlush(pond);
    } catch (DataIntegrityViolationException ex) {
      throw DatabaseConstraintTranslator.translate(ex)
          .<RuntimeException>map(mapped -> mapped)
          .orElse(ex);
    }
  }

  private List<SensorChannelConfig> loadSortedSensors(UUID pondId) {
    return sortSensors(sensorConfigRepository.findByPondId(pondId));
  }

  private List<SensorChannelConfig> sortSensors(List<SensorChannelConfig> sensors) {
    return sensors.stream().sorted(CHANNEL_ORDER).toList();
  }

  private List<WidgetCard> layout(UUID pondId) {
    return dashboards.findById(pondId).map(DashboardLayout::getCards).orElse(List.of());
  }

  @Transactional
  public void replaceLayout(UUID pondId, UUID actor, List<WidgetCard> cards) {
    requireOwnedPondForUpdate(pondId, actor);
    dashboards.save(new DashboardLayout(pondId, cards));
  }

  @Transactional
  public SensorPatchResult changeSensor(
      UUID pondId, UUID actor, SensorChange change, String rawKey) {
    // Serialize with concurrent patches and MAC changes before reading the current flags.
    Pond pond = requireOwnedPondForUpdate(pondId, actor);
    UUID key = requirePatchKey(rawKey);
    var previous = patches.find(actor, pondId, key, change);
    if (previous.isPresent()) {
      return previous.get();
    }
    SensorChannelConfig sensor = sensorConfigRepository.findByPondId(pondId).stream()
        .filter(row -> row.getChannelCode() == change.channel())
        .findFirst()
        .orElseThrow(() -> new PondValidationException("Ao chưa có cấu hình kênh này."));
    Instant now = Instant.now();
    boolean samplingChanged =
        change.enabled() != null && change.enabled() != sensor.isSamplingEnabled();
    if (samplingChanged) {
      if (!change.enabled() && change.affectsSafety() && !change.confirmed()) {
        throw new SensorConflictException(
            "SAFETY_CONFIRMATION_REQUIRED", "Cần xác nhận thay đổi hồ sơ an toàn cho ăn.");
      }
      if (pond.getDeviceMac() == null) {
        throw new SensorConflictException("NO_BOUND_DEVICE", "Hãy gắn bo trước khi đổi lấy mẫu.");
      }
    }
    if (samplingChanged) {
      sensor.changeSampling(change.enabled(), now);
      outboxPublisher.appendSensorChange(
          pondId, pond.getDeviceMac(), actor, change.channel(), change.enabled(), now);
    }
    if (change.hidden() != null && change.hidden() != sensor.isHidden()) {
      sensor.changeVisibility(change.hidden(), now);
    }
    if (change.threshold() != null) {
      SensorChange.ThresholdPatch patch = change.threshold();
      int nextHold =
          patch.holdSeconds() != null
              ? patch.holdSeconds()
              : sensor.getThreshold().getHoldSeconds();
      ThresholdRule nextRule = new ThresholdRule(patch.min(), patch.max(), nextHold);
      if (!nextRule.sameRule(sensor.getThreshold())) {
        sensor.changeThreshold(nextRule, now);
        outboxPublisher.appendThresholdUpdated(pondId, change.channel(), nextRule, now);
      }
    }
    List<NotifyChannel> effectiveChannels =
        NotifyChannelJson.decode(objectMapper, sensor.getNotifyChannelsJson());
    if (change.notifyChannels() != null && !change.notifyChannels().equals(effectiveChannels)) {
      effectiveChannels = List.copyOf(change.notifyChannels());
      sensor.changeNotifyChannels(NotifyChannelJson.encode(objectMapper, effectiveChannels), now);
    }
    SensorPatchResult result = SensorPatchResult.from(sensor, effectiveChannels);
    patches.save(actor, pondId, key, change, result);
    return result;
  }

  private UUID requirePatchKey(String value) {
    if (value == null || !value.matches(
        "[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")) {
      throw new PondValidationException("Idempotency-Key phải là UUID.");
    }
    return UUID.fromString(value);
  }
}
