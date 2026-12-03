#include <Arduino.h>
#include <SPI.h>
#include <esp_timer.h>
#include <esp_bt.h>
#include <esp_wifi.h>

#include "protocentralAds1292r.h"

/**
 * ============================================================================
 * FIRMWARE M1: BRING-UP ADS1292R TẦNG 1 ĐẾN TẦNG 4 (THEO HARDWARE_PLAN.PDF)
 * ============================================================================
 * Cấu hình khoá (Mục 4.3):
 *   - Kênh sEMG : Kênh 2 (CH1 tắt & shorted: CH1SET = 0x81)
 *   - Gain      : Mặc định 6 (CH2SET = 0x00); hỗ trợ 4 (0x40), 6 (0x00), 12 (0x60)
 *   - ODR       : 2000 SPS (CONFIG1 = 0x04)
 *   - Lead-Off  : TẮT (CONFIG2 bit6 = 0, LOFFSENS = 0x00)
 *   - RLD       : BẬT, tham chiếu nội (RLDSENS = 0x2C, RESP2 = 0x03)
 *   - MCU/Radio : CPU cố định 240 MHz, Wi-Fi & BLE TẮT
 *
 * Sơ đồ chân đang cắm (ESP32-S3 <-> ProtoCentral ADS1292R Breakout v4):
 *   CSB=10, SCK=12, MOSI=11, MISO=13, DRDY=4, START=8, RST/PWDN=9
 * ============================================================================
 */

#define PIN_ADS_CS    10
#define PIN_ADS_PWDN  9
#define PIN_ADS_SCK   12
#define PIN_ADS_MOSI  11
#define PIN_ADS_MISO  13
#define PIN_ADS_START 8
#define PIN_ADS_DRDY  4

constexpr uint32_t SERIAL_BAUD = 2000000;
constexpr const char *BUILD_TAG = "m1_bringup_v1_20261119";

SPIClass adsSpiBus(FSPI);

struct AdsSample {
  uint32_t seq;
  uint64_t timestampUs;
  int32_t ch1Raw;
  int32_t ch2Raw;
};

constexpr UBaseType_t ADS_QUEUE_LEN = 1024;
QueueHandle_t adsQueue = nullptr;
SemaphoreHandle_t adsBusMutex = nullptr;
TaskHandle_t adsTaskHandle = nullptr;
portMUX_TYPE adsDrdyMux = portMUX_INITIALIZER_UNLOCKED;

volatile bool g_acqActive = false;
volatile uint32_t adsDrdyCount = 0;
volatile uint64_t adsDrdyUs = 0;
volatile uint32_t adsMissedFrames = 0;
volatile uint32_t adsBadFrames = 0;
volatile uint32_t adsOverrunFrames = 0;
volatile uint32_t adsHeaderBadFrames = 0;
volatile uint8_t g_lastBadRaw9[9] = {0};
volatile uint32_t adsQueueDrops = 0;
uint32_t adsSerialDrops = 0;

enum class RunMode {
  IDLE,
  STREAM_SAMPLES,   // Tầng 2 (Test signal) & Tầng 3 (Noise short)
  DROP_TEST_5MIN    // Tầng 4 (5 phút @ 2000 SPS)
};

RunMode g_mode = RunMode::IDLE;
uint32_t g_targetSamples = 0;
uint32_t g_receivedSamples = 0;
uint64_t g_runStartUs = 0;
uint64_t g_firstSampleUs = 0;
uint64_t g_lastSampleUs = 0;
uint32_t g_lastReportMs = 0;
const char *g_runLabel = "IDLE";
int g_currentGain = 6;

// Gửi lệnh SPI 1 byte cho ADS1292R đúng timing datasheet (t_SCCS & t_SDECODE >= 4*t_CLK = 7.81 us @ 512 kHz)
void sendAdsCmdSafe(uint8_t cmd) {
  adsSpiBus.beginTransaction(SPISettings(ADS1292_SPI_CLOCK, MSBFIRST, SPI_MODE1));
  digitalWrite(PIN_ADS_CS, LOW);
  delayMicroseconds(4);
  adsSpiBus.transfer(cmd);
  delayMicroseconds(16); // >= 4 * t_CLK (7.81 us) trước khi kéo CS lên HIGH!
  digitalWrite(PIN_ADS_CS, HIGH);
  adsSpiBus.endTransaction();
  delayMicroseconds(16);
}

uint8_t regReadSafe(uint8_t addr) {
  uint8_t opcode = (addr & 0x1F) | RREG;
  adsSpiBus.beginTransaction(SPISettings(ADS1292_SPI_CLOCK, MSBFIRST, SPI_MODE1));
  digitalWrite(PIN_ADS_CS, LOW);
  delayMicroseconds(4);
  adsSpiBus.transfer(opcode);
  delayMicroseconds(12);
  adsSpiBus.transfer(0x00); // đọc 1 thanh ghi (n-1 = 0)
  delayMicroseconds(12);
  uint8_t val = adsSpiBus.transfer(0x00);
  delayMicroseconds(16);    // t_SCCS >= 7.81 us
  digitalWrite(PIN_ADS_CS, HIGH);
  adsSpiBus.endTransaction();
  delayMicroseconds(16);
  return val;
}

void regWriteSafe(uint8_t addr, uint8_t data) {
  // Mask các bit reserved theo datasheet ADS1292R
  switch (addr) {
    case 1:  data = data & 0x87; break;
    case 2:  data = (data & 0xFB) | 0x80; break;
    case 3:  data = (data & 0xFD) | 0x10; break;
    case 7:  data = data & 0x3F; break;
    case 8:  data = data & 0x5F; break;
    case 9:  data |= 0x02; break;
    case 10: data = (data & 0x87) | 0x01; break;
    case 11: data = data & 0x0F; break;
    default: break;
  }
  uint8_t opcode = (addr & 0x1F) | WREG;
  adsSpiBus.beginTransaction(SPISettings(ADS1292_SPI_CLOCK, MSBFIRST, SPI_MODE1));
  digitalWrite(PIN_ADS_CS, LOW);
  delayMicroseconds(4);
  adsSpiBus.transfer(opcode);
  delayMicroseconds(12);
  adsSpiBus.transfer(0x00); // ghi 1 thanh ghi (n-1 = 0)
  delayMicroseconds(12);
  adsSpiBus.transfer(data);
  delayMicroseconds(16);    // t_SCCS >= 7.81 us
  digitalWrite(PIN_ADS_CS, HIGH);
  adsSpiBus.endTransaction();
  delayMicroseconds(16);
}

void readAds9BytesSafe(uint8_t *buf9) {
  adsSpiBus.beginTransaction(SPISettings(ADS1292_SPI_CLOCK, MSBFIRST, SPI_MODE1));
  digitalWrite(PIN_ADS_CS, LOW);
  delayMicroseconds(4);
  for (int i = 0; i < 9; i++) {
    buf9[i] = adsSpiBus.transfer(0x00);
  }
  delayMicroseconds(12); // Đảm bảo t_SCCS >= 7.81 us
  digitalWrite(PIN_ADS_CS, HIGH);
  adsSpiBus.endTransaction();
}

void IRAM_ATTR onAdsDrdy() {
  if (!g_acqActive) return;
  portENTER_CRITICAL_ISR(&adsDrdyMux);
  adsDrdyCount++;
  adsDrdyUs = esp_timer_get_time();
  portEXIT_CRITICAL_ISR(&adsDrdyMux);
  BaseType_t woken = pdFALSE;
  vTaskNotifyGiveFromISR(adsTaskHandle, &woken);
  if (woken) portYIELD_FROM_ISR();
}

void adsReaderTask(void *) {
  attachInterrupt(digitalPinToInterrupt(PIN_ADS_DRDY), onAdsDrdy, FALLING);
  uint32_t lastSeq = 0;

  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    if (!g_acqActive) {
      lastSeq = 0;
      continue;
    }

    portENTER_CRITICAL(&adsDrdyMux);
    uint32_t seq = adsDrdyCount;
    uint64_t tsUs = adsDrdyUs;
    portEXIT_CRITICAL(&adsDrdyMux);

    if (seq == lastSeq) continue;
    if (seq < lastSeq) lastSeq = 0; // Đã reset phiên mới

    uint8_t raw9[9] = {0};
    xSemaphoreTake(adsBusMutex, portMAX_DELAY);
    readAds9BytesSafe(raw9);
    xSemaphoreGive(adsBusMutex);

    portENTER_CRITICAL(&adsDrdyMux);
    bool overrun = (adsDrdyCount != seq);
    portEXIT_CRITICAL(&adsDrdyMux);

    if (lastSeq != 0 && (seq - lastSeq) > 1) {
      adsMissedFrames += (seq - lastSeq - 1);
    }
    lastSeq = seq;

    bool headerOk = ((raw9[0] & 0xF0) == 0xC0);
    if (!headerOk || overrun) {
      ++adsBadFrames;
      if (overrun) ++adsOverrunFrames;
      if (!headerOk) {
        ++adsHeaderBadFrames;
        for (int k = 0; k < 9; k++) g_lastBadRaw9[k] = raw9[k];
      }
      continue;
    }

    int32_t ch1 = ((uint32_t)raw9[3] << 16) | ((uint32_t)raw9[4] << 8) | raw9[5];
    if (ch1 & 0x00800000) ch1 |= 0xFF000000;
    int32_t ch2 = ((uint32_t)raw9[6] << 16) | ((uint32_t)raw9[7] << 8) | raw9[8];
    if (ch2 & 0x00800000) ch2 |= 0xFF000000;

    AdsSample sample{seq, tsUs, ch1, ch2};
    if (xQueueSend(adsQueue, &sample, 0) != pdTRUE) {
      ++adsQueueDrops;
    }
  }
}

void stopAcquisition() {
  g_acqActive = false;
  g_mode = RunMode::IDLE;
  if (adsBusMutex) xSemaphoreTake(adsBusMutex, portMAX_DELAY);
  digitalWrite(PIN_ADS_START, LOW);
  delay(5);
  sendAdsCmdSafe(CMD_SDATAC);
  delay(5);
  if (adsBusMutex) xSemaphoreGive(adsBusMutex);
  if (adsQueue) xQueueReset(adsQueue);
}

uint8_t gainToRegBits(int gain) {
  switch (gain) {
    case 4:  return 0x40; // GAIN2[2:0] = 100
    case 6:  return 0x00; // GAIN2[2:0] = 000
    case 12: return 0x60; // GAIN2[2:0] = 110
    default: return 0x00; // mặc định Gain 6
  }
}

// Ghi cấu hình thanh ghi ADS1292R và kiểm tra đọc lại (Tầng 1)
bool configureAndVerifyAds(int gain, uint8_t ch2Mux, bool enableTest1Hz, bool printTable) {
  stopAcquisition();

  const uint8_t cfg1     = 0x04; // 2000 SPS, Continuous
  const uint8_t cfg2     = enableTest1Hz ? 0xA3 : 0xA0; // VREF nội 2.42V, Lead-Off TẮT
  const uint8_t loff     = 0x10; // Default, Lead-Off TẮT
  const uint8_t ch1set   = 0x81; // CH1 Power-down + input shorted
  const uint8_t ch2set   = (uint8_t)(gainToRegBits(gain) | (ch2Mux & 0x0F));
  const uint8_t rldsens  = 0x2C; // RLD buffer BẬT, chọn RLD2N & RLD2P
  const uint8_t loffsens = 0x00; // TẮT nguồn dòng Lead-Off 6nA
  const uint8_t resp1    = 0x02; // Tắt mạch hô hấp
  const uint8_t resp2    = 0x03; // RLDREF_INT = 1 (tham chiếu nội AVDD/2), bit0 = 1

  struct RegSpec {
    uint8_t addr;
    const char *name;
    uint8_t expected;
  };
  const RegSpec specs[] = {
      {ADS1292_REG_CONFIG1,  "CONFIG1 ", cfg1},
      {ADS1292_REG_CONFIG2,  "CONFIG2 ", cfg2},
      {ADS1292_REG_LOFF,     "LOFF    ", loff},
      {ADS1292_REG_CH1SET,   "CH1SET  ", ch1set},
      {ADS1292_REG_CH2SET,   "CH2SET  ", ch2set},
      {ADS1292_REG_RLDSENS,  "RLDSENS ", rldsens},
      {ADS1292_REG_LOFFSENS, "LOFFSENS", loffsens},
      {ADS1292_REG_RESP1,    "RESP1   ", resp1},
      {ADS1292_REG_RESP2,    "RESP2   ", resp2},
  };

  if (adsBusMutex) xSemaphoreTake(adsBusMutex, portMAX_DELAY);

  if (printTable) {
    // Đợi POR ổn định & reset cứng sạch
    ads1292r::ads1292Reset(PIN_ADS_PWDN);
    delay(200);
    digitalWrite(PIN_ADS_START, LOW);
    delay(20);
    sendAdsCmdSafe(CMD_SDATAC);
    delay(10);
    sendAdsCmdSafe(CMD_SDATAC);
    delay(20);
  } else {
    // Đảm bảo đã thoát hẳn RDATAC trước khi ghi thanh ghi mới cho Gain 4/6/12
    sendAdsCmdSafe(CMD_SDATAC);
    delay(10);
    sendAdsCmdSafe(CMD_SDATAC);
    delay(10);
  }

  uint8_t devId = regReadSafe(ADS1292_REG_ID);

  // Nếu đọc ID != 0x73, chạy ngay chẩn đoán phần cứng SPI & DRDY để khoanh vùng chân lỗi
  if (printTable && devId != 0x73) {
    Serial.println("# [DIAG] ID != 0x73 -> Chay chan doan nhanh SPI & xung DRDY...");
    // 1. Thử đọc ID ở các tốc độ SPI chậm hơn (100kHz, 250kHz, 500kHz, 1MHz) & cả MODE1/MODE0
    const uint32_t speeds[] = {100000, 250000, 500000, 1000000};
    for (uint32_t sp : speeds) {
      ads1292r::setSPISettings(sp, MSBFIRST, SPI_MODE1);
      ads1292r::ads1292StopReadDataContinuous(PIN_ADS_CS);
      delay(5);
      uint8_t id1 = ads1292r::ads1292RegRead(ADS1292_REG_ID, PIN_ADS_CS);
      ads1292r::setSPISettings(sp, MSBFIRST, SPI_MODE0);
      uint8_t id0 = ads1292r::ads1292RegRead(ADS1292_REG_ID, PIN_ADS_CS);
      Serial.printf("# [DIAG] SPI=%lu Hz | MODE1 ID=0x%02X | MODE0 ID=0x%02X\n",
                    (unsigned long)sp, id1, id0);
      if (id1 == 0x73) { devId = 0x73; break; }
    }
    ads1292r::setSPISettings(ADS1292_SPI_CLOCK, ADS1292_SPI_BITORDER, ADS1292_SPI_MODE);

    // 2. Kiểm tra xung DRDY trong 200ms khi bật START=HIGH (mặc định 500 SPS => kỳ vọng ~100 xung)
    pinMode(PIN_ADS_DRDY, INPUT);
    digitalWrite(PIN_ADS_START, HIGH);
    delay(20);
    int prevDrdy = digitalRead(PIN_ADS_DRDY);
    int drdyFalls = 0;
    int drdyHighCnt = 0;
    uint32_t t0 = millis();
    while (millis() - t0 < 200) {
      int cur = digitalRead(PIN_ADS_DRDY);
      if (cur == HIGH) drdyHighCnt++;
      if (prevDrdy == HIGH && cur == LOW) drdyFalls++;
      prevDrdy = cur;
      delayMicroseconds(50);
    }
    digitalWrite(PIN_ADS_START, LOW);
    Serial.printf("# [DIAG] DRDY (GPIO %d) trong 200ms: falling_edges=%d (ky vong ~100 @500SPS) | high_samples=%d | final=%d\n",
                  PIN_ADS_DRDY, drdyFalls, drdyHighCnt, prevDrdy);

    // 3. Thử đọc 9 byte RDATA trực tiếp bằng lệnh 0x12
    ads1292r::ads1292StartDataConvCommand(PIN_ADS_CS);
    delay(10);
    ads1292r::ads1292SPICommandData(CMD_RDATA, PIN_ADS_CS);
    uint8_t raw9[9] = {0};
    ads1292r::readRawSamples(PIN_ADS_CS, raw9);
    Serial.printf("# [DIAG] RDATA 9 bytes: %02X %02X %02X | %02X %02X %02X | %02X %02X %02X\n",
                  raw9[0], raw9[1], raw9[2], raw9[3], raw9[4], raw9[5], raw9[6], raw9[7], raw9[8]);
    ads1292r::ads1292StopReadDataContinuous(PIN_ADS_CS);
    delay(5);
  }
  for (const auto &s : specs) {
    regWriteSafe(s.addr, s.expected);
    delay(2);
  }

  bool allMatch = (devId == 0x73);
  if (printTable) {
    Serial.println("# === TIER1_BEGIN ===");
    Serial.printf("# BUILD=%s | CPU_MHZ=%lu | RADIO=OFF | ODR=2000SPS | GAIN=%d | MUX=0x%02X | TEST1HZ=%d\n",
                  BUILD_TAG, (unsigned long)getCpuFrequencyMhz(), gain, ch2Mux, enableTest1Hz ? 1 : 0);
    Serial.printf("# DEVICE_ID=0x%02X | EXPECTED=0x73 | STATUS=%s\n",
                  devId, (devId == 0x73) ? "PASS" : "FAIL");
    Serial.println("# REG_ADDR | REG_NAME | WRITTEN | READBACK | MATCH");
  }

  for (const auto &s : specs) {
    uint8_t rb = regReadSafe(s.addr);
    bool match = (rb == s.expected);
    if (!match) allMatch = false;
    if (printTable) {
      Serial.printf("# 0x%02X     | %s | 0x%02X    | 0x%02X     | %s\n",
                    s.addr, s.name, s.expected, rb, match ? "PASS" : "FAIL");
    }
  }

  uint8_t loffStat = regReadSafe(ADS1292_REG_LOFFSTAT);
  uint8_t gpioReg  = regReadSafe(ADS1292_REG_GPIO);
  if (printTable) {
    Serial.printf("# 0x08     | LOFFSTAT | (RO)    | 0x%02X     | INFO\n", loffStat);
    Serial.printf("# 0x0B     | GPIO     | (INFO)  | 0x%02X     | INFO\n", gpioReg);
    Serial.printf("# TIER1_SUMMARY=%s\n", allMatch ? "PASS" : "FAIL");
    Serial.println("# === TIER1_END ===");
  }

  if (adsBusMutex) xSemaphoreGive(adsBusMutex);
  g_currentGain = gain;
  return allMatch;
}

void startAcquisitionRun(RunMode mode, const char *label, int gain, uint8_t ch2Mux,
                         bool enableTest1Hz, uint32_t targetSamples) {
  bool regOk = configureAndVerifyAds(gain, ch2Mux, enableTest1Hz, false);

  portENTER_CRITICAL(&adsDrdyMux);
  adsDrdyCount = 0;
  adsDrdyUs = 0;
  portEXIT_CRITICAL(&adsDrdyMux);
  adsMissedFrames = 0;
  adsBadFrames = 0;
  adsOverrunFrames = 0;
  adsHeaderBadFrames = 0;
  adsQueueDrops = 0;
  adsSerialDrops = 0;
  xQueueReset(adsQueue);

  g_mode = mode;
  g_runLabel = label;
  g_targetSamples = targetSamples;
  g_receivedSamples = 0;
  g_firstSampleUs = 0;
  g_lastSampleUs = 0;
  g_lastReportMs = millis();

  Serial.printf("# === RUN_BEGIN | LABEL=%s | GAIN=%d | MUX=0x%02X | TEST1HZ=%d | TARGET=%lu | REG_OK=%d ===\n",
                label, gain, ch2Mux, enableTest1Hz ? 1 : 0, (unsigned long)targetSamples, regOk ? 1 : 0);

  if (adsBusMutex) xSemaphoreTake(adsBusMutex, portMAX_DELAY);
  sendAdsCmdSafe(CMD_RDATAC);
  delay(10);
  if (adsBusMutex) xSemaphoreGive(adsBusMutex);

  g_runStartUs = esp_timer_get_time();
  g_acqActive = true;
  digitalWrite(PIN_ADS_START, HIGH);
}

void finishAcquisitionRun() {
  uint64_t endUs = g_lastSampleUs > g_firstSampleUs ? g_lastSampleUs : esp_timer_get_time();
  double durSec = (g_receivedSamples > 1 && g_lastSampleUs > g_firstSampleUs)
                      ? (double)(g_lastSampleUs - g_firstSampleUs) / 1e6
                      : (double)(endUs - g_runStartUs) / 1e6;
  double fsActual = (durSec > 0.0 && g_receivedSamples > 1)
                        ? (double)(g_receivedSamples - 1) / durSec
                        : 0.0;
  uint32_t totalDrops = adsMissedFrames + adsBadFrames + adsQueueDrops + adsSerialDrops;

  stopAcquisition();

  Serial.printf("# === RUN_END | LABEL=%s | SAMPLES=%lu | DUR_S=%.3f | FS_HZ=%.3f | MISSED=%lu | BAD=%lu | QDROP=%lu | SDROP=%lu | STATUS=%s ===\n",
                g_runLabel,
                (unsigned long)g_receivedSamples,
                durSec,
                fsActual,
                (unsigned long)adsMissedFrames,
                (unsigned long)adsBadFrames,
                (unsigned long)adsQueueDrops,
                (unsigned long)adsSerialDrops,
                (totalDrops == 0 && g_receivedSamples >= g_targetSamples) ? "PASS" : "FAIL");
}

// ============================================================================
// CÁC CHẾ ĐỘ ĐO DÒNG PPK2 CHO M2 (ĐO RIÊNG BOARD ADS1292R @ 2000 SPS)
// ============================================================================
void enterM2PowerDown() {
  stopAcquisition();
  if (adsBusMutex) xSemaphoreTake(adsBusMutex, portMAX_DELAY);
  digitalWrite(PIN_ADS_START, LOW);
  digitalWrite(PIN_ADS_CS, HIGH);
  digitalWrite(PIN_ADS_PWDN, LOW); // Hardware Power-Down (~10 uA chip ADS1292R) -> đo sàn LED+LDO+TXB0108
  if (adsBusMutex) xSemaphoreGive(adsBusMutex);
  Serial.println("# [M2_STATE=0] HARDWARE_POWER_DOWN (RST/PWDN=LOW) -> Do san dong tinh board (LED+LDO+TXB0108)");
}

void enterM2Standby() {
  stopAcquisition();
  // Đánh thức từ power-down nếu trước đó đang ở trạng thái w
  if (digitalRead(PIN_ADS_PWDN) == LOW) {
    ads1292r::ads1292Reset(PIN_ADS_PWDN);
    delay(200);
  }
  bool ok = configureAndVerifyAds(6, 0x00, false, false);
  if (adsBusMutex) xSemaphoreTake(adsBusMutex, portMAX_DELAY);
  // Tắt RLD trong Standby để đúng trạng thái standby sạch
  regWriteSafe(ADS1292_REG_RLDSENS, 0x00);
  delay(2);
  digitalWrite(PIN_ADS_START, LOW);
  sendAdsCmdSafe(CMD_SDATAC);
  delay(2);
  sendAdsCmdSafe(CMD_STANDBY); // Đưa ADS1292R vào chế độ Standby (0x04)
  if (adsBusMutex) xSemaphoreGive(adsBusMutex);
  Serial.printf("# [M2_STATE=1] STANDBY (CMD_STANDBY=0x04, RLD=OFF, START=LOW, REG_OK=%d)\n", ok ? 1 : 0);
}

void enterM2Converting(bool enableRld, bool readSpiOnDrdy) {
  stopAcquisition();
  if (digitalRead(PIN_ADS_PWDN) == LOW) {
    ads1292r::ads1292Reset(PIN_ADS_PWDN);
    delay(200);
  }
  if (adsBusMutex) xSemaphoreTake(adsBusMutex, portMAX_DELAY);
  sendAdsCmdSafe(CMD_WAKEUP); // Thoát Standby nếu trước đó đang ở trạng thái x
  delay(20);
  if (adsBusMutex) xSemaphoreGive(adsBusMutex);

  bool ok = configureAndVerifyAds(6, 0x00, false, false);
  if (adsBusMutex) xSemaphoreTake(adsBusMutex, portMAX_DELAY);
  // Bật hoặc tắt RLD theo yêu cầu M2
  uint8_t rldVal = enableRld ? 0x2C : 0x00;
  regWriteSafe(ADS1292_REG_RLDSENS, rldVal);
  delay(2);
  uint8_t rldRb = regReadSafe(ADS1292_REG_RLDSENS);
  if (rldRb != rldVal) ok = false;
  sendAdsCmdSafe(CMD_RDATAC);
  delay(10);
  if (adsBusMutex) xSemaphoreGive(adsBusMutex);

  g_acqActive = readSpiOnDrdy; // false: chỉ đo dòng chuyển đổi ADC; true: kèm đọc SPI 2000 SPS thực tế
  digitalWrite(PIN_ADS_START, HIGH);

  Serial.printf("# [M2_STATE=%s] CONVERTING_2000SPS | GAIN=6 | LOFF=OFF | RLD=%s (0x%02X) | SPI_READ=%s | REG_OK=%d\n",
                enableRld ? (readSpiOnDrdy ? "3B" : "3A") : "2",
                enableRld ? "ON" : "OFF",
                rldRb,
                readSpiOnDrdy ? "ON" : "OFF",
                ok ? 1 : 0);
}

void printMenu() {
  Serial.println("\n# ======================================================================");
  Serial.println("#   ADS1292R M1 BRING-UP & M2 PPK2 FIRMWARE (ESP32-S3 @ 240 MHz, RADIO OFF)");
  Serial.println("# ======================================================================");
  Serial.println("#   --- M1 BRING-UP ---");
  Serial.println("#   [1]  Tang 1: Doc Device ID (0x73) & doi chieu 11 thanh ghi (Muc 4.3)");
  Serial.println("#   [2]  Tang 2: Tin hieu Test noi 1 Hz (Gain 6, 10s = 20,000 mau)");
  Serial.println("#   [a/b/c] Tang 3: Nhieu ngan mach NOI  (MUX=0x01) - Gain 4 / 6 / 12");
  Serial.println("#   [d/e/f] Tang 3: Nhieu ngan mach NGOAI (MUX=0x00) - Gain 4 / 6 / 12");
  Serial.println("#   [4]  Tang 4: Dem mau mat 5 phut @ 2000 SPS (Gain 6, 600,000 mau)");
  Serial.println("#   --- M2 DO DONG AFE BANG PPK2 (2000 SPS, GAIN 6, LOFF OFF) ---");
  Serial.println("#   [w]  M2-0: Hardware Power-Down (PWDN=LOW -> do dong tinh LED+LDO+TXB)");
  Serial.println("#   [x]  M2-1: Standby (CMD_STANDBY=0x04, RLD=OFF)");
  Serial.println("#   [y]  M2-2: Dang chuyen doi 2000 SPS, TAT RLD (SPI idle)");
  Serial.println("#   [z]  M2-3A: Dang chuyen doi 2000 SPS, BAT RLD (SPI idle)");
  Serial.println("#   [v]  M2-3B: Dang chuyen doi 2000 SPS, BAT RLD + DOC SPI lien tuc");
  Serial.println("#   [s]  Dung phep do hien tai | [h] In lai menu");
  Serial.println("# ======================================================================");
}

void setup() {
  // Khoá CPU 240 MHz & tắt hẳn radio Wi-Fi / BLE (Mục 4.3 & 6.7)
  setCpuFrequencyMhz(240);
  btStop();
  esp_wifi_stop();

  Serial.setTxBufferSize(32768);
  Serial.begin(SERIAL_BAUD);
  delay(1000);

  pinMode(PIN_ADS_CS, OUTPUT);
  digitalWrite(PIN_ADS_CS, HIGH);
  pinMode(PIN_ADS_DRDY, INPUT); // Không dùng INPUT_PULLUP vì board v4 dùng TXB0108 level shifter
  pinMode(PIN_ADS_START, OUTPUT);
  digitalWrite(PIN_ADS_START, LOW);

  adsSpiBus.begin(PIN_ADS_SCK, PIN_ADS_MISO, PIN_ADS_MOSI, -1);
  ads1292r::ads1292Init(adsSpiBus, PIN_ADS_CS, PIN_ADS_PWDN, PIN_ADS_START);

  adsQueue = xQueueCreate(ADS_QUEUE_LEN, sizeof(AdsSample));
  adsBusMutex = xSemaphoreCreateMutex();
  xTaskCreatePinnedToCore(adsReaderTask, "ads_m1_reader", 4096, nullptr,
                          configMAX_PRIORITIES - 2, &adsTaskHandle, 0);

  printMenu();
  // Tự động chạy kiểm tra Tầng 1 ngay khi khởi động
  configureAndVerifyAds(6, 0x00, false, true);
}

void loop() {
  if (Serial.available()) {
    char cmd = (char)Serial.read();
    if (cmd == '\n' || cmd == '\r' || cmd == ' ') {
      // bỏ qua ký tự trắng
    } else if (cmd == 'h' || cmd == 'H' || cmd == '?') {
      printMenu();
    } else if (cmd == 's' || cmd == 'S') {
      stopAcquisition();
      Serial.println("# STOPPED");
    } else if (cmd == '1') {
      configureAndVerifyAds(6, 0x00, false, true);
    } else if (cmd == '2') {
      startAcquisitionRun(RunMode::STREAM_SAMPLES, "tier2_test_signal_g6", 6, 0x05, true, 20000);
    } else if (cmd == 'a' || cmd == 'A') {
      startAcquisitionRun(RunMode::STREAM_SAMPLES, "tier3_internal_short_g4", 4, 0x01, false, 30000);
    } else if (cmd == 'b' || cmd == 'B') {
      startAcquisitionRun(RunMode::STREAM_SAMPLES, "tier3_internal_short_g6", 6, 0x01, false, 30000);
    } else if (cmd == 'c' || cmd == 'C') {
      startAcquisitionRun(RunMode::STREAM_SAMPLES, "tier3_internal_short_g12", 12, 0x01, false, 30000);
    } else if (cmd == 'd' || cmd == 'D') {
      startAcquisitionRun(RunMode::STREAM_SAMPLES, "tier3_external_short_g4", 4, 0x00, false, 30000);
    } else if (cmd == 'e' || cmd == 'E') {
      startAcquisitionRun(RunMode::STREAM_SAMPLES, "tier3_external_short_g6", 6, 0x00, false, 30000);
    } else if (cmd == 'f' || cmd == 'F') {
      startAcquisitionRun(RunMode::STREAM_SAMPLES, "tier3_external_short_g12", 12, 0x00, false, 30000);
    } else if (cmd == '4') {
      startAcquisitionRun(RunMode::DROP_TEST_5MIN, "tier4_drop_test_5min_g6", 6, 0x00, false, 600000);
    } else if (cmd == 'w' || cmd == 'W') {
      enterM2PowerDown();
    } else if (cmd == 'x' || cmd == 'X') {
      enterM2Standby();
    } else if (cmd == 'y' || cmd == 'Y') {
      enterM2Converting(false, false);
    } else if (cmd == 'z' || cmd == 'Z') {
      enterM2Converting(true, false);
    } else if (cmd == 'v' || cmd == 'V') {
      enterM2Converting(true, true);
    }
  }

  // Nếu đang ở chế độ M2-3B (đọc SPI liên tục @ 2000 SPS nhưng không stream Serial), rút rỗng hàng đợi để không tràn
  if (g_mode == RunMode::IDLE) {
    if (g_acqActive) {
      AdsSample dump;
      while (xQueueReceive(adsQueue, &dump, 0) == pdTRUE) {}
    }
    delay(2);
    return;
  }

  AdsSample sample;
  while (xQueueReceive(adsQueue, &sample, 0) == pdTRUE) {
    if (g_receivedSamples == 0) g_firstSampleUs = sample.timestampUs;
    g_lastSampleUs = sample.timestampUs;
    g_receivedSamples++;

    if (g_mode == RunMode::STREAM_SAMPLES) {
      char line[64];
      int n = snprintf(line, sizeof(line), "$M1,%lu,%llu,%ld\n",
                       (unsigned long)sample.seq,
                       (unsigned long long)sample.timestampUs,
                       (long)sample.ch2Raw);
      if (n > 0 && Serial.availableForWrite() >= n) {
        Serial.write(reinterpret_cast<const uint8_t *>(line), (size_t)n);
      } else {
        ++adsSerialDrops;
      }
    }

    if (g_receivedSamples >= g_targetSamples) {
      finishAcquisitionRun();
      break;
    }
  }

  if (g_mode == RunMode::STREAM_SAMPLES && g_receivedSamples == 0) {
    uint32_t nowMs = millis();
    if (nowMs - g_lastReportMs >= 2000) {
      g_lastReportMs = nowMs;
      // Nếu sau 2 giây vẫn chưa có mẫu nào, thử gửi thêm lệnh SPI CMD_START (0x08) đề phòng dây START lỏng
      if (adsDrdyCount == 0 && adsBusMutex) {
        xSemaphoreTake(adsBusMutex, portMAX_DELAY);
        digitalWrite(PIN_ADS_START, LOW);
        delayMicroseconds(10);
        ads1292r::ads1292StartDataConvCommand(PIN_ADS_CS);
        delayMicroseconds(10);
        ads1292r::ads1292StartReadDataContinuous(PIN_ADS_CS);
        xSemaphoreGive(adsBusMutex);
      }
      Serial.printf("# [STREAM_DIAG] drdy=%lu bad=%lu (ovf=%lu hdr=%lu) missed=%lu qdrop=%lu raw9=%02X %02X %02X | %02X %02X %02X | %02X %02X %02X\n",
                    (unsigned long)adsDrdyCount, (unsigned long)adsBadFrames,
                    (unsigned long)adsOverrunFrames, (unsigned long)adsHeaderBadFrames,
                    (unsigned long)adsMissedFrames, (unsigned long)adsQueueDrops,
                    g_lastBadRaw9[0], g_lastBadRaw9[1], g_lastBadRaw9[2],
                    g_lastBadRaw9[3], g_lastBadRaw9[4], g_lastBadRaw9[5],
                    g_lastBadRaw9[6], g_lastBadRaw9[7], g_lastBadRaw9[8]);
    }
  }

  if (g_mode == RunMode::DROP_TEST_5MIN) {
    uint32_t nowMs = millis();
    if (nowMs - g_lastReportMs >= 5000) {
      g_lastReportMs = nowMs;
      double elapsedSec = (g_lastSampleUs > g_firstSampleUs)
                              ? (double)(g_lastSampleUs - g_firstSampleUs) / 1e6
                              : 0.0;
      double fsNow = (elapsedSec > 0.0 && g_receivedSamples > 1)
                         ? (double)(g_receivedSamples - 1) / elapsedSec
                         : 0.0;
      Serial.printf("# T4_PROGRESS | SAMPLES=%lu/%lu | ELAPSED_S=%.1f | FS_HZ=%.2f | MISSED=%lu | BAD=%lu | QDROP=%lu\n",
                    (unsigned long)g_receivedSamples,
                    (unsigned long)g_targetSamples,
                    elapsedSec,
                    fsNow,
                    (unsigned long)adsMissedFrames,
                    (unsigned long)adsBadFrames,
                    (unsigned long)adsQueueDrops);
    }
  }
}
