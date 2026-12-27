package com.aquacare.pondconfig.application;

import org.springframework.http.HttpStatus;

/**
 * Thrown when a MAC address fails syntax validation or is absent from provisioned_mac_projection
 * (HTTP 422, OpenAPI InvalidMac).
 */
public class InvalidMacException extends PondException {

  private InvalidMacException(String code, String message) {
    super(HttpStatus.UNPROCESSABLE_ENTITY, code, message);
  }

  public static InvalidMacException invalidFormat() {
    return new InvalidMacException(
        "INVALID_MAC", "Địa chỉ MAC không đúng định dạng XX:XX:XX:XX:XX:XX (chữ hoa).");
  }

  public static InvalidMacException notProvisioned() {
    return new InvalidMacException(
        "MAC_NOT_PROVISIONED", "Địa chỉ MAC không có trong danh mục thiết bị hợp lệ.");
  }

  public static InvalidMacException notReadyForBinding() {
    return new InvalidMacException(
        "MAC_NOT_READY", "Thiết bị MAC chưa ở trạng thái sẵn sàng để gắn vào ao.");
  }
}
