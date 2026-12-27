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

/**
 * Aggregate root representing an aquaculture pond/tank profile and its 1-1 board MAC binding
 * (SRS FR-POND-001, Appendix B.5.2).
 */
@Entity
@Table(name = "ponds", schema = "pond_config_schema")
public class Pond {

  @Id
  @Column(name = "id", nullable = false, updatable = false)
  private UUID id;

  @Column(name = "owner_user_id", nullable = false, updatable = false)
  private UUID ownerUserId;

  @Column(name = "device_mac", length = 17)
  private String deviceMac;

  @Column(name = "pond_name", nullable = false, length = 120)
  private String pondName;

  @Enumerated(EnumType.STRING)
  @Column(name = "pond_type", nullable = false, length = 32)
  private PondType pondType;

  @Column(name = "camera_stream_url")
  private String cameraStreamUrl;

  @Column(name = "created_at", nullable = false, updatable = false)
  private Instant createdAt;

  @Column(name = "updated_at", nullable = false)
  private Instant updatedAt;

  protected Pond() {
  }

  public Pond(
      UUID id,
      UUID ownerUserId,
      String pondName,
      PondType pondType,
      String deviceMac,
      String cameraStreamUrl,
      Instant now) {
    this.id = Objects.requireNonNull(id, "id must not be null");
    this.ownerUserId = Objects.requireNonNull(ownerUserId, "ownerUserId must not be null");
    this.pondName = Objects.requireNonNull(pondName, "pondName must not be null").trim();
    this.pondType = Objects.requireNonNull(pondType, "pondType must not be null");
    this.deviceMac = deviceMac == null ? null : MacAddress.requireValid(deviceMac);
    this.cameraStreamUrl = cameraStreamUrl;
    this.createdAt = Objects.requireNonNull(now, "now must not be null");
    this.updatedAt = now;
  }

  public boolean isOwnedBy(UUID userId) {
    return ownerUserId.equals(userId);
  }

  public boolean hasDeviceBound() {
    return deviceMac != null;
  }

  public void bindDevice(String mac, Instant now) {
    this.deviceMac = MacAddress.requireValid(mac);
    this.updatedAt = Objects.requireNonNull(now, "now must not be null");
  }

  /**
   * Removes the current MAC binding if present.
   *
   * @return previously bound MAC address, or {@code null} if the pond was already unbound
   */
  public String unbindDevice(Instant now) {
    String previous = this.deviceMac;
    if (previous != null) {
      this.deviceMac = null;
      this.updatedAt = Objects.requireNonNull(now, "now must not be null");
    }
    return previous;
  }

  public void updateProfile(
      String newPondName,
      PondType newPondType,
      boolean updateCameraStreamUrl,
      String newCameraStreamUrl,
      Instant now) {
    if (newPondName != null) {
      this.pondName = newPondName.trim();
    }
    if (newPondType != null) {
      this.pondType = newPondType;
    }
    if (updateCameraStreamUrl) {
      this.cameraStreamUrl = newCameraStreamUrl;
    }
    this.updatedAt = Objects.requireNonNull(now, "now must not be null");
  }

  public UUID getId() {
    return id;
  }

  public UUID getOwnerUserId() {
    return ownerUserId;
  }

  public String getDeviceMac() {
    return deviceMac;
  }

  public String getPondName() {
    return pondName;
  }

  public PondType getPondType() {
    return pondType;
  }

  public String getCameraStreamUrl() {
    return cameraStreamUrl;
  }

  public Instant getCreatedAt() {
    return createdAt;
  }

  public Instant getUpdatedAt() {
    return updatedAt;
  }
}
