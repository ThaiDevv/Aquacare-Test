package com.aquacare.common.web;

import jakarta.servlet.DispatcherType;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.util.UUID;
import java.util.concurrent.TimeUnit;
import java.util.regex.Pattern;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.web.filter.OncePerRequestFilter;

/**
 * Servlet filter that enforces the AquaCare X-Correlation-ID contract across both REQUEST and ERROR
 * dispatches: reuses a valid incoming X-Correlation-ID header or generates a UUID v4, binds it to
 * SLF4J MDC, echoes it in the response header (including error responses), and logs request status
 * accurately (reporting 500 when an unhandled exception escapes).
 */
public class CorrelationIdFilter extends OncePerRequestFilter {

  public static final String REQUEST_ATTRIBUTE_NAME =
      CorrelationIdContext.class.getName() + ".CORRELATION_ID";

  private static final Logger LOGGER = LoggerFactory.getLogger(CorrelationIdFilter.class);
  private static final int MAX_CORRELATION_ID_LENGTH = 128;
  private static final Pattern SAFE_HEADER_PATTERN = Pattern.compile("^[\\x21-\\x7E]{1,128}$");

  @Override
  protected boolean shouldNotFilterErrorDispatch() {
    return false;
  }

  @Override
  protected void doFilterInternal(
      HttpServletRequest request,
      HttpServletResponse response,
      FilterChain filterChain)
      throws ServletException, IOException {
    boolean isErrorDispatch = request.getDispatcherType() == DispatcherType.ERROR;
    String correlationId = resolveForRequest(request, isErrorDispatch);
    request.setAttribute(REQUEST_ATTRIBUTE_NAME, correlationId);

    MDC.put(CorrelationIdContext.MDC_KEY, correlationId);
    response.setHeader(CorrelationIdContext.HEADER_NAME, correlationId);

    if (isErrorDispatch) {
      try {
        filterChain.doFilter(request, response);
      } finally {
        MDC.remove(CorrelationIdContext.MDC_KEY);
      }
      return;
    }

    long startNanos = System.nanoTime();
    boolean unhandledFailure = false;
    try {
      filterChain.doFilter(request, response);
    } catch (Throwable ex) {
      unhandledFailure = true;
      throw ex;
    } finally {
      int status = response.getStatus();
      if (unhandledFailure && status < 400) {
        status = HttpServletResponse.SC_INTERNAL_SERVER_ERROR;
      }
      long durationMs = TimeUnit.NANOSECONDS.toMillis(System.nanoTime() - startNanos);
      LOGGER.info(
          "HTTP {} {} -> {} ({} ms)",
          request.getMethod(),
          request.getRequestURI(),
          status,
          durationMs);
      MDC.remove(CorrelationIdContext.MDC_KEY);
    }
  }

  private String resolveForRequest(HttpServletRequest request, boolean isErrorDispatch) {
    if (isErrorDispatch) {
      Object saved = request.getAttribute(REQUEST_ATTRIBUTE_NAME);
      if (saved instanceof String savedId && !savedId.isBlank()) {
        return savedId;
      }
    }
    return resolveCorrelationId(request.getHeader(CorrelationIdContext.HEADER_NAME));
  }

  private String resolveCorrelationId(String incomingHeader) {
    if (incomingHeader == null) {
      return UUID.randomUUID().toString();
    }
    String trimmed = incomingHeader.trim();
    if (trimmed.isEmpty()
        || trimmed.length() > MAX_CORRELATION_ID_LENGTH
        || !SAFE_HEADER_PATTERN.matcher(trimmed).matches()) {
      return UUID.randomUUID().toString();
    }
    return trimmed;
  }
}
