package com.aquacare.pondconfig.api;

import com.aquacare.pondconfig.application.CreatePondCommand;
import com.aquacare.pondconfig.application.InvalidMacException;
import com.aquacare.pondconfig.application.PondValidationException;
import com.aquacare.pondconfig.application.UpdatePondCommand;
import com.aquacare.pondconfig.domain.MacAddress;
import com.aquacare.pondconfig.domain.PondType;
import com.fasterxml.jackson.databind.JsonNode;
import java.net.URI;
import java.util.Iterator;
import java.util.Locale;
import java.util.Set;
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
}
