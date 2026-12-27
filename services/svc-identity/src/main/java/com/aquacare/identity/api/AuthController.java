package com.aquacare.identity.api;

import com.aquacare.identity.api.AuthDtos.LoginRequest;
import com.aquacare.identity.api.AuthDtos.LogoutRequest;
import com.aquacare.identity.api.AuthDtos.RefreshRequest;
import com.aquacare.identity.api.AuthDtos.RegistrationRequest;
import com.aquacare.identity.api.AuthDtos.StepUpRequest;
import com.aquacare.identity.api.AuthDtos.StepUpResponse;
import com.aquacare.identity.api.AuthDtos.TokenPairResponse;
import com.aquacare.identity.api.AuthDtos.UserProfileResponse;
import com.aquacare.identity.application.AuthModels.LoginCommand;
import com.aquacare.identity.application.AuthModels.RegisterCommand;
import com.aquacare.identity.application.AuthModels.StepUpResult;
import com.aquacare.identity.application.AuthModels.TokenPairResult;
import com.aquacare.identity.application.AuthModels.UserProfileResult;
import com.aquacare.identity.application.AuthService;
import com.aquacare.identity.application.IdentityException;
import jakarta.validation.Valid;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * REST endpoints for authentication, token lifecycle, step-up confirmation, and user profile
 * (contracts/openapi.yaml v0.2.0, FR-AUTH-001).
 */
@RestController
@RequestMapping("/api/v1/auth")
public class AuthController {

  private final AuthService authService;

  public AuthController(AuthService authService) {
    this.authService = authService;
  }

  @PostMapping("/register")
  public ResponseEntity<UserProfileResponse> register(
      @Valid @RequestBody RegistrationRequest request) {
    UserProfileResult result =
        authService.register(
            new RegisterCommand(request.email(), request.password(), request.fullName()));
    return ResponseEntity.status(HttpStatus.CREATED).body(toProfileResponse(result));
  }

  @PostMapping("/login")
  public ResponseEntity<TokenPairResponse> login(@Valid @RequestBody LoginRequest request) {
    TokenPairResult result =
        authService.login(new LoginCommand(request.email(), request.password()));
    return ResponseEntity.ok(toTokenPairResponse(result));
  }

  @PostMapping("/refresh")
  public ResponseEntity<TokenPairResponse> refresh(@Valid @RequestBody RefreshRequest request) {
    TokenPairResult result = authService.refresh(request.refreshToken());
    return ResponseEntity.ok(toTokenPairResponse(result));
  }

  @PostMapping("/logout")
  public ResponseEntity<Void> logout(
      @AuthenticationPrincipal Jwt jwt, @Valid @RequestBody LogoutRequest request) {
    authService.logout(extractUserId(jwt), request.refreshToken());
    return ResponseEntity.noContent().build();
  }

  @GetMapping("/me")
  public ResponseEntity<UserProfileResponse> me(@AuthenticationPrincipal Jwt jwt) {
    return ResponseEntity.ok(toProfileResponse(authService.me(extractUserId(jwt))));
  }

  @PostMapping("/step-up")
  public ResponseEntity<StepUpResponse> stepUp(
      @AuthenticationPrincipal Jwt jwt, @Valid @RequestBody StepUpRequest request) {
    StepUpResult result =
        authService.stepUp(extractUserId(jwt), request.password(), request.purpose());
    return ResponseEntity.ok(new StepUpResponse(result.stepUpToken(), result.expiresInSeconds()));
  }

  private UUID extractUserId(Jwt jwt) {
    if (jwt == null || jwt.getSubject() == null) {
      throw IdentityException.invalidToken("Phiên đăng nhập không hợp lệ.");
    }
    try {
      return UUID.fromString(jwt.getSubject());
    } catch (IllegalArgumentException ex) {
      throw IdentityException.invalidToken("Phiên đăng nhập không hợp lệ.");
    }
  }

  private UserProfileResponse toProfileResponse(UserProfileResult result) {
    return new UserProfileResponse(result.id(), result.email(), result.fullName(), result.role());
  }

  private TokenPairResponse toTokenPairResponse(TokenPairResult result) {
    return new TokenPairResponse(result.accessToken(), result.refreshToken(), result.role());
  }
}
