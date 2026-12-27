package com.aquacare.pondconfig.domain;

import java.util.List;

/**
 * Newly instantiated pond aggregate together with its default 4 sensor channels and 3 relays.
 */
public record PondProvisioningBundle(
    Pond pond,
    List<SensorChannelConfig> sensors,
    List<ActuatorConfig> actuators) {}
