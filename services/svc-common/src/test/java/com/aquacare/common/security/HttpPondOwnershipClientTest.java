package com.aquacare.common.security;

import static org.assertj.core.api.Assertions.assertThat;

import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.ServerSocket;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.atomic.AtomicReference;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

/**
 * Unit tests for {@link HttpPondOwnershipClient#isOwner(UUID, UUID, String)} (UT-LIB-05, SRS
 * FR-AUTH-001) using only an ephemeral loopback {@link HttpServer}.
 */
class HttpPondOwnershipClientTest {

  private static final UUID POND_ID = UUID.fromString("66666666-6666-4666-8666-666666666666");
  private static final UUID USER_ID = UUID.fromString("77777777-7777-4777-8777-777777777777");
  private static final String BEARER = "stub-jwt-token";

  private HttpServer server;
  private CountDownLatch releaseHang;

  @AfterEach
  void tearDown() {
    if (releaseHang != null) {
      releaseHang.countDown();
      releaseHang = null;
    }
    if (server != null) {
      server.stop(0);
      server = null;
    }
  }

  private String startLoopbackServer(int statusCode, AtomicReference<String> seenAuth)
      throws IOException {
    server = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), 0), 0);
    server.createContext(
        "/api/v1/ponds/" + POND_ID,
        exchange -> {
          if (seenAuth != null) {
            seenAuth.set(exchange.getRequestHeaders().getFirst("Authorization"));
          }
          exchange.sendResponseHeaders(statusCode, -1);
          exchange.close();
        });
    server.start();
    return "http://127.0.0.1:" + server.getAddress().getPort();
  }

  @Test
  @DisplayName("UT-LIB-05: trả true khi máy chủ HTTP giả trả 200")
  void shouldReturnTrueOnHttp200() throws IOException {
    AtomicReference<String> seenAuth = new AtomicReference<>();
    String baseUrl = startLoopbackServer(200, seenAuth);
    HttpPondOwnershipClient client = new HttpPondOwnershipClient(baseUrl);

    assertThat(client.isOwner(POND_ID, USER_ID, BEARER)).isTrue();
    assertThat(seenAuth.get()).isEqualTo("Bearer " + BEARER);
  }

  @ParameterizedTest(name = "HTTP {0} -> false")
  @ValueSource(ints = {403, 404, 500})
  @DisplayName("UT-LIB-05: trả false và không ném lỗi khi máy chủ trả 403, 404, 500")
  void shouldReturnFalseOnNon200Statuses(int statusCode) throws IOException {
    String baseUrl = startLoopbackServer(statusCode, null);
    HttpPondOwnershipClient client = new HttpPondOwnershipClient(baseUrl);

    assertThat(client.isOwner(POND_ID, USER_ID, BEARER)).isFalse();
  }

  @Test
  @DisplayName("UT-LIB-05: trả false và không ném lỗi khi máy chủ không trả lời")
  void shouldReturnFalseWhenServerDoesNotRespond() throws IOException {
    releaseHang = new CountDownLatch(1);
    CountDownLatch handlerLatch = releaseHang;
    server = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), 0), 0);
    server.createContext(
        "/api/v1/ponds/" + POND_ID,
        exchange -> {
          try {
            handlerLatch.await();
          } catch (InterruptedException ignored) {
            Thread.currentThread().interrupt();
          } finally {
            exchange.close();
          }
        });
    server.start();

    String baseUrl = "http://127.0.0.1:" + server.getAddress().getPort();
    HttpPondOwnershipClient client = new HttpPondOwnershipClient(baseUrl);

    assertThat(client.isOwner(POND_ID, USER_ID, BEARER)).isFalse();
  }

  @Test
  @DisplayName("UT-LIB-05: trả false và không ném lỗi khi kết nối bị từ chối")
  void shouldReturnFalseWhenConnectionRefused() throws IOException {
    int closedPort;
    try (ServerSocket socket = new ServerSocket(0, 1, InetAddress.getLoopbackAddress())) {
      closedPort = socket.getLocalPort();
    }
    HttpPondOwnershipClient client = new HttpPondOwnershipClient("http://127.0.0.1:" + closedPort);

    assertThat(client.isOwner(POND_ID, USER_ID, BEARER)).isFalse();
  }
}
