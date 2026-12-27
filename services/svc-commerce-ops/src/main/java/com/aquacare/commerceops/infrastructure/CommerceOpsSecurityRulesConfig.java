package com.aquacare.commerceops.infrastructure;

import com.aquacare.common.security.AquaCareSecurityCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;

/**
 * RBAC route rules for svc-commerce-ops (contracts/openapi.yaml v0.2.0, SRS FR-AUTH-001,
 * FR-COM-001..002, FR-ADM-001, FR-OPS-001..004).
 */
@Configuration
public class CommerceOpsSecurityRulesConfig {

  @Bean
  AquaCareSecurityCustomizer commerceOpsSecurityCustomizer() {
    return auth ->
        auth.requestMatchers(HttpMethod.GET, "/api/v1/packages", "/api/v1/packages/*")
            .permitAll()
            .requestMatchers("/api/v1/packages/**")
            .hasRole("ADMIN")
            .requestMatchers(HttpMethod.GET, "/api/v1/orders", "/api/v1/orders/*")
            .hasAnyRole("CUSTOMER", "ADMIN", "WAREHOUSE", "DELIVERY")
            .requestMatchers(HttpMethod.POST, "/api/v1/orders")
            .hasRole("CUSTOMER")
            .requestMatchers(HttpMethod.POST, "/api/v1/orders/*/approve")
            .hasRole("ADMIN")
            .requestMatchers(HttpMethod.PATCH, "/api/v1/orders/*/status")
            .hasAnyRole("DELIVERY", "WAREHOUSE", "ADMIN")
            .requestMatchers("/api/v1/orders/**")
            .hasRole("ADMIN")
            .requestMatchers("/api/v1/warehouse/**")
            .hasAnyRole("WAREHOUSE", "ADMIN")
            .requestMatchers("/api/v1/delivery/**")
            .hasAnyRole("DELIVERY", "ADMIN")
            .requestMatchers("/api/v1/maintenance/**")
            .hasAnyRole("MAINTENANCE", "ADMIN")
            .requestMatchers(HttpMethod.POST, "/api/v1/tickets")
            .hasAnyRole("CUSTOMER", "SUPPORT", "ADMIN")
            .requestMatchers("/api/v1/tickets/**")
            .hasAnyRole("CUSTOMER", "SUPPORT", "MAINTENANCE", "ADMIN");
  }
}
