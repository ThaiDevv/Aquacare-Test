package com.aquacare.common.security;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyFactory;
import java.security.interfaces.RSAPublicKey;
import java.security.spec.X509EncodedKeySpec;
import java.util.Base64;
import org.springframework.core.io.Resource;
import org.springframework.core.io.ResourceLoader;

/**
 * Parses X.509 PEM RSA public keys from inline environment variables or filesystem/resource paths.
 */
public final class RsaPublicKeyLoader {

  private static final String BEGIN_MARKER = "-----BEGIN PUBLIC KEY-----";
  private static final String END_MARKER = "-----END PUBLIC KEY-----";

  private RsaPublicKeyLoader() {
  }

  public static RSAPublicKey parsePem(String pemContent) {
    if (pemContent == null || pemContent.isBlank()) {
      throw new IllegalArgumentException("JWT public key PEM must not be blank");
    }
    String normalized = pemContent.replace("\\n", "\n").replace("\r", "").trim();
    if (!normalized.contains(BEGIN_MARKER) || !normalized.contains(END_MARKER)) {
      throw new IllegalArgumentException(
          "JWT public key must be a valid PEM SubjectPublicKeyInfo");
    }
    String base64Body =
        normalized
            .replace(BEGIN_MARKER, "")
            .replace(END_MARKER, "")
            .replaceAll("\\s+", "");
    try {
      byte[] derBytes = Base64.getDecoder().decode(base64Body);
      X509EncodedKeySpec spec = new X509EncodedKeySpec(derBytes);
      return (RSAPublicKey) KeyFactory.getInstance("RSA").generatePublic(spec);
    } catch (Exception ex) {
      throw new IllegalArgumentException("Failed to parse RS256 public key PEM", ex);
    }
  }

  public static RSAPublicKey loadFromLocation(String location, ResourceLoader resourceLoader) {
    if (location == null || location.isBlank()) {
      throw new IllegalArgumentException("JWT public key location must not be blank");
    }
    String trimmed = location.trim();
    try {
      if (!trimmed.contains(":")) {
        String content = Files.readString(Path.of(trimmed), StandardCharsets.UTF_8);
        return parsePem(content);
      }
      Resource resource = resourceLoader.getResource(trimmed);
      String content = resource.getContentAsString(StandardCharsets.UTF_8);
      return parsePem(content);
    } catch (IOException ex) {
      throw new IllegalStateException(
          "Failed to read RS256 JWT public key from location: " + trimmed, ex);
    }
  }
}
