package com.aquacare.identity.infrastructure;

import com.aquacare.identity.domain.AuditLog;
import java.time.Instant;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

/**
 * Append-only Spring Data repository for identity_schema.audit_logs (NFR-SEC-004).
 */
public interface AuditLogRepository extends JpaRepository<AuditLog, UUID> {

  @Modifying
  @Query(
      value =
          "INSERT INTO identity_schema.audit_logs "
              + "(id, event_id, user_id, action_code, correlation_id, detail, logged_at) "
              + "VALUES (:id, :eventId, :userId, :actionCode, :correlationId, CAST(:detail AS jsonb), :loggedAt) "
              + "ON CONFLICT (event_id) DO NOTHING",
      nativeQuery = true)
  int insertIdempotent(
      @Param("id") UUID id,
      @Param("eventId") UUID eventId,
      @Param("userId") UUID userId,
      @Param("actionCode") String actionCode,
      @Param("correlationId") String correlationId,
      @Param("detail") String detail,
      @Param("loggedAt") Instant loggedAt);
}
