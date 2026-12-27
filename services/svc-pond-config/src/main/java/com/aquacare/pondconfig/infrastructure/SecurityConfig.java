package com.aquacare.pondconfig.infrastructure;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.interfaces.RSAPublicKey;
import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnMissingBean;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.io.Resource;
import org.springframework.core.io.ResourceLoader;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.oauth2.core.DelegatingOAuth2TokenValidator;
import org.springframework.security.oauth2.core.OAuth2TokenValidator;
import org.springframework.security.oauth2.jose.jws.SignatureAlgorithm;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.JwtValidators;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.util.StringUtils;

/**
 * Stateless OAuth2 Resource Server security enforcing RS256 JWT validation and CUSTOMER RBAC for
 * pond configuration endpoints (SRS FR-AUTH-001, NFR-SEC-001, NFR-SEC-002).
 */
@Configuration
@EnableWebSecurity
@EnableConfigurationProperties(JwtProperties.class)
public class SecurityConfig {

  private static final Logger LOGGER = LoggerFactory.getLogger(SecurityConfig.class);

  @Bean
  SecurityFilterChain securityFilterChain(
      HttpSecurity http, SecurityErrorWriter errorWriter) throws Exception {
    JwtRoleAuthenticationConverter authConverter = new JwtRoleAuthenticationConverter();
    return http.csrf(AbstractHttpConfigurer::disable)
        .httpBasic(AbstractHttpConfigurer::disable)
        .formLogin(AbstractHttpConfigurer::disable)
        .sessionManagement(
            session -> session.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
        .authorizeHttpRequests(
            auth ->
                auth.requestMatchers("/health", "/health/**")
                    .permitAll()
                    .requestMatchers("/error")
                    .permitAll()
                    .requestMatchers("/api/v1/ponds", "/api/v1/ponds/**")
                    .hasRole("CUSTOMER")
                    .anyRequest()
                    .authenticated())
        .oauth2ResourceServer(
            oauth2 ->
                oauth2
                    .authenticationEntryPoint(
                        (request, response, ex) -> errorWriter.writeUnauthorized(request, response))
                    .accessDeniedHandler(
                        (request, response, ex) -> errorWriter.writeForbidden(request, response))
                    .jwt(jwt -> jwt.jwtAuthenticationConverter(authConverter)))
        .exceptionHandling(
            exceptions ->
                exceptions
                    .authenticationEntryPoint(
                        (request, response, ex) -> errorWriter.writeUnauthorized(request, response))
                    .accessDeniedHandler(
                        (request, response, ex) -> errorWriter.writeForbidden(request, response)))
        .build();
  }

  @Bean
  @ConditionalOnMissingBean(JwtDecoder.class)
  JwtDecoder jwtDecoder(JwtProperties properties, ResourceLoader resourceLoader) {
    NimbusJwtDecoder decoder = buildDecoder(properties, resourceLoader);
    OAuth2TokenValidator<Jwt> baseValidator =
        StringUtils.hasText(properties.issuer())
            ? JwtValidators.createDefaultWithIssuer(properties.issuer().trim())
            : JwtValidators.createDefault();
    decoder.setJwtValidator(
        new DelegatingOAuth2TokenValidator<>(List.of(baseValidator, new AccessTokenValidator())));
    return decoder;
  }

  private NimbusJwtDecoder buildDecoder(JwtProperties properties, ResourceLoader resourceLoader) {
    if (StringUtils.hasText(properties.publicKey())) {
      RSAPublicKey key = RsaPublicKeyParser.parse(properties.publicKey());
      return NimbusJwtDecoder.withPublicKey(key)
          .signatureAlgorithm(SignatureAlgorithm.RS256)
          .build();
    }
    if (StringUtils.hasText(properties.publicKeyLocation())) {
      RSAPublicKey key = loadKeyFromResource(properties.publicKeyLocation().trim(), resourceLoader);
      return NimbusJwtDecoder.withPublicKey(key)
          .signatureAlgorithm(SignatureAlgorithm.RS256)
          .build();
    }
    if (StringUtils.hasText(properties.jwkSetUri())) {
      return NimbusJwtDecoder.withJwkSetUri(properties.jwkSetUri().trim())
          .jwsAlgorithm(SignatureAlgorithm.RS256)
          .build();
    }
    LOGGER.warn(
        "No JWT_PUBLIC_KEY, JWT_PUBLIC_KEY_LOCATION, or JWT_JWK_SET_URI configured; "
            + "using an ephemeral fail-closed RSA key until JWT verification is configured.");
    RSAPublicKey ephemeralKey = RsaPublicKeyParser.generateEphemeralFailClosedPublicKey();
    return NimbusJwtDecoder.withPublicKey(ephemeralKey)
        .signatureAlgorithm(SignatureAlgorithm.RS256)
        .build();
  }

  private RSAPublicKey loadKeyFromResource(String location, ResourceLoader resourceLoader) {
    Resource resource = resourceLoader.getResource(location);
    try {
      String pem = resource.getContentAsString(StandardCharsets.UTF_8);
      return RsaPublicKeyParser.parse(pem);
    } catch (IOException ex) {
      throw new IllegalStateException(
          "Failed to load JWT public key from location: " + location, ex);
    }
  }
}
