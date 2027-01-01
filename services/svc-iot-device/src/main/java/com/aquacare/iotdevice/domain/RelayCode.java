package com.aquacare.iotdevice.domain;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Rơ-le điều khiển thủ công trên bo mạch (SRS FR-DEV-001, contracts/openapi.yaml). Bit 0 là PUMP,
 * bit 1 là AERATOR (máy cho ăn đi qua svc-feeding-vision, không mở trực tiếp ở API rơ-le).
 */
public enum RelayCode {
  PUMP(1),
  AERATOR(2);

  private final int bitMask;

  RelayCode(int bitMask) {
    this.bitMask = bitMask;
  }

  public int bitMask() {
    return bitMask;
  }

  public boolean isOn(int relayBitmap) {
    return (relayBitmap & bitMask) != 0;
  }

  public int applyTo(int currentBitmap, boolean on) {
    return on ? (currentBitmap | bitMask) : (currentBitmap & ~bitMask);
  }

  public static RelayCode parseStrict(String raw) {
    if (raw == null || raw.isBlank()) {
      throw new IllegalArgumentException("relay chỉ chấp nhận PUMP hoặc AERATOR");
    }
    return switch (raw.trim()) {
      case "PUMP" -> PUMP;
      case "AERATOR" -> AERATOR;
      default -> throw new IllegalArgumentException("relay chỉ chấp nhận PUMP hoặc AERATOR");
    };
  }

  public static Map<String, Boolean> toMap(int relayBitmap) {
    Map<String, Boolean> relays = new LinkedHashMap<>();
    relays.put(PUMP.name(), PUMP.isOn(relayBitmap));
    relays.put(AERATOR.name(), AERATOR.isOn(relayBitmap));
    return relays;
  }
}
