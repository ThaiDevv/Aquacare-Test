package com.aquacare.pondconfig.infrastructure;

import java.time.OffsetDateTime;
import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

/**
 * JPA repository for transactional outbox records with SKIP LOCKED batch claiming.
 */
public interface OutboxEventRepository extends JpaRepository<OutboxEvent, UUID> {

  @Query(
      value =
          "SELECT e.* FROM pond_config_schema.outbox_events e "
              + "WHERE e.status = 'PENDING' "
              + "AND e.next_retry_at <= :now "
              + "AND NOT EXISTS ("
              + "SELECT 1 FROM pond_config_schema.outbox_events earlier "
              + "WHERE earlier.aggregate_type = e.aggregate_type "
              + "AND earlier.aggregate_id = e.aggregate_id "
              + "AND earlier.status = 'PENDING' "
              + "AND earlier.sequence_no < e.sequence_no"
              + ") "
              + "ORDER BY e.sequence_no ASC "
              + "LIMIT :limit "
              + "FOR UPDATE OF e SKIP LOCKED",
      nativeQuery = true)
  List<OutboxEvent> lockNextPendingBatch(
      @Param("now") OffsetDateTime now, @Param("limit") int limit);
}
