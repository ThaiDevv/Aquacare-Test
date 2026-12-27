package com.aquacare.pondconfig.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.Objects;
import java.util.UUID;
import org.hibernate.annotations.ColumnTransformer;

/**
 * Per-relay actuator configuration for a pond (SRS B.2 ACTUATOR_CONFIGS, B.5.2 ActuatorConfig).
 */
@Entity
@Table(name = "actuator_configs", schema = "pond_config_schema")
public class ActuatorConfig {

  @Id
  @Column(name = "id", nullable = false, updatable = false)
  private UUID id;

  @Column(name = "pond_id", nullable = false, updatable = false)
  private UUID pondId;

  @Enumerated(EnumType.STRING)
  @Column(name = "relay_code", nullable = false, updatable = false, length = 16)
  private RelayCode relayCode;

  @Enumerated(EnumType.STRING)
  @Column(name = "control_mode", nullable = false, length = 16)
  private ControlMode controlMode;

  @Column(name = "timer_schedules", nullable = false, columnDefinition = "jsonb")
  @ColumnTransformer(write = "?::jsonb")
  private String timerSchedulesJson;

  @Column(name = "updated_at", nullable = false)
  private Instant updatedAt;

  protected ActuatorConfig() {
  }

  public ActuatorConfig(
      UUID id,
      UUID pondId,
      RelayCode relayCode,
      ControlMode controlMode,
      String timerSchedulesJson,
      Instant updatedAt) {
    this.id = Objects.requireNonNull(id, "id must not be null");
    this.pondId = Objects.requireNonNull(pondId, "pondId must not be null");
    this.relayCode = Objects.requireNonNull(relayCode, "relayCode must not be null");
    this.controlMode = Objects.requireNonNull(controlMode, "controlMode must not be null");
    this.timerSchedulesJson =
        Objects.requireNonNull(timerSchedulesJson, "timerSchedulesJson must not be null");
    this.updatedAt = Objects.requireNonNull(updatedAt, "updatedAt must not be null");
  }

  public UUID getId() {
    return id;
  }

  public UUID getPondId() {
    return pondId;
  }

  public RelayCode getRelayCode() {
    return relayCode;
  }

  public ControlMode getControlMode() {
    return controlMode;
  }

  public String getTimerSchedulesJson() {
    return timerSchedulesJson;
  }

  public Instant getUpdatedAt() {
    return updatedAt;
  }
}
