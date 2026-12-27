package com.aquacare.notification.infrastructure;

import com.aquacare.common.security.AquaCareSecurityCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * RBAC route rules for svc-notification (contracts/openapi.yaml v0.2.0, SRS FR-AUTH-001).
 */
@Configuration
public class NotificationSecurityRulesConfig {

  @Bean
  AquaCareSecurityCustomizer notificationSecurityCustomizer() {
    return auth ->
        auth.requestMatchers("/api/v1/alerts", "/api/v1/alerts/**")
            .hasAnyRole("CUSTOMER", "ADMIN");
  }
}
