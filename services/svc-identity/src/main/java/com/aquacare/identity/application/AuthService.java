package com.aquacare.identity.application;

import com.aquacare.identity.application.AuthModels.LoginCommand;
import com.aquacare.identity.application.AuthModels.RegisterCommand;
import com.aquacare.identity.application.AuthModels.StepUpResult;
import com.aquacare.identity.application.AuthModels.TokenPairResult;
import com.aquacare.identity.application.AuthModels.UserProfileResult;
import com.aquacare.identity.application.LoginFailureTracker.FailureOutcome;
import com.aquacare.identity.domain.JwtIssuer;
import com.aquacare.identity.domain.PasswordHasher;
import com.aquacare.identity.domain.RefreshToken;
import com.aquacare.identity.domain.StepUpPurpose;
import com.aquacare.identity.domain.TokenHasher;
import com.aquacare.identity.domain.User;
import com.aquacare.identity.domain.UserRole;
import com.aquacare.identity.infrastructure.JwtProperties;
import com.aquacare.identity.infrastructure.RefreshTokenRepository;
import com.aquacare.identity.infrastructure.UserRepository;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

/**
 * Core authentication, session rotation/revocation, step-up confirmation, and profile service
 * (SRS FR-AUTH-001, NFR-SEC-001, NFR-SEC-003, NFR-SEC-004).
 */
@Service
public class AuthService {

  private final UserRepository userRepository;
  private final RefreshTokenRepository refreshTokenRepository;
  private final PasswordHasher passwordHasher;
  private final JwtIssuer jwtIssuer;
  private final JwtProperties jwtProperties;
  private final LoginFailureTracker loginFailureTracker;
  private final AuditWriter auditWriter;
  private final TransactionTemplate transactionTemplate;

  public AuthService(
      UserRepository userRepository,
      RefreshTokenRepository refreshTokenRepository,
      PasswordHasher passwordHasher,
      JwtIssuer jwtIssuer,
      JwtProperties jwtProperties,
      LoginFailureTracker loginFailureTracker,
      AuditWriter auditWriter,
      TransactionTemplate transactionTemplate) {
    this.userRepository = userRepository;
    this.refreshTokenRepository = refreshTokenRepository;
    this.passwordHasher = passwordHasher;
    this.jwtIssuer = jwtIssuer;
    this.jwtProperties = jwtProperties;
    this.loginFailureTracker = loginFailureTracker;
    this.auditWriter = auditWriter;
    this.transactionTemplate = transactionTemplate;
  }

  public UserProfileResult register(RegisterCommand command) {
    String email = normalizeEmail(command.email());
    String fullName = command.fullName().trim();
    if (userRepository.findByEmailIgnoreCase(email).isPresent()) {
      throw IdentityException.emailAlreadyExists();
    }

    // Hash password outside the DB transaction so Hikari connections are never held during Argon2id.
    String passwordHash = passwordHasher.hash(command.password());
    Instant now = Instant.now();
    User user = new User(UUID.randomUUID(), email, fullName, UserRole.CUSTOMER, passwordHash, now);

    try {
      User saved = transactionTemplate.execute(status -> userRepository.saveAndFlush(user));
      return toProfile(saved);
    } catch (DataIntegrityViolationException ex) {
      throw IdentityException.emailAlreadyExists();
    }
  }

  public TokenPairResult login(LoginCommand command) {
    Instant now = Instant.now();
    String email = normalizeEmail(command.email());
    User user = userRepository.findByEmailIgnoreCase(email).orElse(null);

    if (user == null) {
      passwordHasher.verifyDummy(command.password());
      auditWriter.recordLoginAuditInNewTx(
          null, Map.of("stage", "LOGIN", "outcome", "USER_NOT_FOUND"), now);
      throw IdentityException.invalidCredentials();
    }

    if (user.isLocked()) {
      auditWriter.recordLoginAuditInNewTx(
          user.getId(), Map.of("stage", "LOGIN", "outcome", "ACCOUNT_LOCKED"), now);
      throw IdentityException.accountLocked();
    }

    if (user.isTemporarilyLocked(now)) {
      long retryAfter = user.remainingLockSeconds(now);
      auditWriter.recordLoginAuditInNewTx(
          user.getId(), Map.of("stage", "LOGIN", "outcome", "TEMP_LOCKED"), now);
      throw IdentityException.tooManyAttempts(retryAfter);
    }

    if (!passwordHasher.verify(command.password(), user.getPasswordHash())) {
      FailureOutcome outcome = loginFailureTracker.recordFailure(user.getId(), now, "LOGIN");
      if (outcome.lockedNow()) {
        throw IdentityException.tooManyAttempts(outcome.retryAfterSeconds());
      }
      throw IdentityException.invalidCredentials();
    }

    return completeLogin(user.getId(), now);
  }

  public TokenPairResult refresh(String rawRefreshToken) {
    Instant now = Instant.now();
    String tokenHash = TokenHasher.sha256Hex(rawRefreshToken);

    return transactionTemplate.execute(
        status -> {
          RefreshToken existing =
              refreshTokenRepository
                  .findByTokenHashForUpdate(tokenHash)
                  .orElseThrow(
                      () ->
                          IdentityException.invalidToken(
                              "Phiên làm mới không hợp lệ hoặc đã hết hạn."));

          if (!existing.isActive(now)) {
            throw IdentityException.invalidToken("Refresh token đã bị thu hồi hoặc đã hết hạn.");
          }

          User user =
              userRepository
                  .findById(existing.getUserId())
                  .orElseThrow(IdentityException::accountLocked);
          if (user.isLocked()) {
            throw IdentityException.accountLocked();
          }

          String newRawToken = TokenHasher.generateOpaqueToken();
          RefreshToken replacement =
              new RefreshToken(
                  UUID.randomUUID(),
                  user.getId(),
                  TokenHasher.sha256Hex(newRawToken),
                  now.plusSeconds(jwtProperties.refreshTokenTtlSeconds()),
                  now);
          // Flush replacement first so replaced_by_id FK always references an existing row.
          refreshTokenRepository.saveAndFlush(replacement);
          existing.revoke(now, replacement.getId());
          refreshTokenRepository.save(existing);

          String accessToken = jwtIssuer.issueAccess(user);
          return new TokenPairResult(accessToken, newRawToken, user.getRole());
        });
  }

  public void logout(UUID currentUserId, String rawRefreshToken) {
    Instant now = Instant.now();
    String tokenHash = TokenHasher.sha256Hex(rawRefreshToken);

    transactionTemplate.executeWithoutResult(
        status -> {
          RefreshToken existing =
              refreshTokenRepository
                  .findByTokenHashForUpdate(tokenHash)
                  .orElseThrow(() -> IdentityException.invalidToken("Refresh token không hợp lệ."));

          if (!existing.getUserId().equals(currentUserId)) {
            throw IdentityException.forbidden("Bạn không có quyền thu hồi phiên này.");
          }
          if (!existing.isActive(now)) {
            throw IdentityException.invalidToken("Refresh token đã bị thu hồi hoặc đã hết hạn.");
          }

          existing.revoke(now, null);
          refreshTokenRepository.save(existing);
        });
  }

  public UserProfileResult me(UUID currentUserId) {
    User user =
        userRepository.findById(currentUserId).orElseThrow(IdentityException::accountLocked);
    if (user.isLocked()) {
      throw IdentityException.accountLocked();
    }
    return toProfile(user);
  }

  public StepUpResult stepUp(UUID currentUserId, String password, StepUpPurpose purpose) {
    Instant now = Instant.now();
    User user =
        userRepository.findById(currentUserId).orElseThrow(IdentityException::accountLocked);
    if (user.isLocked()) {
      throw IdentityException.accountLocked();
    }
    if (!purpose.isAllowedFor(user.getRole())) {
      throw IdentityException.forbidden("Vai trò hiện tại không được phép thực hiện thao tác này.");
    }
    if (user.isTemporarilyLocked(now)) {
      throw IdentityException.tooManyAttempts(user.remainingLockSeconds(now));
    }

    if (!passwordHasher.verify(password, user.getPasswordHash())) {
      FailureOutcome outcome = loginFailureTracker.recordFailure(user.getId(), now, "STEP_UP");
      if (outcome.lockedNow()) {
        throw IdentityException.tooManyAttempts(outcome.retryAfterSeconds());
      }
      throw IdentityException.invalidCredentials();
    }

    return transactionTemplate.execute(
        status -> {
          User lockedUser =
              userRepository
                  .findByIdForUpdate(user.getId())
                  .orElseThrow(IdentityException::accountLocked);
          if (lockedUser.isLocked()) {
            throw IdentityException.accountLocked();
          }
          if (lockedUser.isTemporarilyLocked(now)) {
            throw IdentityException.tooManyAttempts(lockedUser.remainingLockSeconds(now));
          }
          if (lockedUser.resetFailedLogins(now)) {
            userRepository.save(lockedUser);
          }
          int ttl = jwtProperties.stepUpTokenTtlSeconds();
          String stepUpToken = jwtIssuer.issueStepUp(lockedUser, purpose, ttl);
          return new StepUpResult(stepUpToken, ttl);
        });
  }

  private TokenPairResult completeLogin(UUID userId, Instant now) {
    return transactionTemplate.execute(
        status -> {
          User lockedUser =
              userRepository.findByIdForUpdate(userId).orElseThrow(IdentityException::accountLocked);
          if (lockedUser.isLocked()) {
            auditWriter.recordLoginAuditInNewTx(
                lockedUser.getId(), Map.of("stage", "LOGIN", "outcome", "ACCOUNT_LOCKED"), now);
            throw IdentityException.accountLocked();
          }
          if (lockedUser.isTemporarilyLocked(now)) {
            long retryAfter = lockedUser.remainingLockSeconds(now);
            auditWriter.recordLoginAuditInNewTx(
                lockedUser.getId(), Map.of("stage", "LOGIN", "outcome", "TEMP_LOCKED"), now);
            throw IdentityException.tooManyAttempts(retryAfter);
          }
          if (lockedUser.resetFailedLogins(now)) {
            userRepository.save(lockedUser);
          }

          String rawRefreshToken = TokenHasher.generateOpaqueToken();
          RefreshToken refreshToken =
              new RefreshToken(
                  UUID.randomUUID(),
                  lockedUser.getId(),
                  TokenHasher.sha256Hex(rawRefreshToken),
                  now.plusSeconds(jwtProperties.refreshTokenTtlSeconds()),
                  now);
          refreshTokenRepository.save(refreshToken);

          Map<String, Object> detail = new LinkedHashMap<>();
          detail.put("stage", "LOGIN");
          detail.put("outcome", "SUCCESS");
          detail.put("role", lockedUser.getRole().name());
          auditWriter.recordLoginAudit(lockedUser.getId(), detail, now);

          String accessToken = jwtIssuer.issueAccess(lockedUser);
          return new TokenPairResult(accessToken, rawRefreshToken, lockedUser.getRole());
        });
  }

  private String normalizeEmail(String rawEmail) {
    return rawEmail.trim().toLowerCase(Locale.ROOT);
  }

  private UserProfileResult toProfile(User user) {
    return new UserProfileResult(user.getId(), user.getEmail(), user.getFullName(), user.getRole());
  }
}
