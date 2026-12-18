package com.aquacare.common.config;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.boot.SpringApplication;
import org.springframework.core.env.MapPropertySource;
import org.springframework.core.env.StandardEnvironment;

/**
 * Unit tests for {@link FlywayEnvEnvironmentPostProcessor} (TC-OOP4-03C).
 */
class FlywayEnvEnvironmentPostProcessorTest {

  private static final String DEFAULT_SOURCE = "aquacareFlywayEnvDefaults";

  private final FlywayEnvEnvironmentPostProcessor processor =
      new FlywayEnvEnvironmentPostProcessor();

  @Test
  void shouldMapFlywayEnvironmentVariablesAndPreservePasswordWhitespace() {
    StandardEnvironment env = new StandardEnvironment();
    env.getPropertySources().addFirst(new MapPropertySource("testEnv", Map.of(
        "FLYWAY_URL", "  jdbc:postgresql://db:5432/postgres  ",
        "FLYWAY_USER", "  aquacare_migrator \r",
        "FLYWAY_PASSWORD", "  pass with spaces \r")));

    processor.postProcessEnvironment(env, new SpringApplication());

    assertThat(env.getProperty("spring.flyway.url"))
        .isEqualTo("jdbc:postgresql://db:5432/postgres");
    assertThat(env.getProperty("spring.flyway.user")).isEqualTo("aquacare_migrator");
    assertThat(env.getProperty("spring.flyway.password")).isEqualTo("  pass with spaces ");
    assertThat(env.getPropertySources().contains(DEFAULT_SOURCE)).isTrue();
  }

  @Test
  void shouldNotOverrideHigherPrioritySpringFlywayProperties() {
    StandardEnvironment env = new StandardEnvironment();
    env.getPropertySources().addFirst(new MapPropertySource("higherPriority", Map.of(
        "spring.flyway.url", "jdbc:postgresql://override:5432/override",
        "spring.flyway.user", "override_user",
        "spring.flyway.password", "override_pass",
        "FLYWAY_URL", "jdbc:postgresql://fallback:5432/fallback",
        "FLYWAY_USER", "fallback_user",
        "FLYWAY_PASSWORD", "fallback_pass")));

    processor.postProcessEnvironment(env, new SpringApplication());

    assertThat(env.getProperty("spring.flyway.url"))
        .isEqualTo("jdbc:postgresql://override:5432/override");
    assertThat(env.getProperty("spring.flyway.user")).isEqualTo("override_user");
    assertThat(env.getProperty("spring.flyway.password")).isEqualTo("override_pass");
    assertThat(env.getPropertySources().contains(DEFAULT_SOURCE)).isFalse();
  }

  @Test
  void shouldInsertDefaultsAfterSystemEnvironmentForPrecedence() {
    StandardEnvironment env = new StandardEnvironment();
    env.getPropertySources().addFirst(new MapPropertySource("rawFlywayEnv", Map.of(
        "FLYWAY_USER", "migrator_from_custom_env")));

    processor.postProcessEnvironment(env, new SpringApplication());

    int sysEnvIdx = env.getPropertySources().precedenceOf(
        env.getPropertySources().get(StandardEnvironment.SYSTEM_ENVIRONMENT_PROPERTY_SOURCE_NAME));
    int defaultsIdx = env.getPropertySources().precedenceOf(
        env.getPropertySources().get(DEFAULT_SOURCE));
    assertThat(defaultsIdx).isGreaterThan(sysEnvIdx);
  }

  @Test
  void shouldIgnoreBlankUrlAndUserAndEmptyPassword() {
    StandardEnvironment env = new StandardEnvironment();
    env.getPropertySources().addFirst(new MapPropertySource("blankEnv", Map.of(
        "FLYWAY_URL", "   \r  ",
        "FLYWAY_USER", "",
        "FLYWAY_PASSWORD", "\r")));

    processor.postProcessEnvironment(env, new SpringApplication());

    assertThat(env.getProperty("spring.flyway.url")).isNull();
    assertThat(env.getProperty("spring.flyway.user")).isNull();
    assertThat(env.getProperty("spring.flyway.password")).isNull();
    assertThat(env.getPropertySources().contains(DEFAULT_SOURCE)).isFalse();
  }
}
