package com.aquacare.common.security;

import static org.assertj.core.api.Assertions.assertThat;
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
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.security.authentication.TestingAuthenticationToken;
import org.springframework.security.authorization.AuthorizationDecision;
import org.springframework.security.core.Authentication;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.web.access.intercept.RequestAuthorizationContext;

/**
 * Unit tests for {@link PondOwnershipAuthorizationManager#check} (UT-LIB-04, SRS FR-AUTH-001).
 */
class PondOwnershipAuthorizationManagerTest {

  private static final UUID USER_ID = UUID.fromString("44444444-4444-4444-8444-444444444444");
  private static final UUID POND_ID = UUID.fromString("55555555-5555-4555-8555-555555555555");
  private static final String RAW_TOKEN = "mock-jwt-token";

  private PondOwnershipClient ownershipClient;
  private PondOwnershipAuthorizationManager manager;

  @BeforeEach
  void setUp() {
    ownershipClient = mock(PondOwnershipClient.class);
    manager = new PondOwnershipAuthorizationManager(ownershipClient);
  }

  private static Authentication authenticatedCustomer() {
    Jwt jwt =
        new Jwt(
            RAW_TOKEN,
            Instant.parse("2027-01-02T05:00:00Z"),
            Instant.parse("2027-01-02T05:15:00Z"),
            Map.of("alg", "RS256"),
            Map.of("sub", USER_ID.toString(), "role", "CUSTOMER"));
    TestingAuthenticationToken token = new TestingAuthenticationToken(jwt, null, "ROLE_CUSTOMER");
    token.setAuthenticated(true);
    return token;
  }

  private static RequestAuthorizationContext contextForPath(String path) {
    return new RequestAuthorizationContext(new MockHttpServletRequest("GET", path));
  }

  @Test
  @DisplayName("UT-LIB-04: cho qua khi chủ ao gọi /api/v1/ponds/{uuid}/telemetry")
  void shouldGrantAccessToPondOwner() {
    when(ownershipClient.isOwner(POND_ID, USER_ID, RAW_TOKEN)).thenReturn(true);

    AuthorizationDecision decision =
        manager.check(
            PondOwnershipAuthorizationManagerTest::authenticatedCustomer,
            contextForPath("/api/v1/ponds/" + POND_ID + "/telemetry"));

    assertThat(decision).isNotNull();
    assertThat(decision.isGranted()).isTrue();
    verify(ownershipClient).isOwner(POND_ID, USER_ID, RAW_TOKEN);
  }

  @Test
  @DisplayName("UT-LIB-04: từ chối khi người dùng khác gọi /api/v1/ponds/{uuid}/telemetry")
  void shouldDenyNonOwner() {
    when(ownershipClient.isOwner(POND_ID, USER_ID, RAW_TOKEN)).thenReturn(false);

    AuthorizationDecision decision =
        manager.check(
            PondOwnershipAuthorizationManagerTest::authenticatedCustomer,
            contextForPath("/api/v1/ponds/" + POND_ID + "/telemetry"));

    assertThat(decision).isNotNull();
    assertThat(decision.isGranted()).isFalse();
    verify(ownershipClient).isOwner(POND_ID, USER_ID, RAW_TOKEN);
  }

  @Test
  @DisplayName("UT-LIB-04: từ chối khi pondId = abc")
  void shouldDenyInvalidPondId() {
    AuthorizationDecision decision =
        manager.check(
            PondOwnershipAuthorizationManagerTest::authenticatedCustomer,
            contextForPath("/api/v1/ponds/abc/telemetry"));

    assertThat(decision).isNotNull();
    assertThat(decision.isGranted()).isFalse();
    verifyNoInteractions(ownershipClient);
  }

  @Test
  @DisplayName("UT-LIB-04: từ chối khi chưa đăng nhập")
  void shouldDenyUnauthenticatedCaller() {
    AuthorizationDecision nullDecision =
        manager.check(() -> null, contextForPath("/api/v1/ponds/" + POND_ID + "/telemetry"));

    TestingAuthenticationToken unauth = new TestingAuthenticationToken("anon", null);
    unauth.setAuthenticated(false);
    AuthorizationDecision falseAuthDecision =
        manager.check(() -> unauth, contextForPath("/api/v1/ponds/" + POND_ID + "/telemetry"));

    assertThat(nullDecision.isGranted()).isFalse();
    assertThat(falseAuthDecision.isGranted()).isFalse();
    verifyNoInteractions(ownershipClient);
  }
}
