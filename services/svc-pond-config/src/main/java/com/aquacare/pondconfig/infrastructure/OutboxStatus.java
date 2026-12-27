package com.aquacare.pondconfig.infrastructure;

/**
 * Delivery status of a transactional outbox record.
 */
public enum OutboxStatus {
  PENDING,
  PUBLISHED,
  FAILED
}
