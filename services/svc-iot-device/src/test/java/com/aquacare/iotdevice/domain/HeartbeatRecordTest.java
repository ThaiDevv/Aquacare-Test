package com.aquacare.iotdevice.domain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.stream.Stream;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;

/**
 * Unit tests for {@link HeartbeatRecord#from(JsonNode)} (UT-IOT-05, asyncapi.yaml).
 */
class HeartbeatRecordTest {

  private static final ObjectMapper JSON = new ObjectMapper();

  private static JsonNode parse(String raw) throws Exception {
    return JSON.readTree(raw);
  }

  private static Stream<Arguments> invalidHeartbeats() {
    return Stream.of(
        Arguments.of("uptimeSec = -1", "{\"uptimeSec\":-1,\"fwVersion\":\"v1.0.0\"}"),
        Arguments.of("uptimeSec = \"10\"", "{\"uptimeSec\":\"10\",\"fwVersion\":\"v1.0.0\"}"),
        Arguments.of("thiếu uptimeSec", "{\"fwVersion\":\"v1.0.0\"}"),
        Arguments.of("thiếu fwVersion", "{\"uptimeSec\":0}"),
        Arguments.of("fwVersion rỗng", "{\"uptimeSec\":0,\"fwVersion\":\"\"}"),
        Arguments.of("rssi = \"abc\"", "{\"uptimeSec\":10,\"fwVersion\":\"v1.0.0\",\"rssi\":\"abc\"}"));
  }

  @Test
  @DisplayName("UT-IOT-05: chấp nhận uptimeSec = 0 và rssi thiếu")
  void shouldAcceptZeroUptimeAndMissingRssi() throws Exception {
    HeartbeatRecord record =
        HeartbeatRecord.from(parse("{\"uptimeSec\":0,\"fwVersion\":\"v1.0.0\"}"));

    assertThat(record.uptimeSec()).isZero();
    assertThat(record.fwVersion()).isEqualTo("v1.0.0");
    assertThat(record.rssi()).isNull();
  }

  @ParameterizedTest(name = "từ chối: {0}")
  @MethodSource("invalidHeartbeats")
  @DisplayName("UT-IOT-05: từ chối heartbeat sai uptimeSec, fwVersion hoặc rssi")
  void shouldRejectInvalidHeartbeats(String scenario, String payload) throws Exception {
    assertThatThrownBy(() -> HeartbeatRecord.from(parse(payload)))
        .as(scenario)
        .isInstanceOf(IllegalArgumentException.class)
        .satisfies(ex -> assertThat(ex.getMessage()).isNotBlank());
  }
}
