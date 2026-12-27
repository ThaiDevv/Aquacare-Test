package com.aquacare.common.security;

import com.aquacare.common.web.CorrelationIdContext;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;

/**
 * Fail-closed HTTP implementation of PondOwnershipClient that delegates ownership verification to
 * svc-pond-config (GET /api/v1/ponds/{pondId}) while forwarding the caller's Bearer JWT and
 * X-Correlation-ID.
 */
public class HttpPondOwnershipClient implements PondOwnershipClient {

  private static final Logger LOGGER = LoggerFactory.getLogger(HttpPondOwnershipClient.class);
  private static final Duration TIMEOUT = Duration.ofSeconds(3);

  private final String pondConfigBaseUrl;
  private final HttpClient httpClient;

  public HttpPondOwnershipClient(String pondConfigBaseUrl) {
    this.pondConfigBaseUrl = pondConfigBaseUrl;
    this.httpClient = HttpClient.newBuilder().connectTimeout(TIMEOUT).build();
  }

  @Override
  public boolean isOwner(UUID pondId, UUID userId, String rawBearerToken) {
    if (pondId == null || userId == null || rawBearerToken == null || rawBearerToken.isBlank()) {
      return false;
    }
    try {
      URI uri = URI.create(pondConfigBaseUrl + "/api/v1/ponds/" + pondId);
      HttpRequest.Builder requestBuilder =
          HttpRequest.newBuilder(uri)
              .timeout(TIMEOUT)
              .header(HttpHeaders.AUTHORIZATION, "Bearer " + rawBearerToken.trim())
              .header(HttpHeaders.ACCEPT, MediaType.APPLICATION_JSON_VALUE)
              .GET();
      CorrelationIdContext.current()
          .ifPresent(cid -> requestBuilder.header(CorrelationIdContext.HEADER_NAME, cid));

      HttpResponse<Void> response =
          httpClient.send(requestBuilder.build(), HttpResponse.BodyHandlers.discarding());
      int status = response.statusCode();
      if (status == 200) {
        return true;
      }
      if (status != 403 && status != 404) {
        LOGGER.warn(
            "Pond ownership check returned unexpected HTTP {} for pondId={}", status, pondId);
      }
      return false;
    } catch (InterruptedException ex) {
      Thread.currentThread().interrupt();
      LOGGER.warn("Pond ownership check interrupted for pondId={}", pondId);
      return false;
    } catch (Exception ex) {
      LOGGER.warn(
          "Pond ownership check failed closed for pondId={}: {}",
          pondId,
          ex.getClass().getSimpleName());
      return false;
    }
  }
}
