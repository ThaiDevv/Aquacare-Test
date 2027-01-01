package com.aquacare.pondconfig.application;

import com.aquacare.pondconfig.domain.Pond;
import com.aquacare.pondconfig.domain.SensorChannelConfig;
import com.aquacare.pondconfig.domain.WidgetCard;
import java.util.List;

/**
 * Read projection combining a Pond aggregate with its 4 ordered sensor channel configurations.
 */
public record PondDetails(Pond pond, List<SensorChannelConfig> sensors, List<WidgetCard> layout) {}
