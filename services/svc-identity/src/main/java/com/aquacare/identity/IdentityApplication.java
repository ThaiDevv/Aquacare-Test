package com.aquacare.identity;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Entry point for svc-identity (identity_schema).
 */
@SpringBootApplication
public class IdentityApplication {

  public static void main(final String[] args) {
    SpringApplication.run(IdentityApplication.class, args);
  }
}
