// E001 LED テープ（J5）の点灯テスト
//
// 書き込み: pio run -e led_test -t upload   →   pio device monitor（115200bps）
//
// 電源を入れると、次のテストを順にくり返す（1 つ 3 秒、ドットの移動は LED の数しだい）。
//   1. 先頭の 1 個だけ 赤 → 緑 → 青   … データが届くか、色の順番（GRB）が合っているか
//   2. 全部 赤 / 緑 / 青 / 白          … 全部の LED の 3 色が光るか（白は電流が多いので暗め）
//   3. 白いドットが先頭から末尾へ移動   … 途中で止まる所があれば、その手前の LED かはんだ付けが悪い
//   4. 虹が流れる                      … 最後の見た目の確認
//
// シリアルから送るキー:
//   n = 次のテスト   p = 今のテストで止める / 再開   1〜4 = そのテストへ
//   + / - = 明るさを上げる / 下げる   x = 消灯して 5V を切る（もう一度 x で再開）

#include <Arduino.h>
#include <FastLED.h>
#include <WiFi.h>

#include "config.h"

// テスト用の明るさと電流の上限（USB 給電でも D2 の 1A を超えないように控えめ）
constexpr uint8_t TEST_BRIGHTNESS = 64;   // 0〜255
constexpr uint32_t TEST_MAX_MA = 500;     // [mA]
constexpr uint32_t STEP_MS = 3000;        // テスト 1 つの長さ（ドット以外）
constexpr uint32_t DOT_MS = 150;          // ドットが 1 個進む時間

static CRGB leds[NUM_LEDS];
static uint8_t brightness = TEST_BRIGHTNESS;

enum Test { FIRST_RGB, ALL_COLORS, DOT, RAINBOW, NUM_TESTS };
static const char* const TEST_NAMES[] = {
  "1. first LED R/G/B", "2. all R/G/B/W", "3. moving dot", "4. rainbow",
};

static int test = FIRST_RGB;
static uint32_t testStart = 0;
static bool paused = false;
static bool outputOn = true;
static int lastSub = -1;  // シリアルに出した小さな段階（色やドットの位置）

static void set5V(bool on) {
  digitalWrite(PIN_EN_5V, on ? HIGH : LOW);
  if (on) delay(5);  // AP63205 のソフトスタート待ち
}

static uint32_t testLength(int t) {
  switch (t) {
    case FIRST_RGB:  return STEP_MS;          // 3 色 × 1 秒
    case ALL_COLORS: return STEP_MS * 4 / 3;  // 4 色 × 1 秒
    case DOT:        return (uint32_t)NUM_LEDS * DOT_MS;
    default:         return STEP_MS * 2;
  }
}

static void startTest(int t) {
  test = t;
  testStart = millis();
  lastSub = -1;
  FastLED.clear();
  Serial.printf("\n== %s%s\n", TEST_NAMES[test], paused ? " (paused)" : "");
}

// sub が変わったときだけシリアルに出す
static void report(int sub, const char* fmt, ...) {
  if (sub == lastSub) return;
  lastSub = sub;
  char buf[64];
  va_list ap;
  va_start(ap, fmt);
  vsnprintf(buf, sizeof(buf), fmt, ap);
  va_end(ap);
  Serial.println(buf);
}

static void drawTest(uint32_t t) {
  FastLED.clear();
  switch (test) {
    case FIRST_RGB: {
      static const CRGB c[] = {CRGB::Red, CRGB::Green, CRGB::Blue};
      static const char* const n[] = {"red", "green", "blue"};
      int i = (t / 1000) % 3;
      leds[0] = c[i];
      report(i, "  LED 1 = %s", n[i]);
      break;
    }
    case ALL_COLORS: {
      // 白は 3 色ぶん電流が流れるので 1/3 の明るさにする
      static const CRGB c[] = {CRGB::Red, CRGB::Green, CRGB::Blue, CRGB(85, 85, 85)};
      static const char* const n[] = {"red", "green", "blue", "white"};
      int i = (t / 1000) % 4;
      fill_solid(leds, NUM_LEDS, c[i]);
      report(i, "  all = %s", n[i]);
      break;
    }
    case DOT: {
      int i = (t / DOT_MS) % NUM_LEDS;
      leds[i] = CRGB::White;
      // 10 個ごと（と最後）に位置を出す
      if (i % 10 == 0 || i == NUM_LEDS - 1) report(i, "  dot at LED %d / %d", i + 1, NUM_LEDS);
      break;
    }
    default: {
      uint8_t delta = max(1, 256 / NUM_LEDS);
      fill_rainbow(leds, NUM_LEDS, (uint8_t)(t / 10), delta);
      break;
    }
  }
}

static void handleSerial() {
  while (Serial.available()) {
    int c = Serial.read();
    switch (c) {
      case 'n':
        startTest((test + 1) % NUM_TESTS);
        break;
      case 'p':
        paused = !paused;
        Serial.println(paused ? "paused" : "resumed");
        break;
      case '1': case '2': case '3': case '4':
        startTest(c - '1');
        break;
      case '+':
      case '-':
        brightness = (c == '+') ? qadd8(brightness, 16) : qsub8(brightness, 16);
        FastLED.setBrightness(brightness);
        Serial.printf("brightness %u / 255\n", brightness);
        break;
      case 'x':
        outputOn = !outputOn;
        if (outputOn) {
          set5V(true);
          startTest(test);
        } else {
          FastLED.clear(true);
          set5V(false);
          Serial.println("LED off, 5V off (x = on)");
        }
        break;
    }
  }
}

void setup() {
  pinMode(PIN_EN_5V, OUTPUT);
  digitalWrite(PIN_EN_5V, LOW);
  pinMode(PIN_AMP_SD, OUTPUT);  // アンプは使わないので切っておく
  digitalWrite(PIN_AMP_SD, LOW);
  pinMode(PIN_LED_DATA, OUTPUT);
  digitalWrite(PIN_LED_DATA, LOW);

  Serial.begin(115200);
  WiFi.mode(WIFI_OFF);
  btStop();

  FastLED.addLeds<WS2812B, PIN_LED_DATA, GRB>(leds, NUM_LEDS);
  FastLED.setBrightness(brightness);
  FastLED.setMaxPowerInVoltsAndMilliamps(5, TEST_MAX_MA);
  FastLED.clear();

  set5V(true);
  FastLED.show();  // まず全部消す（電源投入時に勝手に光っている LED を消す）

  Serial.println();
  Serial.println("E001 LED test");
  Serial.printf("LED %d, brightness %u / 255, max %u mA\n", NUM_LEDS, brightness, TEST_MAX_MA);
  Serial.println("keys: n = next, p = pause, 1-4 = test, +/- = brightness, x = off/on");
  startTest(FIRST_RGB);
}

void loop() {
  handleSerial();

  static uint32_t pausedAt = 0;
  uint32_t now = millis();
  if (paused) {
    if (pausedAt == 0) pausedAt = now;
    return;  // 今の表示のまま止める
  }
  if (pausedAt != 0) {  // 止めていた時間ぶん、テストの開始時刻をずらす
    testStart += now - pausedAt;
    pausedAt = 0;
  }

  if (!outputOn) {
    delay(10);
    return;
  }

  uint32_t t = now - testStart;
  if (t >= testLength(test)) {
    startTest((test + 1) % NUM_TESTS);
    t = 0;
  }

  static uint32_t lastFrame = 0;
  if (now - lastFrame >= 16) {  // 約 60 フレーム/秒
    lastFrame = now;
    drawTest(t);
    FastLED.show();
  }
  delay(1);
}
