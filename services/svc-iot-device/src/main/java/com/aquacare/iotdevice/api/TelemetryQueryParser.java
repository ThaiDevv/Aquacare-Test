package com.aquacare.iotdevice.api;

import com.aquacare.iotdevice.application.TelemetryValidationException;
import com.aquacare.iotdevice.domain.SensorChannel;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.format.DateTimeParseException;
import java.util.regex.Pattern;
import org.springframework.stereotype.Component;

/** Kiểm tra nghiêm ngặt tham số truy vấn của API lịch sử số đo (OOP-38). */
@Component
public class TelemetryQueryParser {

  private static final Pattern OFFSET_ZONE = Pattern.compile("(?:Z|[+-]\\d{2}:\\d{2})$");

  /** Tham số đã chuẩn hóa, thời gian được chuyển về UTC dạng {@link Instant}. */
  public record Query(SensorChannel channel, Instant from, Instant to) {}

  public Query parse(String channel, String from, String to) {
    return new Query(parseChannel(channel), parseInstant("from", from), parseInstant("to", to));
  }

  public SensorChannel parseChannel(String raw) {
    if (raw == null || raw.isBlank()) {
      throw invalid("Tham số 'channel' là bắt buộc và phải là một trong: PH, TDS, TEMP, LEVEL.");
    }
    try {
      return SensorChannel.valueOf(raw);
    } catch (IllegalArgumentException e) {
      throw invalid("Tham số 'channel' phải là một trong: PH, TDS, TEMP, LEVEL.");
    }
  }

  public Instant parseInstant(String name, String raw) {
    if (raw == null || raw.isBlank()) {
      throw invalid(
          "Tham số '"
              + name
              + "' là bắt buộc và phải là thời gian ISO-8601 có múi giờ (ví dụ"
              + " 2026-12-22T00:00:00Z).");
    }
    if (!OFFSET_ZONE.matcher(raw).find()) {
      throw invalidTime(name);
    }
    try {
      OffsetDateTime timestamp = OffsetDateTime.parse(raw);
      int year = timestamp.getYear();
      if (year < 1970 || year > 9999) {
        throw invalidTime(name);
      }
      return timestamp.toInstant();
    } catch (DateTimeParseException e) {
      throw invalidTime(name);
    }
  }

  private static TelemetryValidationException invalidTime(String name) {
    return invalid(
        "Tham số '"
            + name
            + "' phải là thời gian ISO-8601 có múi giờ (ví dụ 2026-12-22T00:00:00Z).");
  }

  private static TelemetryValidationException invalid(String message) {
    return new TelemetryValidationException("VALIDATION_ERROR", message);
  }
}
