package com.aquacare.common.security;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import java.time.Instant;
import java.util.Map;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.EnumSource;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.oauth2.jwt.Jwt;

/**
 * Unit tests for {@link AquaCareAuthorizationGuard#requirePondOwner(Jwt, UUID)} (UT-LIB-03, SRS
 * FR-AUTH-001).
 *
 * <p>Lưu ý: Dòng {@code ADMIN} chưa được assert vì đang chờ chốt {@code V-31} trong
 * {@code docs/testing/TEST-PLAN.md}.
 */
class AquaCareAuthorizationGuardTest {

  private static final UUID USER_ID = UUID.fromString("22222222-2222-4222-8222-222222222222");
  private static final UUID POND_ID = UUID.fromString("33333333-3333-4333-8333-333333333333");
  private static final String RAW_TOKEN = "mock-access-token";

  private PondOwnershipClient ownershipClient;
  private AquaCareAuthorizationGuard guard;

  @BeforeEach
  void setUp() {
    ownershipClient = mock(PondOwnershipClient.class);
    guard = new AquaCareAuthorizationGuard(ownershipClient);
  }

  private static Jwt jwtForRole(AquaCareRole role) {
    return new Jwt(
        RAW_TOKEN,
        Instant.parse("2027-01-02T05:00:00Z"),
        Instant.parse("2027-01-02T05:15:00Z"),
        Map.of("alg", "RS256"),
        Map.of("sub", USER_ID.toString(), "role", role.name()));
  }

  @Test
  @DisplayName("UT-LIB-03: CUSTOMER là chủ ao trả về thông tin người dùng")
  void shouldReturnPrincipalWhenCustomerOwnsPond() {
    Jwt jwt = jwtForRole(AquaCareRole.CUSTOMER);
    when(ownershipClient.isOwner(POND_ID, USER_ID, RAW_TOKEN)).thenReturn(true);

    AuthenticatedPrincipal principal = guard.requirePondOwner(jwt, POND_ID);

    assertThat(principal.userId()).isEqualTo(USER_ID);
    assertThat(principal.role()).isEqualTo(AquaCareRole.CUSTOMER);
    assertThat(principal.jwt()).isSameAs(jwt);
    verify(ownershipClient).isOwner(POND_ID, USER_ID, RAW_TOKEN);
  }

  @Test
  @DisplayName("UT-LIB-03: CUSTOMER không phải chủ ao ném AccessDeniedException")
  void shouldDenyCustomerWhoDoesNotOwnPond() {
    Jwt jwt = jwtForRole(AquaCareRole.CUSTOMER);
    when(ownershipClient.isOwner(POND_ID, USER_ID, RAW_TOKEN)).thenReturn(false);

    assertThatThrownBy(() -> guard.requirePondOwner(jwt, POND_ID))
        .isInstanceOf(AccessDeniedException.class);
    verify(ownershipClient).isOwner(POND_ID, USER_ID, RAW_TOKEN);
  }

  // Vai trò ADMIN được tách riêng chờ chốt V-31; không tắt test bằng @Disabled.
  @ParameterizedTest(name = "từ chối vai trò {0}")
  @EnumSource(
      value = AquaCareRole.class,
      names = {"WAREHOUSE", "DELIVERY", "MAINTENANCE", "SUPPORT"})
  @DisplayName("UT-LIB-03: các vai trò nhân sự (trừ ADMIN chờ V-31) ném AccessDeniedException")
  void shouldDenyNonCustomerRolesPendingV31ForAdmin(AquaCareRole role) {
    Jwt jwt = jwtForRole(role);

    assertThatThrownBy(() -> guard.requirePondOwner(jwt, POND_ID))
        .isInstanceOf(AccessDeniedException.class);
    verifyNoInteractions(ownershipClient);
  }

  @Test
  @DisplayName("UT-LIB-03: pondId = null ném AccessDeniedException")
  void shouldDenyWhenPondIdIsNull() {
    Jwt jwt = jwtForRole(AquaCareRole.CUSTOMER);

    assertThatThrownBy(() -> guard.requirePondOwner(jwt, null))
        .isInstanceOf(AccessDeniedException.class);
    verifyNoInteractions(ownershipClient);
  }
}
