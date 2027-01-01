package com.aquacare.iotdevice.domain;

/** Kênh cảm biến theo SensorChannel trong contracts/asyncapi.yaml. */
public enum SensorChannel {
  PH,
  TDS,
  TEMP,
  LEVEL;

  public static SensorChannel fromCode(String raw) {
    if (raw == null || raw.isBlank()) {
      return null;
    }
    return switch (raw.trim()) {
      case "PH" -> PH;
      case "TDS" -> TDS;
      case "TEMP" -> TEMP;
      case "LEVEL" -> LEVEL;
      default -> null;
    };
  }
}
