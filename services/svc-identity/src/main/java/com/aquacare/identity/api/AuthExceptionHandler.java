package com.aquacare.identity.api;

import com.aquacare.common.web.CorrelationIdContext;
import com.aquacare.identity.application.IdentityException;
import com.fasterxml.jackson.databind.exc.UnrecognizedPropertyException;
import jakarta.validation.ConstraintViolationException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.validation.FieldError;
import org.springframework.web.HttpMediaTypeNotSupportedException;
import org.springframework.web.HttpRequestMethodNotSupportedException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.servlet.NoHandlerFoundException;
import org.springframework.web.servlet.resource.NoResourceFoundException;

/**
 * Translates identity, validation, and unexpected errors into OpenAPI Error payloads without
 * exposing internal stack traces or database details (SRS NFR-USA-002).
 */
@RestControllerAdvice
public class AuthExceptionHandler {

  private static final Logger LOGGER = LoggerFactory.getLogger(AuthExceptionHandler.class);

  @ExceptionHandler(IdentityException.class)
  ResponseEntity<ErrorResponse> handleIdentityException(IdentityException ex) {
    ResponseEntity.BodyBuilder builder = ResponseEntity.status(ex.getStatus());
    if (ex.getRetryAfterSeconds() != null) {
      builder.header(HttpHeaders.RETRY_AFTER, String.valueOf(ex.getRetryAfterSeconds()));
    }
    return builder.body(error(ex.getCode(), ex.getMessage()));
  }

  @ExceptionHandler(MethodArgumentNotValidException.class)
  ResponseEntity<ErrorResponse> handleValidation(MethodArgumentNotValidException ex) {
    FieldError fieldError = ex.getBindingResult().getFieldError();
    String message =
        fieldError != null && fieldError.getDefaultMessage() != null
            ? fieldError.getDefaultMessage()
            : "Dữ liệu yêu cầu không hợp lệ.";
    return ResponseEntity.status(HttpStatus.UNPROCESSABLE_ENTITY)
        .body(error("VALIDATION_ERROR", message));
  }

  @ExceptionHandler(ConstraintViolationException.class)
  ResponseEntity<ErrorResponse> handleConstraintViolation(ConstraintViolationException ex) {
    return ResponseEntity.status(HttpStatus.UNPROCESSABLE_ENTITY)
        .body(error("VALIDATION_ERROR", "Dữ liệu yêu cầu không hợp lệ."));
  }

  @ExceptionHandler(HttpMessageNotReadableException.class)
  ResponseEntity<ErrorResponse> handleUnreadableBody(HttpMessageNotReadableException ex) {
    Throwable cause = ex.getCause();
    if (cause instanceof UnrecognizedPropertyException unrecognized) {
      return ResponseEntity.status(HttpStatus.UNPROCESSABLE_ENTITY)
          .body(
              error(
                  "UNKNOWN_FIELD",
                  "Yêu cầu chứa trường không được phép: " + unrecognized.getPropertyName()));
    }
    return ResponseEntity.status(HttpStatus.UNPROCESSABLE_ENTITY)
        .body(error("INVALID_REQUEST_BODY", "Nội dung JSON không hợp lệ hoặc sai giá trị."));
  }

  @ExceptionHandler(HttpMediaTypeNotSupportedException.class)
  ResponseEntity<ErrorResponse> handleUnsupportedMediaType(HttpMediaTypeNotSupportedException ex) {
    return ResponseEntity.status(HttpStatus.UNSUPPORTED_MEDIA_TYPE)
        .body(error("UNSUPPORTED_MEDIA_TYPE", "Định dạng nội dung không được hỗ trợ."));
  }

  @ExceptionHandler(HttpRequestMethodNotSupportedException.class)
  ResponseEntity<ErrorResponse> handleMethodNotAllowed(HttpRequestMethodNotSupportedException ex) {
    return ResponseEntity.status(HttpStatus.METHOD_NOT_ALLOWED)
        .body(error("METHOD_NOT_ALLOWED", "Phương thức HTTP không được hỗ trợ."));
  }

  @ExceptionHandler({NoResourceFoundException.class, NoHandlerFoundException.class})
  ResponseEntity<ErrorResponse> handleNotFound(Exception ex) {
    return ResponseEntity.status(HttpStatus.NOT_FOUND)
        .body(error("NOT_FOUND", "Không tìm thấy đường dẫn yêu cầu."));
  }

  @ExceptionHandler(Exception.class)
  ResponseEntity<ErrorResponse> handleUnexpected(Exception ex) {
    LOGGER.error("Unhandled exception in svc-identity", ex);
    return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
        .body(error("INTERNAL_ERROR", "Hệ thống đang gặp sự cố. Vui lòng thử lại sau."));
  }

  private ErrorResponse error(String code, String message) {
    return new ErrorResponse(code, message, CorrelationIdContext.current().orElse(null));
  }
}
