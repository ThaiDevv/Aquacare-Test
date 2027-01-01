package com.aquacare.iotdevice.domain;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.util.ArrayList;
import java.util.List;
import java.util.stream.Stream;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;

/**
 * Kiểm thử đơn vị toàn bộ 16 tổ hợp mặt nạ kênh ADC (TC-POND-06.02, FR-POND-003, OOP-63 / OOP-41).
 * Công thức độc lập từ AsyncAPI: PH*1 + TDS*2 + TEMP*4 + LEVEL*8.
 */
class SensorMaskCombinationTest {

  private static Stream<Arguments> allSixteenCombinations() {
    List<Arguments> rows = new ArrayList<>(16);
    for (int ph = 0; ph <= 1; ph++) {
      for (int tds = 0; tds <= 1; tds++) {
        for (int temp = 0; temp <= 1; temp++) {
          for (int level = 0; level <= 1; level++) {
            int expected = ph * 1 + tds * 2 + temp * 4 + level * 8;
            rows.add(Arguments.of(ph == 1, tds == 1, temp == 1, level == 1, expected));
          }
        }
      }
    }
    return rows.stream();
  }

  @ParameterizedTest(name = "PH={0}, TDS={1}, TEMP={2}, LEVEL={3} => adcMask={4}")
  @MethodSource("allSixteenCombinations")
  void computesExactMaskFromZeroAndFullStartingStates(
      boolean ph, boolean tds, boolean temp, boolean level, int expectedMask) {
    int fromZero = 0;
    fromZero = DeviceRuntimeState.applyChannelBit(fromZero, SensorChannel.PH, ph);
    fromZero = DeviceRuntimeState.applyChannelBit(fromZero, SensorChannel.TDS, tds);
    fromZero = DeviceRuntimeState.applyChannelBit(fromZero, SensorChannel.TEMP, temp);
    fromZero = DeviceRuntimeState.applyChannelBit(fromZero, SensorChannel.LEVEL, level);

    int fromFull = 15;
    fromFull = DeviceRuntimeState.applyChannelBit(fromFull, SensorChannel.PH, ph);
    fromFull = DeviceRuntimeState.applyChannelBit(fromFull, SensorChannel.TDS, tds);
    fromFull = DeviceRuntimeState.applyChannelBit(fromFull, SensorChannel.TEMP, temp);
    fromFull = DeviceRuntimeState.applyChannelBit(fromFull, SensorChannel.LEVEL, level);

    assertEquals(expectedMask, fromZero, "Mask tính từ 0 không khớp công thức bit");
    assertEquals(expectedMask, fromFull, "Mask tính từ 15 không khớp công thức bit");
    System.out.printf(
        "TC-POND-06.02 PH=%s TDS=%s TEMP=%s LEVEL=%s => fromZero=%d fromFull=%d expected=%d%n",
        ph, tds, temp, level, fromZero, fromFull, expectedMask);
  }

  @Test
  void channelBitsMatchAsyncApiContractAndSanitizeUpperBits() {
    assertEquals(1, DeviceRuntimeState.channelBit(SensorChannel.PH));
    assertEquals(2, DeviceRuntimeState.channelBit(SensorChannel.TDS));
    assertEquals(4, DeviceRuntimeState.channelBit(SensorChannel.TEMP));
    assertEquals(8, DeviceRuntimeState.channelBit(SensorChannel.LEVEL));
    assertEquals(13, DeviceRuntimeState.applyChannelBit(15, SensorChannel.TDS, false));
    assertEquals(7, DeviceRuntimeState.applyChannelBit(15, SensorChannel.LEVEL, false));
    assertEquals(4, DeviceRuntimeState.applyChannelBit(0, SensorChannel.TEMP, true));
    assertEquals(13, DeviceRuntimeState.applyChannelBit(0xFF, SensorChannel.TDS, false));
    assertEquals(15, DeviceRuntimeState.applyChannelBit(0xF0 | 15, SensorChannel.PH, true));
    assertEquals(0, DeviceRuntimeState.applyChannelBit(0x10, SensorChannel.PH, false));
  }
}
