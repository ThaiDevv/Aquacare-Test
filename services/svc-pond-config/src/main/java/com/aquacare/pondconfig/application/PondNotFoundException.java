package com.aquacare.pondconfig.application;

import java.util.UUID;
import org.springframework.http.HttpStatus;

/**
 * Thrown when the requested pond profile does not exist (HTTP 404).
 */
public class PondNotFoundException extends PondException {

  public PondNotFoundException(UUID pondId) {
    super(HttpStatus.NOT_FOUND, "POND_NOT_FOUND", "Không tìm thấy hồ sơ ao: " + pondId + ".");
  }
}
