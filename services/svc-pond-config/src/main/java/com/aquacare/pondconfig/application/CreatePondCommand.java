package com.aquacare.pondconfig.application;

import com.aquacare.pondconfig.domain.PondType;

/**
 * Validated input command for creating a new pond profile with an initial 1-1 MAC binding.
 */
public record CreatePondCommand(
    String pondName, PondType pondType, String deviceMac, String cameraStreamUrl) {}
