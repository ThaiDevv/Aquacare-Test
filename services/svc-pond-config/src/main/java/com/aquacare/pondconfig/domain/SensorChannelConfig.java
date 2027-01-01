package com.aquacare.pondconfig.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Embedded;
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
 * Per-channel sensor configuration for a pond (SRS B.2 SENSOR_CONFIGS, B.5.2
 * SensorChannelConfig).
 * Stores Hide/Disable flags and alert thresholds without performing threshold
 * evaluation.
 */
@Entity
@Table(name = "sensor_configs", schema = "pond_config_schema")
public class SensorChannelConfig {

  @Id
  @Column(name = "id", nullable = false, updatable = false)
  private UUID id;

  @Column(name = "pond_id", nullable = false, updatable = false)
  private UUID pondId;

  @Enumerated(EnumType.STRING)
  @Column(name = "channel_code", nullable = false, updatable = false, length = 16)
  private SensorChannel channelCode;

  @Column(name = "is_hidden", nullable = false)
  private boolean hidden;

  @Column(name = "is_sampling_enabled", nullable = false)
  private boolean samplingEnabled;

  @Enumerated(EnumType.STRING)
  @Column(name = "sync_status", nullable = false, length = 32)
  private SyncStatus syncStatus;

  @Embedded
  private ThresholdRule threshold;

  @Column(name = "notify_channels", nullable = false, columnDefinition = "jsonb")
  @ColumnTransformer(write = "?::jsonb")
  private String notifyChannelsJson;

  @Column(name = "updated_at", nullable = false)
  private Instant updatedAt;

  protected SensorChannelConfig() {
  }

  public SensorChannelConfig(
      UUID id,
      UUID pondId,
      SensorChannel channelCode,
      boolean hidden,
      boolean samplingEnabled,
      SyncStatus syncStatus,
      ThresholdRule threshold,
      String notifyChannelsJson,
      Instant updatedAt) {
    this.id = Objects.requireNonNull(id, "id must not be null");
    this.pondId = Objects.requireNonNull(pondId, "pondId must not be null");
    this.channelCode = Objects.requireNonNull(channelCode, "channelCode must not be null");
    this.hidden = hidden;
    this.samplingEnabled = samplingEnabled;
    this.syncStatus = Objects.requireNonNull(syncStatus, "syncStatus must not be null");
    this.threshold = Objects.requireNonNull(threshold, "threshold must not be null");
    this.notifyChannelsJson = Objects.requireNonNull(notifyChannelsJson, "notifyChannelsJson must not be null");
    this.updatedAt = Objects.requireNonNull(updatedAt, "updatedAt must not be null");
  }

  public UUID getId() {
    return id;
  }

  public UUID getPondId() {
    return pondId;
  }

  public SensorChannel getChannelCode() {
    return channelCode;
  }

  public boolean isHidden() {
    return hidden;
  }

  public boolean isSamplingEnabled() {
    return samplingEnabled;
  }

  public SyncStatus getSyncStatus() {
    return syncStatus;
  }

  public ThresholdRule getThreshold() {
    return threshold;
  }

  public String getNotifyChannelsJson() {
    return notifyChannelsJson;
  }

  public Instant getUpdatedAt() {
    return updatedAt;
  }

  public void changeVisibility(boolean hide, Instant now) {
    hidden = hide;
    updatedAt = now;
  }

  public void changeSampling(boolean enabled, Instant now) {
    samplingEnabled = enabled;
    syncStatus = SyncStatus.PENDING_SYNC;
    updatedAt = now;
  }

  public void changeThreshold(ThresholdRule nextThreshold, Instant now) {
    Objects.requireNonNull(nextThreshold, "nextThreshold must not be null");
    nextThreshold.validate();
    threshold = nextThreshold;
    updatedAt = now;
  }

  public void changeNotifyChannels(String nextNotifyChannelsJson, Instant now) {
    notifyChannelsJson =
        Objects.requireNonNull(nextNotifyChannelsJson, "nextNotifyChannelsJson must not be null");
    updatedAt = now;
  }
}
