package com.aquacare.identity.domain;

/**
 * Six RBAC roles defined in AquaCare SRS FR-AUTH-001 and OpenAPI UserRole schema.
 */
public enum UserRole {
  CUSTOMER,
  ADMIN,
  WAREHOUSE,
  DELIVERY,
  MAINTENANCE,
  SUPPORT
}
