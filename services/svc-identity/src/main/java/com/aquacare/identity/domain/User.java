package com.aquacare.identity.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.Duration;
import java.time.Instant;
import java.util.UUID;

/**
 * User account stored in identity_schema.users (SRS B.2, FR-AUTH-001).
 */
@Entity
@Table(name = "users", schema = "identity_schema")
public class User {

  @Id
  @Column(name = "id", nullable = false, updatable = false)
  private UUID id;

  @Column(name = "email", nullable = false, length = 254)
  private String email;

  @Column(name = "full_name", nullable = false, length = 120)
  private String fullName;

  @Enumerated(EnumType.STRING)
  @Column(name = "role", nullable = false, length = 32)
  private UserRole role;

  @Column(name = "password_hash", nullable = false)
  private String passwordHash;

  @Column(name = "locked", nullable = false)
  private boolean locked;

  @Column(name = "failed_login_attempts", nullable = false)
  private int failedLoginAttempts;

  @Column(name = "locked_until")
  private Instant lockedUntil;

  @Column(name = "created_at", nullable = false, updatable = false)
  private Instant createdAt;

  @Column(name = "updated_at", nullable = false)
  private Instant updatedAt;

  protected User() {
  }

  public User(
      UUID id,
      String email,
      String fullName,
      UserRole role,
      String passwordHash,
      Instant now) {
    this.id = id;
    this.email = email;
    this.fullName = fullName;
    this.role = role;
    this.passwordHash = passwordHash;
    this.locked = false;
    this.failedLoginAttempts = 0;
    this.createdAt = now;
    this.updatedAt = now;
  }

  public boolean isTemporarilyLocked(Instant now) {
    return lockedUntil != null && lockedUntil.isAfter(now);
  }

  /**
   * Records a failed password attempt, clearing an expired temporary lock first.
   *
   * @return true when this attempt triggers a new temporary lockout window
   */
  public boolean recordFailedLogin(Instant now, int maxAttempts, Duration lockoutDuration) {
    if (lockedUntil != null && !lockedUntil.isAfter(now)) {
      failedLoginAttempts = 0;
      lockedUntil = null;
    }
    failedLoginAttempts += 1;
    updatedAt = now;
    if (failedLoginAttempts >= maxAttempts) {
      lockedUntil = now.plus(lockoutDuration);
      return true;
    }
    return false;
  }

  public boolean resetFailedLogins(Instant now) {
    if (failedLoginAttempts == 0 && lockedUntil == null) {
      return false;
    }
    failedLoginAttempts = 0;
    lockedUntil = null;
    updatedAt = now;
    return true;
  }

  public long remainingLockSeconds(Instant now) {
    if (!isTemporarilyLocked(now)) {
      return 0L;
    }
    long seconds = Duration.between(now, lockedUntil).toSeconds();
    return Math.max(1L, seconds);
  }

  public UUID getId() {
    return id;
  }

  public String getEmail() {
    return email;
  }

  public String getFullName() {
    return fullName;
  }

  public UserRole getRole() {
    return role;
  }

  public String getPasswordHash() {
    return passwordHash;
  }

  public boolean isLocked() {
    return locked;
  }

  public int getFailedLoginAttempts() {
    return failedLoginAttempts;
  }

  public Instant getLockedUntil() {
    return lockedUntil;
  }

  public Instant getCreatedAt() {
    return createdAt;
  }

  public Instant getUpdatedAt() {
    return updatedAt;
  }
}
