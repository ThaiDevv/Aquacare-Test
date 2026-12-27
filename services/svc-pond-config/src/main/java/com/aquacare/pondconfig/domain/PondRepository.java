package com.aquacare.pondconfig.domain;

import jakarta.persistence.LockModeType;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

/**
 * Persistence contract for Pond aggregates (SRS Appendix B.5.2).
 */
public interface PondRepository extends JpaRepository<Pond, UUID> {

  List<Pond> findByOwnerUserIdOrderByCreatedAtAscIdAsc(UUID ownerUserId);

  Optional<Pond> findByIdAndOwnerUserId(UUID id, UUID ownerUserId);

  boolean existsByDeviceMac(String deviceMac);

  @Lock(LockModeType.PESSIMISTIC_WRITE)
  @Query("SELECT p FROM Pond p WHERE p.id = :id")
  Optional<Pond> findByIdForUpdate(@Param("id") UUID id);
}
