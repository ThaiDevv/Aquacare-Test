package com.aquacare.pondconfig.application;

import com.aquacare.pondconfig.domain.NotifyChannel;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.List;

/** Shared JSON codec for {@code sensor_configs.notify_channels}. */
public final class NotifyChannelJson {

  private NotifyChannelJson() {}

  public static List<NotifyChannel> decode(ObjectMapper mapper, String rawJson) {
    try {
      return List.of(mapper.readValue(rawJson, NotifyChannel[].class));
    } catch (JsonProcessingException ex) {
      throw new IllegalStateException("Invalid stored notifyChannels JSON", ex);
    }
  }

  public static String encode(ObjectMapper mapper, List<NotifyChannel> channels) {
    try {
      return mapper.writeValueAsString(channels);
    } catch (JsonProcessingException ex) {
      throw new IllegalStateException("Cannot serialize notifyChannels JSON", ex);
    }
  }
}
