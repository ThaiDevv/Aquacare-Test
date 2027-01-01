package com.aquacare.iotdevice.api;

import com.aquacare.iotdevice.application.TelemetryHistoryService;
import java.util.List;
import java.util.UUID;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/**
 * API lịch sử số đo {@code GET /api/v1/ponds/{pondId}/telemetry} (OOP-38 / LOI-02-02,
 * contracts/openapi.yaml). Quyền sở hữu ao được kiểm tra trước khi tới controller bởi
 * PondOwnershipAuthorizationManager (OOP-27).
 */
@RestController
@RequestMapping(path = "/api/v1/ponds/{pondId}/telemetry", produces = MediaType.APPLICATION_JSON_VALUE)
public class TelemetryController {

  private final TelemetryQueryParser queryParser;
  private final TelemetryHistoryService historyService;

  public TelemetryController(
      TelemetryQueryParser queryParser, TelemetryHistoryService historyService) {
    this.queryParser = queryParser;
    this.historyService = historyService;
  }

  @GetMapping
  public List<TelemetryPointResponse> getTelemetryHistory(
      @PathVariable("pondId") UUID pondId,
      @RequestParam(name = "channel", required = false) String channel,
      @RequestParam(name = "from", required = false) String from,
      @RequestParam(name = "to", required = false) String to) {
    TelemetryQueryParser.Query query = queryParser.parse(channel, from, to);
    return historyService.getHistory(pondId, query.channel(), query.from(), query.to()).stream()
        .map(TelemetryPointResponse::from)
        .toList();
  }
}
