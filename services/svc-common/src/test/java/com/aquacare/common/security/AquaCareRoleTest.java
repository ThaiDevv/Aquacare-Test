package com.aquacare.common.security;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Optional;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.NullAndEmptySource;
import org.junit.jupiter.params.provider.ValueSource;

/**
 * Unit tests for {@link AquaCareRole#fromClaim(String)} (UT-LIB-01, SRS FR-AUTH-001).
 */
class AquaCareRoleTest {

  @ParameterizedTest(name = "{0} -> {1}")
  @CsvSource({
    "CUSTOMER, CUSTOMER",
    "ADMIN, ADMIN",
    "WAREHOUSE, WAREHOUSE",
    "DELIVERY, DELIVERY",
    "MAINTENANCE, MAINTENANCE",
    "SUPPORT, SUPPORT"
  })
  @DisplayName("UT-LIB-01: đọc đúng 6 vai trò hợp lệ")
  void shouldParseSixValidRoles(String claim, AquaCareRole expected) {
    Optional<AquaCareRole> parsed = AquaCareRole.fromClaim(claim);
    assertThat(parsed).contains(expected);
  }

  @ParameterizedTest(name = "vai trò không hợp lệ: [{0}]")
  @NullAndEmptySource
  @ValueSource(strings = {"OPERATOR", "GUEST"})
  @DisplayName("UT-LIB-01: trả rỗng cho null, rỗng, OPERATOR, GUEST")
  void shouldReturnEmptyForInvalidClaims(String claim) {
    assertThat(AquaCareRole.fromClaim(claim)).isEmpty();
  }
}
