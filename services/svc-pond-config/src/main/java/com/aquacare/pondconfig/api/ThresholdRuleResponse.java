package com.aquacare.pondconfig.api;

/**
 * Threshold payload matching OpenAPI ThresholdRule schema.
 */
public record ThresholdRuleResponse(double min, double max, int holdSeconds) {}
