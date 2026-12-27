package com.aquacare.identity.infrastructure;

import com.aquacare.common.web.CorrelationIdContext;
import com.aquacare.identity.api.ErrorResponse;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;

/**
 * Writes standard OpenAPI Error JSON responses from Spring Security entry points/handlers.
 */
@Component
public class SecurityErrorWriter {

  private final ObjectMapper objectMapper;

  public SecurityErrorWriter(ObjectMapper objectMapper) {
    this.objectMapper = objectMapper;
  }

  public void writeUnauthorized(HttpServletRequest request, HttpServletResponse response)
      throws IOException {
    write(
        response,
        HttpStatus.UNAUTHORIZED,
        "UNAUTHORIZED",
        "Thông tin xác thực thiếu, không hợp lệ hoặc đã hết hạn.");
  }

  public void writeForbidden(HttpServletRequest request, HttpServletResponse response)
      throws IOException {
    write(
        response,
        HttpStatus.FORBIDDEN,
        "FORBIDDEN",
        "Bạn không có quyền thực hiện thao tác này.");
  }

  private void write(
      HttpServletResponse response, HttpStatus status, String code, String message)
      throws IOException {
    response.setStatus(status.value());
    response.setContentType(MediaType.APPLICATION_JSON_VALUE);
    response.setCharacterEncoding(StandardCharsets.UTF_8.name());
    String correlationId = CorrelationIdContext.current().orElse(null);
    objectMapper.writeValue(
        response.getWriter(), new ErrorResponse(code, message, correlationId));
  }
}
