package com.aquacare.iotdevice.api;

import com.aquacare.common.security.AquaCareAuthorizationGuard;
import com.aquacare.common.security.AuthenticatedPrincipal;
import com.aquacare.iotdevice.application.DeviceCommandException;
import com.aquacare.iotdevice.application.DeviceCommandService;
import com.aquacare.iotdevice.domain.RelayCode;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.util.Iterator;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * API điều khiển rơ-le thủ công {@code POST /api/v1/ponds/{pondId}/relays/{relay}} (SRS FR-DEV-001,
 * OOP-41, contracts/openapi.yaml). Quyền sở hữu ao được kiểm tra trước khi tới controller bởi
 * PondOwnershipAuthorizationManager (OOP-27).
 */
@RestController
@RequestMapping(
    path = "/api/v1/ponds/{pondId}/relays/{relay}",
    produces = MediaType.APPLICATION_JSON_VALUE)
public class RelayController {

  private final DeviceCommandService commandService;
  private final AquaCareAuthorizationGuard authorizationGuard;
  private final ObjectMapper json;

  public RelayController(
      DeviceCommandService commandService,
      AquaCareAuthorizationGuard authorizationGuard,
      ObjectMapper json) {
    this.commandService = commandService;
    this.authorizationGuard = authorizationGuard;
    this.json = json;
  }

  @PostMapping(consumes = MediaType.APPLICATION_JSON_VALUE)
  public ResponseEntity<RelayCommandResponse> controlRelay(
      @PathVariable("pondId") UUID pondId,
      @PathVariable("relay") String rawRelay,
      @RequestHeader(name = "Idempotency-Key", required = false) String rawIdempotencyKey,
      @RequestBody(required = false) byte[] rawBody,
      @AuthenticationPrincipal Jwt jwt) {
    RelayCode relay = parseRelay(rawRelay);
    UUID idempotencyKey = parseRequiredUuid(rawIdempotencyKey);
    boolean desiredOn = parseDesiredOn(rawBody);
    AuthenticatedPrincipal principal = authorizationGuard.requireAuthenticated(jwt);

    DeviceCommandService.RelayDispatchResult result =
        commandService.sendRelayCommand(
            pondId, relay, desiredOn, idempotencyKey, principal.userId());
    return ResponseEntity.status(HttpStatus.ACCEPTED).body(RelayCommandResponse.from(result));
  }

  private RelayCode parseRelay(String rawRelay) {
    try {
      return RelayCode.parseStrict(rawRelay);
    } catch (IllegalArgumentException ex) {
      throw new DeviceCommandException(
          HttpStatus.UNPROCESSABLE_ENTITY, "VALIDATION_ERROR", ex.getMessage());
    }
  }

  private UUID parseRequiredUuid(String rawKey) {
    if (rawKey == null || rawKey.isBlank()) {
      throw new DeviceCommandException(
          HttpStatus.UNPROCESSABLE_ENTITY,
          "VALIDATION_ERROR",
          "Idempotency-Key là bắt buộc và phải có định dạng UUID.");
    }
    String trimmed = rawKey.trim();
    try {
      UUID parsed = UUID.fromString(trimmed);
      if (!parsed.toString().equalsIgnoreCase(trimmed)) {
        throw new IllegalArgumentException();
      }
      return parsed;
    } catch (IllegalArgumentException ex) {
      throw new DeviceCommandException(
          HttpStatus.UNPROCESSABLE_ENTITY,
          "VALIDATION_ERROR",
          "Idempotency-Key phải có định dạng UUID hợp lệ.");
    }
  }

  private boolean parseDesiredOn(byte[] rawBody) {
    if (rawBody == null || rawBody.length == 0) {
      throw new DeviceCommandException(
          HttpStatus.UNPROCESSABLE_ENTITY,
          "VALIDATION_ERROR",
          "Thiếu nội dung JSON với trường boolean 'on'.");
    }
    JsonNode root;
    try {
      root = json.reader().with(DeserializationFeature.FAIL_ON_TRAILING_TOKENS).readTree(rawBody);
    } catch (IOException ex) {
      throw new DeviceCommandException(
          HttpStatus.UNPROCESSABLE_ENTITY,
          "VALIDATION_ERROR",
          "Nội dung JSON của yêu cầu không hợp lệ.");
    }
    if (root == null || !root.isObject()) {
      throw new DeviceCommandException(
          HttpStatus.UNPROCESSABLE_ENTITY,
          "VALIDATION_ERROR",
          "Nội dung yêu cầu phải là JSON object.");
    }
    Iterator<String> fieldNames = root.fieldNames();
    while (fieldNames.hasNext()) {
      String field = fieldNames.next();
      if (!"on".equals(field)) {
        throw new DeviceCommandException(
            HttpStatus.UNPROCESSABLE_ENTITY,
            "VALIDATION_ERROR",
            "Trường không được hỗ trợ: '" + field + "'.");
      }
    }
    JsonNode onNode = root.get("on");
    if (onNode == null || !onNode.isBoolean()) {
      throw new DeviceCommandException(
          HttpStatus.UNPROCESSABLE_ENTITY,
          "VALIDATION_ERROR",
          "Trường 'on' là bắt buộc và phải có kiểu boolean.");
    }
    return onNode.asBoolean();
  }
}
