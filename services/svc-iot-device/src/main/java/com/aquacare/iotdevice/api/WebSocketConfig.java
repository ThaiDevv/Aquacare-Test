package com.aquacare.iotdevice.api;

import com.aquacare.iotdevice.IotProperties;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.socket.config.annotation.EnableWebSocket;
import org.springframework.web.socket.config.annotation.WebSocketConfigurer;
import org.springframework.web.socket.config.annotation.WebSocketHandlerRegistry;

@Configuration
@EnableWebSocket
public class WebSocketConfig implements WebSocketConfigurer {

  private final LiveTelemetryWebSocketHandler handler;
  private final IotProperties properties;

  public WebSocketConfig(LiveTelemetryWebSocketHandler handler, IotProperties properties) {
    this.handler = handler;
    this.properties = properties;
  }

  @Override
  public void registerWebSocketHandlers(WebSocketHandlerRegistry registry) {
    registry
        .addHandler(handler, LiveTelemetryWebSocketHandler.PATH)
        .setAllowedOriginPatterns(properties.ws().allowedOriginPatterns().toArray(String[]::new));
  }
}
