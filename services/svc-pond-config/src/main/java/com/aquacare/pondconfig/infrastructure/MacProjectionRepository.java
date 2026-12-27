package com.aquacare.pondconfig.infrastructure;

import org.springframework.data.jpa.repository.JpaRepository;

/**
 * Repository for local provisioned MAC catalog lookups.
 */
public interface MacProjectionRepository extends JpaRepository<MacProjection, String> {
}
