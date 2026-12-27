package com.aquacare.pondconfig.api;

import com.aquacare.common.web.CorrelationIdContext;
import com.aquacare.common.web.CorrelationIdFilter;
import com.aquacare.pondconfig.application.DatabaseConstraintTranslator;
import com.aquacare.pondconfig.application.PondException;
import jakarta.servlet.http.HttpServletRequest;
import java.util.Optional;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.AuthenticationException;
import org.springframework.web.HttpMediaTypeNotSupportedException;
import org.springframework.web.HttpRequestMethodNotSupportedException;
import org.springframework.web.bind.MissingServletRequestParameterException;
import org.springframework.web.bind.ServletRequestBindingException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;
import org.springframework.web.servlet.resource.NoResourceFoundException;

/**
 * Translates domain, validation, concurrency, and web errors into OpenAPI Error responses without
 * leaking raw infrastructure details (SRS NFR-USA-002).
 */
@RestControllerAdvice
public class PondExceptionHandler {

  private static final Logger LOGGER = LoggerFactory.getLogger(PondExceptionHandler.class);

  @ExceptionHandler(PondException.class)
  public ResponseEntity<ErrorResponse> handlePondException(
      PondException ex, HttpServletRequest request) {
    return buildError(ex.getStatus(), ex.getErrorCode(), ex.getMessage(), request);
  }

  @ExceptionHandler(DataIntegrityViolationException.class)
  public ResponseEntity<ErrorResponse> handleDataIntegrityViolation(
      DataIntegrityViolationException ex, HttpServletRequest request) {
    Optional<PondException> translated = DatabaseConstraintTranslator.translate(ex);
    if (translated.isPresent()) {
      PondException mapped = translated.get();
      return buildError(mapped.getStatus(), mapped.getErrorCode(), mapped.getMessage(), request);
    }
    LOGGER.warn("Unhandled database integrity violation: {}", ex.getMessage());
    return buildError(
        HttpStatus.CONFLICT,
        "DATA_CONFLICT",
        "Yêu cầu xung đột với trạng thái dữ liệu hiện tại.",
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

  @ExceptionHandler(HttpMessageNotReadableException.class)
  public ResponseEntity<ErrorResponse> handleUnreadableBody(
      HttpMessageNotReadableException ex, HttpServletRequest request) {
    return buildError(
        HttpStatus.UNPROCESSABLE_ENTITY,
        "VALIDATION_ERROR",
        "Nội dung JSON của yêu cầu không hợp lệ hoặc bị thiếu.",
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

  @ExceptionHandler(HttpMediaTypeNotSupportedException.class)
  public ResponseEntity<ErrorResponse> handleUnsupportedMediaType(
      HttpMediaTypeNotSupportedException ex, HttpServletRequest request) {
    return buildError(
        HttpStatus.UNSUPPORTED_MEDIA_TYPE,
        "UNSUPPORTED_MEDIA_TYPE",
        "Nội dung yêu cầu phải có Content-Type là application/json.",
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
    LOGGER.error("Unexpected error while handling {} {}", request.getMethod(), request.getRequestURI(), ex);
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
