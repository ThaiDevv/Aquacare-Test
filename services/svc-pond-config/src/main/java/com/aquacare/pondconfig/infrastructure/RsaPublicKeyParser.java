package com.aquacare.pondconfig.infrastructure;

import java.security.GeneralSecurityException;
import java.security.KeyFactory;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.PublicKey;
import java.security.interfaces.RSAPublicKey;
import java.security.spec.X509EncodedKeySpec;
import java.util.Base64;

/**
 * Parses X.509 PEM / Base64 RSA public keys for RS256 JWT signature verification.
 */
public final class RsaPublicKeyParser {

  private static final String PEM_BEGIN = "-----BEGIN PUBLIC KEY-----";
  private static final String PEM_END = "-----END PUBLIC KEY-----";
  private static final int EPHEMERAL_KEY_BITS = 2048;

  private RsaPublicKeyParser() {
  }

  public static RSAPublicKey parse(String rawPemOrBase64) {
    if (rawPemOrBase64 == null || rawPemOrBase64.isBlank()) {
      throw new IllegalArgumentException("JWT public key must not be blank");
    }
    String normalized =
        rawPemOrBase64
            .replace("\\n", "\n")
            .replace(PEM_BEGIN, "")
            .replace(PEM_END, "")
            .replaceAll("\\s+", "");
    try {
      byte[] derBytes = Base64.getDecoder().decode(normalized);
      PublicKey key =
          KeyFactory.getInstance("RSA").generatePublic(new X509EncodedKeySpec(derBytes));
      if (key instanceof RSAPublicKey rsaPublicKey) {
        return rsaPublicKey;
      }
      throw new IllegalStateException("Configured JWT public key is not an RSA public key");
    } catch (IllegalArgumentException | GeneralSecurityException ex) {
      throw new IllegalStateException("Failed to parse RSA public key for JWT verification", ex);
    }
  }

  public static RSAPublicKey generateEphemeralFailClosedPublicKey() {
    try {
      KeyPairGenerator generator = KeyPairGenerator.getInstance("RSA");
      generator.initialize(EPHEMERAL_KEY_BITS);
      KeyPair keyPair = generator.generateKeyPair();
      return (RSAPublicKey) keyPair.getPublic();
    } catch (GeneralSecurityException ex) {
      throw new IllegalStateException("Failed to generate ephemeral RSA key", ex);
    }
  }
}
