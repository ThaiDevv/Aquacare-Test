package com.aquacare.pondconfig.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.util.List;
import java.util.UUID;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

/** JSON preserves card order, including an explicitly cleared dashboard. */
@Entity
@Table(name = "dashboard_widgets", schema = "pond_config_schema")
public class DashboardLayout {

  @Id
  @Column(name = "pond_id")
  private UUID pondId;

  @JdbcTypeCode(SqlTypes.JSON)
  @Column(name = "layout", nullable = false, columnDefinition = "jsonb")
  private List<WidgetCard> cards;

  protected DashboardLayout() {}

  public DashboardLayout(UUID pondId, List<WidgetCard> cards) {
    this.pondId = pondId;
    this.cards = List.copyOf(cards);
  }

  public UUID getPondId() {
    return pondId;
  }

  public List<WidgetCard> getCards() {
    return List.copyOf(cards);
  }
}
