package com.aquacare.identity.api;

import com.aquacare.identity.infrastructure.RsaKeyLoader.RsaKeyMaterial;
import com.nimbusds.jose.jwk.JWKSet;
import java.util.Map;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Exposes the public RS256 JWK Set (RFC 7517) internally for downstream microservices and Kong
 * (never exposes private key parameters).
 */
@RestController
public class JwksController {

  private final Map<String, Object> publicJwkSet;

  public JwksController(RsaKeyMaterial keyMaterial) {
    this.publicJwkSet = new JWKSet(keyMaterial.rsaJwk().toPublicJWK()).toJSONObject();
  }

  @GetMapping(value = "/.well-known/jwks.json", produces = MediaType.APPLICATION_JSON_VALUE)
  public Map<String, Object> jwks() {
    return publicJwkSet;
  }
}
