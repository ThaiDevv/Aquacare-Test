package com.aquacare.pondconfig.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Embeddable;

/**
 * Value object holding min/max safe bounds and hysteresis hold duration (SRS B.5.2).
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
    this.min = min;
    this.max = max;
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
