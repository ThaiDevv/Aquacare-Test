package com.aquacare.common.config;

import java.util.LinkedHashMap;
import java.util.Map;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.env.EnvironmentPostProcessor;
import org.springframework.core.env.ConfigurableEnvironment;
import org.springframework.core.env.MapPropertySource;
import org.springframework.core.env.MutablePropertySources;
import org.springframework.core.env.StandardEnvironment;

/**
 * Maps optional non-empty OOP-3 Flyway environment variables (FLYWAY_URL, FLYWAY_USER,
 * FLYWAY_PASSWORD) to Spring Boot's spring.flyway.* properties without overriding higher-priority
 * CLI arguments, JVM system properties, or SPRING_FLYWAY_* variables.
 */
public class FlywayEnvEnvironmentPostProcessor implements EnvironmentPostProcessor {

  private static final String PROPERTY_SOURCE_NAME = "aquacareFlywayEnvDefaults";

  @Override
  public void postProcessEnvironment(
      ConfigurableEnvironment environment,
      SpringApplication application) {
    Map<String, Object> defaults = new LinkedHashMap<>();
    mapIfUnset(environment, "FLYWAY_URL", "spring.flyway.url", true, defaults);
    mapIfUnset(environment, "FLYWAY_USER", "spring.flyway.user", true, defaults);
    mapIfUnset(environment, "FLYWAY_PASSWORD", "spring.flyway.password", false, defaults);

    if (defaults.isEmpty()) {
      return;
    }
    MapPropertySource source = new MapPropertySource(PROPERTY_SOURCE_NAME, defaults);
    MutablePropertySources sources = environment.getPropertySources();
    if (sources.contains(StandardEnvironment.SYSTEM_ENVIRONMENT_PROPERTY_SOURCE_NAME)) {
      sources.addAfter(StandardEnvironment.SYSTEM_ENVIRONMENT_PROPERTY_SOURCE_NAME, source);
    } else {
      sources.addLast(source);
    }
  }

  private void mapIfUnset(
      ConfigurableEnvironment environment,
      String envKey,
      String targetProperty,
      boolean trimWhitespace,
      Map<String, Object> defaults) {
    String existing = environment.getProperty(targetProperty);
    if (existing != null && !existing.isEmpty()) {
      return;
    }
    String raw = environment.getProperty(envKey);
    if (raw == null) {
      return;
    }
    String cleaned = raw.replace("\r", "");
    if (trimWhitespace) {
      cleaned = cleaned.trim();
    }
    if (!cleaned.isEmpty()) {
      defaults.put(targetProperty, cleaned);
    }
  }
}
