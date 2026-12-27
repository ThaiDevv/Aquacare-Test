package com.aquacare.identity.api;

import com.aquacare.identity.domain.StepUpPurpose;
import com.aquacare.identity.domain.UserRole;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.util.UUID;

/**
 * Request and response DTOs matching contracts/openapi.yaml (v0.2.0) identity schemas.
 */
public final class AuthDtos {

  private AuthDtos() {
  }

  public record RegistrationRequest(
      @NotBlank(message = "Email không được để trống.")
      @Email(message = "Email không đúng định dạng.")
      @Size(max = 254, message = "Email vượt quá độ dài cho phép.")
      String email,
      @NotBlank(message = "Mật khẩu không được để trống.")
      @Size(min = 8, max = 128, message = "Mật khẩu phải dài từ 8 đến 128 ký tự.")
      String password,
      @NotBlank(message = "Họ tên không được để trống.")
      @Size(max = 120, message = "Họ tên vượt quá 120 ký tự.")
      String fullName) {}

  public record LoginRequest(
      @NotBlank(message = "Email không được để trống.")
      @Email(message = "Email không đúng định dạng.")
      @Size(max = 254, message = "Email vượt quá độ dài cho phép.")
      String email,
      @NotBlank(message = "Mật khẩu không được để trống.")
      @Size(max = 128, message = "Mật khẩu vượt quá độ dài cho phép.")
      String password) {}

  public record RefreshRequest(
      @NotBlank(message = "Refresh token không được để trống.")
      String refreshToken) {}

  public record LogoutRequest(
      @NotBlank(message = "Refresh token không được để trống.")
      String refreshToken) {}

  public record StepUpRequest(
      @NotBlank(message = "Mật khẩu không được để trống.")
      @Size(max = 128, message = "Mật khẩu vượt quá độ dài cho phép.")
      String password,
      @NotNull(message = "Mục đích xác nhận không được để trống.")
      StepUpPurpose purpose) {}

  public record UserProfileResponse(UUID id, String email, String fullName, UserRole role) {}

  public record TokenPairResponse(String accessToken, String refreshToken, UserRole role) {}

  public record StepUpResponse(String stepUpToken, int expiresInSeconds) {}
}
