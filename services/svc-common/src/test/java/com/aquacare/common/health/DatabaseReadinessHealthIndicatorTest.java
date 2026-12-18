package com.aquacare.common.health;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import ch.qos.logback.classic.Level;
import ch.qos.logback.classic.Logger;
import ch.qos.logback.classic.spi.ILoggingEvent;
import ch.qos.logback.core.read.ListAppender;
import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import javax.sql.DataSource;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.slf4j.LoggerFactory;
import org.springframework.boot.actuate.health.Health;
import org.springframework.boot.actuate.health.Status;

/**
 * Unit tests for {@link DatabaseReadinessHealthIndicator} (TC-OOP4-03B).
 */
class DatabaseReadinessHealthIndicatorTest {

  private Logger indicatorLogger;
  private ListAppender<ILoggingEvent> logAppender;

  @BeforeEach
  void setUp() {
    indicatorLogger = (Logger) LoggerFactory.getLogger(DatabaseReadinessHealthIndicator.class);
    logAppender = new ListAppender<>();
    logAppender.start();
    indicatorLogger.addAppender(logAppender);
  }

  @AfterEach
  void tearDown() {
    indicatorLogger.detachAppender(logAppender);
    logAppender.stop();
  }

  @Test
  void shouldReturnUpWhenSelectOneReturnsRow() throws Exception {
    DataSource dataSource = mock(DataSource.class);
    Connection connection = mock(Connection.class);
    PreparedStatement statement = mock(PreparedStatement.class);
    ResultSet resultSet = mock(ResultSet.class);

    when(dataSource.getConnection()).thenReturn(connection);
    when(connection.prepareStatement("SELECT 1")).thenReturn(statement);
    when(statement.executeQuery()).thenReturn(resultSet);
    when(resultSet.next()).thenReturn(true);

    Health health = new DatabaseReadinessHealthIndicator(dataSource).health();

    assertThat(health.getStatus()).isEqualTo(Status.UP);
    verify(statement).setQueryTimeout(2);
    assertThat(logAppender.list).isEmpty();
  }

  @Test
  void shouldReturnDownAndLogErrorWhenSelectOneReturnsEmptyResult() throws Exception {
    DataSource dataSource = mock(DataSource.class);
    Connection connection = mock(Connection.class);
    PreparedStatement statement = mock(PreparedStatement.class);
    ResultSet resultSet = mock(ResultSet.class);

    when(dataSource.getConnection()).thenReturn(connection);
    when(connection.prepareStatement("SELECT 1")).thenReturn(statement);
    when(statement.executeQuery()).thenReturn(resultSet);
    when(resultSet.next()).thenReturn(false);

    Health health = new DatabaseReadinessHealthIndicator(dataSource).health();

    assertThat(health.getStatus()).isEqualTo(Status.DOWN);
    assertThat(logAppender.list).hasSize(1);
    assertThat(logAppender.list.get(0).getLevel()).isEqualTo(Level.ERROR);
    assertThat(logAppender.list.get(0).getFormattedMessage()).contains("empty result");
  }

  @Test
  void shouldReturnDownAndRedactPasswordParamAndUrlUserinfo() throws Exception {
    DataSource dataSource = mock(DataSource.class);
    SQLException root = new SQLException(
        "FATAL: failed jdbc:postgresql://svc_iot:SuperS3cret!@db.local:5432/postgres"
            + "?password=AnotherSecret99&sslmode=require\nline2");
    RuntimeException wrapper = new RuntimeException("connection wrapper", root);
    when(dataSource.getConnection()).thenThrow(wrapper);

    Health health = new DatabaseReadinessHealthIndicator(dataSource).health();

    assertThat(health.getStatus()).isEqualTo(Status.DOWN);
    assertThat(logAppender.list).hasSize(1);
    ILoggingEvent event = logAppender.list.get(0);
    assertThat(event.getLevel()).isEqualTo(Level.ERROR);
    String msg = event.getFormattedMessage();
    assertThat(msg)
        .contains("://***:***@")
        .contains("password=***")
        .doesNotContain("SuperS3cret!")
        .doesNotContain("AnotherSecret99")
        .doesNotContain("svc_iot")
        .doesNotContain("\n");
  }

  @Test
  void shouldHandleBlankRootCauseMessageAndCaseInsensitivePasswordParam() throws Exception {
    DataSource dsBlank = mock(DataSource.class);
    when(dsBlank.getConnection()).thenThrow(new SQLException("   "));

    Health blankHealth = new DatabaseReadinessHealthIndicator(dsBlank).health();
    assertThat(blankHealth.getStatus()).isEqualTo(Status.DOWN);
    assertThat(logAppender.list.get(0).getFormattedMessage()).contains("SQLException");

    DataSource dsUpper = mock(DataSource.class);
    when(dsUpper.getConnection()).thenThrow(new SQLException("PASSWORD=TopSecretValue;user=alice"));

    Health upperHealth = new DatabaseReadinessHealthIndicator(dsUpper).health();
    assertThat(upperHealth.getStatus()).isEqualTo(Status.DOWN);
    assertThat(logAppender.list.get(1).getFormattedMessage())
        .contains("PASSWORD=***")
        .doesNotContain("TopSecretValue");
  }
}
