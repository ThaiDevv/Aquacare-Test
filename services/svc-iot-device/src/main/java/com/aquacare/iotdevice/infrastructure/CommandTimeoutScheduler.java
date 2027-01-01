package com.aquacare.iotdevice.infrastructure;

import com.aquacare.iotdevice.application.DeviceCommandService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.dao.DataAccessException;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/**
 * Tác vụ định kỳ kiểm tra các lệnh quá hạn 3 giây không có ACK để hoàn trả trạng thái đã xác nhận
 * gần nhất và đẩy lỗi tới WebSocket (SRS FR-DEV-001, OOP-41).
 */
@Component
@ConditionalOnProperty(
    name = "aquacare.command.timeout-detector-enabled",
    havingValue = "true",
    matchIfMissing = true)
public class CommandTimeoutScheduler {

  private static final Logger LOG = LoggerFactory.getLogger(CommandTimeoutScheduler.class);

  private final DeviceCommandService commandService;

  public CommandTimeoutScheduler(DeviceCommandService commandService) {
    this.commandService = commandService;
  }

  @Scheduled(fixedDelayString = "${aquacare.command.timeout-check-interval-ms:250}")
  public void sweepTimedOutCommands() {
    try {
      commandService.processTimedOutCommands();
    } catch (DataAccessException ex) {
      LOG.error("Lỗi CSDL khi kiểm tra lệnh quá hạn ACK: {}", ex.getMessage());
    }
  }
}
