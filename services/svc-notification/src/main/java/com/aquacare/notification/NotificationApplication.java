package com.aquacare.notification;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Entry point for svc-notification (notification_schema).
 */
@SpringBootApplication
public class NotificationApplication {

  public static void main(final String[] args) {
    SpringApplication.run(NotificationApplication.class, args);
  }
}
