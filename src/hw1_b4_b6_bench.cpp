#include <Arduino.h>
#include <Preferences.h>
#include <SPI.h>
#include <driver/gpio.h>
#include <esp_bt.h>
#include <esp_sleep.h>
#include <esp_timer.h>
#include <esp_wifi.h>

#include "BMI160.h"

/**
 * ============================================================================
 * FIRMWARE HW-1 BENCH B-4 & B-6 (ESP32-S3 + ADS1292R + GY-BMI160 FIFO)
 * ============================================================================
 * - Radio Wi-Fi & BLE tat hoan toan.
 * - Ho tro doi xung CPU {80, 160, 240} MHz luu NVS + test 10 phut 2000 SPS.
 * - Ho tro che do do khong day USB (headless PPK2) cho B-4a, B-4b (Light Sleep
 *   + doc FIFO BMI160 moi 0.5 s) va B-6 (rieng module GY-BMI160 Gyro 100 Hz FIFO).
 * - Co cua so 3 giay khi khoi dong: nhan phim BOOT (GPIO 0) hoac gui ky tu qua
 *   Serial de quay ve che do tuong tac (idle).
 * ============================================================================
 */

// --- Chan ADS1292R (FSPI) ---
#define PIN_ADS_CS    10
#define PIN_ADS_PWDN  9
#define PIN_ADS_SCK   12
#define PIN_ADS_MOSI  11
#define PIN_ADS_MISO  13
#define PIN_ADS_START 8
#define PIN_ADS_DRDY  4

// --- Chan BMI160 (HSPI) ---
#ifndef BMI160_MOSI_PIN
#define BMI160_MOSI_PIN 5
#endif
#ifndef BMI160_SCK_PIN
#define BMI160_SCK_PIN  6
#endif
#ifndef BMI160_MISO_PIN
#define BMI160_MISO_PIN 7
#endif
#ifndef BMI160_CS_PIN
#define BMI160_CS_PIN   15
#endif

#define PIN_WAKE_MARKER 16
#define PIN_BOOT_BTN    0

namespace {

constexpr uint32_t SERIAL_BAUD = 2000000;
constexpr uint32_t ADS_SPI_CLOCK = 1000000;
constexpr uint64_t FIFO_SLEEP_US = 500000ULL; // T_fifo = 0.5 s

// ADS1292R commands & registers
constexpr uint8_t CMD_WAKEUP = 0x02;
constexpr uint8_t CMD_STANDBY = 0x04;
constexpr uint8_t CMD_RDATAC = 0x10;
constexpr uint8_t CMD_SDATAC = 0x11;
constexpr uint8_t CMD_RREG = 0x20;
constexpr uint8_t CMD_WREG = 0x40;

constexpr uint8_t REG_ID = 0x00;
constexpr uint8_t REG_CONFIG1 = 0x01;
constexpr uint8_t REG_CONFIG2 = 0x02;
constexpr uint8_t REG_LOFF = 0x03;
constexpr uint8_t REG_CH1SET = 0x04;
constexpr uint8_t REG_CH2SET = 0x05;
constexpr uint8_t REG_RLDSENS = 0x06;
constexpr uint8_t REG_LOFFSENS = 0x07;
constexpr uint8_t REG_RESP1 = 0x09;
constexpr uint8_t REG_RESP2 = 0x0A;

enum class BenchMode {
  IDLE,
  B4A_500,
  B4A_1000,
  B4A_2000,
  B4B_SLEEP,
  B6_IMU
};

struct AdsSample {
  uint32_t seq;
  uint64_t tsUs;
  int32_t ch2Raw;
};

SPIClass adsSpi(FSPI);
SPIClass bmiSpi(HSPI);
BMI160 imu(bmiSpi, BMI160_CS_PIN);
Preferences prefs;

constexpr UBaseType_t ADS_QUEUE_LEN = 1024;
QueueHandle_t adsQueue = nullptr;
SemaphoreHandle_t adsBusMutex = nullptr;
TaskHandle_t adsTaskHandle = nullptr;
portMUX_TYPE adsDrdyMux = portMUX_INITIALIZER_UNLOCKED;

volatile bool g_acqActive = false;
volatile bool g_drdyAttached = false;
volatile uint32_t adsDrdyCount = 0;
volatile uint64_t adsDrdyUs = 0;
volatile uint32_t adsMissedFrames = 0;
volatile uint32_t adsBadFrames = 0;
volatile uint32_t adsOverrunFrames = 0;
volatile uint32_t adsHeaderBadFrames = 0;
volatile uint32_t adsQueueDrops = 0;

uint32_t g_cpuMhz = 80;
BenchMode g_savedMode = BenchMode::IDLE;
BenchMode g_activeMode = BenchMode::IDLE;
bool g_imuReady = false;
bool g_adsResetDone = false;
uint32_t g_lastImuPollMs = 0;
String g_cmdBuf;

// Drop-test state
bool g_dropRunning = false;
uint32_t g_dropTargetSamples = 0;
uint32_t g_dropReceived = 0;
uint64_t g_dropFirstUs = 0;
uint64_t g_dropLastUs = 0;
uint64_t g_dropStartUs = 0;
uint32_t g_dropLastReportMs = 0;

const char *modeToName(BenchMode mode) {
  switch (mode) {
    case BenchMode::B4A_500:  return "b4a_500";
    case BenchMode::B4A_1000: return "b4a_1000";
    case BenchMode::B4A_2000: return "b4a_2000";
    case BenchMode::B4B_SLEEP: return "b4b_sleep";
    case BenchMode::B6_IMU:   return "b6_imu";
    case BenchMode::IDLE:
    default:                  return "idle";
  }
}

bool parseModeName(const char *name, BenchMode &out) {
  if (strcmp(name, "idle") == 0) {
    out = BenchMode::IDLE;
    return true;
  }
  if (strcmp(name, "b4a_500") == 0) {
    out = BenchMode::B4A_500;
    return true;
  }
  if (strcmp(name, "b4a_1000") == 0) {
    out = BenchMode::B4A_1000;
    return true;
  }
  if (strcmp(name, "b4a_2000") == 0) {
    out = BenchMode::B4A_2000;
    return true;
  }
  if (strcmp(name, "b4b_sleep") == 0) {
    out = BenchMode::B4B_SLEEP;
    return true;
  }
  if (strcmp(name, "b6_imu") == 0) {
    out = BenchMode::B6_IMU;
    return true;
  }
  return false;
}

uint8_t odrToCfg1(uint32_t odrSps) {
  switch (odrSps) {
    case 500:  return 0x02;
    case 1000: return 0x03;
    case 2000:
    default:   return 0x04;
  }
}

void sendAdsCmdSafe(uint8_t cmd) {
  adsSpi.beginTransaction(SPISettings(ADS_SPI_CLOCK, MSBFIRST, SPI_MODE1));
  digitalWrite(PIN_ADS_CS, LOW);
  delayMicroseconds(4);
  adsSpi.transfer(cmd);
  delayMicroseconds(16);
  digitalWrite(PIN_ADS_CS, HIGH);
  adsSpi.endTransaction();
  delayMicroseconds(16);
}

uint8_t regReadSafe(uint8_t addr) {
  uint8_t opcode = (addr & 0x1F) | CMD_RREG;
  adsSpi.beginTransaction(SPISettings(ADS_SPI_CLOCK, MSBFIRST, SPI_MODE1));
  digitalWrite(PIN_ADS_CS, LOW);
  delayMicroseconds(4);
  adsSpi.transfer(opcode);
  delayMicroseconds(12);
  adsSpi.transfer(0x00);
  delayMicroseconds(12);
  uint8_t val = adsSpi.transfer(0x00);
  delayMicroseconds(16);
  digitalWrite(PIN_ADS_CS, HIGH);
  adsSpi.endTransaction();
  delayMicroseconds(16);
  return val;
}

void regWriteSafe(uint8_t addr, uint8_t data) {
  switch (addr) {
    case 1:  data = data & 0x87; break;
    case 2:  data = (data & 0xFB) | 0x80; break;
    case 3:  data = (data & 0xFD) | 0x10; break;
    case 7:  data = data & 0x3F; break;
    case 9:  data |= 0x02; break;
    case 10: data = (data & 0x87) | 0x01; break;
    default: break;
  }
  uint8_t opcode = (addr & 0x1F) | CMD_WREG;
  adsSpi.beginTransaction(SPISettings(ADS_SPI_CLOCK, MSBFIRST, SPI_MODE1));
  digitalWrite(PIN_ADS_CS, LOW);
  delayMicroseconds(4);
  adsSpi.transfer(opcode);
  delayMicroseconds(12);
  adsSpi.transfer(0x00);
  delayMicroseconds(12);
  adsSpi.transfer(data);
  delayMicroseconds(16);
  digitalWrite(PIN_ADS_CS, HIGH);
  adsSpi.endTransaction();
  delayMicroseconds(16);
}

void readAds9BytesSafe(uint8_t *buf9) {
  adsSpi.beginTransaction(SPISettings(ADS_SPI_CLOCK, MSBFIRST, SPI_MODE1));
  digitalWrite(PIN_ADS_CS, LOW);
  delayMicroseconds(4);
  for (int i = 0; i < 9; i++) {
    buf9[i] = adsSpi.transfer(0x00);
  }
  delayMicroseconds(12);
  digitalWrite(PIN_ADS_CS, HIGH);
  adsSpi.endTransaction();
}

void hardResetAds() {
  digitalWrite(PIN_ADS_START, LOW);
  digitalWrite(PIN_ADS_CS, HIGH);
  digitalWrite(PIN_ADS_PWDN, HIGH);
  delay(20);
  digitalWrite(PIN_ADS_PWDN, LOW);
  delay(20);
  digitalWrite(PIN_ADS_PWDN, HIGH);
  delay(200);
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

void ensureDrdyInterrupt(bool attached) {
  if (attached && !g_drdyAttached) {
    attachInterrupt(digitalPinToInterrupt(PIN_ADS_DRDY), onAdsDrdy, FALLING);
    g_drdyAttached = true;
  } else if (!attached && g_drdyAttached) {
    detachInterrupt(digitalPinToInterrupt(PIN_ADS_DRDY));
    g_drdyAttached = false;
  }
}

void adsReaderTask(void *) {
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
    if (seq < lastSeq) lastSeq = 0;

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
      if (!headerOk) ++adsHeaderBadFrames;
      continue;
    }

    int32_t ch2 = ((uint32_t)raw9[6] << 16) | ((uint32_t)raw9[7] << 8) | raw9[8];
    if (ch2 & 0x00800000) ch2 |= 0xFF000000;

    AdsSample sample{seq, tsUs, ch2};
    if (xQueueSend(adsQueue, &sample, 0) != pdTRUE) {
      ++adsQueueDrops;
    }
  }
}

void stopAdsAcquisition() {
  g_acqActive = false;
  g_dropRunning = false;
  if (adsBusMutex) xSemaphoreTake(adsBusMutex, portMAX_DELAY);
  digitalWrite(PIN_ADS_START, LOW);
  delay(5);
  sendAdsCmdSafe(CMD_SDATAC);
  delay(5);
  if (adsBusMutex) xSemaphoreGive(adsBusMutex);
  if (adsQueue) xQueueReset(adsQueue);
}

bool configureLockedAds(uint32_t odrSps, uint8_t *outDevId = nullptr, bool verbose = false) {
  stopAdsAcquisition();
  if (!g_adsResetDone || digitalRead(PIN_ADS_PWDN) == LOW) {
    hardResetAds();
    g_adsResetDone = true;
  }
  if (adsBusMutex) xSemaphoreTake(adsBusMutex, portMAX_DELAY);
  sendAdsCmdSafe(CMD_WAKEUP);
  delay(20);
  sendAdsCmdSafe(CMD_SDATAC);
  delay(10);
  sendAdsCmdSafe(CMD_SDATAC);
  delay(10);

  uint8_t devId = regReadSafe(REG_ID);
  if (outDevId) *outDevId = devId;
  if (verbose && devId != 0x73) {
    Serial.printf("# [ADS_ID] got=0x%02X expected=0x73\n", devId);
  }
  const struct {
    uint8_t addr;
    uint8_t val;
  } specs[] = {
      {REG_CONFIG1, odrToCfg1(odrSps)}, // 500/1000/2000 SPS
      {REG_CONFIG2, 0xA0},              // VREF 2.42 V, LOFF OFF
      {REG_LOFF, 0x10},                 // LOFF default
      {REG_CH1SET, 0x81},               // CH1 power-down + shorted
      {REG_CH2SET, 0x00},               // CH2 normal, Gain 6
      {REG_RLDSENS, 0x2C},              // RLD buffer ON, CH2
      {REG_LOFFSENS, 0x00},             // LOFF sense OFF
      {REG_RESP1, 0x02},
      {REG_RESP2, 0x03},                // RLDREF_INT = 1
  };
  for (const auto &s : specs) {
    regWriteSafe(s.addr, s.val);
    delay(2);
  }
  bool ok = (devId == 0x73);
  for (const auto &s : specs) {
    uint8_t rb = regReadSafe(s.addr);
    if (rb != s.val) {
      ok = false;
      if (verbose) {
        Serial.printf("# [REG_MISMATCH] addr=0x%02X expected=0x%02X got=0x%02X\n",
                      s.addr, s.val, rb);
      }
    }
  }
  if (adsBusMutex) xSemaphoreGive(adsBusMutex);
  return ok;
}

bool startAdsConverting(uint32_t odrSps, uint8_t *outDevId = nullptr, bool verbose = false) {
  bool ok = configureLockedAds(odrSps, outDevId, verbose);
  portENTER_CRITICAL(&adsDrdyMux);
  adsDrdyCount = 0;
  adsDrdyUs = 0;
  portEXIT_CRITICAL(&adsDrdyMux);
  adsMissedFrames = 0;
  adsBadFrames = 0;
  adsOverrunFrames = 0;
  adsHeaderBadFrames = 0;
  adsQueueDrops = 0;
  xQueueReset(adsQueue);

  if (adsBusMutex) xSemaphoreTake(adsBusMutex, portMAX_DELAY);
  sendAdsCmdSafe(CMD_RDATAC);
  delay(5);
  if (adsBusMutex) xSemaphoreGive(adsBusMutex);

  ensureDrdyInterrupt(true);
  g_acqActive = true;
  digitalWrite(PIN_ADS_START, HIGH);
  return ok;
}

void putAdsStandby(uint32_t odrSps = 2000) {
  configureLockedAds(odrSps);
  ensureDrdyInterrupt(false);
  if (adsBusMutex) xSemaphoreTake(adsBusMutex, portMAX_DELAY);
  regWriteSafe(REG_RLDSENS, 0x00);
  delay(2);
  digitalWrite(PIN_ADS_START, LOW);
  sendAdsCmdSafe(CMD_SDATAC);
  delay(2);
  sendAdsCmdSafe(CMD_STANDBY);
  if (adsBusMutex) xSemaphoreGive(adsBusMutex);
}

void putAdsPowerDown() {
  stopAdsAcquisition();
  ensureDrdyInterrupt(false);
  digitalWrite(PIN_ADS_START, LOW);
  digitalWrite(PIN_ADS_CS, HIGH);
  digitalWrite(PIN_ADS_PWDN, LOW);
  g_adsResetDone = false;
}

void setGpioHoldForAdsAndImu(bool enable) {
  const gpio_num_t pins[] = {
      (gpio_num_t)PIN_ADS_PWDN,
      (gpio_num_t)PIN_ADS_CS,
      (gpio_num_t)PIN_ADS_START,
      (gpio_num_t)BMI160_CS_PIN,
  };
  for (gpio_num_t p : pins) {
    if (enable) {
      gpio_hold_en(p);
    } else {
      gpio_hold_dis(p);
    }
  }
}

void parkBmiSpiBus() {
  bmiSpi.end();
  pinMode(BMI160_SCK_PIN, INPUT);
  pinMode(BMI160_MOSI_PIN, INPUT);
  pinMode(BMI160_MISO_PIN, INPUT);
  digitalWrite(BMI160_CS_PIN, HIGH);
}

void resumeBmiSpiBus() {
  bmiSpi.begin(BMI160_SCK_PIN, BMI160_MISO_PIN, BMI160_MOSI_PIN, -1);
}

void startDropTest(uint32_t seconds) {
  if (seconds < 5 || seconds > 3600) seconds = 600;
  uint8_t devId = 0;
  bool ok = startAdsConverting(2000, &devId, true);
  if (!ok) {
    stopAdsAcquisition();
    ensureDrdyInterrupt(false);
    Serial.printf("# [ERR] ADS1292R register verification failed (ADS_ID=0x%02X) — aborting DROPTEST\n", devId);
    return;
  }
  g_dropRunning = true;
  g_dropTargetSamples = seconds * 2000UL;
  g_dropReceived = 0;
  g_dropFirstUs = 0;
  g_dropLastUs = 0;
  g_dropStartUs = esp_timer_get_time();
  g_dropLastReportMs = millis();

  Serial.printf("# === DROPTEST_BEGIN | CPU_MHZ=%lu | ADS_ID=0x%02X | TARGET=%lu | DUR_S=%lu | REG_OK=1 ===\n",
                (unsigned long)getCpuFrequencyMhz(),
                devId,
                (unsigned long)g_dropTargetSamples,
                (unsigned long)seconds);
}

void runB6Test(uint32_t cycles) {
  if (cycles < 1 || cycles > 120) cycles = 10;
  stopAdsAcquisition();
  ensureDrdyInterrupt(false);
  resumeBmiSpiBus();
  g_imuReady = imu.beginGyroFifo100Hz();
  parkBmiSpiBus();
  if (!g_imuReady) {
    Serial.printf("# [ERR] BMI160 beginGyroFifo100Hz failed: %s\n", imu.error());
    return;
  }
  Serial.printf("# === B6TEST_BEGIN | CYCLES=%lu | T_FIFO_MS=500 ===\n", (unsigned long)cycles);
  int16_t samples[170][3];
  int totalFrames = 0;
  int errors = 0;
  for (uint32_t c = 1; c <= cycles; ++c) {
    delay(500);
    uint16_t bytesRead = 0;
    resumeBmiSpiBus();
    int n = imu.readFifoGyro(samples, 170, &bytesRead);
    parkBmiSpiBus();
    if (n < 0) {
      ++errors;
      Serial.printf("# B6_CYCLE %lu/%lu | ERR=%s\n", (unsigned long)c, (unsigned long)cycles, imu.error());
    } else {
      totalFrames += n;
      float gx = n > 0 ? BMI160::gyroDps(samples[n - 1][0]) : 0.0f;
      float gy = n > 0 ? BMI160::gyroDps(samples[n - 1][1]) : 0.0f;
      float gz = n > 0 ? BMI160::gyroDps(samples[n - 1][2]) : 0.0f;
      Serial.printf("# B6_CYCLE %lu/%lu | bytes=%u | frames=%d | last_dps=(%.2f, %.2f, %.2f)\n",
                    (unsigned long)c, (unsigned long)cycles, bytesRead, n, gx, gy, gz);
    }
  }
  Serial.printf("# === B6TEST_END | TOTAL_FRAMES=%d | ERRORS=%d | STATUS=%s ===\n",
                totalFrames, errors, errors == 0 ? "PASS" : "FAIL");
}

void runSleepTest(uint32_t cycles) {
  if (cycles < 1 || cycles > 60) cycles = 10;
  putAdsStandby(2000);
  resumeBmiSpiBus();
  g_imuReady = imu.beginGyroFifo100Hz();
  if (!g_imuReady) {
    parkBmiSpiBus();
    Serial.printf("# [ERR] BMI160 beginGyroFifo100Hz failed: %s\n", imu.error());
    return;
  }

  // Drain any stale samples before starting timed sleep cycles.
  int16_t samples[170][3];
  imu.readFifoGyro(samples, 170);
  parkBmiSpiBus();

  Serial.printf("# === SLEEPTEST_BEGIN | CYCLES=%lu | CPU_MHZ=%lu | T_FIFO_MS=500 ===\n",
                (unsigned long)cycles, (unsigned long)getCpuFrequencyMhz());
  Serial.flush();

  setGpioHoldForAdsAndImu(true);
  int totalFrames = 0;
  int errors = 0;
  uint64_t totalWakeWorkUs = 0;

  for (uint32_t c = 1; c <= cycles; ++c) {
    digitalWrite(PIN_WAKE_MARKER, LOW);
    esp_sleep_enable_timer_wakeup(FIFO_SLEEP_US);
    esp_light_sleep_start();
    uint64_t tWake = esp_timer_get_time();
    digitalWrite(PIN_WAKE_MARKER, HIGH);

    gpio_hold_dis((gpio_num_t)BMI160_CS_PIN);
    resumeBmiSpiBus();
    uint16_t bytesRead = 0;
    int n = imu.readFifoGyro(samples, 170, &bytesRead);
    parkBmiSpiBus();
    gpio_hold_en((gpio_num_t)BMI160_CS_PIN);

    totalWakeWorkUs += (esp_timer_get_time() - tWake);
    if (n < 0) {
      ++errors;
    } else {
      totalFrames += n;
    }
  }

  digitalWrite(PIN_WAKE_MARKER, LOW);
  setGpioHoldForAdsAndImu(false);
  delay(50);

  Serial.printf("# === SLEEPTEST_END | CYCLES=%lu | TOTAL_FRAMES=%d | AVG_WAKE_WORK_US=%.1f | ERRORS=%d | STATUS=%s ===\n",
                (unsigned long)cycles, totalFrames,
                (double)totalWakeWorkUs / (double)cycles,
                errors, (errors == 0 && totalFrames > 0) ? "PASS" : "FAIL");
}

void printMenu() {
  Serial.println("\n# ===================================================================");
  Serial.println("#   HW-1 BENCH FIRMWARE: B-4 (ESP32-S3) & B-6 (BMI160 GYRO FIFO)");
  Serial.println("# ===================================================================");
  Serial.printf("#   CPU_MHZ=%lu | SAVED_MODE=%s | ACTIVE_MODE=%s\n",
                (unsigned long)getCpuFrequencyMhz(),
                modeToName(g_savedMode),
                modeToName(g_activeMode));
  Serial.println("#   @CPU <80|160|240>          Dat xung CPU va luu NVS");
  Serial.println("#   @DROPTEST [sec]            Chay 2000 SPS (mac dinh 600s) dem mau mat");
  Serial.println("#   @B6TEST [cycles]           Kiem tra BMI160 Gyro 100 Hz FIFO");
  Serial.println("#   @SLEEPTEST [cycles]        Thu esp_light_sleep_start + doc FIFO 0.5s");
  Serial.println("#   @MODE <idle|b4a_500|b4a_1000|b4a_2000|b4b_sleep|b6_imu>");
  Serial.println("#                              Luu che do khong day USB cho lan boot sau");
  Serial.println("#   @STATUS                    Doc ADS ID & trang thai BMI160");
  Serial.println("#   [s] Dung test hien tai | [h] In lai menu");
  Serial.println("# ===================================================================");
}

void printStatus() {
  uint8_t adsId = 0;
  bool adsOk = configureLockedAds(2000, &adsId, true);
  bool imuOk = imu.beginGyroFifo100Hz();
  Serial.printf("# STATUS | CPU_MHZ=%lu | SAVED_MODE=%s | ADS_ID=0x%02X | ADS_REG=%s | BMI160_FIFO=%s (%s)\n",
                (unsigned long)getCpuFrequencyMhz(),
                modeToName(g_savedMode),
                adsId,
                adsOk ? "OK" : "FAIL",
                imuOk ? "OK" : "FAIL",
                imu.error());
}

void enterHeadlessMode(BenchMode mode) {
  g_activeMode = mode;
  Serial.printf("# ENTERING_HEADLESS_MODE=%s | CPU_MHZ=%lu | Closing USB Serial...\n",
                modeToName(mode), (unsigned long)getCpuFrequencyMhz());
  Serial.flush();
  delay(50);

  if (mode == BenchMode::B4A_500 || mode == BenchMode::B4A_1000 || mode == BenchMode::B4A_2000) {
    uint32_t sps = (mode == BenchMode::B4A_500) ? 500 : (mode == BenchMode::B4A_1000 ? 1000 : 2000);
    g_imuReady = imu.beginGyroFifo100Hz();
    g_lastImuPollMs = millis();
    startAdsConverting(sps);
    Serial.end();
  } else if (mode == BenchMode::B4B_SLEEP) {
    putAdsStandby(2000);
    resumeBmiSpiBus();
    g_imuReady = imu.beginGyroFifo100Hz();
    if (g_imuReady) {
      int16_t flushBuf[170][3];
      imu.readFifoGyro(flushBuf, 170);
    }
    parkBmiSpiBus();
    Serial.end();
    setGpioHoldForAdsAndImu(true);
  } else if (mode == BenchMode::B6_IMU) {
    putAdsPowerDown();
    resumeBmiSpiBus();
    g_imuReady = imu.beginGyroFifo100Hz();
    parkBmiSpiBus();
    g_lastImuPollMs = millis();
    Serial.end();
  }
}

void handleLineCommand(const String &cmdLine) {
  char tag[16] = {0};
  char arg1[32] = {0};
  uint32_t numArg = 0;

  if (sscanf(cmdLine.c_str(), "%15s %31s", tag, arg1) >= 1) {
    if (strcmp(tag, "CPU") == 0) {
      uint32_t mhz = (uint32_t)atoi(arg1);
      if (mhz != 80 && mhz != 160 && mhz != 240) {
        Serial.println("# [ERR] Use @CPU <80|160|240>");
        return;
      }
      g_cpuMhz = mhz;
      setCpuFrequencyMhz(g_cpuMhz);
      prefs.putUInt("cpu_mhz", g_cpuMhz);
      Serial.printf("# CPU_MHZ=%lu (saved to NVS)\n", (unsigned long)getCpuFrequencyMhz());
      return;
    }

    if (strcmp(tag, "DROPTEST") == 0) {
      uint32_t sec = strlen(arg1) > 0 ? (uint32_t)atoi(arg1) : 600;
      startDropTest(sec);
      return;
    }

    if (strcmp(tag, "B6TEST") == 0) {
      uint32_t cycles = strlen(arg1) > 0 ? (uint32_t)atoi(arg1) : 10;
      runB6Test(cycles);
      return;
    }

    if (strcmp(tag, "SLEEPTEST") == 0) {
      uint32_t cycles = strlen(arg1) > 0 ? (uint32_t)atoi(arg1) : 10;
      runSleepTest(cycles);
      return;
    }

    if (strcmp(tag, "MODE") == 0) {
      BenchMode m;
      if (!parseModeName(arg1, m)) {
        Serial.println("# [ERR] Use @MODE <idle|b4a_500|b4a_1000|b4a_2000|b4b_sleep|b6_imu>");
        return;
      }
      g_savedMode = m;
      prefs.putString("boot_mode", modeToName(m));
      Serial.printf("# SAVED_MODE=%s (CPU=%lu MHz). Unplug USB and power via PPK2 (or reset).\n",
                    modeToName(m), (unsigned long)g_cpuMhz);
      return;
    }

    if (strcmp(tag, "STATUS") == 0) {
      printStatus();
      return;
    }
  }

  if (sscanf(cmdLine.c_str(), "%15s %lu", tag, &numArg) == 1 && strcmp(tag, "STATUS") == 0) {
    printStatus();
    return;
  }

  Serial.printf("# [ERR] Unknown command: @%s\n", cmdLine.c_str());
}

} // namespace

void setup() {
  btStop();
  esp_wifi_stop();

  prefs.begin("hw1_b4", false);
  g_cpuMhz = prefs.getUInt("cpu_mhz", 80);
  if (g_cpuMhz != 80 && g_cpuMhz != 160 && g_cpuMhz != 240) g_cpuMhz = 80;
  setCpuFrequencyMhz(g_cpuMhz);

  String modeStr = prefs.getString("boot_mode", "idle");
  if (!parseModeName(modeStr.c_str(), g_savedMode)) {
    g_savedMode = BenchMode::IDLE;
  }

  pinMode(PIN_BOOT_BTN, INPUT_PULLUP);
  pinMode(PIN_WAKE_MARKER, OUTPUT);
  digitalWrite(PIN_WAKE_MARKER, LOW);

  pinMode(PIN_ADS_CS, OUTPUT);
  digitalWrite(PIN_ADS_CS, HIGH);
  pinMode(PIN_ADS_DRDY, INPUT);
  pinMode(PIN_ADS_START, OUTPUT);
  digitalWrite(PIN_ADS_START, LOW);
  pinMode(PIN_ADS_PWDN, OUTPUT);
  digitalWrite(PIN_ADS_PWDN, HIGH);

  pinMode(BMI160_CS_PIN, OUTPUT);
  digitalWrite(BMI160_CS_PIN, HIGH);

  adsSpi.begin(PIN_ADS_SCK, PIN_ADS_MISO, PIN_ADS_MOSI, -1);
  bmiSpi.begin(BMI160_SCK_PIN, BMI160_MISO_PIN, BMI160_MOSI_PIN, -1);

  adsQueue = xQueueCreate(ADS_QUEUE_LEN, sizeof(AdsSample));
  adsBusMutex = xSemaphoreCreateMutex();
  xTaskCreatePinnedToCore(adsReaderTask, "ads_b4_reader", 4096, nullptr,
                          configMAX_PRIORITIES - 2, &adsTaskHandle, 0);

  Serial.setTxBufferSize(8192);
  Serial.begin(SERIAL_BAUD);

  if (g_savedMode != BenchMode::IDLE) {
    bool overrideToIdle = false;
    uint32_t t0 = millis();
    while (millis() - t0 < 3000) {
      if (digitalRead(PIN_BOOT_BTN) == LOW || Serial.available() > 0) {
        overrideToIdle = true;
        while (Serial.available()) Serial.read();
        break;
      }
      delay(20);
    }
    if (!overrideToIdle) {
      enterHeadlessMode(g_savedMode);
      return;
    }
    Serial.println("# [OVERRIDE] Entering interactive IDLE mode (NVS boot_mode kept).");
  } else {
    delay(800);
  }

  g_activeMode = BenchMode::IDLE;
  printMenu();
}

void loop() {
  if (g_activeMode == BenchMode::B4B_SLEEP) {
    digitalWrite(PIN_WAKE_MARKER, LOW);
    esp_sleep_enable_timer_wakeup(FIFO_SLEEP_US);
    esp_light_sleep_start();
    digitalWrite(PIN_WAKE_MARKER, HIGH);
    if (g_imuReady) {
      gpio_hold_dis((gpio_num_t)BMI160_CS_PIN);
      resumeBmiSpiBus();
      int16_t fifoBuf[170][3];
      imu.readFifoGyro(fifoBuf, 170);
      parkBmiSpiBus();
      gpio_hold_en((gpio_num_t)BMI160_CS_PIN);
    }
    return;
  }

  if (g_activeMode == BenchMode::B6_IMU) {
    delay(500);
    resumeBmiSpiBus();
    if (!g_imuReady) {
      g_imuReady = imu.beginGyroFifo100Hz();
    } else {
      int16_t fifoBuf[170][3];
      if (imu.readFifoGyro(fifoBuf, 170) < 0) {
        g_imuReady = false;
      }
    }
    parkBmiSpiBus();
    return;
  }

  if (g_activeMode == BenchMode::B4A_500 ||
      g_activeMode == BenchMode::B4A_1000 ||
      g_activeMode == BenchMode::B4A_2000) {
    AdsSample s;
    if (xQueueReceive(adsQueue, &s, pdMS_TO_TICKS(50)) == pdTRUE) {
      for (int i = 0; i < 63 && xQueueReceive(adsQueue, &s, 0) == pdTRUE; ++i) {
      }
    }
    if (g_imuReady && (millis() - g_lastImuPollMs >= 500)) {
      g_lastImuPollMs = millis();
      int16_t fifoBuf[170][3];
      imu.readFifoGyro(fifoBuf, 170);
    }
    return;
  }

  // Interactive IDLE mode: non-blocking line-buffered Serial input
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (g_dropRunning && g_cmdBuf.isEmpty() && (c == 's' || c == 'S')) {
      stopAdsAcquisition();
      ensureDrdyInterrupt(false);
      Serial.println("\n# STOPPED");
      continue;
    }
    if (c == '\r' || c == '\n') {
      if (!g_cmdBuf.isEmpty()) {
        Serial.println();
        g_cmdBuf.trim();
        if (g_cmdBuf.startsWith("@")) {
          handleLineCommand(g_cmdBuf.substring(1));
        } else if (g_cmdBuf.equalsIgnoreCase("h") || g_cmdBuf == "?") {
          printMenu();
        } else if (g_cmdBuf.equalsIgnoreCase("s")) {
          stopAdsAcquisition();
          ensureDrdyInterrupt(false);
          Serial.println("# STOPPED");
        } else if (!g_cmdBuf.isEmpty()) {
          Serial.printf("# [ERR] Unknown command: %s\n", g_cmdBuf.c_str());
        }
        g_cmdBuf = "";
      }
    } else if (c == '\b' || c == 0x7F) {
      if (!g_cmdBuf.isEmpty()) {
        g_cmdBuf.remove(g_cmdBuf.length() - 1);
        Serial.print("\b \b");
      }
    } else if (c >= 0x20 && c < 0x7F) {
      if (g_cmdBuf.length() < 64) {
        g_cmdBuf += c;
        Serial.write((uint8_t)c);
      }
    }
  }

  if (!g_dropRunning) {
    delay(5);
    return;
  }

  AdsSample sample;
  int drained = 0;
  for (; drained < 64 && xQueueReceive(adsQueue, &sample, 0) == pdTRUE; ++drained) {
    if (g_dropReceived == 0) g_dropFirstUs = sample.tsUs;
    g_dropLastUs = sample.tsUs;
    g_dropReceived++;

    if (g_dropReceived >= g_dropTargetSamples) {
      double durSec = (g_dropReceived > 1 && g_dropLastUs > g_dropFirstUs)
                          ? (double)(g_dropLastUs - g_dropFirstUs) / 1e6
                          : (double)(esp_timer_get_time() - g_dropStartUs) / 1e6;
      double fsActual = (durSec > 0.0 && g_dropReceived > 1)
                            ? (double)(g_dropReceived - 1) / durSec
                            : 0.0;
      uint32_t totalDrops = adsMissedFrames + adsBadFrames + adsQueueDrops;
      stopAdsAcquisition();
      ensureDrdyInterrupt(false);
      Serial.printf("# === DROPTEST_END | CPU_MHZ=%lu | SAMPLES=%lu | DUR_S=%.3f | FS_HZ=%.3f | MISSED=%lu | BAD=%lu | QDROP=%lu | STATUS=%s ===\n",
                    (unsigned long)getCpuFrequencyMhz(),
                    (unsigned long)g_dropReceived,
                    durSec,
                    fsActual,
                    (unsigned long)adsMissedFrames,
                    (unsigned long)adsBadFrames,
                    (unsigned long)adsQueueDrops,
                    (totalDrops == 0 && g_dropReceived >= g_dropTargetSamples) ? "PASS" : "FAIL");
      break;
    }
  }
  if (drained == 0 && g_dropRunning) {
    delay(1);
  }

  if (g_dropRunning) {
    uint32_t nowMs = millis();
    if (nowMs - g_dropLastReportMs >= 10000) {
      g_dropLastReportMs = nowMs;
      double elapsed = (g_dropLastUs > g_dropFirstUs)
                           ? (double)(g_dropLastUs - g_dropFirstUs) / 1e6
                           : (double)(esp_timer_get_time() - g_dropStartUs) / 1e6;
      double fsNow = (elapsed > 0.0 && g_dropReceived > 1)
                         ? (double)(g_dropReceived - 1) / elapsed
                         : 0.0;
      Serial.printf("# DROPTEST_PROGRESS | CPU_MHZ=%lu | SAMPLES=%lu/%lu | ELAPSED_S=%.1f | FS_HZ=%.2f | MISSED=%lu | BAD=%lu | QDROP=%lu\n",
                    (unsigned long)getCpuFrequencyMhz(),
                    (unsigned long)g_dropReceived,
                    (unsigned long)g_dropTargetSamples,
                    elapsed,
                    fsNow,
                    (unsigned long)adsMissedFrames,
                    (unsigned long)adsBadFrames,
                    (unsigned long)adsQueueDrops);
    }
  }
}
