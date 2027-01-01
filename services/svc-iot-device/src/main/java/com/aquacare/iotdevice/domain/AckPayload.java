package com.aquacare.iotdevice.domain;

import com.fasterxml.jackson.databind.JsonNode;

/**
 * Bản tin ACK từ bo mạch trên topic {@code aquacare/nodes/{mac}/ack} (contracts/asyncapi.yaml
 * v0.2.2, OOP-36, OOP-41).
 */
public record AckPayload(
    String commandId,
    CommandStatus status,
    String detail,
    Integer relayBitmap,
    Integer adcMask) {

  private static final int MAX_COMMAND_ID_LENGTH = 64;
  private static final int MAX_DETAIL_LENGTH = 255;

  public static AckPayload from(JsonNode root) {
    if (root == null || !root.isObject()) {
      throw new IllegalArgumentException("payload ACK không phải JSON object");
    }
    JsonNode idNode = root.get("commandId");
    if (idNode == null || !idNode.isTextual()) {
      throw new IllegalArgumentException("thiếu hoặc sai kiểu commandId");
    }
    String commandId = idNode.asText().trim();
    if (commandId.isEmpty() || commandId.length() > MAX_COMMAND_ID_LENGTH) {
      throw new IllegalArgumentException("commandId không hợp lệ");
    }

    JsonNode statusNode = root.get("status");
    if (statusNode == null || !statusNode.isTextual()) {
      throw new IllegalArgumentException("thiếu hoặc sai kiểu status");
    }
    CommandStatus status = parseAckStatus(statusNode.asText().trim());

    String detail = null;
    JsonNode detailNode = root.get("detail");
    if (detailNode != null && !detailNode.isNull()) {
      if (!detailNode.isTextual()) {
        throw new IllegalArgumentException("detail phải là chuỗi");
      }
      String trimmed = detailNode.asText().trim();
      if (!trimmed.isEmpty()) {
        detail =
            trimmed.length() > MAX_DETAIL_LENGTH
                ? trimmed.substring(0, MAX_DETAIL_LENGTH)
                : trimmed;
      }
    }

    Integer relayBitmap = parseOptionalRangeInt(root, "relayBitmap", 0, 255);
    Integer adcMask = parseOptionalRangeInt(root, "adcMask", 0, 15);
    return new AckPayload(commandId, status, detail, relayBitmap, adcMask);
  }

  private static CommandStatus parseAckStatus(String raw) {
    return switch (raw) {
      case "APPLIED" -> CommandStatus.APPLIED;
      case "REJECTED_LOCAL" -> CommandStatus.REJECTED_LOCAL;
      case "DUPLICATE" -> CommandStatus.DUPLICATE;
      default -> throw new IllegalArgumentException("status ACK không hợp lệ");
    };
  }

  private static Integer parseOptionalRangeInt(JsonNode root, String field, int min, int max) {
    JsonNode node = root.get(field);
    if (node == null || node.isNull()) {
      return null;
    }
    if (!node.isIntegralNumber() || !node.canConvertToInt()) {
      throw new IllegalArgumentException(field + " phải là số nguyên");
    }
    int value = node.asInt();
    if (value < min || value > max) {
      throw new IllegalArgumentException(field + " phải nằm trong [" + min + ", " + max + "]");
    }
    return value;
  }
}
