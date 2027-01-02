package com.aquacare.iotdevice.domain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.time.Instant;
import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

/**
 * Unit tests for {@link PondMacEvent#from(com.fasterxml.jackson.databind.JsonNode, String)}
 * (UT-IOT-06, asyncapi.yaml).
 */
class PondMacEventTest {

  private static final ObjectMapper JSON = new ObjectMapper();
  private static final UUID EVENT_ID = UUID.fromString("11111111-1111-4111-8111-111111111111");
  private static final UUID POND_ID = UUID.fromString("22222222-2222-4222-8222-222222222222");

  private static ObjectNode validMacBound() {
    ObjectNode node = JSON.createObjectNode();
    node.put("eventId", EVENT_ID.toString());
    node.put("eventType", PondMacEvent.EVENT_MAC_BOUND);
    node.put("occurredAt", "2027-01-02T05:00:00Z");
    node.put("correlationId", "corr-iot-06");
    node.put("pondId", POND_ID.toString());
    node.put("deviceMac", "A1:B2:C3:D4:E5:F6");
    return node;
  }

  @Test
  @DisplayName("UT-IOT-06: chấp nhận sự kiện MacBound hợp lệ")
  void shouldParseValidMacBoundEvent() {
    PondMacEvent event = PondMacEvent.from(validMacBound(), PondMacEvent.EVENT_MAC_BOUND);

    assertThat(event.eventId()).isEqualTo(EVENT_ID);
    assertThat(event.eventType()).isEqualTo(PondMacEvent.EVENT_MAC_BOUND);
    assertThat(event.occurredAt()).isEqualTo(Instant.parse("2027-01-02T05:00:00Z"));
    assertThat(event.correlationId()).isEqualTo("corr-iot-06");
    assertThat(event.pondId()).isEqualTo(POND_ID);
    assertThat(event.deviceMac().compact()).isEqualTo("A1B2C3D4E5F6");
  }

  @ParameterizedTest(name = "thiếu trường {0}")
  @ValueSource(strings = {"eventId", "eventType", "occurredAt", "correlationId", "pondId", "deviceMac"})
  @DisplayName("UT-IOT-06: từ chối khi thiếu từng trường bắt buộc")
  void shouldRejectWhenRequiredFieldMissing(String field) {
    ObjectNode payload = validMacBound();
    payload.remove(field);

    assertThatThrownBy(() -> PondMacEvent.from(payload, PondMacEvent.EVENT_MAC_BOUND))
        .isInstanceOf(IllegalArgumentException.class)
        .satisfies(ex -> assertThat(ex.getMessage()).isNotBlank());
  }

  @Test
  @DisplayName("UT-IOT-06: từ chối khi eventType không khớp")
  void shouldRejectMismatchedEventType() {
    ObjectNode payload = validMacBound();
    payload.put("eventType", PondMacEvent.EVENT_MAC_UNBOUND);

    assertThatThrownBy(() -> PondMacEvent.from(payload, PondMacEvent.EVENT_MAC_BOUND))
        .isInstanceOf(IllegalArgumentException.class)
        .satisfies(ex -> assertThat(ex.getMessage()).isNotBlank());
  }

  @Test
  @DisplayName("UT-IOT-06: từ chối khi MAC viết chữ thường")
  void shouldRejectLowercaseMac() {
    ObjectNode payload = validMacBound();
    payload.put("deviceMac", "a1:b2:c3:d4:e5:f6");

    assertThatThrownBy(() -> PondMacEvent.from(payload, PondMacEvent.EVENT_MAC_BOUND))
        .isInstanceOf(IllegalArgumentException.class)
        .satisfies(ex -> assertThat(ex.getMessage()).isNotBlank());
  }
}
