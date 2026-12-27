package com.aquacare.iotdevice.infrastructure;

import com.aquacare.common.security.AquaCareSecurityCustomizer;
import com.aquacare.common.security.PondOwnershipAuthorizationManager;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;

/**
 * RBAC and pond-ownership route rules for svc-iot-device (contracts/openapi.yaml v0.2.0,
 * SRS FR-AUTH-001, FR-DEV-003, NFR-SEC-002).
 */
@Configuration
public class IotDeviceSecurityRulesConfig {

  @Bean
  AquaCareSecurityCustomizer iotDeviceSecurityCustomizer(
      PondOwnershipAuthorizationManager pondOwnershipAuthorizationManager) {
    return auth ->
        auth.requestMatchers("/ws/v1/ponds/*/live")
            .permitAll()
            .requestMatchers(
                HttpMethod.GET,
                "/api/v1/ponds/{pondId}/telemetry",
                "/api/v1/ponds/{pondId}/telemetry/**")
            .access(pondOwnershipAuthorizationManager)
            .requestMatchers(HttpMethod.POST, "/api/v1/ponds/{pondId}/relays/**")
            .access(pondOwnershipAuthorizationManager)
            .requestMatchers(HttpMethod.POST, "/api/v1/devices/firmware-releases")
            .hasRole("ADMIN")
            .requestMatchers(HttpMethod.GET, "/api/v1/devices/firmware-releases")
            .hasAnyRole("CUSTOMER", "ADMIN")
            .requestMatchers("/api/v1/devices/*/ota-jobs", "/api/v1/devices/*/ota-jobs/**")
            .hasAnyRole("CUSTOMER", "ADMIN")
            .requestMatchers("/api/v1/ponds/{pondId}/**")
            .access(pondOwnershipAuthorizationManager)
            .requestMatchers("/api/v1/devices/**")
            .hasRole("ADMIN");
  }
}
