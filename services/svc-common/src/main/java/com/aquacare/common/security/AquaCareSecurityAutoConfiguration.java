package com.aquacare.common.security;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.security.interfaces.RSAPublicKey;
import java.util.List;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.boot.autoconfigure.AutoConfiguration;
import org.springframework.boot.autoconfigure.condition.ConditionalOnMissingBean;
import org.springframework.boot.autoconfigure.condition.ConditionalOnWebApplication;
import org.springframework.boot.autoconfigure.jackson.JacksonAutoConfiguration;
import org.springframework.boot.autoconfigure.security.oauth2.resource.servlet.OAuth2ResourceServerAutoConfiguration;
import org.springframework.boot.autoconfigure.security.servlet.SecurityAutoConfiguration;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.core.io.ResourceLoader;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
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
 * Shared stateless OAuth2 Resource Server auto-configuration for AquaCare Java microservices
 * (OOP-27, SRS FR-AUTH-001, NFR-SEC-001, NFR-SEC-002). Every bean is ConditionalOnMissingBean so
 * individual services (such as svc-identity OOP-26) can override without conflict.
 */
@AutoConfiguration(
    after = JacksonAutoConfiguration.class,
    before = {SecurityAutoConfiguration.class, OAuth2ResourceServerAutoConfiguration.class})
@ConditionalOnWebApplication(type = ConditionalOnWebApplication.Type.SERVLET)
@EnableConfigurationProperties(AquaCareJwtProperties.class)
public class AquaCareSecurityAutoConfiguration {

  @Bean
  @ConditionalOnMissingBean
  public SecurityErrorWriter aquaCareSecurityErrorWriter(ObjectMapper objectMapper) {
    return new SecurityErrorWriter(objectMapper);
  }

  @Bean
  @ConditionalOnMissingBean
  public PondOwnershipClient aquaCarePondOwnershipClient(AquaCareJwtProperties properties) {
    return new HttpPondOwnershipClient(properties.resolvedPondConfigBaseUrl());
  }

  @Bean
  @ConditionalOnMissingBean
  public AquaCareAuthorizationGuard aquaCareAuthorizationGuard(
      PondOwnershipClient pondOwnershipClient) {
    return new AquaCareAuthorizationGuard(pondOwnershipClient);
  }

  @Bean
  @ConditionalOnMissingBean
  public PondOwnershipAuthorizationManager aquaCarePondOwnershipAuthorizationManager(
      PondOwnershipClient pondOwnershipClient) {
    return new PondOwnershipAuthorizationManager(pondOwnershipClient);
  }

  @Bean
  @ConditionalOnMissingBean(JwtDecoder.class)
  public JwtDecoder aquaCareJwtDecoder(
      AquaCareJwtProperties properties, ResourceLoader resourceLoader) {
    AquaCareJwtProperties.JwtConfig jwtCfg = properties.jwtOrEmpty();
    if (!StringUtils.hasText(jwtCfg.issuer())) {
      throw new IllegalStateException(
          "JWT_ISSUER (aquacare.security.jwt.issuer) must not be blank");
    }
    NimbusJwtDecoder decoder = buildDecoder(jwtCfg, resourceLoader);
    OAuth2TokenValidator<Jwt> baseValidator =
        JwtValidators.createDefaultWithIssuer(jwtCfg.issuer().trim());
    decoder.setJwtValidator(
        new DelegatingOAuth2TokenValidator<>(
            List.of(baseValidator, new AquaCareAccessTokenValidator())));
    return decoder;
  }

  @Bean
  @ConditionalOnMissingBean(SecurityFilterChain.class)
  public SecurityFilterChain aquaCareSecurityFilterChain(
      HttpSecurity http,
      SecurityErrorWriter errorWriter,
      ObjectProvider<AquaCareSecurityCustomizer> customizers)
      throws Exception {
    AquaCareJwtAuthenticationConverter authConverter = new AquaCareJwtAuthenticationConverter();
    return http.csrf(AbstractHttpConfigurer::disable)
        .httpBasic(AbstractHttpConfigurer::disable)
        .formLogin(AbstractHttpConfigurer::disable)
        .sessionManagement(
            session -> session.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
        .authorizeHttpRequests(
            auth -> {
              auth.requestMatchers("/health", "/health/**", "/error").permitAll();
              customizers.orderedStream().forEach(customizer -> customizer.customize(auth));
              auth.anyRequest().authenticated();
            })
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

  private NimbusJwtDecoder buildDecoder(
      AquaCareJwtProperties.JwtConfig jwtCfg, ResourceLoader resourceLoader) {
    if (StringUtils.hasText(jwtCfg.publicKey())) {
      RSAPublicKey key = RsaPublicKeyLoader.parsePem(jwtCfg.publicKey());
      return NimbusJwtDecoder.withPublicKey(key)
          .signatureAlgorithm(SignatureAlgorithm.RS256)
          .build();
    }
    if (StringUtils.hasText(jwtCfg.publicKeyLocation())) {
      RSAPublicKey key =
          RsaPublicKeyLoader.loadFromLocation(jwtCfg.publicKeyLocation(), resourceLoader);
      return NimbusJwtDecoder.withPublicKey(key)
          .signatureAlgorithm(SignatureAlgorithm.RS256)
          .build();
    }
    String jwkSetUri =
        StringUtils.hasText(jwtCfg.jwkSetUri())
            ? jwtCfg.jwkSetUri().trim()
            : "http://svc-identity:8081/.well-known/jwks.json";
    return NimbusJwtDecoder.withJwkSetUri(jwkSetUri)
        .jwsAlgorithm(SignatureAlgorithm.RS256)
        .build();
  }
}
