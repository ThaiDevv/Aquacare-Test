package com.aquacare.iotdevice.api;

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
import org.springframework.stereotype.Component;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.handler.TextWebSocketHandler;

/**
 * WebSocket /ws/v1/ponds/{pondId}/live. Bản tin đầu tiên client gửi phải là
 * {"type":"auth","token":"<JWT>"}, sau đó mới nhận số đo của ao.
 */
@Component
public class LiveTelemetryWebSocketHandler extends TextWebSocketHandler {

  static final String PATH = "/ws/v1/ponds/*/live";
  private static final Pattern POND_PATH = Pattern.compile("/ws/v1/ponds/([^/]+)/live");
  private static final String POND = "pondId";
  private static final String LIVE_SOCKET = "liveSocket";

  private static final String AUTH_TIMER = "authTimer";
  private final ScheduledExecutorService timers =
      Executors.newSingleThreadScheduledExecutor(Thread.ofPlatform().daemon().factory());
  private final LiveTelemetryHub hub;
  private final ObjectMapper json;

  public LiveTelemetryWebSocketHandler(LiveTelemetryHub hub, ObjectMapper json) {
    this.hub = hub;
    this.json = json;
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
      return; // đã xác thực; client không cần gửi gì thêm ở Sprint 1
    }
    if (!isAuthMessage(message.getPayload())) {
      session.close(
          CloseStatus.POLICY_VIOLATION.withReason(
              "bản tin đầu tiên phải là {\"type\":\"auth\",\"token\":...}"));
      return;
    }
    UUID pondId = (UUID) session.getAttributes().get(POND);
    if (pondId == null || !cancelTimeout(session)) {
      return;
    }
    session.getAttributes().put(LIVE_SOCKET, true);
    hub.subscribe(pondId, session);
    if (!session.isOpen()) {
      hub.unsubscribe(pondId, session);
    }
  }

  @Override
  public void afterConnectionClosed(WebSocketSession session, CloseStatus status) {
    cancelTimeout(session);
    UUID pondId = (UUID) session.getAttributes().get(POND);
    if (pondId != null) {
      hub.unsubscribe(pondId, session);
    }
  }

  // shortcut: chỉ kiểm tra có token, chưa kiểm chữ ký JWT và quyền sở hữu ao; bổ sung khi
  // svc-identity phát hành JWT.
  private boolean isAuthMessage(String payload) {
    try {
      JsonNode node = json.readTree(payload);
      return node.path("type").asText().equals("auth")
          && node.path("token").isTextual()
          && !node.path("token").asText().isBlank();
    } catch (IOException e) {
      return false;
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
