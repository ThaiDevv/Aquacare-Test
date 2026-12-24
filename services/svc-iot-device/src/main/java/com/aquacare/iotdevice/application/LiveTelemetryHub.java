package com.aquacare.iotdevice.application;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.annotation.PreDestroy;
import java.io.IOException;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.RejectedExecutionException;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;

/**
 * Observer: giữ các kết nối WebSocket theo ao và đẩy số đo mới tới tất cả kết nối đang xem ao đó.
 */
@Component
public class LiveTelemetryHub {

  private static final Logger LOG = LoggerFactory.getLogger(LiveTelemetryHub.class);

  private final Map<UUID, Map<WebSocketSession, ThreadPoolExecutor>> sessionsByPond =
      new ConcurrentHashMap<>();
  private final ObjectMapper json;

  public LiveTelemetryHub(ObjectMapper json) {
    this.json = json;
  }

  public void subscribe(UUID pondId, WebSocketSession socket) {
    sessionsByPond.compute(
        pondId,
        (id, sockets) -> {
          Map<WebSocketSession, ThreadPoolExecutor> members =
              sockets == null ? new ConcurrentHashMap<>() : sockets;
          // Một hàng đợi hữu hạn cho mỗi client, giữ thứ tự mà không chặn MQTT.
          members.computeIfAbsent(
              socket,
              key -> new ThreadPoolExecutor(
                  1, 1, 0, TimeUnit.SECONDS, new ArrayBlockingQueue<>(64),
                  Thread.ofVirtual().name("live-" + key.getId()).factory()));
          return members;
        });
  }

  public void unsubscribe(UUID pondId, WebSocketSession socket) {
    sessionsByPond.computeIfPresent(
        pondId,
        (id, sockets) -> {
          ThreadPoolExecutor sender = sockets.remove(socket);
          if (sender != null) {
            sender.shutdownNow();
          }
          return sockets.isEmpty() ? null : sockets;
        });
  }

  public void publish(UUID pondId, Object payload) {
    Map<WebSocketSession, ThreadPoolExecutor> sockets = sessionsByPond.get(pondId);
    if (sockets == null || sockets.isEmpty()) {
      return;
    }
    TextMessage message;
    try {
      message = new TextMessage(json.writeValueAsString(payload));
    } catch (JsonProcessingException e) {
      throw new IllegalStateException("Không chuyển được số đo sang JSON", e);
    }
    sockets.forEach(
        (socket, sender) -> {
          try {
            sender.execute(() -> send(pondId, socket, message));
          } catch (RejectedExecutionException e) {
            if (!sender.isShutdown()) {
              unsubscribe(pondId, socket);
              Thread.startVirtualThread(() -> close(socket));
            }
          }
        });
  }

  private void send(UUID pondId, WebSocketSession socket, TextMessage message) {
    try {
      socket.sendMessage(message);
    } catch (IOException | RuntimeException e) {
      LOG.debug("WebSocket {} disconnected: {}", socket.getId(), e.getMessage());
      try {
        close(socket);
      } finally {
        unsubscribe(pondId, socket);
      }
    }
  }

  private void close(WebSocketSession socket) {
    try {
      socket.close(CloseStatus.SESSION_NOT_RELIABLE);
    } catch (IOException e) {
      LOG.debug("Cannot close WebSocket {}", socket.getId(), e);
    }
  }

  @PreDestroy
  void shutdown() {
    sessionsByPond.values().forEach(group -> group.values().forEach(ThreadPoolExecutor::shutdownNow));
    sessionsByPond.clear();
  }
}
