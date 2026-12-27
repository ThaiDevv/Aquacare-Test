package com.aquacare.identity.infrastructure;

import com.aquacare.identity.domain.PasswordHasher;
import com.aquacare.identity.domain.User;
import com.aquacare.identity.domain.UserRole;
import java.time.Instant;
import java.util.List;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Component;

/**
 * Opt-in initializer seeding one sample account per RBAC role when SEED_USERS_ENABLED=true.
 * Passwords are supplied exclusively via SEED_USER_PASSWORD and are never logged or committed.
 */
@Component
@ConditionalOnProperty(name = "aquacare.security.seed.enabled", havingValue = "true")
public class SeedUsersInitializer implements ApplicationRunner {

  private static final Logger LOGGER = LoggerFactory.getLogger(SeedUsersInitializer.class);
  private static final int MIN_PASSWORD_LENGTH = 8;
  private static final int MAX_PASSWORD_LENGTH = 128;

  private static final List<SeedAccount> SEED_ACCOUNTS =
      List.of(
          new SeedAccount("customer@aquacare.local", "AquaCare Customer", UserRole.CUSTOMER),
          new SeedAccount("admin@aquacare.local", "AquaCare Admin", UserRole.ADMIN),
          new SeedAccount("warehouse@aquacare.local", "AquaCare Warehouse", UserRole.WAREHOUSE),
          new SeedAccount("delivery@aquacare.local", "AquaCare Delivery", UserRole.DELIVERY),
          new SeedAccount(
              "maintenance@aquacare.local", "AquaCare Maintenance", UserRole.MAINTENANCE),
          new SeedAccount("support@aquacare.local", "AquaCare Support", UserRole.SUPPORT));

  private final SeedProperties seedProperties;
  private final UserRepository userRepository;
  private final PasswordHasher passwordHasher;

  public SeedUsersInitializer(
      SeedProperties seedProperties,
      UserRepository userRepository,
      PasswordHasher passwordHasher) {
    this.seedProperties = seedProperties;
    this.userRepository = userRepository;
    this.passwordHasher = passwordHasher;
  }

  @Override
  public void run(ApplicationArguments args) {
    String password = seedProperties.password();
    if (password == null
        || password.isBlank()
        || password.length() < MIN_PASSWORD_LENGTH
        || password.length() > MAX_PASSWORD_LENGTH) {
      throw new IllegalStateException(
          "SEED_USERS_ENABLED=true requires SEED_USER_PASSWORD (length 8..128 characters).");
    }

    Instant now = Instant.now();
    for (SeedAccount account : SEED_ACCOUNTS) {
      if (userRepository.findByEmailIgnoreCase(account.email()).isPresent()) {
        continue;
      }
      String hash = passwordHasher.hash(password);
      User user =
          new User(
              UUID.randomUUID(),
              account.email(),
              account.fullName(),
              account.role(),
              hash,
              now);
      try {
        userRepository.saveAndFlush(user);
        LOGGER.info("Seeded sample account email={} role={}", account.email(), account.role());
      } catch (DataIntegrityViolationException ex) {
        LOGGER.debug("Sample account already exists email={}", account.email());
      }
    }
  }

  private record SeedAccount(String email, String fullName, UserRole role) {}
}
