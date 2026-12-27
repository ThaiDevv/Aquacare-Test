package com.aquacare.iotdevice.infrastructure;

/** Processing lifecycle of a transactional outbox event row. */
public enum OutboxStatus {
  PENDING,
  PUBLISHED,
  FAILED
}
