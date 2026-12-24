# syntax=docker/dockerfile:1
# Multi-stage Dockerfile for svc-notification (build context: ./services)
FROM maven:3.9.9-eclipse-temurin-21-alpine AS builder

WORKDIR /workspace

COPY .mvn ./.mvn
COPY pom.xml ./
COPY checkstyle/google_checks.xml ./checkstyle/google_checks.xml
COPY svc-common/pom.xml ./svc-common/pom.xml
COPY svc-identity/pom.xml ./svc-identity/pom.xml
COPY svc-pond-config/pom.xml ./svc-pond-config/pom.xml
COPY svc-iot-device/pom.xml ./svc-iot-device/pom.xml
COPY svc-commerce-ops/pom.xml ./svc-commerce-ops/pom.xml
COPY svc-notification/pom.xml ./svc-notification/pom.xml

COPY svc-common/src ./svc-common/src
COPY svc-notification/src ./svc-notification/src

RUN --mount=type=cache,target=/root/.m2 \
  mvn -B -q -pl svc-notification -am package \
  && cp svc-notification/target/svc-notification.jar /workspace/app.jar

FROM eclipse-temurin:21-jre-alpine AS runtime

RUN apk add --no-cache curl \
  && addgroup -S -g 10001 aquacare \
  && adduser -S -u 10001 -G aquacare aquacare

WORKDIR /app

COPY --from=builder /workspace/app.jar /app/app.jar
RUN chmod 0444 /app/app.jar

USER 10001:10001

ENV SERVER_PORT=8087
EXPOSE 8087

HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=5 \
  CMD curl -fsS --max-time 4 "http://127.0.0.1:${SERVER_PORT}/health/ready" >/dev/null || exit 1

ENTRYPOINT ["java", "-Xmx256m", "-XX:+ExitOnOutOfMemoryError", "-jar", "/app/app.jar"]
