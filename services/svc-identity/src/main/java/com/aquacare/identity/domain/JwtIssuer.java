package com.aquacare.identity.domain;

/**
 * Issues RS256-signed access and step-up JWT tokens (SRS B.5.2, FR-AUTH-001).
 */
public interface JwtIssuer {

  String issueAccess(User user);

  String issueStepUp(User user, StepUpPurpose purpose, int ttlSeconds);
}
