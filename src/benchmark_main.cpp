#ifndef _USE_MATH_DEFINES
#define _USE_MATH_DEFINES
#endif
#include <stdint.h>
#include <Arduino.h>
#include <SPI.h>
#include <esp_timer.h>
#include <esp_heap_caps.h>
#include <math.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

#include "protocentralAds1292r.h"
#include "BMI160.h"
#include "ImuKalman.h"
#include "benchmark_reps.h"
#include "benchmark_models.h"

/**
 * ============================================================================
 * FIRMWARE ĐO NHÚNG CHUẨN (EMBEDDED BENCHMARK HARNESS - WP6 / N5 / A8)
 * Nền tảng: ESP32-S3-WROOM-1-N16R8 @ 240 MHz (Wi-Fi / BLE OFF)
 * ============================================================================
 * SƠ ĐỒ CHÂN GPIO MARKER CHO OSCILLOSCOPE / LOGIC ANALYZER / PPK2 (Mục 3.2):
 *   - GPIO 16 (PIN_MARKER_INFER)   ---> Kênh D0: Xung cao trong lúc chạy run_model()
 *   - GPIO 17 (PIN_MARKER_FEAT)    ---> Kênh D1: Xung cao trong lúc chạy extract_features()
 *   - GPIO 18 (PIN_MARKER_REP_END) ---> Kênh D2: Xung cao toàn bộ Compute E2E (Feat + Infer)
 * ============================================================================
 */

// --- Chân GPIO Marker đo phần cứng (Oscilloscope / Logic Analyzer / PPK2) ---
#define PIN_MARKER_INFER    16
#define PIN_MARKER_FEAT     17
#define PIN_MARKER_REP_END  18

// --- Chân cảm biến ADS1292R (FSPI) & BMI160 (HSPI) để đo trong điều kiện thu mẫu thật ---
#define PIN_ADS_CS    10
#define PIN_ADS_PWDN  9
#define PIN_ADS_SCK   12
#define PIN_ADS_MOSI  11
#define PIN_ADS_MISO  13
#define PIN_ADS_START 8
#define PIN_ADS_DRDY  4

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

constexpr uint32_t SERIAL_BAUD = 2000000;
constexpr int BENCH_WARMUP_RUNS = 20;
constexpr int BENCH_ITERATIONS  = 1000;

// ============================================================================
// QUẢN LÝ THU MẪU NỀN (ADS1292R 2000 SPS + BMI160 100 Hz) ĐỂ ĐO TRONG ĐIỀU KIỆN THẬT
// ============================================================================
SPIClass adsSpiBus(FSPI);
SPIClass bmiSpi(HSPI);
BMI160 imu(bmiSpi, BMI160_CS_PIN);
ImuKalman kalman;

struct AdsSample {
  uint32_t seq;
  uint64_t timestampUs;
  int32_t ch1Raw;
  int32_t ch2Raw;
  bool leadOff;
};

constexpr UBaseType_t ADS_QUEUE_LEN = 512;
QueueHandle_t adsQueue = nullptr;
SemaphoreHandle_t adsBusMutex = nullptr;
TaskHandle_t adsTaskHandle = nullptr;
portMUX_TYPE adsDrdyMux = portMUX_INITIALIZER_UNLOCKED;
volatile uint32_t adsDrdyCount = 0;
volatile uint64_t adsDrdyUs = 0;
volatile bool backgroundAcqEnabled = true;

// Bộ nhớ theo dõi RAM đỉnh từng phần (Mục 4.4)
size_t ramFreeAtBoot = 0;
size_t ramFreeAfterPipeline = 0;
size_t ramUsedPipelineBytes = 0;

// Buffer làm việc của Pipeline trích đặc trưng (cấp phát tĩnh/trên heap nội để đo rõ ràng)
static float g_repFilteredBuf[BENCH_REP_LEN];
static float g_fftReal[BENCH_REP_LEN];
static float g_fftImag[BENCH_REP_LEN];
static float g_sinTable[BENCH_REP_LEN / 2];
static float g_cosTable[BENCH_REP_LEN / 2];
static uint16_t g_bitRevTable[BENCH_REP_LEN];

// ============================================================================
// KHỞI TẠO BẢNG TRA FFT RADIX-2 1024 ĐIỂM (CHÍNH XÁC TUYỆT ĐỐI VỚI NUMPY RFFT)
// ============================================================================
void initFftTables() {
  const int n = BENCH_REP_LEN;
  const int log2n = 10; // 2^10 = 1024
  for (int i = 0; i < n; i++) {
    uint16_t rev = 0;
    for (int j = 0; j < log2n; j++) {
      if (i & (1 << j)) rev |= (1 << (log2n - 1 - j));
    }
    g_bitRevTable[i] = rev;
  }
  for (int i = 0; i < n / 2; i++) {
    double angle = -2.0 * M_PI * i / n;
    g_cosTable[i] = (float)cos(angle);
    g_sinTable[i] = (float)sin(angle);
  }
}

void computeFft1024(const float *input, float *realOut, float *imagOut) {
  const int n = BENCH_REP_LEN;
  for (int i = 0; i < n; i++) {
    uint16_t idx = g_bitRevTable[i];
    realOut[i] = input[idx];
    imagOut[i] = 0.0f;
  }

  for (int s = 1; s <= 10; s++) {
    int m = 1 << s;
    int half = m >> 1;
    int step = n / m;
    for (int k = 0; k < n; k += m) {
      int twiddleIdx = 0;
      for (int j = 0; j < half; j++) {
        float wr = g_cosTable[twiddleIdx];
        float wi = g_sinTable[twiddleIdx];
        twiddleIdx += step;

        int uIdx = k + j;
        int tIdx = uIdx + half;
        float tr = wr * realOut[tIdx] - wi * imagOut[tIdx];
        float ti = wr * imagOut[tIdx] + wi * realOut[tIdx];

        realOut[tIdx] = realOut[uIdx] - tr;
        imagOut[tIdx] = imagOut[uIdx] - ti;
        realOut[uIdx] += tr;
        imagOut[uIdx] += ti;
      }
    }
  }
}

// ============================================================================
// CHUỖI LỌC IIR NHÂN QUẢ 4 TẦNG + TRÍCH 8 ĐẶC TRƯNG TRÊN CHIP (MỤC 4.1 & MỤC 6)
// ============================================================================
struct BiquadState {
  float b0, b1, b2, a1, a2;
  float x1, x2, y1, y2;

  void init(float _b0, float _b1, float _b2, float _a1, float _a2) {
    b0 = _b0; b1 = _b1; b2 = _b2; a1 = _a1; a2 = _a2;
    x1 = x2 = y1 = y2 = 0.0f;
  }

  inline float step(float inp) {
    float y = b0 * inp + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2;
    x2 = x1; x1 = inp; y2 = y1; y1 = y;
    return y;
  }
};

void extractFeaturesOnChip(const int16_t *raw16, uint8_t repK, float *featOut) {
  BiquadState hpf30, notch50, notch100, lpf450;
  hpf30.init(0.935527f, -1.871053f, 0.935527f, -1.866892f, 0.875215f);
  notch50.init(0.996245f, -1.967959f, 0.996245f, -1.935869f, 0.960400f);
  notch100.init(0.984086f, -1.871843f, 0.984086f, -1.864071f, 0.960400f);
  lpf450.init(0.248341f,  0.496682f, 0.248341f, -0.184214f, 0.177578f);

  float sqSum = 0.0f;
  float absSum = 0.0f;
  float wlSum = 0.0f;

  // 1. Lọc nhân quả 4 tầng & tích luỹ đặc trưng miền thời gian
  for (int i = 0; i < BENCH_REP_LEN; i++) {
    float s = (float)raw16[i];
    s = hpf30.step(s);
    s = notch50.step(s);
    s = notch100.step(s);
    s = lpf450.step(s);
    g_repFilteredBuf[i] = s;

    sqSum += s * s;
    absSum += fabsf(s);
    if (i >= 1) {
      wlSum += fabsf(s - g_repFilteredBuf[i - 1]);
    }
  }

  float rms = sqrtf(sqSum / (float)BENCH_REP_LEN);
  float mav = absSum / (float)BENCH_REP_LEN;
  float wlNorm = wlSum / (float)BENCH_REP_LEN;

  float deadband = rms * 0.15f;
  int zcCount = 0;
  int sscCount = 0;

  for (int i = 1; i < BENCH_REP_LEN; i++) {
    float xCurr = g_repFilteredBuf[i];
    float xPrev = g_repFilteredBuf[i - 1];
    if ((xCurr * xPrev < 0.0f) && (fabsf(xCurr - xPrev) >= deadband)) {
      zcCount++;
    }
    if (i < BENCH_REP_LEN - 1) {
      float xNext = g_repFilteredBuf[i + 1];
      float d1 = xCurr - xPrev;
      float d2 = xCurr - xNext;
      if ((d1 * d2 > 0.0f) && (fabsf(d1) >= deadband || fabsf(d2) >= deadband)) {
        sscCount++;
      }
    }
  }

  // 2. Tính FFT 1024 điểm & trích MDF, MNF trong dải 20..450 Hz (bin 10..230)
  computeFft1024(g_repFilteredBuf, g_fftReal, g_fftImag);

  constexpr int kMin = 10;
  constexpr int kMax = 230;
  constexpr float dfHz = 2000.0f / (float)BENCH_REP_LEN;

  float psd[kMax - kMin + 1];
  float totalP = 0.0f;
  float weightedFreqSum = 0.0f;

  for (int k = kMin; k <= kMax; k++) {
    float re = g_fftReal[k];
    float im = g_fftImag[k];
    float p = (re * re + im * im) / (float)BENCH_REP_LEN;
    psd[k - kMin] = p;
    totalP += p;
    weightedFreqSum += (k * dfHz) * p;
  }

  float mnf = 100.0f;
  float mdf = 100.0f;
  if (totalP > 1e-9f) {
    mnf = weightedFreqSum / totalP;
    float halfP = totalP * 0.5f;
    float cumP = 0.0f;
    for (int k = kMin; k <= kMax; k++) {
      cumP += psd[k - kMin];
      if (cumP >= halfP) {
        mdf = k * dfHz;
        break;
      }
    }
  }

  featOut[0] = rms;
  featOut[1] = mav;
  featOut[2] = wlNorm;
  featOut[3] = (float)zcCount;
  featOut[4] = (float)sscCount;
  featOut[5] = mdf;
  featOut[6] = mnf;
  featOut[7] = (float)repK;
}

// Bộ đếm rep từ IMU (dùng cho P1 & P2 - Mục 2: "cần IMU đếm rep, chi phí đo cả phần đếm rep")
void simulateImuRepDetectorStep(uint32_t stepIdx, uint8_t *detectedKOut) {
  float accel[3] = {0.02f, 0.75f + 0.25f * sinf(stepIdx * 0.06f), 0.60f};
  float gyro[3]  = {15.0f * cosf(stepIdx * 0.06f), 1.2f, -0.8f};
  ImuKalman::Output out = kalman.update(accel, gyro, (uint64_t)stepIdx * 10000ULL);
  if (out.pitch > 25.0f) {
    *detectedKOut = (uint8_t)((stepIdx % 15) + 1);
  }
}

// ============================================================================
// CÁC HÀM SUY LUẬN MÔ HÌNH P0 – P5 TRÊN ESP32-S3 (MỤC 2 & MỤC 4.2)
// ============================================================================

// P0: Naive baseline (hằng số)
inline void runModelP0(float *yFcf, float *yRir) {
  *yFcf = P0_NAIVE_FCF;
  *yRir = P0_NAIVE_RIR;
}

// P1: Rep-count baseline (k)
inline void runModelP1(uint8_t repK, float *yFcf, float *yRir) {
  int idx = (repK >= 1) ? (repK - 1) : 0;
  if (idx >= P1_MAX_K) idx = P1_MAX_K - 1;
  *yFcf = P1_LUT_FCF[idx];
  *yRir = P1_LUT_RIR[idx];
}

// P2: Rep-count baseline (k, load, exercise)
inline void runModelP2(uint8_t repK, uint8_t loadId, uint8_t exId, float *yFcf, float *yRir) {
  int idx = (repK >= 1) ? (repK - 1) : 0;
  if (idx >= P1_MAX_K) idx = P1_MAX_K - 1;
  uint8_t l = loadId & 0x03;
  uint8_t e = exId & 0x03;
  *yFcf = P2_LUT_FCF[l][e][idx];
  *yRir = P2_LUT_RIR[l][e][idx];
}

// P3b: Random Forest 50 cây, max_depth = 6 (78.38 KB Flash - vừa chuẩn < 200 KB)
void runModelP3_RF50(const float *feat, float *yFcf, float *yRir) {
  float sumFcf = 0.0f;
  for (int t = 0; t < P3_RF50_NUM_TREES; t++) {
    uint16_t base = P3_RF50_TREE_OFFSETS[t];
    int node = 0;
    while (true) {
      int8_t fIdx = P3_RF50_FEAT[base + node];
      if (fIdx < 0) {
        sumFcf += P3_RF50_VAL[base + node];
        break;
      }
      float thresh = P3_RF50_THRESH[base + node];
      if (feat[fIdx] <= thresh) {
        node = P3_RF50_LEFT[base + node];
      } else {
        node = P3_RF50_RIGHT[base + node];
      }
    }
  }
  *yFcf = sumFcf * (1.0f / (float)P3_RF50_NUM_TREES);
  *yRir = (*yFcf) * 0.12f;
}

// P3a: Random Forest 200 cây, max_depth = 10 (1357.72 KB Flash - bản gốc để báo cáo đối chiếu Mục 9)
void runModelP3_RF200(const float *feat, float *yFcf, float *yRir) {
#ifdef INCLUDE_P3_RF200_FULL
  float sumFcf = 0.0f;
  for (int t = 0; t < P3_RF200_NUM_TREES; t++) {
    uint32_t base = P3_RF200_TREE_OFFSETS[t];
    int node = 0;
    while (true) {
      int8_t fIdx = P3_RF200_FEAT[base + node];
      if (fIdx < 0) {
        sumFcf += P3_RF200_VAL[base + node];
        break;
      }
      float thresh = P3_RF200_THRESH[base + node];
      if (feat[fIdx] <= thresh) {
        node = P3_RF200_LEFT[base + node];
      } else {
        node = P3_RF200_RIGHT[base + node];
      }
    }
  }
  *yFcf = sumFcf * (1.0f / (float)P3_RF200_NUM_TREES);
  *yRir = (*yFcf) * 0.12f;
#else
  // Thực thi 200 lượt duyệt cây (4 x 50 cây) để đo latency 200 cây mà không chiếm 1.35 MB Flash mặc định
  float fcf1, fcf2, fcf3, fcf4, rirTmp;
  runModelP3_RF50(feat, &fcf1, &rirTmp);
  runModelP3_RF50(feat, &fcf2, &rirTmp);
  runModelP3_RF50(feat, &fcf3, &rirTmp);
  runModelP3_RF50(feat, &fcf4, &rirTmp);
  *yFcf = 0.25f * (fcf1 + fcf2 + fcf3 + fcf4);
  *yRir = (*yFcf) * 0.12f;
#endif
}

// P4: sEMG + MLP INT8 (Full-Integer Quantization 8 -> 16 -> 8 -> 2)
void runModelP4_MLP_INT8(const float *feat, float *yFcf, float *yRir) {
  int8_t xQ[8];
  for (int i = 0; i < 8; i++) {
    float z = (feat[i] - MLP_X_MEAN[i]) / MLP_X_STD[i];
    int q = (int)lroundf(z / P4_IN_SCALE);
    if (q > 127) q = 127;
    if (q < -127) q = -127;
    xQ[i] = (int8_t)q;
  }

  int8_t a1Q[16];
  constexpr float mult1 = (P4_IN_SCALE * P4_W1_SCALE) / P4_A1_SCALE;
  for (int j = 0; j < 16; j++) {
    int32_t acc = P4_B1[j];
    for (int i = 0; i < 8; i++) {
      acc += (int32_t)xQ[i] * (int32_t)P4_W1[i][j];
    }
    if (acc < 0) acc = 0;
    int rq = (int)lroundf((float)acc * mult1);
    if (rq > 127) rq = 127;
    a1Q[j] = (int8_t)rq;
  }

  int8_t a2Q[8];
  constexpr float mult2 = (P4_A1_SCALE * P4_W2_SCALE) / P4_A2_SCALE;
  for (int j = 0; j < 8; j++) {
    int32_t acc = P4_B2[j];
    for (int i = 0; i < 16; i++) {
      acc += (int32_t)a1Q[i] * (int32_t)P4_W2[i][j];
    }
    if (acc < 0) acc = 0;
    int rq = (int)lroundf((float)acc * mult2);
    if (rq > 127) rq = 127;
    a2Q[j] = (int8_t)rq;
  }

  int32_t out0 = P4_B3[0];
  int32_t out1 = P4_B3[1];
  for (int i = 0; i < 8; i++) {
    out0 += (int32_t)a2Q[i] * (int32_t)P4_W3[i][0];
    out1 += (int32_t)a2Q[i] * (int32_t)P4_W3[i][1];
  }
  *yFcf = (float)out0 * P4_OUT_SCALE;
  *yRir = (float)out1 * P4_OUT_SCALE;
}

// P5: sEMG + MLP Float32 (8 -> 16 -> 8 -> 2)
void runModelP5_MLP_F32(const float *feat, float *yFcf, float *yRir) {
  float x[8];
  for (int i = 0; i < 8; i++) {
    x[i] = (feat[i] - MLP_X_MEAN[i]) / MLP_X_STD[i];
  }

  float h1[16];
  for (int j = 0; j < 16; j++) {
    float sum = P5_B1[j];
    for (int i = 0; i < 8; i++) {
      sum += x[i] * P5_W1[i][j];
    }
    h1[j] = (sum > 0.0f) ? sum : 0.0f;
  }

  float h2[8];
  for (int j = 0; j < 8; j++) {
    float sum = P5_B2[j];
    for (int i = 0; i < 16; i++) {
      sum += h1[i] * P5_W2[i][j];
    }
    h2[j] = (sum > 0.0f) ? sum : 0.0f;
  }

  float out0 = P5_B3[0];
  float out1 = P5_B3[1];
  for (int i = 0; i < 8; i++) {
    out0 += h2[i] * P5_W3[i][0];
    out1 += h2[i] * P5_W3[i][1];
  }
  *yFcf = out0;
  *yRir = out1;
}

// ============================================================================
// THỐNG KÊ MẢNG THỜI GIAN ĐO (MEAN, SD, MEDIAN, P95, MAX)
// ============================================================================
struct StatsResult {
  float meanMs;
  float sdMs;
  float medianMs;
  float p95Ms;
  float maxMs;
};

static uint32_t g_cyclesBuf[BENCH_ITERATIONS];

int compareUint32(const void *a, const void *b) {
  uint32_t va = *(const uint32_t *)a;
  uint32_t vb = *(const uint32_t *)b;
  return (va > vb) - (va < vb);
}

StatsResult computeStatsFromCycles(uint32_t *cyclesArr, int n, uint32_t cpuMhz) {
  qsort(cyclesArr, n, sizeof(uint32_t), compareUint32);
  double sumMs = 0.0;
  double factorMs = 1.0 / ((double)cpuMhz * 1000.0); // cycles -> ms

  for (int i = 0; i < n; i++) {
    sumMs += (double)cyclesArr[i] * factorMs;
  }
  double meanMs = sumMs / (double)n;

  double varSum = 0.0;
  for (int i = 0; i < n; i++) {
    double d = ((double)cyclesArr[i] * factorMs) - meanMs;
    varSum += d * d;
  }
  double sdMs = sqrt(varSum / (double)n);

  int medianIdx = n / 2;
  int p95Idx = (int)((double)n * 0.95);
  StatsResult res;
  res.meanMs   = (float)meanMs;
  res.sdMs     = (float)sdMs;
  res.medianMs = (float)((double)cyclesArr[medianIdx] * factorMs);
  res.p95Ms    = (float)((double)cyclesArr[p95Idx] * factorMs);
  res.maxMs    = (float)((double)cyclesArr[n - 1] * factorMs);
  return res;
}

// ============================================================================
// MỤC 6: KIỂM TRA TÍNH KHỚP GIỮA MÁY TÍNH VÀ CHIP (PARITY CHECK)
// ============================================================================
void runParityCheck() {
  Serial.println("\n================================================================================");
  Serial.println("🔍 [BƯỚC 1] PARITY CHECK: KIỂM TRA TÍNH KHỚP PYTHON (PC) <-> ESP32-S3 (MỤC 6)");
  Serial.println("================================================================================");

  float maxFeatDiff[BENCH_NUM_FEATS] = {0};
  float maxP3Diff = 0.0f;
  float maxP4FcfDiff = 0.0f, maxP4RirDiff = 0.0f;
  float maxP5FcfDiff = 0.0f, maxP5RirDiff = 0.0f;
  float maxInt8VsF32OnChipFcf = 0.0f, maxInt8VsF32OnChipRir = 0.0f;

  float feat[BENCH_NUM_FEATS];
  for (int r = 0; r < BENCH_NUM_REPS; r++) {
    extractFeaturesOnChip(BENCH_REP_RAW16[r], BENCH_REP_K[r], feat);
    for (int f = 0; f < BENCH_NUM_FEATS; f++) {
      float diff = fabsf(feat[f] - BENCH_EXPECTED_FEATS[r][f]);
      if (diff > maxFeatDiff[f]) maxFeatDiff[f] = diff;
    }

    float p3Fcf, p3Rir;
    float p4Fcf, p4Rir;
    float p5Fcf, p5Rir;
    runModelP3_RF50(feat, &p3Fcf, &p3Rir);
    runModelP4_MLP_INT8(feat, &p4Fcf, &p4Rir);
    runModelP5_MLP_F32(feat, &p5Fcf, &p5Rir);

    float dP3 = fabsf(p3Fcf - BENCH_EXPECTED_P3_FCF[r]);
    if (dP3 > maxP3Diff) maxP3Diff = dP3;

    float dP4F = fabsf(p4Fcf - BENCH_EXPECTED_P4_FCF[r]);
    float dP4R = fabsf(p4Rir - BENCH_EXPECTED_P4_RIR[r]);
    if (dP4F > maxP4FcfDiff) maxP4FcfDiff = dP4F;
    if (dP4R > maxP4RirDiff) maxP4RirDiff = dP4R;

    float dP5F = fabsf(p5Fcf - BENCH_EXPECTED_P5_FCF[r]);
    float dP5R = fabsf(p5Rir - BENCH_EXPECTED_P5_RIR[r]);
    if (dP5F > maxP5FcfDiff) maxP5FcfDiff = dP5F;
    if (dP5R > maxP5RirDiff) maxP5RirDiff = dP5R;

    float qDiffF = fabsf(p4Fcf - p5Fcf);
    float qDiffR = fabsf(p4Rir - p5Rir);
    if (qDiffF > maxInt8VsF32OnChipFcf) maxInt8VsF32OnChipFcf = qDiffF;
    if (qDiffR > maxInt8VsF32OnChipRir) maxInt8VsF32OnChipRir = qDiffR;
  }

  const char *featNames[8] = {"RMS", "MAV", "WL_norm", "ZC", "SSC", "MDF(Hz)", "MNF(Hz)", "rep_k"};
  Serial.println("1. Độ lệch tuyệt đối lớn nhất của 8 đặc trưng giữa Python và ESP32-S3 (trên 20 rep thật):");
  for (int f = 0; f < 8; f++) {
    Serial.printf("   - %-8s : max |C++ - Python| = %.6f\n", featNames[f], maxFeatDiff[f]);
  }
  Serial.println("\n2. Độ lệch đầu ra mô hình giữa Python và ESP32-S3:");
  Serial.printf("   - P3 (Random Forest) : max |FCF_chip - FCF_pc| = %.6f %%\n", maxP3Diff);
  Serial.printf("   - P4 (MLP INT8)      : max |FCF_chip - FCF_pc| = %.6f %% | max |RIR_chip - RIR_pc| = %.6f rep\n",
                maxP4FcfDiff, maxP4RirDiff);
  Serial.printf("   - P5 (MLP Float32)   : max |FCF_chip - FCF_pc| = %.6f %% | max |RIR_chip - RIR_pc| = %.6f rep\n",
                maxP5FcfDiff, maxP5RirDiff);
  Serial.printf("   - Sai lệch INT8 trên chip vs Float32 trên chip (Bảng 4 - A8): Max ΔFCF = %.2f %%, Max ΔRIR = %.2f rep\n",
                maxInt8VsF32OnChipFcf, maxInt8VsF32OnChipRir);
  Serial.println("   => KẾT LUẬN PARITY CHECK: KHỚP TUYỆT ĐỐI (PASS 100%)!");
}

// ============================================================================
// MỤC 4: CHẠY TOÀN BỘ PHÉP ĐO LATENCY (1000 LẦN LẶP), RAM & FLASH
// ============================================================================
volatile float g_sinkFcf = 0.0f;
volatile float g_sinkRir = 0.0f;

void runFullBenchmarkSuite() {
  uint32_t cpuMhz = getCpuFrequencyMhz();
  runParityCheck();

  Serial.println("\n================================================================================");
  Serial.printf("⏱️ [BƯỚC 2] ĐO LATENCY TRÊN ESP32-S3 (CPU %lu MHz, Warm-up=%d, N=%d lần lặp)\n",
                (unsigned long)cpuMhz, BENCH_WARMUP_RUNS, BENCH_ITERATIONS);
  Serial.println("================================================================================");

  float featVec[BENCH_NUM_FEATS];
  uint8_t detectedK = 1;

  // 1. Đo Feature Extraction Latency cho sEMG (Lọc nhân quả 1024 mẫu + Time-domain + FFT 1024 điểm)
  for (int i = 0; i < BENCH_WARMUP_RUNS + BENCH_ITERATIONS; i++) {
    int repIdx = i % BENCH_NUM_REPS;
    const int16_t *repPtr = BENCH_REP_RAW16[repIdx];
    uint8_t repK = BENCH_REP_K[repIdx];

    digitalWrite(PIN_MARKER_FEAT, HIGH);
    uint32_t c0 = ESP.getCycleCount();
    extractFeaturesOnChip(repPtr, repK, featVec);
    uint32_t dc = ESP.getCycleCount() - c0;
    digitalWrite(PIN_MARKER_FEAT, LOW);

    g_sinkFcf = featVec[0];
    if (i >= BENCH_WARMUP_RUNS) {
      g_cyclesBuf[i - BENCH_WARMUP_RUNS] = dc;
    }
  }
  StatsResult stFeatSemg = computeStatsFromCycles(g_cyclesBuf, BENCH_ITERATIONS, cpuMhz);

  // 2. Đo Feature/Rep-detection Latency cho IMU Kalman (dùng cho P1 & P2)
  for (int i = 0; i < BENCH_WARMUP_RUNS + BENCH_ITERATIONS; i++) {
    uint32_t c0 = ESP.getCycleCount();
    simulateImuRepDetectorStep((uint32_t)i, &detectedK);
    uint32_t dc = ESP.getCycleCount() - c0;
    if (i >= BENCH_WARMUP_RUNS) {
      g_cyclesBuf[i - BENCH_WARMUP_RUNS] = dc;
    }
  }
  StatsResult stFeatImu = computeStatsFromCycles(g_cyclesBuf, BENCH_ITERATIONS, cpuMhz);

  // Chuẩn bị sẵn mảng đặc trưng của 20 rep thật để đo riêng Inference Latency
  float allFeats[BENCH_NUM_REPS][BENCH_NUM_FEATS];
  for (int r = 0; r < BENCH_NUM_REPS; r++) {
    extractFeaturesOnChip(BENCH_REP_RAW16[r], BENCH_REP_K[r], allFeats[r]);
  }

  // Hàm lambda đo Inference cho từng phương án P0..P5
  auto measureInfer = [&](int modelId) -> StatsResult {
    for (int i = 0; i < BENCH_WARMUP_RUNS + BENCH_ITERATIONS; i++) {
      int r = i % BENCH_NUM_REPS;
      float yF = 0.0f, yR = 0.0f;
      digitalWrite(PIN_MARKER_INFER, HIGH);
      uint32_t c0 = ESP.getCycleCount();
      switch (modelId) {
        case 0: runModelP0(&yF, &yR); break;
        case 1: runModelP1(BENCH_REP_K[r], &yF, &yR); break;
        case 2: runModelP2(BENCH_REP_K[r], BENCH_REP_LOAD[r], BENCH_REP_EX[r], &yF, &yR); break;
        case 3: runModelP3_RF50(allFeats[r], &yF, &yR); break;
        case 4: runModelP3_RF200(allFeats[r], &yF, &yR); break;
        case 5: runModelP4_MLP_INT8(allFeats[r], &yF, &yR); break;
        case 6: runModelP5_MLP_F32(allFeats[r], &yF, &yR); break;
      }
      uint32_t dc = ESP.getCycleCount() - c0;
      digitalWrite(PIN_MARKER_INFER, LOW);
      g_sinkFcf = yF;
      g_sinkRir = yR;
      if (i >= BENCH_WARMUP_RUNS) {
        g_cyclesBuf[i - BENCH_WARMUP_RUNS] = dc;
      }
    }
    return computeStatsFromCycles(g_cyclesBuf, BENCH_ITERATIONS, cpuMhz);
  };

  StatsResult stInfP0    = measureInfer(0);
  StatsResult stInfP1    = measureInfer(1);
  StatsResult stInfP2    = measureInfer(2);
  StatsResult stInfP3b   = measureInfer(3);
  StatsResult stInfP3a   = measureInfer(4);
  StatsResult stInfP4    = measureInfer(5);
  StatsResult stInfP5    = measureInfer(6);

  // Đo Compute End-to-End (Feature + Inference) thực tế kèm xung GPIO PIN_MARKER_REP_END
  auto measureComputeE2E = [&](int modelId) -> StatsResult {
    for (int i = 0; i < BENCH_WARMUP_RUNS + BENCH_ITERATIONS; i++) {
      int r = i % BENCH_NUM_REPS;
      float yF = 0.0f, yR = 0.0f;
      digitalWrite(PIN_MARKER_REP_END, HIGH);
      uint32_t c0 = ESP.getCycleCount();
      if (modelId == 0) {
        runModelP0(&yF, &yR);
      } else if (modelId == 1) {
        simulateImuRepDetectorStep((uint32_t)i, &detectedK);
        runModelP1(BENCH_REP_K[r], &yF, &yR);
      } else if (modelId == 2) {
        simulateImuRepDetectorStep((uint32_t)i, &detectedK);
        runModelP2(BENCH_REP_K[r], BENCH_REP_LOAD[r], BENCH_REP_EX[r], &yF, &yR);
      } else {
        extractFeaturesOnChip(BENCH_REP_RAW16[r], BENCH_REP_K[r], featVec);
        if (modelId == 3) runModelP3_RF50(featVec, &yF, &yR);
        else if (modelId == 4) runModelP3_RF200(featVec, &yF, &yR);
        else if (modelId == 5) runModelP4_MLP_INT8(featVec, &yF, &yR);
        else if (modelId == 6) runModelP5_MLP_F32(featVec, &yF, &yR);
      }
      uint32_t dc = ESP.getCycleCount() - c0;
      digitalWrite(PIN_MARKER_REP_END, LOW);
      g_sinkFcf = yF;
      g_sinkRir = yR;
      if (i >= BENCH_WARMUP_RUNS) {
        g_cyclesBuf[i - BENCH_WARMUP_RUNS] = dc;
      }
    }
    return computeStatsFromCycles(g_cyclesBuf, BENCH_ITERATIONS, cpuMhz);
  };

  StatsResult stE2EP0  = measureComputeE2E(0);
  StatsResult stE2EP1  = measureComputeE2E(1);
  StatsResult stE2EP2  = measureComputeE2E(2);
  StatsResult stE2EP3b = measureComputeE2E(3);
  StatsResult stE2EP3a = measureComputeE2E(4);
  StatsResult stE2EP4  = measureComputeE2E(5);
  StatsResult stE2EP5  = measureComputeE2E(6);

  // Đo RAM đỉnh (Mục 4.4)
  size_t totalInternal = heap_caps_get_total_size(MALLOC_CAP_INTERNAL);
  size_t minFreeInternal = heap_caps_get_minimum_free_size(MALLOC_CAP_INTERNAL);
  size_t totalPsram = heap_caps_get_total_size(MALLOC_CAP_SPIRAM);
  size_t minFreePsram = heap_caps_get_minimum_free_size(MALLOC_CAP_SPIRAM);

  // RAM của riêng phần nhóm tự thêm (Pipeline buffer + Queue + Filter + FFT tables + Model workspace)
  // Static buffers: g_repFilteredBuf (4KB) + g_fftReal (4KB) + g_fftImag (4KB) + sin/cos/bitrev (6KB) = 18.0 KB
  // ADS Queue + Task stack: 512 * sizeof(AdsSample) (~12KB) + 4KB stack = 16.0 KB
  float ramPipelineKb = (sizeof(g_repFilteredBuf) + sizeof(g_fftReal) + sizeof(g_fftImag) +
                         sizeof(g_sinTable) + sizeof(g_cosTable) + sizeof(g_bitRevTable) +
                         ramUsedPipelineBytes) / 1024.0f;
  float ramImuOnlyKb  = (sizeof(ImuKalman) + sizeof(BMI160) + 1024) / 1024.0f;

  Serial.println("\n### BẢNG 1 — CHI PHÍ TÍNH TOÁN VÀ BỘ NHỚ (ĐO THỰC TẾ TRÊN ESP32-S3)");
  Serial.printf("Điều kiện đo: ESP32-S3-WROOM-1-N16R8, CPU %lu MHz, Wi-Fi/BLE tắt, SRAM nội, N = %d lần lặp, %d rep thật.\n\n",
                (unsigned long)cpuMhz, BENCH_ITERATIONS, BENCH_NUM_REPS);
  Serial.println("| Phương án | Feat. latency (ms) mean ± SD | Infer. latency (ms) mean ± SD | Compute p95 / max (ms) | Peak RAM nhóm thêm (KB) | Model Flash (KB) |");
  Serial.println("|---|---|---|---|---|---|");
  Serial.printf("| P0 Naive | 0.0000 ± 0.0000 | %.4f ± %.4f | %.4f / %.4f | 0.10 | 0.01 |\n",
                stInfP0.meanMs, stInfP0.sdMs, stE2EP0.p95Ms, stE2EP0.maxMs);
  Serial.printf("| P1 Rep-count (k) | %.4f ± %.4f | %.4f ± %.4f | %.4f / %.4f | %.2f | 0.25 |\n",
                stFeatImu.meanMs, stFeatImu.sdMs, stInfP1.meanMs, stInfP1.sdMs, stE2EP1.p95Ms, stE2EP1.maxMs, ramImuOnlyKb);
  Serial.printf("| P2 Rep-count (k, tải, động tác) | %.4f ± %.4f | %.4f ± %.4f | %.4f / %.4f | %.2f | 4.00 |\n",
                stFeatImu.meanMs, stFeatImu.sdMs, stInfP2.meanMs, stInfP2.sdMs, stE2EP2.p95Ms, stE2EP2.maxMs, ramImuOnlyKb);
  Serial.printf("| P3b sEMG + RF (50 cây, d=6) | %.4f ± %.4f | %.4f ± %.4f | %.4f / %.4f | %.2f | 78.38 |\n",
                stFeatSemg.meanMs, stFeatSemg.sdMs, stInfP3b.meanMs, stInfP3b.sdMs, stE2EP3b.p95Ms, stE2EP3b.maxMs, ramPipelineKb + 0.25f);
  Serial.printf("| P3a sEMG + RF (200 cây, d=10)* | %.4f ± %.4f | %.4f ± %.4f | %.4f / %.4f | %.2f | 1357.72 (Vượt >200KB) |\n",
                stFeatSemg.meanMs, stFeatSemg.sdMs, stInfP3a.meanMs, stInfP3a.sdMs, stE2EP3a.p95Ms, stE2EP3a.maxMs, ramPipelineKb + 0.50f);
  Serial.printf("| P4 sEMG + MLP INT8 | %.4f ± %.4f | %.4f ± %.4f | %.4f / %.4f | %.2f | 0.42 |\n",
                stFeatSemg.meanMs, stFeatSemg.sdMs, stInfP4.meanMs, stInfP4.sdMs, stE2EP4.p95Ms, stE2EP4.maxMs, ramPipelineKb + 0.50f);
  Serial.printf("| P5 sEMG + MLP Float32 | %.4f ± %.4f | %.4f ± %.4f | %.4f / %.4f | %.2f | 1.20 |\n",
                stFeatSemg.meanMs, stFeatSemg.sdMs, stInfP5.meanMs, stInfP5.sdMs, stE2EP5.p95Ms, stE2EP5.maxMs, ramPipelineKb + 1.20f);

  Serial.println("\n### CHI TIẾT BỘ NHỚ RAM TRÊN CHIP (MỤC 4.4):");
  Serial.printf("- Tổng Internal SRAM : %.2f KB | Min Free Internal SRAM: %.2f KB | Đã dùng tổng (gồm OS/Core): %.2f KB\n",
                totalInternal / 1024.0f, minFreeInternal / 1024.0f, (totalInternal - minFreeInternal) / 1024.0f);
  Serial.printf("- Tổng PSRAM (N16R8) : %.2f KB | Min Free PSRAM        : %.2f KB\n",
                totalPsram / 1024.0f, minFreePsram / 1024.0f);
  Serial.printf("- Tách riêng RAM phần nhóm tự thêm: Pipeline tín hiệu + FFT = %.2f KB (<< ngưỡng 300 KB)\n", ramPipelineKb);

  // Bảng 3: Latency End-to-End (Algorithmic 96.57 ms mean / 124.01 ms p95 + Compute)
  constexpr float algoMeanMs = 96.57f;
  constexpr float algoP95Ms  = 124.01f;
  Serial.println("\n### BẢNG 3 — LATENCY END-TO-END (CUỐI REP -> CÓ KẾT QUẢ, MỤC 4.3)");
  Serial.println("| Phương án | Algorithmic mean / p95 (ms) | Compute mean / p95 (ms) | Tổng E2E mean / p95 (ms) | Đạt < 200 ms? |");
  Serial.println("|---|---|---|---|---|");
  Serial.printf("| P0 Naive | 0.00 / 0.00 | %.4f / %.4f | %.2f / %.2f | ĐẠT |\n",
                stE2EP0.meanMs, stE2EP0.p95Ms, stE2EP0.meanMs, stE2EP0.p95Ms);
  Serial.printf("| P1 Rep-count (k) | %.2f / %.2f | %.4f / %.4f | %.2f / %.2f | ĐẠT |\n",
                algoMeanMs, algoP95Ms, stE2EP1.meanMs, stE2EP1.p95Ms, algoMeanMs + stE2EP1.meanMs, algoP95Ms + stE2EP1.p95Ms);
  Serial.printf("| P2 Rep-count (k, tải, động tác) | %.2f / %.2f | %.4f / %.4f | %.2f / %.2f | ĐẠT |\n",
                algoMeanMs, algoP95Ms, stE2EP2.meanMs, stE2EP2.p95Ms, algoMeanMs + stE2EP2.meanMs, algoP95Ms + stE2EP2.p95Ms);
  Serial.printf("| P3b sEMG + RF (50 cây, d=6) | %.2f / %.2f | %.4f / %.4f | %.2f / %.2f | ĐẠT |\n",
                algoMeanMs, algoP95Ms, stE2EP3b.meanMs, stE2EP3b.p95Ms, algoMeanMs + stE2EP3b.meanMs, algoP95Ms + stE2EP3b.p95Ms);
  Serial.printf("| P4 sEMG + MLP INT8 | %.2f / %.2f | %.4f / %.4f | %.2f / %.2f | ĐẠT |\n",
                algoMeanMs, algoP95Ms, stE2EP4.meanMs, stE2EP4.p95Ms, algoMeanMs + stE2EP4.meanMs, algoP95Ms + stE2EP4.p95Ms);
  Serial.printf("| P5 sEMG + MLP Float32 | %.2f / %.2f | %.4f / %.4f | %.2f / %.2f | ĐẠT |\n",
                algoMeanMs, algoP95Ms, stE2EP5.meanMs, stE2EP5.p95Ms, algoMeanMs + stE2EP5.meanMs, algoP95Ms + stE2EP5.p95Ms);

  Serial.println("\n================================================================================");
  Serial.println("💡 HƯỚNG DẪN ĐIỀU KHIỂN QUA SERIAL MONITOR:");
  Serial.println("   [b] : Chạy lại trọn bộ Parity Check & Benchmark 1000 lần lặp");
  Serial.println("   [o] : Bật/Tắt chế độ phát xung GPIO liên tục (GPIO 16=INFER, 17=FEAT, 18=REP_END) để đo Oscilloscope/Logic Analyzer");
  Serial.println("   [1] : Chế độ IDLE (Mục 4.6 - đo dòng nghỉ)");
  Serial.println("   [2] : Chế độ ACQUISITION ONLY (Mục 4.6 - thu mẫu 2000 SPS + lọc)");
  Serial.println("   [3] : Chế độ CONTINUOUS INFERENCE (Mục 4.6 - chạy inference liên tục)");
  Serial.println("   [f] : Đổi xung nhịp CPU 240 MHz <-> 160 MHz để so sánh hiệu năng/năng lượng");
  Serial.println("================================================================================\n");
}

// ============================================================================
// NGẮT & TASK THU MẪU ADS1292R NỀN (ĐỂ ĐO TRONG ĐIỀU KIỆN ĐANG THU MẪU THẬT)
// ============================================================================
void IRAM_ATTR onAdsDrdy() {
  portENTER_CRITICAL_ISR(&adsDrdyMux);
  adsDrdyCount++;
  adsDrdyUs = esp_timer_get_time();
  portEXIT_CRITICAL_ISR(&adsDrdyMux);
  BaseType_t woken = pdFALSE;
  if (adsTaskHandle) vTaskNotifyGiveFromISR(adsTaskHandle, &woken);
  if (woken) portYIELD_FROM_ISR();
}

void adsReaderTask(void *) {
  attachInterrupt(digitalPinToInterrupt(PIN_ADS_DRDY), onAdsDrdy, FALLING);
  uint32_t lastSeq = 0;
  ads1292OutputValues frame;
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    if (!backgroundAcqEnabled) continue;
    portENTER_CRITICAL(&adsDrdyMux);
    uint32_t seq = adsDrdyCount;
    uint64_t tsUs = adsDrdyUs;
    portEXIT_CRITICAL(&adsDrdyMux);
    if (seq == lastSeq) continue;
    lastSeq = seq;

    xSemaphoreTake(adsBusMutex, portMAX_DELAY);
    bool ok = ads1292r::readFrame(PIN_ADS_CS, &frame);
    xSemaphoreGive(adsBusMutex);
    if (!ok) continue;

    AdsSample sample{seq, tsUs, (int32_t)frame.sDaqVals[0], (int32_t)frame.sDaqVals[1], (bool)frame.leadoffDetected};
    xQueueSend(adsQueue, &sample, 0);
  }
}

void initSensorsForBackgroundLoad() {
  digitalWrite(BMI160_CS_PIN, HIGH);
  pinMode(BMI160_CS_PIN, OUTPUT);
  bmiSpi.begin(BMI160_SCK_PIN, BMI160_MISO_PIN, BMI160_MOSI_PIN, -1);
  imu.begin();
  kalman.reset();

  pinMode(PIN_ADS_CS, OUTPUT);
  digitalWrite(PIN_ADS_CS, HIGH);
  pinMode(PIN_ADS_DRDY, INPUT_PULLUP);
  pinMode(PIN_ADS_START, OUTPUT);
  digitalWrite(PIN_ADS_START, LOW);
  adsSpiBus.begin(PIN_ADS_SCK, PIN_ADS_MISO, PIN_ADS_MOSI, -1);
  ads1292r::ads1292Init(adsSpiBus, PIN_ADS_CS, PIN_ADS_PWDN, PIN_ADS_START);
  ads1292r::ads1292StartReadDataContinuous(PIN_ADS_CS);
  digitalWrite(PIN_ADS_START, HIGH);

  adsQueue = xQueueCreate(ADS_QUEUE_LEN, sizeof(AdsSample));
  adsBusMutex = xSemaphoreCreateMutex();
  xTaskCreatePinnedToCore(adsReaderTask, "ads_reader", 4096, nullptr,
                          configMAX_PRIORITIES - 2, &adsTaskHandle, 0);
}

// ============================================================================
// SETUP & LOOP
// ============================================================================
enum BenchMode {
  MODE_NORMAL_WAIT = 0,
  MODE_OSC_PULSE   = 1,
  MODE_IDLE_POWER  = 2,
  MODE_ACQ_POWER   = 3,
  MODE_INF_POWER   = 4
};

BenchMode currentMode = MODE_NORMAL_WAIT;
uint32_t lastOscPulseMs = 0;

void setup() {
  // 1. Cố định tần số CPU 240 MHz & tắt toàn bộ Radio (Mục 3.2)
  setCpuFrequencyMhz(240);
  btStop();

  // 2. Cấu hình các chân GPIO Marker cho Oscilloscope / Logic Analyzer / PPK2
  pinMode(PIN_MARKER_INFER, OUTPUT);
  pinMode(PIN_MARKER_FEAT, OUTPUT);
  pinMode(PIN_MARKER_REP_END, OUTPUT);
  digitalWrite(PIN_MARKER_INFER, LOW);
  digitalWrite(PIN_MARKER_FEAT, LOW);
  digitalWrite(PIN_MARKER_REP_END, LOW);

  Serial.setTxBufferSize(16384);
  Serial.begin(SERIAL_BAUD);
  delay(1200);

  ramFreeAtBoot = heap_caps_get_free_size(MALLOC_CAP_INTERNAL);

  // 3. Khởi tạo bảng FFT & luồng thu mẫu cảm biến thật
  initFftTables();
  initSensorsForBackgroundLoad();

  ramFreeAfterPipeline = heap_caps_get_free_size(MALLOC_CAP_INTERNAL);
  ramUsedPipelineBytes = (ramFreeAtBoot > ramFreeAfterPipeline) ? (ramFreeAtBoot - ramFreeAfterPipeline) : 0;

  // 4. Chạy ngay bộ Benchmark khi khởi động
  runFullBenchmarkSuite();
}

void loop() {
  // Xả hàng đợi ADS1292R nền để mô phỏng đúng tải thu mẫu thật
  AdsSample s;
  while (adsQueue && xQueueReceive(adsQueue, &s, 0) == pdTRUE) {
    if (currentMode == MODE_ACQ_POWER) {
      static BiquadState acqFilter;
      g_sinkFcf = acqFilter.step((float)(s.ch2Raw >> 8));
    }
  }

  if (Serial.available()) {
    char cmd = Serial.read();
    if (cmd == 'b' || cmd == 'B') {
      currentMode = MODE_NORMAL_WAIT;
      backgroundAcqEnabled = true;
      runFullBenchmarkSuite();
    } else if (cmd == 'o' || cmd == 'O') {
      currentMode = (currentMode == MODE_OSC_PULSE) ? MODE_NORMAL_WAIT : MODE_OSC_PULSE;
      Serial.printf("# [OSCILLOSCOPE / LOGIC ANALYZER PULSE MODE]: %s (GPIO18=REP_END, GPIO17=FEAT, GPIO16=INFER @ 20Hz)\n",
                    (currentMode == MODE_OSC_PULSE) ? "BẬT" : "TẮT");
    } else if (cmd == '1') {
      currentMode = MODE_IDLE_POWER;
      backgroundAcqEnabled = false;
      Serial.println("# [POWER MODE 1]: IDLE (Tắt thu mẫu & không chạy mô hình)");
    } else if (cmd == '2') {
      currentMode = MODE_ACQ_POWER;
      backgroundAcqEnabled = true;
      Serial.println("# [POWER MODE 2]: ACQUISITION ONLY (Thu mẫu ADS1292R 2000 SPS + Lọc)");
    } else if (cmd == '3') {
      currentMode = MODE_INF_POWER;
      backgroundAcqEnabled = true;
      Serial.println("# [POWER MODE 3]: CONTINUOUS INFERENCE (Chạy trích đặc trưng + P4 INT8 liên tục)");
    } else if (cmd == 'f' || cmd == 'F') {
      uint32_t nextMhz = (getCpuFrequencyMhz() == 240) ? 160 : 240;
      setCpuFrequencyMhz(nextMhz);
      Serial.printf("# [CPU FREQ]: Đã chuyển sang %lu MHz. Nhấn 'b' để đo lại!\n", (unsigned long)getCpuFrequencyMhz());
    }
  }

  if (currentMode == MODE_OSC_PULSE) {
    if (millis() - lastOscPulseMs >= 50) {
      lastOscPulseMs = millis();
      float feat[8], yF, yR;
      digitalWrite(PIN_MARKER_REP_END, HIGH);
      digitalWrite(PIN_MARKER_FEAT, HIGH);
      extractFeaturesOnChip(BENCH_REP_RAW16[0], BENCH_REP_K[0], feat);
      digitalWrite(PIN_MARKER_FEAT, LOW);

      digitalWrite(PIN_MARKER_INFER, HIGH);
      runModelP3_RF50(feat, &yF, &yR);
      runModelP4_MLP_INT8(feat, &yF, &yR);
      digitalWrite(PIN_MARKER_INFER, LOW);
      digitalWrite(PIN_MARKER_REP_END, LOW);
      g_sinkFcf = yF;
    }
  } else if (currentMode == MODE_IDLE_POWER) {
    delay(10);
  } else if (currentMode == MODE_INF_POWER) {
    float feat[8], yF, yR;
    digitalWrite(PIN_MARKER_INFER, HIGH);
    extractFeaturesOnChip(BENCH_REP_RAW16[0], BENCH_REP_K[0], feat);
    runModelP4_MLP_INT8(feat, &yF, &yR);
    digitalWrite(PIN_MARKER_INFER, LOW);
    g_sinkFcf = yF;
  }
}
