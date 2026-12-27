package com.aquacare.pondconfig.application;

import com.aquacare.pondconfig.domain.PondType;

/**
 * Validated partial update command for PATCH /ponds/{pondId}. Preserves MAC binding untouched.
 */
public record UpdatePondCommand(
    String pondName,
    PondType pondType,
    boolean updateCameraStreamUrl,
    String cameraStreamUrl) {}
