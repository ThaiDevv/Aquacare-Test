package com.aquacare.pondconfig.application;

import java.sql.SQLException;
import java.util.Locale;
import java.util.Optional;
import org.hibernate.exception.ConstraintViolationException;
import org.springframework.dao.DataIntegrityViolationException;

/**
 * Translates PostgreSQL / Hibernate constraint violations into domain PondExceptions without
 * exposing raw database diagnostics (SRS NFR-USA-002, FR-POND-001).
 */
public final class DatabaseConstraintTranslator {

  private static final int MAX_CAUSE_DEPTH = 20;
  private static final String SQLSTATE_UNIQUE_VIOLATION = "23505";
  private static final String SQLSTATE_FOREIGN_KEY_VIOLATION = "23503";
  private static final String SQLSTATE_CHECK_VIOLATION = "23514";

  private DatabaseConstraintTranslator() {
  }

  public static Optional<PondException> translate(DataIntegrityViolationException ex) {
    Throwable current = ex;
    int depth = 0;
    while (current != null && depth < MAX_CAUSE_DEPTH) {
      if (current instanceof ConstraintViolationException cve) {
        Optional<PondException> mapped = mapByConstraintName(cve.getConstraintName());
        if (mapped.isPresent()) {
          return mapped;
        }
      }
      if (current instanceof SQLException sqlEx) {
        Optional<PondException> mapped = mapBySqlException(sqlEx);
        if (mapped.isPresent()) {
          return mapped;
        }
      }
      current = current.getCause();
      depth += 1;
    }
    return Optional.empty();
  }

  private static Optional<PondException> mapByConstraintName(String constraintName) {
    if (constraintName == null || constraintName.isBlank()) {
      return Optional.empty();
    }
    String normalized = constraintName.toLowerCase(Locale.ROOT);
    if (normalized.contains("uq_ponds_device_mac")) {
      return Optional.of(MacConflictException.macAlreadyBound());
    }
    if (normalized.contains("fk_ponds_device_mac")) {
      return Optional.of(InvalidMacException.notProvisioned());
    }
    if (normalized.contains("chk_ponds_device_mac_format")) {
      return Optional.of(InvalidMacException.invalidFormat());
    }
    return Optional.empty();
  }

  private static Optional<PondException> mapBySqlException(SQLException sqlEx) {
    String sqlState = sqlEx.getSQLState();
    String detail = sqlEx.getMessage() == null ? "" : sqlEx.getMessage().toLowerCase(Locale.ROOT);
    if (SQLSTATE_UNIQUE_VIOLATION.equals(sqlState)) {
      if (detail.contains("uq_ponds_device_mac") || detail.contains("device_mac")) {
        return Optional.of(MacConflictException.macAlreadyBound());
      }
    }
    if (SQLSTATE_FOREIGN_KEY_VIOLATION.equals(sqlState)) {
      if (detail.contains("fk_ponds_device_mac")
          || detail.contains("provisioned_mac_projection")) {
        return Optional.of(InvalidMacException.notProvisioned());
      }
    }
    if (SQLSTATE_CHECK_VIOLATION.equals(sqlState)) {
      if (detail.contains("chk_ponds_device_mac_format")) {
        return Optional.of(InvalidMacException.invalidFormat());
      }
      return Optional.of(new PondValidationException("Dữ liệu hồ sơ ao không hợp lệ."));
    }
    return Optional.empty();
  }
}
