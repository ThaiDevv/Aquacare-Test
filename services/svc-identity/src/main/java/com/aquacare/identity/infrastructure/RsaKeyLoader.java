package com.aquacare.identity.infrastructure;

import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.jwk.KeyUse;
import com.nimbusds.jose.jwk.RSAKey;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyFactory;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.interfaces.RSAPrivateCrtKey;
import java.security.interfaces.RSAPrivateKey;
import java.security.interfaces.RSAPublicKey;
import java.security.spec.InvalidKeySpecException;
import java.security.spec.PKCS8EncodedKeySpec;
import java.security.spec.RSAPublicKeySpec;
import java.security.spec.X509EncodedKeySpec;
import java.util.Base64;
import java.util.HexFormat;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.io.Resource;
import org.springframework.core.io.ResourceLoader;
import org.springframework.util.StringUtils;

/**
 * Loads an RS256 signing key pair from PEM env values or Spring resource locations without storing
 * private keys in Git. Ephemeral key generation is strictly opt-in for local development.
 */
public final class RsaKeyLoader {

  private static final Logger LOGGER = LoggerFactory.getLogger(RsaKeyLoader.class);
  private static final HexFormat HEX_FORMAT = HexFormat.of();
  private static final int MIN_RSA_KEY_BITS = 2048;
  private static final String RESOURCE_SCHEME_PATTERN =
      "(?i)^(file|classpath|classpath\\*|http|https):.*";

  private RsaKeyLoader() {
  }

  public static RsaKeyMaterial load(JwtProperties properties, ResourceLoader resourceLoader) {
    String privatePem =
        resolvePem(properties.privateKey(), properties.privateKeyLocation(), resourceLoader);
    String publicPem =
        resolvePem(properties.publicKey(), properties.publicKeyLocation(), resourceLoader);

    RSAPrivateKey privateKey;
    RSAPublicKey publicKey;
    if (!StringUtils.hasText(privatePem)) {
      if (!properties.allowEphemeralKey()) {
        throw new IllegalStateException(
            "Missing JWT signing key. Configure JWT_PRIVATE_KEY or JWT_PRIVATE_KEY_LOCATION "
                + "(PKCS#8 PEM), or set JWT_ALLOW_EPHEMERAL_KEY=true for local dev only.");
      }
      LOGGER.warn(
          "JWT_ALLOW_EPHEMERAL_KEY=true is active; generating an in-memory RSA-2048 key pair. "
              + "Issued tokens become invalid after restart.");
      KeyPair pair = generateRsa2048();
      privateKey = (RSAPrivateKey) pair.getPrivate();
      publicKey = (RSAPublicKey) pair.getPublic();
    } else {
      privateKey = parsePrivateKey(privatePem);
      publicKey =
          StringUtils.hasText(publicPem) ? parsePublicKey(publicPem) : derivePublicKey(privateKey);
      verifyPairMatches(privateKey, publicKey);
      verifyMinimumKeySize(publicKey);
    }

    String keyId =
        StringUtils.hasText(properties.keyId())
            ? properties.keyId().trim()
            : computeKeyId(publicKey);
    RSAKey rsaJwk =
        new RSAKey.Builder(publicKey)
            .privateKey(privateKey)
            .keyUse(KeyUse.SIGNATURE)
            .algorithm(JWSAlgorithm.RS256)
            .keyID(keyId)
            .build();
    return new RsaKeyMaterial(publicKey, privateKey, keyId, rsaJwk);
  }

  private static String resolvePem(
      String inlinePem, String location, ResourceLoader resourceLoader) {
    if (StringUtils.hasText(inlinePem)) {
      return inlinePem.replace("\\n", "\n");
    }
    if (StringUtils.hasText(location)) {
      String trimmed = location.trim();
      try {
        if (trimmed.matches(RESOURCE_SCHEME_PATTERN)) {
          Resource resource = resourceLoader.getResource(trimmed);
          return resource.getContentAsString(StandardCharsets.UTF_8);
        }
        return Files.readString(Path.of(trimmed), StandardCharsets.UTF_8);
      } catch (IOException ex) {
        throw new IllegalStateException("Failed to read JWT key from location: " + trimmed, ex);
      }
    }
    return null;
  }

  private static RSAPrivateKey parsePrivateKey(String pem) {
    if (pem.contains("BEGIN RSA PRIVATE KEY")) {
      throw new IllegalStateException(
          "Unsupported PKCS#1 RSA private key format; convert to PKCS#8 "
              + "(e.g. openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048).");
    }
    byte[] der = decodePemBlock(pem, "PRIVATE KEY");
    try {
      KeyFactory factory = KeyFactory.getInstance("RSA");
      return (RSAPrivateKey) factory.generatePrivate(new PKCS8EncodedKeySpec(der));
    } catch (NoSuchAlgorithmException | InvalidKeySpecException ex) {
      throw new IllegalStateException("Invalid PKCS#8 RSA private key for JWT signing", ex);
    }
  }

  private static RSAPublicKey parsePublicKey(String pem) {
    byte[] der = decodePemBlock(pem, "PUBLIC KEY");
    try {
      KeyFactory factory = KeyFactory.getInstance("RSA");
      return (RSAPublicKey) factory.generatePublic(new X509EncodedKeySpec(der));
    } catch (NoSuchAlgorithmException | InvalidKeySpecException ex) {
      throw new IllegalStateException("Invalid X.509 RSA public key for JWT verification", ex);
    }
  }

  private static byte[] decodePemBlock(String pem, String label) {
    String normalized =
        pem.replace("-----BEGIN " + label + "-----", "")
            .replace("-----END " + label + "-----", "")
            .replaceAll("\\s+", "");
    if (normalized.isEmpty()) {
      throw new IllegalStateException("Empty PEM content for " + label);
    }
    try {
      return Base64.getDecoder().decode(normalized);
    } catch (IllegalArgumentException ex) {
      throw new IllegalStateException("Invalid Base64 PEM content for " + label, ex);
    }
  }

  private static RSAPublicKey derivePublicKey(RSAPrivateKey privateKey) {
    if (!(privateKey instanceof RSAPrivateCrtKey crtKey)) {
      throw new IllegalStateException(
          "Cannot derive public key from non-CRT private key; set JWT_PUBLIC_KEY explicitly.");
    }
    try {
      KeyFactory factory = KeyFactory.getInstance("RSA");
      RSAPublicKeySpec spec =
          new RSAPublicKeySpec(crtKey.getModulus(), crtKey.getPublicExponent());
      return (RSAPublicKey) factory.generatePublic(spec);
    } catch (NoSuchAlgorithmException | InvalidKeySpecException ex) {
      throw new IllegalStateException("Failed to derive RSA public key from private key", ex);
    }
  }

  private static void verifyPairMatches(RSAPrivateKey privateKey, RSAPublicKey publicKey) {
    if (privateKey instanceof RSAPrivateCrtKey crtKey
        && (!crtKey.getModulus().equals(publicKey.getModulus())
            || !crtKey.getPublicExponent().equals(publicKey.getPublicExponent()))) {
      throw new IllegalStateException("Configured JWT private key and public key do not match.");
    }
  }

  private static void verifyMinimumKeySize(RSAPublicKey publicKey) {
    int bits = publicKey.getModulus().bitLength();
    if (bits < MIN_RSA_KEY_BITS) {
      throw new IllegalStateException(
          "JWT RSA key size must be at least " + MIN_RSA_KEY_BITS + " bits (got " + bits + ").");
    }
  }

  private static KeyPair generateRsa2048() {
    try {
      KeyPairGenerator generator = KeyPairGenerator.getInstance("RSA");
      generator.initialize(2048);
      return generator.generateKeyPair();
    } catch (NoSuchAlgorithmException ex) {
      throw new IllegalStateException("RSA algorithm is unavailable", ex);
    }
  }

  private static String computeKeyId(RSAPublicKey publicKey) {
    try {
      MessageDigest digest = MessageDigest.getInstance("SHA-256");
      byte[] hash = digest.digest(publicKey.getEncoded());
      return HEX_FORMAT.formatHex(hash).substring(0, 16);
    } catch (NoSuchAlgorithmException ex) {
      throw new IllegalStateException("SHA-256 algorithm is unavailable", ex);
    }
  }

  public record RsaKeyMaterial(
      RSAPublicKey publicKey,
      RSAPrivateKey privateKey,
      String keyId,
      RSAKey rsaJwk) {}
}
