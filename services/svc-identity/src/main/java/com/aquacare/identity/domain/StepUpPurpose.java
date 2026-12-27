package com.aquacare.identity.domain;

/**
 * Supported purposes for short-lived step-up confirmation tokens (/api/v1/auth/step-up).
 */
public enum StepUpPurpose {
  EMERGENCY_FEED(UserRole.CUSTOMER),
  OTA_RELEASE(UserRole.ADMIN);

  private final UserRole requiredRole;

  StepUpPurpose(UserRole requiredRole) {
    this.requiredRole = requiredRole;
  }

  public boolean isAllowedFor(UserRole role) {
    return requiredRole == role;
  }
}
