package com.aquacare.common.security;

import java.util.UUID;

/**
 * Verifies whether an authenticated user owns a specific pond without violating
 * Schema-per-Service (SRS CON-MICRO-001, FR-AUTH-001, NFR-SEC-002).
 */
public interface PondOwnershipClient {

  boolean isOwner(UUID pondId, UUID userId, String rawBearerToken);
}
