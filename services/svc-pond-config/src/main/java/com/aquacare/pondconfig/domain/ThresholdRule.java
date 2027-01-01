package com.aquacare.pondconfig.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Embeddable;

/**
 * Value object holding min/max safe bounds and hysteresis hold duration (SRS
 * B.5.2).
 */
@Embeddable
public class ThresholdRule {

  @Column(name = "min_threshold", nullable = false)
  private double min;

  @Column(name = "max_threshold", nullable = false)
  private double max;

  @Column(name = "hold_seconds", nullable = false)
  private int holdSeconds;

  protected ThresholdRule() {
  }

  public ThresholdRule(double min, double max, int holdSeconds) {
    this.min = normalizeZero(min);
    this.max = normalizeZero(max);
    this.holdSeconds = holdSeconds;
    validate();
  }

  public void validate() {
    if (!Double.isFinite(min) || !Double.isFinite(max)) {
      throw new IllegalArgumentException("Ngưỡng min/max phải là số hữu hạn.");
    }
    if (min >= max) {
      throw new IllegalArgumentException("Ngưỡng min phải nhỏ hơn ngưỡng max.");
    }
    if (holdSeconds < 0) {
      throw new IllegalArgumentException("Thời gian duy trì ngưỡng không được âm.");
    }
  }

  /** Compares bounds and hold duration using {@link Double#compare} to avoid {@code -0.0} drift. */
  public boolean sameRule(ThresholdRule other) {
    return other != null
        && Double.compare(this.min, other.min) == 0
        && Double.compare(this.max, other.max) == 0
        && this.holdSeconds == other.holdSeconds;
  }

  private static double normalizeZero(double value) {
    return value == 0.0 ? 0.0 : value;
  }

  public double getMin() {
    return min;
  }

  public double getMax() {
    return max;
  }

  public int getHoldSeconds() {
    return holdSeconds;
  }
}
