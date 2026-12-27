package com.aquacare.iotdevice.infrastructure;

import java.time.Clock;
import org.springframework.boot.autoconfigure.condition.ConditionalOnMissingBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.scheduling.annotation.EnableScheduling;

/** Enables Spring scheduling and exposes an injectable UTC {@link Clock}. */
@Configuration
@EnableScheduling
public class SchedulingConfig {

  @Bean
  @ConditionalOnMissingBean(Clock.class)
  Clock systemUtcClock() {
    return Clock.systemUTC();
  }
}
