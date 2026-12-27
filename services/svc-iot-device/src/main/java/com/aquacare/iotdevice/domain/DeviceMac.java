package com.aquacare.iotdevice.domain;

import java.util.Objects;
import java.util.regex.Pattern;

/**
 * Value object for a 48-bit ESP32 MAC address supporting both REST/event colon format
 * ({@code A1:B2:C3:D4:E5:F6}) and MQTT/storage compact format ({@code A1B2C3D4E5F6}).
 */
public final class DeviceMac {

  public static final String COLON_REGEX = "^([0-9A-F]{2}:){5}[0-9A-F]{2}$";
  public static final String COMPACT_REGEX = "^[0-9A-F]{12}$";

  private static final Pattern COLON_PATTERN = Pattern.compile(COLON_REGEX);
  private static final Pattern COMPACT_PATTERN = Pattern.compile(COMPACT_REGEX);

  private final String compact;
  private final String colonSeparated;

  private DeviceMac(String compact) {
    this.compact = compact;
    this.colonSeparated = formatColon(compact);
  }

  public static boolean isValidColonFormat(String candidate) {
    return candidate != null && COLON_PATTERN.matcher(candidate).matches();
  }

  public static boolean isValidCompactFormat(String candidate) {
    return candidate != null && COMPACT_PATTERN.matcher(candidate).matches();
  }

  public static DeviceMac parseColonFormat(String candidate) {
    if (!isValidColonFormat(candidate)) {
      throw new IllegalArgumentException(
          "Địa chỉ MAC phải đúng định dạng viết hoa XX:XX:XX:XX:XX:XX.");
    }
    return new DeviceMac(candidate.replace(":", ""));
  }

  public static DeviceMac parseCompactFormat(String candidate) {
    if (!isValidCompactFormat(candidate)) {
      throw new IllegalArgumentException(
          "Địa chỉ MAC trên MQTT phải gồm đúng 12 ký tự hex viết hoa.");
    }
    return new DeviceMac(candidate);
  }

  public String compact() {
    return compact;
  }

  public String colonSeparated() {
    return colonSeparated;
  }

  private static String formatColon(String compactMac) {
    StringBuilder builder = new StringBuilder(17);
    for (int i = 0; i < compactMac.length(); i += 2) {
      if (i > 0) {
        builder.append(':');
      }
      builder.append(compactMac, i, i + 2);
    }
    return builder.toString();
  }

  @Override
  public boolean equals(Object other) {
    if (this == other) {
      return true;
    }
    if (!(other instanceof DeviceMac that)) {
      return false;
    }
    return compact.equals(that.compact);
  }

  @Override
  public int hashCode() {
    return Objects.hash(compact);
  }

  @Override
  public String toString() {
    return colonSeparated;
  }
}
