package com.aquacare.pondconfig.domain;

/**
 * The 4 standardized water-quality sensor channels on the AquaCare Dual-MCU board with physical
 * measurement bounds from SRS v1.4 (HW-001..HW-004).
 */
public enum SensorChannel {
  PH(0.0, 14.0, "pH"),
  TDS(0.0, 1000.0, "ppm"),
  TEMP(0.0, 60.0, "°C"),
  LEVEL(0.0, 100.0, "%");

  private final double minRange;
  private final double maxRange;
  private final String unit;

  SensorChannel(double minRange, double maxRange, String unit) {
    this.minRange = minRange;
    this.maxRange = maxRange;
    this.unit = unit;
  }

  public double getMinRange() {
    return minRange;
  }

  public double getMaxRange() {
    return maxRange;
  }

  public String getUnit() {
    return unit;
  }

  /**
   * Checks that {@code [min, max]} is finite, strictly ordered, and within this channel's physical
   * measurement range.
   */
  public void validateThresholdRange(double min, double max) {
    if (!Double.isFinite(min) || !Double.isFinite(max)) {
      throw new IllegalArgumentException("Ngưỡng min/max phải là số hữu hạn.");
    }
    if (min >= max) {
      throw new IllegalArgumentException("Ngưỡng min phải nhỏ hơn ngưỡng max.");
    }
    if (min < minRange || max > maxRange) {
      throw new IllegalArgumentException(
          String.format(
              "Ngưỡng kênh %s phải nằm trong dải %.0f–%.0f %s.",
              name(), minRange, maxRange, unit));
    }
  }
}
