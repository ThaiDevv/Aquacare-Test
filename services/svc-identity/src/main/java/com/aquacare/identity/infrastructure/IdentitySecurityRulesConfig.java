package com.aquacare.identity.infrastructure;

import com.aquacare.common.security.AquaCareSecurityCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;

/**
 * RBAC route rules for svc-identity (contracts/openapi.yaml v0.2.0, SRS FR-AUTH-001).
 */
@Configuration
public class IdentitySecurityRulesConfig {

  @Bean
  AquaCareSecurityCustomizer identitySecurityCustomizer() {
    return auth ->
        auth.requestMatchers(
                HttpMethod.POST,
                "/api/v1/auth/register",
                "/api/v1/auth/login",
                "/api/v1/auth/refresh")
            .permitAll()
            .requestMatchers(HttpMethod.GET, "/.well-known/jwks.json")
            .permitAll()
            .requestMatchers("/api/v1/auth/logout", "/api/v1/auth/me", "/api/v1/auth/step-up")
            .hasAnyRole("CUSTOMER", "ADMIN", "WAREHOUSE", "DELIVERY", "MAINTENANCE", "SUPPORT");
  }
}
