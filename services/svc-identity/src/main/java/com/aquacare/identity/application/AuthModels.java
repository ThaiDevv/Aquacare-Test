package com.aquacare.identity.application;

import com.aquacare.identity.domain.UserRole;
import java.util.UUID;

/**
 * Application commands and result records for identity workflows.
 */
public final class AuthModels {

  private AuthModels() {
  }

  public record RegisterCommand(String email, String password, String fullName) {}

  public record LoginCommand(String email, String password) {}

  public record TokenPairResult(String accessToken, String refreshToken, UserRole role) {}

  public record StepUpResult(String stepUpToken, int expiresInSeconds) {}

  public record UserProfileResult(UUID id, String email, String fullName, UserRole role) {}
}
