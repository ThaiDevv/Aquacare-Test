package com.aquacare.pondconfig.infrastructure;

import com.aquacare.pondconfig.domain.ActuatorConfig;
import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

/**
 * JPA repository for pond actuator relay configurations.
 */
public interface ActuatorConfigRepository extends JpaRepository<ActuatorConfig, UUID> {

  List<ActuatorConfig> findByPondId(UUID pondId);
}
