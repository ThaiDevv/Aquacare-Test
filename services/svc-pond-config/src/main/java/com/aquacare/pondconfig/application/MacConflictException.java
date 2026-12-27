package com.aquacare.pondconfig.application;

import org.springframework.http.HttpStatus;

/**
 * Thrown when a 1-1 pond/MAC binding conflicts with an existing binding (HTTP 409).
 */
public class MacConflictException extends PondException {

  private MacConflictException(String code, String message) {
    super(HttpStatus.CONFLICT, code, message);
  }

  public static MacConflictException bindingChanged() {
    return new MacConflictException(
        "MAC_BINDING_CHANGED", "Liên kết bo đã thay đổi. Hãy kiểm tra lại MAC trước khi gỡ.");
  }

  public static MacConflictException macAlreadyBound() {
    return new MacConflictException(
        "MAC_ALREADY_BOUND", "Địa chỉ MAC đang được gắn với một ao khác.");
  }

  public static MacConflictException pondAlreadyHasMac() {
    return new MacConflictException(
        "POND_ALREADY_HAS_MAC",
        "Ao này đang gắn một bo mạch khác. Vui lòng gỡ MAC cũ trước khi gắn bo mạch mới.");
  }
}
