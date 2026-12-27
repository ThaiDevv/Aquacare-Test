package com.aquacare.common.security;

import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.AuthorizeHttpRequestsConfigurer;

/**
 * Extension hook for each Java microservice to declare its OpenAPI RBAC route rules inside the
 * shared SecurityFilterChain provided by svc-common.
 */
@FunctionalInterface
public interface AquaCareSecurityCustomizer {

  void customize(
      AuthorizeHttpRequestsConfigurer<HttpSecurity>.AuthorizationManagerRequestMatcherRegistry
          authorize);
}
