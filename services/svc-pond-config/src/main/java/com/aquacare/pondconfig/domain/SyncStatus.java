package com.aquacare.pondconfig.domain;

/**
 * Synchronization status between cloud sensor config and the physical STM32 ADC mask.
 */
public enum SyncStatus {
  APPLIED,
  PENDING_SYNC
}
