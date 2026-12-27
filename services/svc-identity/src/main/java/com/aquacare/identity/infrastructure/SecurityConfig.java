package com.aquacare.identity.infrastructure;

import com.aquacare.identity.infrastructure.RsaKeyLoader.RsaKeyMaterial;
import com.nimbusds.jose.jwk.JWKSet;
import com.nimbusds.jose.jwk.source.ImmutableJWKSet;
import java.util.List;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.io.ResourceLoader;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.oauth2.core.DelegatingOAuth2TokenValidator;
import org.springframework.security.oauth2.core.OAuth2TokenValidator;
import org.springframework.security.oauth2.jose.jws.SignatureAlgorithm;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.JwtEncoder;
import org.springframework.security.oauth2.jwt.JwtValidators;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.security.oauth2.jwt.NimbusJwtEncoder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.util.StringUtils;

/**
 * Stateless security configuration for svc-identity: RS256 signing/verification, public auth
 * endpoints, and Bearer-protected session endpoints (FR-AUTH-001, NFR-SEC-001).
 */
@Configuration
@EnableWebSecurity
@EnableConfigurationProperties({
  JwtProperties.class,
  Argon2Properties.class,
  LockoutProperties.class,
  SeedProperties.class,
  AuditConsumerProperties.class
})
public class SecurityConfig {

  @Bean
  RsaKeyMaterial rsaKeyMaterial(JwtProperties properties, ResourceLoader resourceLoader) {
    return RsaKeyLoader.load(properties, resourceLoader);
  }

  @Bean
  JwtEncoder jwtEncoder(RsaKeyMaterial keyMaterial) {
    return new NimbusJwtEncoder(new ImmutableJWKSet<>(new JWKSet(keyMaterial.rsaJwk())));
  }

  @Bean
  JwtDecoder jwtDecoder(RsaKeyMaterial keyMaterial, JwtProperties properties) {
    NimbusJwtDecoder decoder =
        NimbusJwtDecoder.withPublicKey(keyMaterial.publicKey())
            .signatureAlgorithm(SignatureAlgorithm.RS256)
            .build();
    OAuth2TokenValidator<Jwt> baseValidator =
        StringUtils.hasText(properties.issuer())
            ? JwtValidators.createDefaultWithIssuer(properties.issuer().trim())
            : JwtValidators.createDefault();
    decoder.setJwtValidator(
        new DelegatingOAuth2TokenValidator<>(List.of(baseValidator, new AccessTokenValidator())));
    return decoder;
  }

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
                auth.requestMatchers("/health", "/health/**", "/error", "/.well-known/jwks.json")
                    .permitAll()
                    .requestMatchers(
                        HttpMethod.POST,
                        "/api/v1/auth/register",
                        "/api/v1/auth/login",
                        "/api/v1/auth/refresh")
                    .permitAll()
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
}
