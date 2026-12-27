package com.aquacare.pondconfig.domain;

import java.time.Instant;
import java.util.List;
import java.util.UUID;
import org.springframework.stereotype.Component;

/**
 * Factory creating a new Pond with default 4 sensor channels, 3 relays, and water-quality
 * thresholds tailored to its PondType (SRS FR-POND-001, Appendix B.5.2).
 */
@Component
public class PondProfileFactory {

  private static final String EMPTY_SCHEDULES_JSON = "[]";
  private static final String WEB_ONLY_CHANNELS_JSON = "[\"WEB_PUSH\"]";
  private static final String WEB_AND_EMAIL_CHANNELS_JSON = "[\"WEB_PUSH\",\"EMAIL\"]";

  public PondProvisioningBundle create(
      UUID ownerUserId,
      String pondName,
      PondType pondType,
      String deviceMac,
      String cameraStreamUrl,
      Instant now) {
    UUID pondId = UUID.randomUUID();
    Pond pond =
        new Pond(pondId, ownerUserId, pondName, pondType, deviceMac, cameraStreamUrl, now);

    List<SensorChannelConfig> sensors = buildDefaultSensors(pondId, pondType, now);
    List<ActuatorConfig> actuators = buildDefaultActuators(pondId, pondType, now);
    return new PondProvisioningBundle(pond, sensors, actuators);
  }

  private List<SensorChannelConfig> buildDefaultSensors(
      UUID pondId, PondType pondType, Instant now) {
    String notifyChannels = defaultNotifyChannels(pondType);
    int holdSeconds = defaultHoldSeconds(pondType);

    return List.of(
        createSensor(
            pondId,
            SensorChannel.PH,
            defaultPhThreshold(pondType, holdSeconds),
            notifyChannels,
            now),
        createSensor(
            pondId,
            SensorChannel.TDS,
            defaultTdsThreshold(pondType, holdSeconds),
            notifyChannels,
            now),
        createSensor(
            pondId,
            SensorChannel.TEMP,
            defaultTempThreshold(pondType, holdSeconds),
            notifyChannels,
            now),
        createSensor(
            pondId,
            SensorChannel.LEVEL,
            defaultLevelThreshold(pondType, holdSeconds),
            notifyChannels,
            now));
  }

  private SensorChannelConfig createSensor(
      UUID pondId,
      SensorChannel channel,
      ThresholdRule threshold,
      String notifyChannelsJson,
      Instant now) {
    return new SensorChannelConfig(
        UUID.randomUUID(),
        pondId,
        channel,
        false,
        true,
        SyncStatus.APPLIED,
        threshold,
        notifyChannelsJson,
        now);
  }

  private List<ActuatorConfig> buildDefaultActuators(
      UUID pondId, PondType pondType, Instant now) {
    return List.of(
        new ActuatorConfig(
            UUID.randomUUID(),
            pondId,
            RelayCode.PUMP,
            defaultPumpMode(pondType),
            EMPTY_SCHEDULES_JSON,
            now),
        new ActuatorConfig(
            UUID.randomUUID(),
            pondId,
            RelayCode.AERATOR,
            defaultAeratorMode(pondType),
            EMPTY_SCHEDULES_JSON,
            now),
        new ActuatorConfig(
            UUID.randomUUID(),
            pondId,
            RelayCode.FEEDER,
            defaultFeederMode(pondType),
            EMPTY_SCHEDULES_JSON,
            now));
  }

  private int defaultHoldSeconds(PondType pondType) {
    return switch (pondType) {
      case ORNAMENTAL -> 60;
      case NURSERY -> 45;
      case COMMERCIAL -> 60;
      case RAS -> 30;
      default -> throw new IllegalArgumentException("Unsupported pondType: " + pondType);
    };
  }

  private String defaultNotifyChannels(PondType pondType) {
    return switch (pondType) {
      case ORNAMENTAL -> WEB_ONLY_CHANNELS_JSON;
      case NURSERY, COMMERCIAL, RAS -> WEB_AND_EMAIL_CHANNELS_JSON;
      default -> throw new IllegalArgumentException("Unsupported pondType: " + pondType);
    };
  }

  private ThresholdRule defaultPhThreshold(PondType pondType, int holdSeconds) {
    return switch (pondType) {
      case ORNAMENTAL -> new ThresholdRule(6.5, 7.5, holdSeconds);
      case NURSERY -> new ThresholdRule(6.8, 7.8, holdSeconds);
      case COMMERCIAL -> new ThresholdRule(7.0, 8.5, holdSeconds);
      case RAS -> new ThresholdRule(6.8, 7.6, holdSeconds);
      default -> throw new IllegalArgumentException("Unsupported pondType: " + pondType);
    };
  }

  private ThresholdRule defaultTdsThreshold(PondType pondType, int holdSeconds) {
    // HW-002 prototype TDS Meter V1.0 measurement range: 0 - 1000 ppm.
    return switch (pondType) {
      case ORNAMENTAL -> new ThresholdRule(100.0, 400.0, holdSeconds);
      case NURSERY -> new ThresholdRule(150.0, 500.0, holdSeconds);
      case COMMERCIAL -> new ThresholdRule(200.0, 800.0, holdSeconds);
      case RAS -> new ThresholdRule(150.0, 600.0, holdSeconds);
      default -> throw new IllegalArgumentException("Unsupported pondType: " + pondType);
    };
  }

  private ThresholdRule defaultTempThreshold(PondType pondType, int holdSeconds) {
    // HW-003 measurement range: 0.0 - 60.0 C.
    return switch (pondType) {
      case ORNAMENTAL -> new ThresholdRule(24.0, 28.0, holdSeconds);
      case NURSERY -> new ThresholdRule(26.0, 30.0, holdSeconds);
      case COMMERCIAL -> new ThresholdRule(25.0, 32.0, holdSeconds);
      case RAS -> new ThresholdRule(25.0, 29.0, holdSeconds);
      default -> throw new IllegalArgumentException("Unsupported pondType: " + pondType);
    };
  }

  private ThresholdRule defaultLevelThreshold(PondType pondType, int holdSeconds) {
    // Water level percentage: 0 - 100 %.
    return switch (pondType) {
      case ORNAMENTAL -> new ThresholdRule(75.0, 95.0, holdSeconds);
      case NURSERY -> new ThresholdRule(70.0, 95.0, holdSeconds);
      case COMMERCIAL -> new ThresholdRule(60.0, 95.0, holdSeconds);
      case RAS -> new ThresholdRule(80.0, 98.0, holdSeconds);
      default -> throw new IllegalArgumentException("Unsupported pondType: " + pondType);
    };
  }

  private ControlMode defaultPumpMode(PondType pondType) {
    return switch (pondType) {
      case ORNAMENTAL -> ControlMode.MANUAL;
      case NURSERY, COMMERCIAL, RAS -> ControlMode.TIMER;
      default -> throw new IllegalArgumentException("Unsupported pondType: " + pondType);
    };
  }

  private ControlMode defaultAeratorMode(PondType pondType) {
    return switch (pondType) {
      case ORNAMENTAL -> ControlMode.MANUAL;
      case NURSERY, COMMERCIAL, RAS -> ControlMode.TIMER;
      default -> throw new IllegalArgumentException("Unsupported pondType: " + pondType);
    };
  }

  private ControlMode defaultFeederMode(PondType pondType) {
    return switch (pondType) {
      case ORNAMENTAL, NURSERY -> ControlMode.TIMER;
      case COMMERCIAL, RAS -> ControlMode.ADAPTIVE;
      default -> throw new IllegalArgumentException("Unsupported pondType: " + pondType);
    };
  }
}
