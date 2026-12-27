package com.aquacare.identity.application;

import com.aquacare.identity.domain.User;
import com.aquacare.identity.infrastructure.LockoutProperties;
import com.aquacare.identity.infrastructure.UserRepository;
import java.time.Duration;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

/**
 * Persists failed login/step-up attempts and lockout audits in an independent transaction so they
 * commit even when AuthService throws 401 or 429.
 */
@Service
public class LoginFailureTracker {

  private final UserRepository userRepository;
  private final AuditWriter auditWriter;
  private final LockoutProperties lockoutProperties;

  public LoginFailureTracker(
      UserRepository userRepository,
      AuditWriter auditWriter,
      LockoutProperties lockoutProperties) {
    this.userRepository = userRepository;
    this.auditWriter = auditWriter;
    this.lockoutProperties = lockoutProperties;
  }

  @Transactional(propagation = Propagation.REQUIRES_NEW)
  public FailureOutcome recordFailure(UUID userId, Instant now, String stage) {
    User user = userRepository.findByIdForUpdate(userId).orElse(null);
    if (user == null) {
      return new FailureOutcome(false, 0L);
    }
    if (user.isTemporarilyLocked(now)) {
      long retryAfter = user.remainingLockSeconds(now);
      writeAudit(user.getId(), stage, "TEMP_LOCKED", user.getFailedLoginAttempts(), now);
      return new FailureOutcome(true, retryAfter);
    }
    boolean lockedNow =
        user.recordFailedLogin(
            now,
            lockoutProperties.maxFailedAttempts(),
            Duration.ofSeconds(lockoutProperties.lockoutSeconds()));
    userRepository.save(user);
    long retryAfter = lockedNow ? user.remainingLockSeconds(now) : 0L;
    writeAudit(
        user.getId(),
        stage,
        lockedNow ? "LOCKED" : "FAILURE",
        user.getFailedLoginAttempts(),
        now);
    return new FailureOutcome(lockedNow, retryAfter);
  }

  private void writeAudit(
      UUID userId, String stage, String outcome, int failedAttempts, Instant now) {
    Map<String, Object> detail = new LinkedHashMap<>();
    detail.put("stage", stage);
    detail.put("outcome", outcome);
    detail.put("failedAttempts", failedAttempts);
    auditWriter.recordLoginAudit(userId, detail, now);
  }

  public record FailureOutcome(boolean lockedNow, long retryAfterSeconds) {}
}
