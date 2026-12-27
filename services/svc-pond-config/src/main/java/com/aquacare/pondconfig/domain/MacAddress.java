package com.aquacare.pondconfig.domain;

import java.util.regex.Pattern;

/**
 * Validates uppercase colon-delimited 48-bit MAC addresses per OpenAPI MacAddress contract.
 */
public final class MacAddress {

  public static final String REGEX = "^([0-9A-F]{2}:){5}[0-9A-F]{2}$";
  private static final Pattern PATTERN = Pattern.compile(REGEX);

  private MacAddress() {
  }

  public static boolean isValid(String candidate) {
    return candidate != null && PATTERN.matcher(candidate).matches();
  }

  public static String requireValid(String candidate) {
    if (!isValid(candidate)) {
      throw new IllegalArgumentException(
          "Địa chỉ MAC phải đúng định dạng viết hoa XX:XX:XX:XX:XX:XX.");
    }
    return candidate;
  }
}
