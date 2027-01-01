package com.aquacare.iotdevice.application;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.annotation.PreDestroy;
import java.io.IOException;
import java.time.Duration;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.RejectedExecutionException;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicLong;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.PingMessage;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketMessage;
import org.springframework.web.socket.WebSocketSession;

/**
 * Observer: giữ các kết nối WebSocket theo ao và đẩy số đo cũng như trạng thái kết nối thiết bị
 * tới tất cả kết nối đang xem ao đó. Khi phiên im lặng, gửi RFC 6455 Ping để giữ kết nối qua Kong
 * (OOP-38 / TON-02-07).
 */
@Component
public class LiveTelemetryHub {

  private static final Logger LOG = LoggerFactory.getLogger(LiveTelemetryHub.class);

  private final Map<UUID, Map<WebSocketSession, ClientSender>> sessionsByPond =
      new ConcurrentHashMap<>();
  private final ObjectMapper json;

  private record ClientSender(ThreadPoolExecutor executor, AtomicLong lastSentNanos) {}

  public LiveTelemetryHub(ObjectMapper json) {
    this.json = json;
  }

  public void subscribe(UUID pondId, WebSocketSession socket) {
    sessionsByPond.compute(
        pondId,
        (id, sockets) -> {
          Map<WebSocketSession, ClientSender> members =
              sockets == null ? new ConcurrentHashMap<>() : sockets;
          // Một hàng đợi hữu hạn cho mỗi client, giữ thứ tự mà không chặn MQTT.
          members.computeIfAbsent(
              socket,
              key ->
                  new ClientSender(
                      new ThreadPoolExecutor(
                          1,
                          1,
                          0,
                          TimeUnit.SECONDS,
                          new ArrayBlockingQueue<>(64),
                          Thread.ofVirtual().name("live-" + key.getId()).factory()),
                      new AtomicLong(System.nanoTime())));
          return members;
        });
  }

  public void unsubscribe(UUID pondId, WebSocketSession socket) {
    sessionsByPond.computeIfPresent(
        pondId,
        (id, sockets) -> {
          ClientSender sender = sockets.remove(socket);
          if (sender != null) {
            sender.executor().shutdownNow();
          }
          return sockets.isEmpty() ? null : sockets;
        });
  }

  public void publish(UUID pondId, Object payload) {
    Map<WebSocketSession, ClientSender> sockets = sessionsByPond.get(pondId);
    if (sockets == null || sockets.isEmpty()) {
      return;
    }
    TextMessage message = serialize(payload);
    sockets.forEach((socket, sender) -> enqueue(pondId, socket, sender, message));
  }

  public void publishDeviceStatus(UUID pondId, DeviceStatusSnapshot snapshot) {
    publish(pondId, deviceStatusPayload(snapshot));
  }

  public void publishCommandResult(UUID pondId, CommandResultEvent event) {
    publish(pondId, commandResultPayload(event));
  }

  public void sendDeviceStatus(
      UUID pondId, WebSocketSession socket, DeviceStatusSnapshot snapshot) {
    Map<WebSocketSession, ClientSender> sockets = sessionsByPond.get(pondId);
    if (sockets == null) {
      return;
    }
    ClientSender sender = sockets.get(socket);
    if (sender == null) {
      return;
    }
    enqueue(pondId, socket, sender, serialize(deviceStatusPayload(snapshot)));
  }

  /**
   * Gửi RFC 6455 Ping tới các phiên đã im lặng ít nhất {@code idleThreshold}. Ping được xếp vào
   * đúng executor đơn luồng của phiên để không gửi song song với TextMessage (Tomcat WebSocket chỉ
   * cho phép một lần ghi tại một thời điểm). Bỏ qua phiên còn bản tin đang chờ trong hàng đợi.
   */
  public void sendKeepalivePings(Duration idleThreshold) {
    if (sessionsByPond.isEmpty()) {
      return;
    }
    long idleNanos = idleThreshold.toNanos();
    sessionsByPond.forEach(
        (pondId, sockets) ->
            sockets.forEach(
                (socket, sender) -> {
                  if (!sender.executor().getQueue().isEmpty()) {
                    return;
                  }
                  if (System.nanoTime() - sender.lastSentNanos().get() < idleNanos) {
                    return;
                  }
                  enqueue(pondId, socket, sender, new PingMessage(), false);
                }));
  }

  public static Map<String, Object> deviceStatusPayload(DeviceStatusSnapshot snapshot) {
    Map<String, Object> payload = new LinkedHashMap<>();
    payload.put("type", "device_status");
    payload.put("pondId", snapshot.pondId());
    payload.put("deviceMac", snapshot.deviceMac());
    payload.put("status", snapshot.status().name());
    payload.put("online", snapshot.online());
    payload.put("lastHeartbeatAt", snapshot.lastHeartbeatAt());
    payload.put("fwVersion", snapshot.fwVersion());
    payload.put("rssi", snapshot.rssi());
    payload.put("uptimeSec", snapshot.uptimeSec());
    payload.put("statusChangedAt", snapshot.statusChangedAt());
    payload.put("updatedAt", snapshot.updatedAt());
    payload.put("activeAdcMask", snapshot.activeAdcMask());
    payload.put("desiredAdcMask", snapshot.desiredAdcMask());
    payload.put("maskSyncStatus", snapshot.maskSyncStatus().name());
    payload.put("relayBitmap", snapshot.relayBitmap());
    payload.put("relays", snapshot.relays());
    return payload;
  }

  public static Map<String, Object> commandResultPayload(CommandResultEvent event) {
    Map<String, Object> payload = new LinkedHashMap<>();
    payload.put("type", "command_result");
    payload.put("commandId", event.commandId());
    payload.put("cmd", event.cmd().name());
    payload.put("pondId", event.pondId());
    payload.put("deviceMac", event.deviceMac());
    payload.put("status", event.status().name());
    payload.put("relay", event.relay() == null ? null : event.relay().name());
    payload.put("desiredOn", event.desiredOn());
    payload.put("confirmedOn", event.confirmedOn());
    payload.put("relayBitmap", event.relayBitmap());
    payload.put("relays", event.relays());
    payload.put("activeAdcMask", event.activeAdcMask());
    payload.put("desiredAdcMask", event.desiredAdcMask());
    payload.put("maskSyncStatus", event.maskSyncStatus().name());
    payload.put("detail", event.detail());
    payload.put("updatedAt", event.updatedAt());
    return payload;
  }

  private TextMessage serialize(Object payload) {
    try {
      return new TextMessage(json.writeValueAsString(payload));
    } catch (JsonProcessingException e) {
      throw new IllegalStateException("Không chuyển được bản tin WebSocket sang JSON", e);
    }
  }

  private void enqueue(
      UUID pondId, WebSocketSession socket, ClientSender sender, WebSocketMessage<?> message) {
    enqueue(pondId, socket, sender, message, true);
  }

  private void enqueue(
      UUID pondId,
      WebSocketSession socket,
      ClientSender sender,
      WebSocketMessage<?> message,
      boolean closeOnOverflow) {
    try {
      sender.executor().execute(() -> send(pondId, socket, sender, message));
    } catch (RejectedExecutionException e) {
      if (!closeOnOverflow) {
        // Ping chỉ best-effort: hàng đợi đầy thì bỏ qua và thử lại ở chu kỳ sau.
        return;
      }
      if (!sender.executor().isShutdown()) {
        unsubscribe(pondId, socket);
        Thread.startVirtualThread(() -> close(socket));
      }
    }
  }

  private void send(
      UUID pondId, WebSocketSession socket, ClientSender sender, WebSocketMessage<?> message) {
    try {
      socket.sendMessage(message);
      sender.lastSentNanos().set(System.nanoTime());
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
    sessionsByPond
        .values()
        .forEach(group -> group.values().forEach(sender -> sender.executor().shutdownNow()));
    sessionsByPond.clear();
  }
}
