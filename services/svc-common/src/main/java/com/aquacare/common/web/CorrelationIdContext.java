package com.aquacare.common.web;

import java.util.Optional;
import org.slf4j.MDC;

/**
 * Utility for accessing the active request's X-Correlation-ID from SLF4J MDC.
 */
public final class CorrelationIdContext {

  public static final String HEADER_NAME = "X-Correlation-ID";
  public static final String MDC_KEY = "correlationId";

  private CorrelationIdContext() {
  }

  public static Optional<String> current() {
    final String value = MDC.get(MDC_KEY);
    if (value == null || value.isBlank()) {
      return Optional.empty();
    }
    return Optional.of(value);
  }
}
