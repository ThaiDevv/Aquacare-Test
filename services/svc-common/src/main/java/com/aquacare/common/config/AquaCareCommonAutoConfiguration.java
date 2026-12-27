package com.aquacare.common.config;

import com.aquacare.common.health.DatabaseReadinessHealthIndicator;
import com.aquacare.common.web.CorrelationIdFilter;
import jakarta.servlet.DispatcherType;
import java.util.EnumSet;
import javax.sql.DataSource;
import org.springframework.boot.actuate.autoconfigure.health.ConditionalOnEnabledHealthIndicator;
import org.springframework.boot.actuate.autoconfigure.jdbc.DataSourceHealthContributorAutoConfiguration;
import org.springframework.boot.actuate.health.HealthIndicator;
import org.springframework.boot.autoconfigure.AutoConfiguration;
import org.springframework.boot.autoconfigure.condition.ConditionalOnBean;
import org.springframework.boot.autoconfigure.condition.ConditionalOnMissingBean;
import org.springframework.boot.autoconfigure.jdbc.DataSourceAutoConfiguration;
import org.springframework.boot.web.servlet.FilterRegistrationBean;
import org.springframework.context.annotation.Bean;
import org.springframework.core.Ordered;

/**
 * Shared Spring Boot auto-configuration for AquaCare Java microservices: registers the
 * X-Correlation-ID servlet filter on REQUEST and ERROR dispatches at highest precedence and
 * provides the credential-redacting database readiness health indicator for /health/ready.
 */
@AutoConfiguration(
    after = DataSourceAutoConfiguration.class,
    before = DataSourceHealthContributorAutoConfiguration.class)
public class AquaCareCommonAutoConfiguration {

  @Bean
  @ConditionalOnMissingBean
  public CorrelationIdFilter correlationIdFilter() {
    return new CorrelationIdFilter();
  }

  @Bean
  @ConditionalOnMissingBean(name = "correlationIdFilterRegistration")
  public FilterRegistrationBean<CorrelationIdFilter> correlationIdFilterRegistration(
      CorrelationIdFilter correlationIdFilter) {
    FilterRegistrationBean<CorrelationIdFilter> registration =
        new FilterRegistrationBean<>(correlationIdFilter);
    registration.setOrder(Ordered.HIGHEST_PRECEDENCE);
    registration.setDispatcherTypes(EnumSet.of(DispatcherType.REQUEST, DispatcherType.ERROR));
    registration.addUrlPatterns("/*");
    return registration;
  }

  @Bean("dbHealthIndicator")
  @ConditionalOnBean(DataSource.class)
  @ConditionalOnEnabledHealthIndicator("db")
  @ConditionalOnMissingBean(name = {"dbHealthIndicator", "dbHealthContributor"})
  public HealthIndicator dbHealthIndicator(DataSource dataSource) {
    return new DatabaseReadinessHealthIndicator(dataSource);
  }
}
