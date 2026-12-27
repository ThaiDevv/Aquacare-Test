package com.aquacare.pondconfig.application;

import org.springframework.http.HttpStatus;

/**
 * Thrown when an authenticated user attempts to access or bind a resource owned by another account
 * (HTTP 403).
 */
public class PondAccessDeniedException extends PondException {

  private PondAccessDeniedException(String message) {
    super(HttpStatus.FORBIDDEN, "FORBIDDEN", message);
  }

  public static PondAccessDeniedException notPondOwner() {
    return new PondAccessDeniedException("Bạn không có quyền thao tác trên hồ sơ ao này.");
  }

  public static PondAccessDeniedException deviceOwnedByAnotherAccount() {
    return new PondAccessDeniedException("Thiết bị MAC này thuộc quyền sở hữu của tài khoản khác.");
  }
}
