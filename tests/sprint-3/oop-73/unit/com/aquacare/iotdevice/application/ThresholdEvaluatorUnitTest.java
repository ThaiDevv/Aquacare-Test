package com.aquacare.iotdevice.application;

import com.aquacare.iotdevice.domain.SensorChannel;
import com.aquacare.iotdevice.domain.ThresholdProjection;
import com.aquacare.iotdevice.domain.ThresholdProjection.BreachState;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/**
 * Unit test thuần đồng hồ giả (MT-1, không CSDL, không RabbitMQ, không sleep) gọi trực tiếp
 * {@link ThresholdEvaluator#evaluateTransition} của {@code svc-iot-device} cho:
 * <ul>
 *   <li>{@code TC-MON-03.02}: Giá trị đúng bằng ngưỡng không phải là vượt (6 giá trị biên)</li>
 *   <li>{@code TC-MON-03.03}: Vượt ngắn hơn thời gian duy trì thì không báo (3 chuỗi A, B, C)</li>
 * </ul>
 *
 * <p>Đặt tạm tại {@code tests/sprint-3/oop-73/unit/} cho tới khi nhánh sprint của repo test đồng
 * bộ mã OOP-43 và {@code spring-boot-starter-test} từ OOSD, sau đó có thể chuyển thẳng vào
 * {@code services/svc-iot-device/src/test/java/com/aquacare/iotdevice/application/}.
 */
public final class ThresholdEvaluatorUnitTest {

  private static final UUID POND_ID = UUID.fromString("11111111-1111-4111-8111-111111111173");
  private static final Duration MAX_FUTURE_SKEW = Duration.ofSeconds(300);

  private record StepResult(String label, String expected, String actual, boolean passed) {}

  private record CaseResult(String caseId, String title, boolean passed, List<StepResult> steps) {}

  public static void main(String[] args) throws IOException {
    String jsonOut = null;
    for (int i = 0; i + 1 < args.length; i++) {
      if ("--json-out".equals(args[i])) {
        jsonOut = args[i + 1];
      }
    }

    List<CaseResult> cases = List.of(runTcMon0302(), runTcMon0303());
    int passed = 0;
    int failed = 0;
    System.out.println("=== OOP-73 Java Unit Tests: ThresholdEvaluator (TC-MON-03.02, TC-MON-03.03) ===");
    for (CaseResult c : cases) {
      if (c.passed()) {
        passed++;
      } else {
        failed++;
      }
      System.out.printf("[%s] %s - %s%n", c.passed() ? "PASS" : "FAIL", c.caseId(), c.title());
      for (StepResult s : c.steps()) {
        System.out.printf(
            "  [%s] %s | expected=%s | actual=%s%n",
            s.passed() ? "OK" : "FAIL", s.label(), s.expected(), s.actual());
      }
    }
    System.out.printf("Summary: %d PASSED, %d FAILED, total %d%n", passed, failed, cases.size());

    if (jsonOut != null) {
      writeJson(Path.of(jsonOut), cases, passed, failed);
    }
    System.exit(failed == 0 ? 0 : 1);
  }

  /** TC-MON-03.02: Ngưỡng 6.5–8.5, holdSeconds=0; 6 giá trị biên: 6.49, 6.50, 6.51, 8.49, 8.50, 8.51. */
  private static CaseResult runTcMon0302() {
    Instant base = Instant.parse("2027-01-01T09:00:00Z");
    double[] values = {6.49, 6.50, 6.51, 8.49, 8.50, 8.51};
    boolean[] expectBreach = {true, false, false, false, false, true};

    List<StepResult> steps = new ArrayList<>();
    boolean allOk = true;
    for (int i = 0; i < values.length; i++) {
      ThresholdProjection proj = freshProjection(6.5, 8.5, 0, base);
      ThresholdEvaluator.EvaluationResult res =
          ThresholdEvaluator.evaluateTransition(
              proj, values[i], base.plusSeconds(1), base.plusSeconds(1), MAX_FUTURE_SKEW);
      boolean actualBreach = res.transition() == ThresholdEvaluator.Transition.BREACHED;
      boolean stateMatches =
          expectBreach[i]
              ? res.nextState() == BreachState.BREACHED
              : res.nextState() == BreachState.NORMAL;
      boolean ok = (actualBreach == expectBreach[i]) && stateMatches;
      if (!ok) {
        allOk = false;
      }
      steps.add(
          new StepResult(
              String.format("value=%.2f", values[i]),
              expectBreach[i] ? "BREACHED (vượt ngưỡng)" : "NONE/NORMAL (trong ngưỡng)",
              res.transition().name() + "/" + res.nextState().name(),
              ok));
    }
    return new CaseResult(
        "TC-MON-03.02", "Giá trị đúng bằng ngưỡng không phải là vượt", allOk, steps);
  }

  /**
   * TC-MON-03.03: Đồng hồ giả, ngưỡng pH 6.5–8.5, holdSeconds=60.
   * - A: vượt 59 giây rồi về 7.2 -> 0 sự kiện BREACHED
   * - B: vượt 61 giây -> đúng 1 sự kiện BREACHED
   * - C: vượt 50 giây, về 7.2 trong 5 giây, vượt tiếp 50 giây -> 0 sự kiện BREACHED
   */
  private static CaseResult runTcMon0303() {
    Instant t0 = Instant.parse("2027-01-01T09:10:00Z");
    List<StepResult> steps = new ArrayList<>();

    // Chuỗi A: vượt 59s (t=0, 30, 59) rồi về 7.2 (t=60)
    int breachesA =
        runSequence(
            6.5,
            8.5,
            60,
            t0,
            new long[] {0, 30, 59, 60},
            new double[] {9.0, 9.0, 9.0, 7.2});
    boolean okA = breachesA == 0;
    steps.add(
        new StepResult(
            "Chuỗi A (vượt 59s rồi về 7.2)",
            "0 ThresholdBreached",
            breachesA + " ThresholdBreached",
            okA));

    // Chuỗi B: vượt 61s (t=0, 30, 59, 61, 70) -> đúng 1 sự kiện tại t=61, không lặp ở t=70
    int breachesB =
        runSequence(
            6.5,
            8.5,
            60,
            t0,
            new long[] {0, 30, 59, 61, 70},
            new double[] {9.0, 9.0, 9.0, 9.0, 9.0});
    boolean okB = breachesB == 1;
    steps.add(
        new StepResult(
            "Chuỗi B (vượt 61s liên tục)",
            "1 ThresholdBreached",
            breachesB + " ThresholdBreached",
            okB));

    // Chuỗi C: vượt 50s (t=0, 25, 50), về 7.2 trong 5s (t=55), vượt tiếp 50s (t=60, 85, 110)
    int breachesC =
        runSequence(
            6.5,
            8.5,
            60,
            t0,
            new long[] {0, 25, 50, 55, 60, 85, 110},
            new double[] {9.0, 9.0, 9.0, 7.2, 9.0, 9.0, 9.0});
    boolean okC = breachesC == 0;
    steps.add(
        new StepResult(
            "Chuỗi C (vượt 50s -> về 7.2 5s -> vượt tiếp 50s)",
            "0 ThresholdBreached (reset bộ đếm)",
            breachesC + " ThresholdBreached",
            okC));

    return new CaseResult(
        "TC-MON-03.03",
        "Vượt ngắn hơn thời gian duy trì thì không báo",
        okA && okB && okC,
        steps);
  }

  private static int runSequence(
      double min,
      double max,
      int holdSeconds,
      Instant base,
      long[] offsetsSec,
      double[] values) {
    ThresholdProjection proj = freshProjection(min, max, holdSeconds, base);
    int breachCount = 0;
    for (int i = 0; i < offsetsSec.length; i++) {
      Instant ts = base.plusSeconds(offsetsSec[i]);
      ThresholdEvaluator.EvaluationResult res =
          ThresholdEvaluator.evaluateTransition(proj, values[i], ts, ts, MAX_FUTURE_SKEW);
      if (res.updated()) {
        proj =
            new ThresholdProjection(
                proj.pondId(),
                proj.channel(),
                proj.minThreshold(),
                proj.maxThreshold(),
                proj.holdSeconds(),
                proj.samplingEnabled(),
                proj.thresholdUpdatedAt(),
                proj.samplingUpdatedAt(),
                res.nextState(),
                res.nextPendingSince(),
                res.evaluatedAt(),
                ts);
      }
      if (res.transition() == ThresholdEvaluator.Transition.BREACHED) {
        breachCount++;
      }
    }
    return breachCount;
  }

  private static ThresholdProjection freshProjection(
      double min, double max, int holdSeconds, Instant updatedAt) {
    return new ThresholdProjection(
        POND_ID,
        SensorChannel.PH,
        min,
        max,
        holdSeconds,
        true,
        updatedAt,
        updatedAt,
        BreachState.NORMAL,
        null,
        null,
        updatedAt);
  }

  private static void writeJson(Path path, List<CaseResult> cases, int passed, int failed)
      throws IOException {
    StringBuilder sb = new StringBuilder();
    sb.append("{\n");
    sb.append("  \"total\": ").append(cases.size()).append(",\n");
    sb.append("  \"passed\": ").append(passed).append(",\n");
    sb.append("  \"failed\": ").append(failed).append(",\n");
    sb.append("  \"cases\": [\n");
    for (int i = 0; i < cases.size(); i++) {
      CaseResult c = cases.get(i);
      sb.append("    {\n");
      sb.append("      \"test_case_id\": \"").append(esc(c.caseId())).append("\",\n");
      sb.append("      \"title\": \"").append(esc(c.title())).append("\",\n");
      sb.append("      \"status\": \"").append(c.passed() ? "PASSED" : "FAILED").append("\",\n");
      sb.append("      \"steps\": [\n");
      for (int j = 0; j < c.steps().size(); j++) {
        StepResult s = c.steps().get(j);
        sb.append("        {\"label\": \"").append(esc(s.label()))
            .append("\", \"expected\": \"").append(esc(s.expected()))
            .append("\", \"actual\": \"").append(esc(s.actual()))
            .append("\", \"passed\": ").append(s.passed()).append("}")
            .append(j + 1 < c.steps().size() ? ",\n" : "\n");
      }
      sb.append("      ]\n");
      sb.append("    }").append(i + 1 < cases.size() ? ",\n" : "\n");
    }
    sb.append("  ]\n");
    sb.append("}\n");
    Files.createDirectories(path.getParent());
    Files.writeString(path, sb.toString(), StandardCharsets.UTF_8);
  }

  private static String esc(String s) {
    return s.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", "\\n");
  }
}
