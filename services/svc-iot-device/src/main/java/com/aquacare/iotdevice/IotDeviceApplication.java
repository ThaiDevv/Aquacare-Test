package com.aquacare.iotdevice;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;
import org.springframework.util.Assert;

@SpringBootApplication
@ConfigurationPropertiesScan
public class IotDeviceApplication {

  public static void main(String[] args) {
    SpringApplication app = new SpringApplication(IotDeviceApplication.class);
    app.addInitializers(
        context -> {
          var env = context.getEnvironment();
          Assert.hasText(
              env.getProperty("spring.datasource.password"),
              "DB_PASSWORD or DB_PASSWORD_IOT_DEVICE must not be blank");
          Assert.hasText(
              env.getProperty("aquacare.mqtt.password"), "MQTT_PASSWORD must not be blank");
        });
    app.run(args);
  }
}
