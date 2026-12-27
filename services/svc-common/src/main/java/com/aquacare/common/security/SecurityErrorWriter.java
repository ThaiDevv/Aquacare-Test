package com.aquacare.common.security;

import com.aquacare.common.web.CorrelationIdContext;
import com.aquacare.common.web.CorrelationIdFilter;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;
import org.springframework.http.MediaType;

/**
 * Serializes 401/403 security errors following the OpenAPI Error schema with X-Correlation-ID.
 */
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
    Map<String, Object> body = new LinkedHashMap<>();
    body.put("code", code);
    body.put("message", message);
    if (correlationId != null) {
      body.put("correlationId", correlationId);
    }
    objectMapper.writeValue(response.getWriter(), body);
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
