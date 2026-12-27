package com.aquacare.pondconfig.infrastructure;

import com.aquacare.pondconfig.domain.SensorChannelConfig;
import java.util.Collection;
import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

/**
 * JPA repository for pond sensor channel configurations.
 */
public interface SensorChannelConfigRepository extends JpaRepository<SensorChannelConfig, UUID> {

  List<SensorChannelConfig> findByPondId(UUID pondId);

  List<SensorChannelConfig> findByPondIdIn(Collection<UUID> pondIds);
}
