package com.aquacare.identity.infrastructure;

import com.aquacare.identity.domain.PasswordHasher;
import java.util.UUID;
import java.util.concurrent.Semaphore;
import org.springframework.security.crypto.argon2.Argon2PasswordEncoder;
import org.springframework.stereotype.Component;

/**
 * Argon2id PasswordHasher implementation with bounded concurrency to protect -Xmx256m containers
 * (SRS B.5.2, NFR-SEC-003).
 */
@Component
public class Argon2idHasher implements PasswordHasher {

  private final Argon2PasswordEncoder encoder;
  private final Semaphore concurrencyGuard;
  private final String dummyHash;

  public Argon2idHasher(Argon2Properties properties) {
    this.encoder =
        new Argon2PasswordEncoder(
            properties.saltLength(),
            properties.hashLength(),
            properties.parallelism(),
            properties.memoryKb(),
            properties.iterations());
    this.concurrencyGuard = new Semaphore(properties.maxConcurrentHashes(), true);
    this.dummyHash = this.encoder.encode(UUID.randomUUID().toString());
  }

  @Override
  public String hash(String rawPassword) {
    acquire();
    try {
      return encoder.encode(rawPassword);
    } finally {
      concurrencyGuard.release();
    }
  }

  @Override
  public boolean verify(String rawPassword, String encodedHash) {
    acquire();
    try {
      return encoder.matches(rawPassword, encodedHash);
    } finally {
      concurrencyGuard.release();
    }
  }

  @Override
  public void verifyDummy(String rawPassword) {
    verify(rawPassword, dummyHash);
  }

  private void acquire() {
    try {
      concurrencyGuard.acquire();
    } catch (InterruptedException ex) {
      Thread.currentThread().interrupt();
      throw new IllegalStateException("Interrupted while waiting for Argon2id slot", ex);
    }
  }
}
