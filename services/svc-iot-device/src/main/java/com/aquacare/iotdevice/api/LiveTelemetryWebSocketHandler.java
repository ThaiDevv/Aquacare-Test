package com.aquacare.iotdevice.api;

import com.aquacare.common.security.AquaCareAuthorizationGuard;
import com.aquacare.common.security.AuthenticatedPrincipal;
import com.aquacare.iotdevice.application.DeviceRuntimeService;
import com.aquacare.iotdevice.application.DeviceStatusSnapshot;
import com.aquacare.iotdevice.application.LiveTelemetryHub;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.annotation.PreDestroy;
import java.io.IOException;
import java.net.URI;
import java.util.UUID;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.TimeUnit;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataAccessException;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.AuthenticationException;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.JwtException;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.handler.TextWebSocketHandler;

/**
 * WebSocket /ws/v1/ponds/{pondId}/live. Bản tin đầu tiên client gửi phải là
 * {"type":"auth","token":"<JWT>"}. Handler xác thực chữ ký RS256, hạn token, vai trò CUSTOMER và
 * quyền sở hữu ao trước khi cho phép đăng ký nhận ảnh chụp trạng thái kết nối thiết bị hiện tại
 * cùng các cập nhật số đo/trạng thái của ao (OOP-27, OOP-29, FR-AUTH-001, FR-MON-001, NFR-SEC-002).
 */
@Component
public class LiveTelemetryWebSocketHandler extends TextWebSocketHandler {

  static final String PATH = "/ws/v1/ponds/*/live";
  private static final Logger LOG = LoggerFactory.getLogger(LiveTelemetryWebSocketHandler.class);
  private static final Pattern POND_PATH = Pattern.compile("/ws/v1/ponds/([^/]+)/live");
  private static final String POND = "pondId";
  private static final String LIVE_SOCKET = "liveSocket";
  private static final String AUTH_USER_ID = "authenticatedUserId";
  private static final String AUTH_TIMER = "authTimer";

  private final ScheduledExecutorService timers =
      Executors.newSingleThreadScheduledExecutor(Thread.ofPlatform().daemon().factory());
  private final LiveTelemetryHub hub;
  private final DeviceRuntimeService deviceRuntimeService;
  private final ObjectMapper json;
  private final JwtDecoder jwtDecoder;
  private final AquaCareAuthorizationGuard authorizationGuard;

  public LiveTelemetryWebSocketHandler(
      LiveTelemetryHub hub,
      DeviceRuntimeService deviceRuntimeService,
      ObjectMapper json,
      JwtDecoder jwtDecoder,
      AquaCareAuthorizationGuard authorizationGuard) {
    this.hub = hub;
    this.deviceRuntimeService = deviceRuntimeService;
    this.json = json;
    this.jwtDecoder = jwtDecoder;
    this.authorizationGuard = authorizationGuard;
  }

  @Override
  public void afterConnectionEstablished(WebSocketSession session) throws IOException {
    UUID pondId = pondIdOf(session.getUri());
    if (pondId == null) {
      session.close(CloseStatus.BAD_DATA.withReason("pondId phải là UUID"));
      return;
    }
    session.getAttributes().put(POND, pondId);
    session.getAttributes().put(
        AUTH_TIMER, timers.schedule(() -> expire(session), 10, TimeUnit.SECONDS));
  }

  @PreDestroy
  void shutdown() {
    timers.shutdownNow();
  }

  private void expire(WebSocketSession session) {
    if (session.getAttributes().remove(AUTH_TIMER) != null) {
      try {
        session.close(CloseStatus.POLICY_VIOLATION.withReason("Auth timeout"));
      } catch (IOException ignored) {
        // The peer already disconnected.
      }
    }
  }

  private boolean cancelTimeout(WebSocketSession session) {
    var timer = (ScheduledFuture<?>) session.getAttributes().remove(AUTH_TIMER);
    if (timer == null) {
      return false;
    }
    timer.cancel(false);
    return true;
  }

  @Override
  protected void handleTextMessage(WebSocketSession session, TextMessage message)
      throws IOException {
    if (session.getAttributes().containsKey(LIVE_SOCKET)) {
      return;
    }
    String token = extractAuthToken(message.getPayload());
    if (token == null) {
      cancelTimeout(session);
      session.close(
          CloseStatus.POLICY_VIOLATION.withReason(
              "bản tin đầu tiên phải là {\"type\":\"auth\",\"token\":...}"));
      return;
    }
    UUID pondId = (UUID) session.getAttributes().get(POND);
    if (pondId == null || !cancelTimeout(session)) {
      return;
    }

    AuthenticatedPrincipal principal = authenticateAndAuthorize(token, pondId, session);
    if (principal == null) {
      return;
    }

    session.getAttributes().put(AUTH_USER_ID, principal.userId());
    session.getAttributes().put(LIVE_SOCKET, true);
    hub.subscribe(pondId, session);
    if (!session.isOpen()) {
      hub.unsubscribe(pondId, session);
      return;
    }
    pushInitialDeviceStatus(pondId, session);
  }

  @Override
  public void afterConnectionClosed(WebSocketSession session, CloseStatus status) {
    cancelTimeout(session);
    UUID pondId = (UUID) session.getAttributes().get(POND);
    if (pondId != null) {
      hub.unsubscribe(pondId, session);
    }
  }

  private void pushInitialDeviceStatus(UUID pondId, WebSocketSession session) {
    try {
      DeviceStatusSnapshot snapshot = deviceRuntimeService.getStatusByPondId(pondId);
      hub.sendDeviceStatus(pondId, session, snapshot);
    } catch (DataAccessException ex) {
      LOG.warn(
          "Không thể đọc trạng thái thiết bị ban đầu cho pondId={}: {}",
          pondId,
          ex.getMessage());
    }
  }

  private AuthenticatedPrincipal authenticateAndAuthorize(
      String token, UUID pondId, WebSocketSession session) throws IOException {
    try {
      Jwt jwt = jwtDecoder.decode(token);
      return authorizationGuard.requirePondOwner(jwt, pondId);
    } catch (JwtException | AuthenticationException ex) {
      LOG.warn("WebSocket JWT rejected for pondId={}: {}", pondId, ex.getClass().getSimpleName());
      session.close(CloseStatus.POLICY_VIOLATION.withReason("JWT không hợp lệ hoặc đã hết hạn"));
      return null;
    } catch (AccessDeniedException ex) {
      LOG.warn("WebSocket access denied for pondId={}", pondId);
      session.close(CloseStatus.POLICY_VIOLATION.withReason("Không có quyền truy cập ao nuôi này"));
      return null;
    }
  }

  private String extractAuthToken(String payload) {
    try {
      JsonNode node = json.readTree(payload);
      if (!node.path("type").asText().equals("auth")) {
        return null;
      }
      JsonNode tokenNode = node.path("token");
      if (!tokenNode.isTextual()) {
        return null;
      }
      String token = tokenNode.asText().trim();
      return token.isEmpty() ? null : token;
    } catch (IOException e) {
      return null;
    }
  }

  private static UUID pondIdOf(URI uri) {
    Matcher matcher = POND_PATH.matcher(uri == null ? "" : uri.getPath());
    if (!matcher.matches()) {
      return null;
    }
    try {
      UUID id = UUID.fromString(matcher.group(1));
      return id.toString().equalsIgnoreCase(matcher.group(1)) ? id : null;
    } catch (IllegalArgumentException e) {
      return null;
    }
  }
}
