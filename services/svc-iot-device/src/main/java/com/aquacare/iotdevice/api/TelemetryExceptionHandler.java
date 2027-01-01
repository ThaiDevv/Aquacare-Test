package com.aquacare.iotdevice.api;

import com.aquacare.common.web.CorrelationIdContext;
import com.aquacare.common.web.CorrelationIdFilter;
import com.aquacare.iotdevice.application.DeviceCommandException;
import com.aquacare.iotdevice.application.TelemetryValidationException;
import jakarta.servlet.http.HttpServletRequest;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.AuthenticationException;
import org.springframework.web.HttpRequestMethodNotSupportedException;
import org.springframework.web.bind.MissingServletRequestParameterException;
import org.springframework.web.bind.ServletRequestBindingException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;
import org.springframework.web.servlet.resource.NoResourceFoundException;

/**
 * Ánh xạ lỗi của API lịch sử số đo sang Error của OpenAPI mà không lộ chi tiết hạ tầng (SRS
 * NFR-USA-002).
 */
@RestControllerAdvice
public class TelemetryExceptionHandler {

  private static final Logger LOGGER = LoggerFactory.getLogger(TelemetryExceptionHandler.class);

  @ExceptionHandler(TelemetryValidationException.class)
  public ResponseEntity<ErrorResponse> handleValidation(
      TelemetryValidationException ex, HttpServletRequest request) {
    return buildError(ex.getStatus(), ex.getErrorCode(), ex.getMessage(), request);
  }

  @ExceptionHandler(DeviceCommandException.class)
  public ResponseEntity<ErrorResponse> handleDeviceCommand(
      DeviceCommandException ex, HttpServletRequest request) {
    return buildError(ex.getStatus(), ex.getErrorCode(), ex.getMessage(), request);
  }

  @ExceptionHandler(HttpMessageNotReadableException.class)
  public ResponseEntity<ErrorResponse> handleNotReadable(
      HttpMessageNotReadableException ex, HttpServletRequest request) {
    return buildError(
        HttpStatus.UNPROCESSABLE_ENTITY,
        "VALIDATION_ERROR",
        "Nội dung JSON của yêu cầu không hợp lệ.",
        request);
  }

  @ExceptionHandler(MethodArgumentTypeMismatchException.class)
  public ResponseEntity<ErrorResponse> handleTypeMismatch(
      MethodArgumentTypeMismatchException ex, HttpServletRequest request) {
    return buildError(
        HttpStatus.UNPROCESSABLE_ENTITY,
        "VALIDATION_ERROR",
        "Tham số '" + ex.getName() + "' không đúng định dạng.",
        request);
  }

  @ExceptionHandler({
      MissingServletRequestParameterException.class,
      ServletRequestBindingException.class
  })
  public ResponseEntity<ErrorResponse> handleRequestBinding(
      Exception ex, HttpServletRequest request) {
    return buildError(
        HttpStatus.UNPROCESSABLE_ENTITY,
        "VALIDATION_ERROR",
        "Thiếu hoặc không hợp lệ tham số bắt buộc của yêu cầu.",
        request);
  }

  @ExceptionHandler(HttpRequestMethodNotSupportedException.class)
  public ResponseEntity<ErrorResponse> handleMethodNotSupported(
      HttpRequestMethodNotSupportedException ex, HttpServletRequest request) {
    return buildError(
        HttpStatus.METHOD_NOT_ALLOWED,
        "METHOD_NOT_ALLOWED",
        "Phương thức HTTP không được hỗ trợ cho đường dẫn này.",
        request);
  }

  @ExceptionHandler(NoResourceFoundException.class)
  public ResponseEntity<ErrorResponse> handleNoResource(
      NoResourceFoundException ex, HttpServletRequest request) {
    return buildError(
        HttpStatus.NOT_FOUND, "NOT_FOUND", "Không tìm thấy tài nguyên được yêu cầu.", request);
  }

  @ExceptionHandler(AccessDeniedException.class)
  public ResponseEntity<ErrorResponse> handleAccessDenied(
      AccessDeniedException ex, HttpServletRequest request) {
    return buildError(
        HttpStatus.FORBIDDEN,
        "FORBIDDEN",
        "Tài khoản không có quyền thực hiện thao tác này.",
        request);
  }

  @ExceptionHandler(AuthenticationException.class)
  public ResponseEntity<ErrorResponse> handleAuthentication(
      AuthenticationException ex, HttpServletRequest request) {
    return buildError(
        HttpStatus.UNAUTHORIZED,
        "UNAUTHORIZED",
        "Thiếu hoặc không hợp lệ thông tin xác thực JWT.",
        request);
  }

  @ExceptionHandler(Exception.class)
  public ResponseEntity<ErrorResponse> handleUnexpected(Exception ex, HttpServletRequest request) {
    LOGGER.error(
        "Unexpected error while handling {} {}", request.getMethod(), request.getRequestURI(), ex);
    return buildError(
        HttpStatus.INTERNAL_SERVER_ERROR,
        "INTERNAL_ERROR",
        "Hệ thống gặp sự cố tạm thời. Vui lòng thử lại sau.",
        request);
  }

  private ResponseEntity<ErrorResponse> buildError(
      HttpStatus status, String code, String message, HttpServletRequest request) {
    String correlationId = resolveCorrelationId(request);
    return ResponseEntity.status(status).body(new ErrorResponse(code, message, correlationId));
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
