package com.aquacare.pondconfig.infrastructure;

import com.aquacare.pondconfig.application.SensorChange;
import com.aquacare.pondconfig.application.SensorConflictException;
import com.aquacare.pondconfig.application.SensorPatchResult;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.Optional;
import java.util.UUID;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

/** Uses the same datasource and transaction as the locked pond and the outbox. */
@Repository
public class SensorPatchRepository {
  private final JdbcTemplate jdbc;
  private final ObjectMapper json;

  public SensorPatchRepository(JdbcTemplate jdbc, ObjectMapper json) {
    this.jdbc = jdbc;
    this.json = json;
  }

  public Optional<SensorPatchResult> find(
      UUID actor, UUID pond, UUID key, SensorChange change) {
    return jdbc.query("""
        SELECT request_body = CAST(? AS jsonb) AS matches, result
        FROM pond_config_schema.sensor_patch_results
        WHERE actor_id = ? AND pond_id = ? AND channel_code = ? AND request_key = ?
        """, (rs, row) -> {
          if (!rs.getBoolean("matches")) {
            throw new SensorConflictException(
                "IDEMPOTENCY_KEY_REUSED", "Khóa đã dùng cho yêu cầu khác.");
          }
          try {
            return json.readValue(rs.getString("result"), SensorPatchResult.class);
          } catch (JsonProcessingException ex) {
            throw new IllegalStateException("Invalid stored sensor response", ex);
          }
        }, encode(change), actor, pond, change.channel().name(), key).stream().findFirst();
  }

  public void save(
      UUID actor, UUID pond, UUID key, SensorChange change, SensorPatchResult result) {
    jdbc.update("""
        INSERT INTO pond_config_schema.sensor_patch_results
          (actor_id, pond_id, channel_code, request_key, request_body, result)
        VALUES (?, ?, ?, ?, CAST(? AS jsonb), CAST(? AS jsonb))
        """, actor, pond, change.channel().name(), key, encode(change), encode(result));
  }

  private String encode(Object value) {
    try {
      return json.writeValueAsString(value);
    } catch (JsonProcessingException ex) {
      throw new IllegalStateException("Cannot store sensor operation", ex);
    }
  }
}
