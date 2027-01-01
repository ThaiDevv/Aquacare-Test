package com.aquacare.pondconfig.domain;

import java.util.UUID;

/** Coordinates and optional identifiers are local to a pond's dashboard. */
public record WidgetCard(
    UUID id, String widgetType, String targetCode, int x, int y, int w, int h) {

  public boolean overlaps(WidgetCard other) {
    return x < (long) other.x + other.w && other.x < (long) x + w
        && y < (long) other.y + other.h && other.y < (long) y + h;
  }
}
