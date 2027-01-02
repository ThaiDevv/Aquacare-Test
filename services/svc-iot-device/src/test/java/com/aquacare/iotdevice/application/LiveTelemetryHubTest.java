package com.aquacare.iotdevice.application;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketMessage;
import org.springframework.web.socket.WebSocketSession;

/**
 * Unit tests for {@link LiveTelemetryHub#publish(UUID, Object)} (UT-IOT-09, SRS:466).
 */
class LiveTelemetryHubTest {

  private final LiveTelemetryHub hub = new LiveTelemetryHub(new ObjectMapper());

  @AfterEach
  void tearDown() {
    hub.shutdown();
  }

  private static WebSocketSession mockSession(
      String id, List<String> captured, CountDownLatch delivered) throws IOException {
    WebSocketSession session = mock(WebSocketSession.class);
    when(session.getId()).thenReturn(id);
    doAnswer(
            inv -> {
              WebSocketMessage<?> message = inv.getArgument(0);
              if (message instanceof TextMessage text) {
                captured.add(text.getPayload());
              }
              delivered.countDown();
              return null;
            })
        .when(session)
        .sendMessage(any(WebSocketMessage.class));
    return session;
  }

  @Test
  @DisplayName("UT-IOT-09: chỉ gửi số đo ao A cho người xem ao A và kết nối hỏng không chặn người khác")
  void shouldDeliverOnlyToPondAViewersAndIsolateBrokenSession() throws Exception {
    UUID pondA = UUID.fromString("55555555-5555-4555-8555-555555555555");
    UUID pondB = UUID.fromString("66666666-6666-4666-8666-666666666666");

    List<String> viewerA1Messages = new CopyOnWriteArrayList<>();
    List<String> viewerA2Messages = new CopyOnWriteArrayList<>();
    List<String> viewerBMessages = new CopyOnWriteArrayList<>();

    CountDownLatch a1Latch = new CountDownLatch(1);
    CountDownLatch a2Latch = new CountDownLatch(1);
    CountDownLatch brokenClosedLatch = new CountDownLatch(1);
    CountDownLatch bSentinelLatch = new CountDownLatch(1);

    WebSocketSession viewerA1 = mockSession("a1", viewerA1Messages, a1Latch);
    WebSocketSession viewerA2 = mockSession("a2", viewerA2Messages, a2Latch);
    WebSocketSession viewerB = mockSession("b1", viewerBMessages, bSentinelLatch);

    WebSocketSession brokenA = mock(WebSocketSession.class);
    when(brokenA.getId()).thenReturn("a-broken");
    doAnswer(
            inv -> {
              throw new IOException("socket closed");
            })
        .when(brokenA)
        .sendMessage(any(WebSocketMessage.class));
    doAnswer(
            inv -> {
              brokenClosedLatch.countDown();
              return null;
            })
        .when(brokenA)
        .close(any(CloseStatus.class));

    hub.subscribe(pondA, viewerA1);
    hub.subscribe(pondA, viewerA2);
    hub.subscribe(pondA, brokenA);
    hub.subscribe(pondB, viewerB);

    hub.publish(pondA, Map.of("pond", "A", "seq", 101));

    assertThat(a1Latch.await(5, TimeUnit.SECONDS)).isTrue();
    assertThat(a2Latch.await(5, TimeUnit.SECONDS)).isTrue();
    assertThat(brokenClosedLatch.await(5, TimeUnit.SECONDS)).isTrue();

    // Đẩy bản tin đánh dấu riêng tới ao B để chứng minh bản tin ao A không bị xếp trước đó.
    hub.publish(pondB, Map.of("pond", "B", "marker", true));
    assertThat(bSentinelLatch.await(5, TimeUnit.SECONDS)).isTrue();

    assertThat(viewerA1Messages).hasSize(1);
    assertThat(viewerA1Messages.getFirst()).contains("\"pond\":\"A\"").contains("\"seq\":101");
    assertThat(viewerA2Messages).hasSize(1);
    assertThat(viewerA2Messages.getFirst()).contains("\"pond\":\"A\"").contains("\"seq\":101");
    assertThat(viewerBMessages).hasSize(1);
    assertThat(viewerBMessages.getFirst()).contains("\"pond\":\"B\"").doesNotContain("\"pond\":\"A\"");
  }
}
