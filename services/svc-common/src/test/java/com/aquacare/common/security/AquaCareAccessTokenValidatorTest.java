package com.aquacare.common.security;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Stream;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import org.springframework.security.oauth2.core.OAuth2TokenValidatorResult;
import org.springframework.security.oauth2.jwt.Jwt;

/**
 * Unit tests for {@link AquaCareAccessTokenValidator#validate(Jwt)} (UT-LIB-02, SRS FR-AUTH-001,
 * openapi.yaml).
 */
class AquaCareAccessTokenValidatorTest {

  private static final String VALID_SUB = UUID.fromString("11111111-1111-4111-8111-111111111111").toString();
  private static final Instant ISSUED_AT = Instant.parse("2027-01-02T05:00:00Z");
  private static final Instant EXPIRES_AT = Instant.parse("2027-01-02T05:15:00Z");

  private final AquaCareAccessTokenValidator validator = new AquaCareAccessTokenValidator();

  private static Jwt buildJwt(Map<String, Object> claims) {
    return new Jwt("token-value", ISSUED_AT, EXPIRES_AT, Map.of("alg", "RS256"), claims);
  }

  private static Stream<Arguments> rejectedTokens() {
    Map<String, Object> missingSub = new LinkedHashMap<>();
    missingSub.put("role", "CUSTOMER");

    Map<String, Object> invalidSub = new LinkedHashMap<>();
    invalidSub.put("sub", "abc");
    invalidSub.put("role", "CUSTOMER");

    Map<String, Object> missingRole = new LinkedHashMap<>();
    missingRole.put("sub", VALID_SUB);

    Map<String, Object> invalidRole = new LinkedHashMap<>();
    invalidRole.put("sub", VALID_SUB);
    invalidRole.put("role", "GUEST");

    Map<String, Object> stepUpPurpose = new LinkedHashMap<>();
    stepUpPurpose.put("sub", VALID_SUB);
    stepUpPurpose.put("role", "CUSTOMER");
    stepUpPurpose.put("purpose", "EMERGENCY_FEED");

    Map<String, Object> refreshType = new LinkedHashMap<>();
    refreshType.put("sub", VALID_SUB);
    refreshType.put("role", "CUSTOMER");
    refreshType.put("token_type", "REFRESH");

    return Stream.of(
        Arguments.of("thiếu sub", buildJwt(missingSub)),
        Arguments.of("sub = abc", buildJwt(invalidSub)),
        Arguments.of("thiếu role", buildJwt(missingRole)),
        Arguments.of("role = GUEST", buildJwt(invalidRole)),
        Arguments.of("purpose = EMERGENCY_FEED", buildJwt(stepUpPurpose)),
        Arguments.of("token_type = REFRESH", buildJwt(refreshType)));
  }

  @Test
  @DisplayName("UT-LIB-02: chấp nhận JWT truy cập hợp lệ")
  void shouldAcceptValidAccessJwt() {
    Jwt jwt = buildJwt(Map.of("sub", VALID_SUB, "role", "CUSTOMER"));

    OAuth2TokenValidatorResult result = validator.validate(jwt);

    assertThat(result.hasErrors()).isFalse();
  }

  @ParameterizedTest(name = "từ chối: {0}")
  @MethodSource("rejectedTokens")
  @DisplayName("UT-LIB-02: từ chối 6 JWT sai sub, role, purpose hoặc token_type")
  void shouldRejectInvalidOrNonAccessJwt(String scenario, Jwt jwt) {
    OAuth2TokenValidatorResult result = validator.validate(jwt);

    assertThat(result.hasErrors()).as(scenario).isTrue();
  }
}
