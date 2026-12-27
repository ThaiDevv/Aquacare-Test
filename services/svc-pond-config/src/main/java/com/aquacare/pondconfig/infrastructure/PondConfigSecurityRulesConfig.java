package com.aquacare.pondconfig.infrastructure;

import com.aquacare.common.security.AquaCareSecurityCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * RBAC route rules for svc-pond-config (contracts/openapi.yaml v0.2.0, SRS FR-AUTH-001).
 */
@Configuration
public class PondConfigSecurityRulesConfig {

  @Bean
  AquaCareSecurityCustomizer pondConfigSecurityCustomizer() {
    return auth -> auth.requestMatchers("/api/v1/ponds", "/api/v1/ponds/**").hasRole("CUSTOMER");
  }
}
