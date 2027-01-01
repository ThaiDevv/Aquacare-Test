package com.aquacare.pondconfig.infrastructure;

import com.aquacare.pondconfig.domain.DashboardLayout;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

/** One dashboard per pond. */
public interface DashboardRepository extends JpaRepository<DashboardLayout, UUID> {}
