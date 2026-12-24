package com.aquacare.common.health;

import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.util.regex.Pattern;
import javax.sql.DataSource;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.actuate.health.Health;
import org.springframework.boot.actuate.health.HealthIndicator;

/**
 * Database readiness health indicator used by Actuator's /health/ready group. Executes a lightweight
 * query against the service's own DataSource and emits a clear, credential-redacted ERROR log with
 * active correlationId whenever the database cannot be reached.
 */
public class DatabaseReadinessHealthIndicator implements HealthIndicator {

  private static final Logger LOGGER =
      LoggerFactory.getLogger(DatabaseReadinessHealthIndicator.class);
  private static final String VALIDATION_QUERY = "SELECT 1";
  private static final int QUERY_TIMEOUT_SECONDS = 2;
  private static final Pattern PASSWORD_PARAM_PATTERN =
      Pattern.compile("(?i)(password\\s*=\\s*)([^&;\\s'\"]+)");
  private static final Pattern URL_USERINFO_PATTERN =
      Pattern.compile("(://)([^/@\\s:]+):([^/@\\s]+)(@)");

  private final DataSource dataSource;

  public DatabaseReadinessHealthIndicator(DataSource dataSource) {
    this.dataSource = dataSource;
  }

  @Override
  public Health health() {
    try (Connection connection = dataSource.getConnection();
        PreparedStatement statement = connection.prepareStatement(VALIDATION_QUERY)) {
      statement.setQueryTimeout(QUERY_TIMEOUT_SECONDS);
      try (ResultSet resultSet = statement.executeQuery()) {
        if (resultSet.next()) {
          return Health.up().build();
        }
      }
      LOGGER.error("Database readiness check returned empty result for validation query");
      return Health.down().build();
    } catch (Exception ex) {
      LOGGER.error(
          "Database readiness check failed: {} - {}",
          ex.getClass().getSimpleName(),
          rootCauseSummary(ex));
      return Health.down().build();
    }
  }

  private String rootCauseSummary(Throwable throwable) {
    Throwable current = throwable;
    while (current.getCause() != null && current.getCause() != current) {
      current = current.getCause();
    }
    String message = current.getMessage();
    if (message == null || message.isBlank()) {
      return current.getClass().getSimpleName();
    }
    String sanitized = message.replaceAll("[\\r\\n]+", " ").trim();
    sanitized = PASSWORD_PARAM_PATTERN.matcher(sanitized).replaceAll("$1***");
    sanitized = URL_USERINFO_PATTERN.matcher(sanitized).replaceAll("$1***:***$4");
    return sanitized;
  }
}
