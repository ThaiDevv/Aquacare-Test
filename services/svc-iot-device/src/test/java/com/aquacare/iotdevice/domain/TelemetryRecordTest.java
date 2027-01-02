package com.aquacare.iotdevice.domain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.junit.jupiter.api.Assertions.assertNotEquals;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.time.Instant;
import java.util.stream.Stream;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;

/**
 * Unit tests for {@link TelemetryRecord} (UT-IOT-02, UT-IOT-03, UT-IOT-04; asyncapi.yaml,
 * SRS:1008).
 */
class TelemetryRecordTest {

  private static final ObjectMapper JSON = new ObjectMapper();

  private static JsonNode parse(String raw) throws Exception {
    return JSON.readTree(raw);
  }

  private static Stream<Arguments> invalidRequiredFields() {
    return Stream.of(
        Arguments.of(
            "thiếu seq",
            "{\"recordedAt\":\"2027-01-02T05:00:00Z\",\"readings\":{\"PH\":7.2}}"),
        Arguments.of(
            "thiếu recordedAt",
            "{\"seq\":1,\"readings\":{\"PH\":7.2}}"),
        Arguments.of(
            "thiếu readings",
            "{\"seq\":1,\"recordedAt\":\"2027-01-02T05:00:00Z\"}"),
        Arguments.of(
            "seq = 1.5",
            "{\"seq\":1.5,\"recordedAt\":\"2027-01-02T05:00:00Z\",\"readings\":{\"PH\":7.2}}"),
        Arguments.of(
            "recordedAt không có múi giờ",
            "{\"seq\":1,\"recordedAt\":\"2027-01-02T05:00:00\",\"readings\":{\"PH\":7.2}}"));
  }

  @Test
  @DisplayName("UT-IOT-02: chấp nhận bản tin telemetry đủ trường bắt buộc")
  void shouldAcceptValidTelemetryRecord() throws Exception {
    TelemetryRecord record =
        TelemetryRecord.from(
            parse("{\"seq\":7,\"recordedAt\":\"2027-01-02T05:00:00Z\",\"readings\":{\"PH\":7.2}}"));

    assertThat(record.seq()).isEqualTo(7L);
    assertThat(record.recordedAt()).isEqualTo(Instant.parse("2027-01-02T05:00:00Z"));
    assertThat(record.readings()).containsEntry(SensorChannel.PH, 7.2);
  }

  @ParameterizedTest(name = "từ chối: {0}")
  @MethodSource("invalidRequiredFields")
  @DisplayName("UT-IOT-02: từ chối bản tin thiếu trường bắt buộc hoặc sai kiểu/múi giờ kèm lý do")
  void shouldRejectMissingOrMalformedRequiredFields(String scenario, String payload)
      throws Exception {
    assertThatThrownBy(() -> TelemetryRecord.from(parse(payload)))
        .as(scenario)
        .isInstanceOf(IllegalArgumentException.class)
        .satisfies(ex -> assertThat(ex.getMessage()).isNotBlank());
  }

  @Test
  @DisplayName("UT-IOT-03: giữ PH, bỏ kênh lạ ABC khi phân tích readings")
  void shouldKeepKnownChannelAndDropUnknownChannel() throws Exception {
    TelemetryRecord record =
        TelemetryRecord.from(
            parse(
                "{\"seq\":8,\"recordedAt\":\"2027-01-02T05:00:00Z\","
                    + "\"readings\":{\"PH\":7.2,\"ABC\":1}}"));

    assertThat(record.readings()).containsOnlyKeys(SensorChannel.PH);
    assertThat(record.readings().get(SensorChannel.PH)).isEqualTo(7.2);
    assertThat(record.ignoredChannels()).isEqualTo(1);
  }

  @Test
  @DisplayName("UT-IOT-03: từ chối readings rỗng và giá trị chuỗi \"7.2\"")
  void shouldRejectEmptyReadingsAndStringReadingValue() throws Exception {
    assertThatThrownBy(
            () ->
                TelemetryRecord.from(
                    parse("{\"seq\":9,\"recordedAt\":\"2027-01-02T05:00:00Z\",\"readings\":{}}")))
        .isInstanceOf(IllegalArgumentException.class)
        .satisfies(ex -> assertThat(ex.getMessage()).isNotBlank());

    assertThatThrownBy(
            () ->
                TelemetryRecord.from(
                    parse(
                        "{\"seq\":10,\"recordedAt\":\"2027-01-02T05:00:00Z\","
                            + "\"readings\":{\"PH\":\"7.2\"}}")))
        .isInstanceOf(IllegalArgumentException.class)
        .satisfies(ex -> assertThat(ex.getMessage()).isNotBlank());
  }

  @Test
  @DisplayName("UT-IOT-03: giữ nguyên mã lỗi trong faults")
  void shouldPreserveSensorFaultCodes() throws Exception {
    TelemetryRecord record =
        TelemetryRecord.from(
            parse(
                "{\"seq\":11,\"recordedAt\":\"2027-01-02T05:00:00Z\","
                    + "\"readings\":{\"PH\":7.2,\"TEMP\":28.5},"
                    + "\"faults\":{\"TEMP\":\"SENSOR_DISCONNECTED\"}}"));

    assertThat(record.faults()).containsEntry("TEMP", "SENSOR_DISCONNECTED");
    assertThat(record.readings()).containsOnlyKeys(SensorChannel.PH);
    assertThat(record.readings().get(SensorChannel.PH)).isEqualTo(7.2);
  }

  @Test
  @DisplayName("UT-IOT-04: idempotencyKey khác nhau khi cùng MAC, cùng seq, khác recordedAt (N-09)")
  void shouldDifferIdempotencyKeyWhenRecordedAtDiffers() throws Exception {
    TelemetryRecord first =
        TelemetryRecord.from(
            parse("{\"seq\":42,\"recordedAt\":\"2027-01-02T05:00:00Z\",\"readings\":{\"PH\":7.2}}"));
    TelemetryRecord second =
        TelemetryRecord.from(
            parse("{\"seq\":42,\"recordedAt\":\"2027-01-02T05:01:00Z\",\"readings\":{\"PH\":7.2}}"));

    String key1 = first.idempotencyKey("A1B2C3D4E5F6", SensorChannel.PH);
    String key2 = second.idempotencyKey("A1B2C3D4E5F6", SensorChannel.PH);

    // Kỳ vọng theo SRS:1008 và UNIT-TESTS.md; dự kiến không đạt do N-09 (thiếu recordedAt).
    assertNotEquals(
        key1,
        key2,
        "SRS:1008 yêu cầu khóa chống trùng phân biệt theo (device_mac, recorded_at, seq) — xem N-09");
  }
}
