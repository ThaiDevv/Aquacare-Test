package com.aquacare.pondconfig.api;

import com.aquacare.pondconfig.application.CreatePondCommand;
import com.aquacare.pondconfig.application.InvalidMacException;
import com.aquacare.pondconfig.application.PondValidationException;
import com.aquacare.pondconfig.application.SensorChange;
import com.aquacare.pondconfig.application.SensorChange.ThresholdPatch;
import com.aquacare.pondconfig.application.UpdatePondCommand;
import com.aquacare.pondconfig.domain.MacAddress;
import com.aquacare.pondconfig.domain.NotifyChannel;
import com.aquacare.pondconfig.domain.PondType;
import com.aquacare.pondconfig.domain.SensorChannel;
import com.aquacare.pondconfig.domain.WidgetCard;
import com.fasterxml.jackson.databind.JsonNode;
import java.net.URI;
import java.util.ArrayList;
import java.util.EnumSet;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.UUID;
import org.springframework.stereotype.Component;

/**
 * Validates and parses JSON payloads for pond creation, profile update, and MAC binding according
 * to the OpenAPI 3.1 contract (OOP-25).
 */
@Component
public class PondRequestParser {

  private static final int MAX_POND_NAME_LENGTH = 120;
  private static final int MAX_CAMERA_URL_LENGTH = 1024;
  private static final Set<String> ALLOWED_CAMERA_SCHEMES =
      Set.of("rtsp", "rtsps", "http", "https");
  private static final Set<String> ALLOWED_UPDATE_FIELDS =
      Set.of("pondName", "pondType", "cameraStreamUrl");

  public CreatePondCommand parseCreate(JsonNode body) {
    requireJsonObject(body);
    String pondName = requirePondName(body.get("pondName"));
    PondType pondType = requirePondType(body.get("pondType"));
    String deviceMac = requireMacAddress(body.get("deviceMac"));

    String cameraStreamUrl = null;
    if (body.has("cameraStreamUrl") && !body.get("cameraStreamUrl").isNull()) {
      cameraStreamUrl = requireValidUri(body.get("cameraStreamUrl"));
    }

    return new CreatePondCommand(pondName, pondType, deviceMac, cameraStreamUrl);
  }

  public UpdatePondCommand parseUpdate(JsonNode body) {
    requireJsonObject(body);
    if (body.isEmpty()) {
      throw new PondValidationException("Cần cung cấp ít nhất một trường hồ sơ ao để cập nhật.");
    }

    Iterator<String> fieldNames = body.fieldNames();
    while (fieldNames.hasNext()) {
      String field = fieldNames.next();
      if (!ALLOWED_UPDATE_FIELDS.contains(field)) {
        throw new PondValidationException("Trường không được phép cập nhật trong hồ sơ ao: " + field + ".");
      }
    }

    String pondName = body.has("pondName") ? requirePondName(body.get("pondName")) : null;
    PondType pondType = body.has("pondType") ? requirePondType(body.get("pondType")) : null;

    boolean updateCameraUrl = body.has("cameraStreamUrl");
    String cameraStreamUrl = null;
    if (updateCameraUrl && !body.get("cameraStreamUrl").isNull()) {
      cameraStreamUrl = requireValidUri(body.get("cameraStreamUrl"));
    }

    return new UpdatePondCommand(pondName, pondType, updateCameraUrl, cameraStreamUrl);
  }

  public String parseMacBind(JsonNode body) {
    requireJsonObject(body);
    return requireMacAddress(body.get("deviceMac"));
  }

  private void requireJsonObject(JsonNode body) {
    if (body == null || !body.isObject()) {
      throw new PondValidationException("Nội dung yêu cầu phải là đối tượng JSON hợp lệ.");
    }
  }

  private String requirePondName(JsonNode node) {
    if (node == null || !node.isTextual()) {
      throw new PondValidationException("Tên ao (pondName) phải là chuỗi không rỗng.");
    }
    String trimmed = node.asText().trim();
    if (trimmed.isEmpty() || trimmed.length() > MAX_POND_NAME_LENGTH) {
      throw new PondValidationException(
          "Tên ao (pondName) phải có độ dài từ 1 đến " + MAX_POND_NAME_LENGTH + " ký tự.");
    }
    return trimmed;
  }

  private PondType requirePondType(JsonNode node) {
    if (node == null || !node.isTextual()) {
      throw new PondValidationException(
          "Loại ao (pondType) phải là một trong: ORNAMENTAL, NURSERY, COMMERCIAL, RAS.");
    }
    try {
      return PondType.valueOf(node.asText());
    } catch (IllegalArgumentException ex) {
      throw new PondValidationException(
          "Loại ao (pondType) phải là một trong: ORNAMENTAL, NURSERY, COMMERCIAL, RAS.");
    }
  }

  private String requireMacAddress(JsonNode node) {
    if (node == null || !node.isTextual()) {
      throw InvalidMacException.invalidFormat();
    }
    String mac = node.asText();
    if (!MacAddress.isValid(mac)) {
      throw InvalidMacException.invalidFormat();
    }
    return mac;
  }

  private String requireValidUri(JsonNode node) {
    if (!node.isTextual()) {
      throw new PondValidationException(
          "Đường dẫn camera (cameraStreamUrl) phải là URI rtsp/rtsps/http/https hợp lệ.");
    }
    String trimmed = node.asText().trim();
    if (trimmed.isEmpty() || trimmed.length() > MAX_CAMERA_URL_LENGTH) {
      throw new PondValidationException(
          "Đường dẫn camera (cameraStreamUrl) phải là URI rtsp/rtsps/http/https hợp lệ.");
    }
    try {
      URI uri = URI.create(trimmed);
      String scheme = uri.getScheme();
      String host = uri.getHost();
      if (!uri.isAbsolute()
          || scheme == null
          || !ALLOWED_CAMERA_SCHEMES.contains(scheme.toLowerCase(Locale.ROOT))
          || host == null
          || host.isBlank()) {
        throw new PondValidationException(
            "Đường dẫn camera (cameraStreamUrl) phải là URI rtsp/rtsps/http/https hợp lệ.");
      }
      return trimmed;
    } catch (IllegalArgumentException ex) {
      throw new PondValidationException(
          "Đường dẫn camera (cameraStreamUrl) phải là URI rtsp/rtsps/http/https hợp lệ.");
    }
  }

  public SensorChange parseSensor(String code, JsonNode body) {
    requireJsonObject(body);
    SensorChannel channel;
    try {
      channel = SensorChannel.valueOf(code);
    } catch (IllegalArgumentException ex) {
      throw new PondValidationException("Kênh cảm biến không hợp lệ.");
    }

    Set<String> allowed =
        Set.of(
            "isHidden",
            "isSamplingEnabled",
            "confirmSafetyProfileChange",
            "threshold",
            "notifyChannels");
    Set<String> booleanFlags =
        Set.of("isHidden", "isSamplingEnabled", "confirmSafetyProfileChange");
    for (Iterator<String> it = body.fieldNames(); it.hasNext(); ) {
      String field = it.next();
      if (!allowed.contains(field)) {
        throw new PondValidationException("Trường không hỗ trợ: " + field);
      }
      if (booleanFlags.contains(field) && !body.get(field).isBoolean()) {
        throw new PondValidationException("Trường phải có kiểu boolean: " + field);
      }
    }
    if (!body.has("isHidden")
        && !body.has("isSamplingEnabled")
        && !body.has("threshold")
        && !body.has("notifyChannels")) {
      throw new PondValidationException(
          "Cần chọn ít nhất một thay đổi hiển thị, lấy mẫu, ngưỡng hoặc kênh thông báo.");
    }

    ThresholdPatch threshold =
        body.has("threshold") ? parseThreshold(channel, body.get("threshold")) : null;
    List<NotifyChannel> notifyChannels =
        body.has("notifyChannels") ? parseNotifyChannels(body.get("notifyChannels")) : null;
    return new SensorChange(
        channel,
        body.has("isHidden") ? body.get("isHidden").booleanValue() : null,
        body.has("isSamplingEnabled") ? body.get("isSamplingEnabled").booleanValue() : null,
        body.path("confirmSafetyProfileChange").asBoolean(false),
        threshold,
        notifyChannels);
  }

  private ThresholdPatch parseThreshold(SensorChannel channel, JsonNode node) {
    if (node == null || !node.isObject()) {
      throw new PondValidationException("Cấu hình ngưỡng (threshold) phải là đối tượng JSON.");
    }
    Set<String> allowed = Set.of("min", "max", "holdSeconds");
    for (Iterator<String> it = node.fieldNames(); it.hasNext(); ) {
      String field = it.next();
      if (!allowed.contains(field)) {
        throw new PondValidationException("Trường ngưỡng không hỗ trợ: " + field);
      }
    }
    double min = requireFiniteNumber(node.get("min"), "threshold.min");
    double max = requireFiniteNumber(node.get("max"), "threshold.max");
    try {
      channel.validateThresholdRange(min, max);
    } catch (IllegalArgumentException ex) {
      throw new PondValidationException(ex.getMessage());
    }
    Integer holdSeconds = null;
    if (node.has("holdSeconds")) {
      JsonNode hold = node.get("holdSeconds");
      if (!hold.isIntegralNumber() || !hold.canConvertToInt() || hold.intValue() < 0) {
        throw new PondValidationException("threshold.holdSeconds phải là số nguyên không âm.");
      }
      holdSeconds = hold.intValue();
    }
    return new ThresholdPatch(min, max, holdSeconds);
  }

  private double requireFiniteNumber(JsonNode node, String field) {
    if (node == null || !node.isNumber()) {
      throw new PondValidationException(field + " phải là số hữu hạn.");
    }
    double value = node.doubleValue();
    if (!Double.isFinite(value)) {
      throw new PondValidationException(field + " phải là số hữu hạn.");
    }
    return value;
  }

  private List<NotifyChannel> parseNotifyChannels(JsonNode node) {
    if (node == null || !node.isArray()) {
      throw new PondValidationException("notifyChannels phải là mảng chuỗi.");
    }
    // EnumSet deduplicates and orders by enum declaration so ["EMAIL","WEB_PUSH"] matches
    // ["WEB_PUSH","EMAIL"] during idempotency checks.
    EnumSet<NotifyChannel> channels = EnumSet.noneOf(NotifyChannel.class);
    for (JsonNode item : node) {
      if (!item.isTextual()) {
        throw new PondValidationException("Phần tử notifyChannels phải là chuỗi hợp lệ.");
      }
      try {
        channels.add(NotifyChannel.valueOf(item.asText()));
      } catch (IllegalArgumentException ex) {
        throw new PondValidationException(
            "Kênh thông báo không hợp lệ: "
                + item.asText()
                + ". Chỉ hỗ trợ WEB_PUSH, EMAIL, MESSAGING.");
      }
    }
    return List.copyOf(channels);
  }

  public List<WidgetCard> parseLayout(JsonNode body) {
    if (!body.isArray()) {
      throw new PondValidationException("Bố cục phải là danh sách thẻ.");
    }
    List<WidgetCard> cards = new ArrayList<>();
    Set<UUID> ids = new HashSet<>();
    for (JsonNode item : body) {
      String type = item.path("widgetType").textValue();
      String target = item.path("targetCode").textValue();
      if (type == null || type.isBlank() || (item.has("targetCode") && target == null)) {
        throw new PondValidationException("Loại thẻ hoặc mã đích không hợp lệ.");
      }
      UUID id = null;
      if (item.has("id")) {
        String raw = item.get("id").asText();
        try {
          id = UUID.fromString(raw);
        } catch (IllegalArgumentException ex) {
          throw new PondValidationException("Mã thẻ phải là UUID.");
        }
        if (!id.toString().equalsIgnoreCase(raw) || !ids.add(id)) {
          throw new PondValidationException("Mã thẻ sai định dạng hoặc bị trùng.");
        }
      }
      WidgetCard card = new WidgetCard(id, type, target,
          dimension(item, "x", 0), dimension(item, "y", 0),
          dimension(item, "w", 1), dimension(item, "h", 1));
      if (cards.stream().anyMatch(card::overlaps)) {
        throw new PondValidationException("Các thẻ không được chồng lấn.");
      }
      cards.add(card);
    }
    return cards;
  }

  private int dimension(JsonNode item, String field, int minimum) {
    JsonNode value = item.path(field);
    if (!value.isIntegralNumber() || !value.canConvertToInt() || value.intValue() < minimum) {
      throw new PondValidationException("Vị trí hoặc kích thước thẻ không hợp lệ: " + field);
    }
    return value.intValue();
  }
}
