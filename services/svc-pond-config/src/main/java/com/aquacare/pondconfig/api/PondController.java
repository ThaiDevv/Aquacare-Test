package com.aquacare.pondconfig.api;

import com.aquacare.pondconfig.application.CreatePondCommand;
import com.aquacare.pondconfig.application.PondService;
import com.aquacare.pondconfig.application.SensorPatchResult;
import com.aquacare.pondconfig.application.UpdatePondCommand;
import com.fasterxml.jackson.databind.JsonNode;
import java.net.URI;
import java.util.List;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.servlet.support.ServletUriComponentsBuilder;

/**
 * REST API controller for pond profile lifecycle and 1-1 board MAC binding/unbinding
 * (OpenAPI 3.1 OOP-25, SRS FR-POND-001).
 */
@RestController
@RequestMapping(path = "/api/v1/ponds", produces = MediaType.APPLICATION_JSON_VALUE)
public class PondController {

  private final PondService pondService;
  private final PondRequestParser requestParser;
  private final PondMapper pondMapper;
  private final AuthenticatedUserResolver userResolver;

  public PondController(
      PondService pondService,
      PondRequestParser requestParser,
      PondMapper pondMapper,
      AuthenticatedUserResolver userResolver) {
    this.pondService = pondService;
    this.requestParser = requestParser;
    this.pondMapper = pondMapper;
    this.userResolver = userResolver;
  }

  @GetMapping
  public List<PondResponse> listPonds(@AuthenticationPrincipal Jwt jwt) {
    UUID ownerUserId = userResolver.requireUserId(jwt);
    return pondService.listPonds(ownerUserId).stream().map(pondMapper::toResponse).toList();
  }

  @PostMapping(consumes = MediaType.APPLICATION_JSON_VALUE)
  public ResponseEntity<PondResponse> createPond(
      @AuthenticationPrincipal Jwt jwt, @RequestBody JsonNode body) {
    UUID ownerUserId = userResolver.requireUserId(jwt);
    CreatePondCommand command = requestParser.parseCreate(body);
    PondResponse response = pondMapper.toResponse(pondService.createPond(ownerUserId, command));
    URI location =
        ServletUriComponentsBuilder.fromCurrentRequest()
            .path("/{id}")
            .buildAndExpand(response.id())
            .toUri();
    return ResponseEntity.created(location).body(response);
  }

  @GetMapping("/{pondId}")
  public PondResponse getPond(
      @AuthenticationPrincipal Jwt jwt, @PathVariable("pondId") UUID pondId) {
    UUID ownerUserId = userResolver.requireUserId(jwt);
    return pondMapper.toResponse(pondService.getPond(pondId, ownerUserId));
  }

  @PatchMapping(path = "/{pondId}", consumes = MediaType.APPLICATION_JSON_VALUE)
  public PondResponse updatePond(
      @AuthenticationPrincipal Jwt jwt,
      @PathVariable("pondId") UUID pondId,
      @RequestBody JsonNode body) {
    UUID ownerUserId = userResolver.requireUserId(jwt);
    UpdatePondCommand command = requestParser.parseUpdate(body);
    return pondMapper.toResponse(pondService.updatePond(pondId, ownerUserId, command));
  }

  @DeleteMapping("/{pondId}")
  @ResponseStatus(HttpStatus.NO_CONTENT)
  public void deletePond(@AuthenticationPrincipal Jwt jwt, @PathVariable("pondId") UUID pondId) {
    UUID ownerUserId = userResolver.requireUserId(jwt);
    pondService.deletePond(pondId, ownerUserId);
  }

  @PutMapping(path = "/{pondId}/mac", consumes = MediaType.APPLICATION_JSON_VALUE)
  @ResponseStatus(HttpStatus.NO_CONTENT)
  public void bindMac(
      @AuthenticationPrincipal Jwt jwt,
      @PathVariable("pondId") UUID pondId,
      @RequestBody JsonNode body) {
    UUID ownerUserId = userResolver.requireUserId(jwt);
    String deviceMac = requestParser.parseMacBind(body);
    pondService.bindMac(pondId, ownerUserId, deviceMac);
  }

  @DeleteMapping("/{pondId}/mac/{expectedMac}")
  @ResponseStatus(HttpStatus.NO_CONTENT)
  public void unbindConfirmedMac(
      @AuthenticationPrincipal Jwt jwt,
      @PathVariable("pondId") UUID pondId,
      @PathVariable("expectedMac") String expectedMac) {
    pondService.unbindConfirmedMac(pondId, userResolver.requireUserId(jwt), expectedMac);
  }

  @DeleteMapping("/{pondId}/mac")
  @ResponseStatus(HttpStatus.NO_CONTENT)
  public void unbindMac(@AuthenticationPrincipal Jwt jwt, @PathVariable("pondId") UUID pondId) {
    UUID ownerUserId = userResolver.requireUserId(jwt);
    pondService.unbindMac(pondId, ownerUserId);
  }

  @PatchMapping(path = "/{pondId}/sensors/{channel}", consumes = MediaType.APPLICATION_JSON_VALUE)
  public SensorChannelConfigResponse patchSensor(
      @AuthenticationPrincipal Jwt jwt, @PathVariable("pondId") UUID pondId,
      @PathVariable("channel") String channel,
      @RequestHeader(value = "Idempotency-Key", required = false) String key,
      @RequestBody JsonNode body) {
    UUID actor = userResolver.requireUserId(jwt);
    SensorPatchResult result =
        pondService.changeSensor(pondId, actor, requestParser.parseSensor(channel, body), key);
    return pondMapper.toSensorResponse(result);
  }

  @PutMapping(path = "/{pondId}/layout", consumes = MediaType.APPLICATION_JSON_VALUE)
  @ResponseStatus(HttpStatus.NO_CONTENT)
  public void replaceLayout(
      @AuthenticationPrincipal Jwt jwt, @PathVariable("pondId") UUID pondId,
      @RequestBody JsonNode body) {
    pondService.replaceLayout(pondId, userResolver.requireUserId(jwt), requestParser.parseLayout(body));
  }
}
