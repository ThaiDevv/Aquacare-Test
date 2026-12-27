package com.aquacare.pondconfig.infrastructure;

import com.aquacare.common.web.CorrelationIdContext;
import com.aquacare.common.web.CorrelationIdFilter;
import com.aquacare.pondconfig.api.ErrorResponse;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;

/**
 * Serializes 401/403 security errors using the OpenAPI Error schema with X-Correlation-ID.
 */
@Component
public class SecurityErrorWriter {

  private final ObjectMapper objectMapper;

  public SecurityErrorWriter(ObjectMapper objectMapper) {
    this.objectMapper = objectMapper;
  }

  public void writeUnauthorized(HttpServletRequest request, HttpServletResponse response)
      throws IOException {
    writeError(
        request,
        response,
        HttpServletResponse.SC_UNAUTHORIZED,
        "UNAUTHORIZED",
        "Thiếu hoặc không hợp lệ thông tin xác thực JWT.");
  }

  public void writeForbidden(HttpServletRequest request, HttpServletResponse response)
      throws IOException {
    writeError(
        request,
        response,
        HttpServletResponse.SC_FORBIDDEN,
        "FORBIDDEN",
        "Tài khoản không có quyền thực hiện thao tác này.");
  }

  private void writeError(
      HttpServletRequest request,
      HttpServletResponse response,
      int status,
      String code,
      String message)
      throws IOException {
    String correlationId = resolveCorrelationId(request);
    response.setStatus(status);
    response.setCharacterEncoding(StandardCharsets.UTF_8.name());
    response.setContentType(MediaType.APPLICATION_JSON_VALUE);
    if (correlationId != null) {
      response.setHeader(CorrelationIdContext.HEADER_NAME, correlationId);
    }
    objectMapper.writeValue(
        response.getWriter(), new ErrorResponse(code, message, correlationId));
  }

  private String resolveCorrelationId(HttpServletRequest request) {
    return CorrelationIdContext.current()
        .orElseGet(
            () -> {
              Object attr = request.getAttribute(CorrelationIdFilter.REQUEST_ATTRIBUTE_NAME);
              return attr instanceof String value && !value.isBlank() ? value : null;
            });
  }
}
