package com.aquacare.common.web;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import ch.qos.logback.classic.Level;
import ch.qos.logback.classic.Logger;
import ch.qos.logback.classic.spi.ILoggingEvent;
import ch.qos.logback.core.read.ListAppender;
import jakarta.servlet.DispatcherType;
import jakarta.servlet.ServletException;
import java.io.IOException;
import java.util.concurrent.atomic.AtomicReference;
import java.util.regex.Pattern;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.mock.web.MockFilterChain;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;

/**
 * Unit tests for {@link CorrelationIdFilter} and {@link CorrelationIdContext} (TC-OOP4-03A).
 */
class CorrelationIdFilterTest {

  private static final Pattern UUID_V4 = Pattern.compile(
      "^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$");

  private CorrelationIdFilter filter;
  private Logger filterLogger;
  private ListAppender<ILoggingEvent> logAppender;

  @BeforeEach
  void setUp() {
    filter = new CorrelationIdFilter();
    filterLogger = (Logger) LoggerFactory.getLogger(CorrelationIdFilter.class);
    logAppender = new ListAppender<>();
    logAppender.start();
    filterLogger.addAppender(logAppender);
    MDC.clear();
  }

  @AfterEach
  void tearDown() {
    filterLogger.detachAppender(logAppender);
    logAppender.stop();
    MDC.clear();
  }

  @Test
  @DisplayName("UT-LIB-06: giữ nguyên X-Correlation-ID hợp lệ (abc-1) và xóa sạch MDC sau request")
  void shouldEchoExactAbc1HeaderAndLeaveEmptyMdc() throws ServletException, IOException {
    MockHttpServletRequest request = new MockHttpServletRequest("GET", "/health/ready");
    request.addHeader(CorrelationIdContext.HEADER_NAME, "abc-1");
    MockHttpServletResponse response = new MockHttpServletResponse();
    AtomicReference<String> seenInMdc = new AtomicReference<>();

    filter.doFilter(
        request, response, (req, res) -> seenInMdc.set(MDC.get(CorrelationIdContext.MDC_KEY)));

    assertThat(seenInMdc.get()).isEqualTo("abc-1");
    assertThat(response.getHeader(CorrelationIdContext.HEADER_NAME)).isEqualTo("abc-1");
    assertThat(MDC.getCopyOfContextMap()).isNullOrEmpty();
  }

  @Test
  @DisplayName("UT-LIB-06: giữ X-Correlation-ID ở các biên độ dài 1..128 và dọn MDC")
  void shouldPreserveValidHeaderAtBoundariesAndClearMdc() throws ServletException, IOException {
    String exact128 = "a".repeat(128);
    for (String validId : new String[] {"a", "abc123", "corr_1-2.3:4!~", exact128}) {
      MockHttpServletRequest request = new MockHttpServletRequest("GET", "/health/ready");
      request.addHeader(CorrelationIdContext.HEADER_NAME, validId);
      MockHttpServletResponse response = new MockHttpServletResponse();
      AtomicReference<String> seenInMdc = new AtomicReference<>();

      filter.doFilter(request, response, (req, res) -> seenInMdc.set(CorrelationIdContext.current().orElse(null)));

      assertThat(seenInMdc.get()).isEqualTo(validId);
      assertThat(response.getHeader(CorrelationIdContext.HEADER_NAME)).isEqualTo(validId);
      assertThat(request.getAttribute(CorrelationIdFilter.REQUEST_ATTRIBUTE_NAME)).isEqualTo(validId);
      assertThat(CorrelationIdContext.current()).isEmpty();
    }
  }

  @Test
  @DisplayName("UT-LIB-06: sinh UUID mới khi thiếu X-Correlation-ID và dọn MDC")
  void shouldGenerateUuidV4WhenHeaderMissing() throws ServletException, IOException {
    MockHttpServletRequest request = new MockHttpServletRequest("GET", "/health/live");
    MockHttpServletResponse response = new MockHttpServletResponse();
    AtomicReference<String> seenInMdc = new AtomicReference<>();

    filter.doFilter(request, response, (req, res) -> seenInMdc.set(MDC.get(CorrelationIdContext.MDC_KEY)));

    assertThat(seenInMdc.get()).matches(UUID_V4);
    assertThat(response.getHeader(CorrelationIdContext.HEADER_NAME)).isEqualTo(seenInMdc.get());
    assertThat(MDC.get(CorrelationIdContext.MDC_KEY)).isNull();
  }

  @ParameterizedTest
  @DisplayName("UT-LIB-06: sinh UUID mới khi X-Correlation-ID chứa dấu cách hoặc không hợp lệ")
  @ValueSource(strings = {
      "",
      "   ",
      "\r\n",
      "bad id with space",
      "bad\tid",
      "abc\r\nX-Injected: 1",
      "abc\nX-Injected: 1",
      "abc\rdef",
      "cảnh-báo",
  })
  void shouldGenerateUuidV4ForInvalidOrCrlfHeaders(String invalidHeader)
      throws ServletException, IOException {
    MockHttpServletRequest request = new MockHttpServletRequest("GET", "/health/ready");
    request.addHeader(CorrelationIdContext.HEADER_NAME, invalidHeader);
    MockHttpServletResponse response = new MockHttpServletResponse();

    filter.doFilter(request, response, new MockFilterChain());

    String generated = response.getHeader(CorrelationIdContext.HEADER_NAME);
    assertThat(generated).isNotNull().matches(UUID_V4);
    assertThat(MDC.get(CorrelationIdContext.MDC_KEY)).isNull();
  }

  @Test
  @DisplayName("UT-LIB-06: sinh UUID mới khi X-Correlation-ID dài 129 ký tự và dọn MDC")
  void shouldGenerateUuidV4WhenHeaderExceeds128Characters() throws ServletException, IOException {
    MockHttpServletRequest request = new MockHttpServletRequest("GET", "/health/ready");
    request.addHeader(CorrelationIdContext.HEADER_NAME, "x".repeat(129));
    MockHttpServletResponse response = new MockHttpServletResponse();

    filter.doFilter(request, response, new MockFilterChain());

    assertThat(response.getHeader(CorrelationIdContext.HEADER_NAME)).matches(UUID_V4);
    assertThat(MDC.get(CorrelationIdContext.MDC_KEY)).isNull();
  }

  @Test
  void shouldPreserveCorrelationIdAcrossErrorDispatchAndClearMdc()
      throws ServletException, IOException {
    MockHttpServletRequest request = new MockHttpServletRequest("GET", "/error");
    request.setDispatcherType(DispatcherType.ERROR);
    request.setAttribute(CorrelationIdFilter.REQUEST_ATTRIBUTE_NAME, "saved-req-id-42");
    request.addHeader(CorrelationIdContext.HEADER_NAME, "other-header-id");
    MockHttpServletResponse response = new MockHttpServletResponse();
    AtomicReference<String> seenInMdc = new AtomicReference<>();

    filter.doFilter(request, response, (req, res) -> seenInMdc.set(MDC.get(CorrelationIdContext.MDC_KEY)));

    assertThat(filter.shouldNotFilterErrorDispatch()).isFalse();
    assertThat(seenInMdc.get()).isEqualTo("saved-req-id-42");
    assertThat(response.getHeader(CorrelationIdContext.HEADER_NAME)).isEqualTo("saved-req-id-42");
    assertThat(MDC.get(CorrelationIdContext.MDC_KEY)).isNull();
  }

  @Test
  void shouldFallbackToHeaderOrUuidOnErrorDispatchWithoutSavedAttribute()
      throws ServletException, IOException {
    MockHttpServletRequest request = new MockHttpServletRequest("GET", "/error");
    request.setDispatcherType(DispatcherType.ERROR);
    request.addHeader(CorrelationIdContext.HEADER_NAME, "fallback-error-id");
    MockHttpServletResponse response = new MockHttpServletResponse();

    filter.doFilter(request, response, new MockFilterChain());

    assertThat(response.getHeader(CorrelationIdContext.HEADER_NAME)).isEqualTo("fallback-error-id");
    assertThat(MDC.get(CorrelationIdContext.MDC_KEY)).isNull();
  }

  @Test
  void shouldLogStatus500WhenUnhandledExceptionEscapes() {
    MockHttpServletRequest request = new MockHttpServletRequest("GET", "/boom");
    request.addHeader(CorrelationIdContext.HEADER_NAME, "err-trace-500");
    MockHttpServletResponse response = new MockHttpServletResponse();
    response.setStatus(MockHttpServletResponse.SC_OK);

    assertThatThrownBy(() -> filter.doFilter(request, response, (req, res) -> {
      throw new IllegalStateException("simulated failure");
    })).isInstanceOf(IllegalStateException.class);

    assertThat(response.getHeader(CorrelationIdContext.HEADER_NAME)).isEqualTo("err-trace-500");
    assertThat(MDC.get(CorrelationIdContext.MDC_KEY)).isNull();
    assertThat(logAppender.list).hasSize(1);
    ILoggingEvent event = logAppender.list.get(0);
    assertThat(event.getLevel()).isEqualTo(Level.INFO);
    assertThat(event.getFormattedMessage()).contains("GET /boom -> 500");
    assertThat(event.getMDCPropertyMap()).containsEntry(CorrelationIdContext.MDC_KEY, "err-trace-500");
  }
}
