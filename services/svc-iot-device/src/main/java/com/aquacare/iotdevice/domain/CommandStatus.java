package com.aquacare.iotdevice.domain;

/** Vòng đời của một lệnh gửi xuống bo mạch (contracts/asyncapi.yaml, FR-DEV-001). */
public enum CommandStatus {
  PENDING,
  APPLIED,
  REJECTED_LOCAL,
  DUPLICATE,
  TIMEOUT,
  SUPERSEDED;

  public boolean isTerminal() {
    return this != PENDING;
  }
}
