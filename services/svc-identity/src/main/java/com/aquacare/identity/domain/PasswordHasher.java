package com.aquacare.identity.domain;

/**
 * Strategy interface for password hashing (SRS B.5.2, NFR-SEC-003).
 */
public interface PasswordHasher {

  String hash(String rawPassword);

  boolean verify(String rawPassword, String encodedHash);

  /**
   * Executes a dummy hash verification to equalize timing when a user account is not found.
   */
  void verifyDummy(String rawPassword);
}
