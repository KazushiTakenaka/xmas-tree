// E001 クリスマスツリー制御基板 ファームウェア
//
// LIGHT ボタン（J7-1 / IO13）: 短押し = 次の光り方、長押し = LED の ON/OFF
// MUSIC ボタン（J7-2 / IO14）: 短押し = 次の曲を鳴らす、長押し = 曲を止める
// シリアル（115200bps）: l / L = LIGHT の短押し / 長押し、m / M = MUSIC の短押し / 長押し
//
// 5V（U1）は LED が点いているか曲が鳴っている間だけ入れ、それ以外は切って電池を節約する。
// 光り方と LED の ON/OFF は不揮発メモリに保存し、次に電源を入れたときに戻す。

#include <Arduino.h>
#include <FastLED.h>
#include <Preferences.h>
#include <WiFi.h>

#include "config.h"
#include "melodies.h"

// =====================================================================
// 5V 電源とアンプ
// =====================================================================
static bool power5vOn = false;

static void set5V(bool on) {
  if (on == power5vOn) return;
  if (on) {
    digitalWrite(PIN_EN_5V, HIGH);
    delay(5);  // AP63205 のソフトスタート待ち
  } else {
    // データ線は送信していない間 LOW（RMT の待機レベル）なので、電源の切れた U6 に High は入らない
    digitalWrite(PIN_EN_5V, LOW);
  }
  power5vOn = on;
}

// =====================================================================
// ボタン（ハードで RC 1ms、ソフトで 30ms のチャタリング除去）
// =====================================================================
enum class BtnEvent { None, Short, Long };

struct Button {
  int pin;
  bool stable = false;      // true = 押されている
  bool lastRaw = false;
  uint32_t changedAt = 0;
  uint32_t pressedAt = 0;
  bool longFired = false;

  explicit Button(int p) : pin(p) {}

  void begin() { pinMode(pin, INPUT); }  // プルアップは基板の R14/R15

  BtnEvent update(uint32_t now) {
    bool raw = digitalRead(pin) == LOW;
    if (raw != lastRaw) {
      lastRaw = raw;
      changedAt = now;
    }
    if (now - changedAt < BTN_DEBOUNCE_MS) return BtnEvent::None;

    if (raw != stable) {
      stable = raw;
      if (stable) {  // 押した
        pressedAt = now;
        longFired = false;
      } else if (!longFired) {  // 長押しになる前に離した
        return BtnEvent::Short;
      }
    }
    if (stable && !longFired && now - pressedAt >= BTN_LONG_MS) {
      longFired = true;
      return BtnEvent::Long;
    }
    return BtnEvent::None;
  }
};

static Button btnLight(PIN_BTN_LIGHT);
static Button btnMusic(PIN_BTN_MUSIC);

// =====================================================================
// 音（LEDC の矩形波 → LPF → PAM8302 → ブザー）
// =====================================================================
struct Player {
  const Song* song = nullptr;
  uint16_t index = 0;
  uint32_t noteStart = 0;
  uint32_t noteLen = 0;
  bool toneOn = false;

  bool playing() const { return song != nullptr; }

  static void tone(uint16_t freq) {
    if (freq == 0) {
      ledcWrite(AUDIO_LEDC_CH, 0);
    } else {
      ledcSetup(AUDIO_LEDC_CH, freq, 8);
      ledcWrite(AUDIO_LEDC_CH, AUDIO_VOLUME);
    }
  }

  void startNote(uint32_t now) {
    const Note& n = song->notes[index];
    noteStart = now;
    noteLen = (uint32_t)n.len * song->msPer16th;
    tone(n.freq);
    toneOn = n.freq != 0;
  }

  void play(const Song& s) {
    set5V(true);
    digitalWrite(PIN_AMP_SD, HIGH);
    delay(10);  // アンプの立ち上がり待ち
    song = &s;
    index = 0;
    startNote(millis());
  }

  void stop() {
    tone(0);
    digitalWrite(PIN_AMP_SD, LOW);
    song = nullptr;
  }

  // 戻り値: 曲が終わったら true
  bool update(uint32_t now) {
    if (!song) return false;
    uint32_t t = now - noteStart;
    // 音の終わり 12% を切って、同じ音が続いても区切れて聞こえるようにする
    if (toneOn && t >= noteLen * 88 / 100) {
      tone(0);
      toneOn = false;
    }
    if (t >= noteLen) {
      if (++index >= song->count) {
        stop();
        return true;
      }
      startNote(now);
    }
    return false;
  }
};

static Player player;
static int songIndex = -1;  // 最後に鳴らした曲

// =====================================================================
// LED の光り方
// =====================================================================
static CRGB leds[NUM_LEDS];

static const CRGB XMAS_COLORS[] = {CRGB::Red, CRGB::Green, CRGB(255, 160, 20), CRGB::White};
constexpr int NUM_XMAS_COLORS = sizeof(XMAS_COLORS) / sizeof(XMAS_COLORS[0]);

// 赤・緑・金・白がランダムにまたたく
static void fxTwinkle(uint32_t) {
  fadeToBlackBy(leds, NUM_LEDS, 12);
  if (random8() < 80) {
    leds[random16(NUM_LEDS)] = XMAS_COLORS[random8(NUM_XMAS_COLORS)];
  }
}

// 虹が流れる
static void fxRainbow(uint32_t now) {
  uint8_t delta = max(1, 256 / NUM_LEDS);
  fill_rainbow(leds, NUM_LEDS, (uint8_t)(now / 20), delta);
}

// ろうそくのようにゆらぐ暖色
static void fxCandle(uint32_t now) {
  for (int i = 0; i < NUM_LEDS; i++) {
    uint8_t n = inoise8(i * 60, now / 3);
    uint8_t v = scale8(n, 200) + 55;
    leds[i] = CHSV(20 + scale8(n, 12), 230, v);
  }
}

// 青い夜に雪がきらめく
static void fxSnow(uint32_t) {
  const CRGB night(0, 0, 18);
  for (int i = 0; i < NUM_LEDS; i++) {
    leds[i].fadeToBlackBy(25);
    leds[i] |= night;
  }
  if (random8() < 50) leds[random16(NUM_LEDS)] = CRGB::White;
}

// 赤と緑のしま模様が流れる
static void fxChase(uint32_t now) {
  uint32_t offset = now / 150;
  for (int i = 0; i < NUM_LEDS; i++) {
    leds[i] = ((i + offset) / 3) % 2 ? CRGB::Red : CRGB::Green;
  }
}

// 全体がゆっくり明滅し、ひと呼吸ごとに色が変わる
static void fxBreath(uint32_t now) {
  const uint32_t period = 4000;
  uint8_t phase = (uint8_t)((now % period) * 256 / period);
  uint8_t v = scale8(sin8(phase - 64), 235) + 20;  // 0 から始まる
  CRGB c = XMAS_COLORS[(now / period) % NUM_XMAS_COLORS];
  c.nscale8_video(v);
  fill_solid(leds, NUM_LEDS, c);
}

struct Effect {
  const char* name;
  void (*fn)(uint32_t now);
};

static const Effect EFFECTS[] = {
  {"Twinkle", fxTwinkle}, {"Rainbow", fxRainbow}, {"Candle", fxCandle},
  {"Snow", fxSnow},       {"Chase", fxChase},     {"Breath", fxBreath},
};
constexpr int NUM_EFFECTS = sizeof(EFFECTS) / sizeof(EFFECTS[0]);

static int effectIndex = 0;
static bool ledsOn = true;

// =====================================================================
// 状態の保存
// =====================================================================
static Preferences prefs;

static void saveState() {
  prefs.putUChar("effect", (uint8_t)effectIndex);
  prefs.putBool("ledsOn", ledsOn);
}

static void loadState() {
  effectIndex = prefs.getUChar("effect", 0);
  if (effectIndex >= NUM_EFFECTS) effectIndex = 0;
  ledsOn = prefs.getBool("ledsOn", true);
}

// =====================================================================
// 操作
// =====================================================================
static void updatePower() {
  if (!ledsOn && !player.playing()) set5V(false);
}

static void onLightShort() {
  if (!ledsOn) {
    ledsOn = true;
  } else {
    effectIndex = (effectIndex + 1) % NUM_EFFECTS;
    FastLED.clear();
  }
  saveState();
  Serial.printf("LIGHT: %s\n", EFFECTS[effectIndex].name);
}

static void onLightLong() {
  ledsOn = !ledsOn;
  if (!ledsOn && power5vOn) {
    FastLED.clear(true);  // 消してから 5V を切る
  }
  saveState();
  updatePower();
  Serial.printf("LIGHT: %s\n", ledsOn ? "ON" : "OFF");
}

static void onMusicShort() {
  songIndex = (songIndex + 1) % NUM_SONGS;
  player.play(SONGS[songIndex]);
  Serial.printf("MUSIC: %s\n", SONGS[songIndex].name);
}

static void onMusicLong() {
  player.stop();
  updatePower();
  Serial.println("MUSIC: stop");
}

static void handleSerial() {
  while (Serial.available()) {
    switch (Serial.read()) {
      case 'l': onLightShort(); break;
      case 'L': onLightLong(); break;
      case 'm': onMusicShort(); break;
      case 'M': onMusicLong(); break;
    }
  }
}

// =====================================================================
void setup() {
  // 5V とアンプは切った状態で始める（基板の R5/R13 と同じ）
  pinMode(PIN_EN_5V, OUTPUT);
  digitalWrite(PIN_EN_5V, LOW);
  pinMode(PIN_AMP_SD, OUTPUT);
  digitalWrite(PIN_AMP_SD, LOW);
  pinMode(PIN_LED_DATA, OUTPUT);
  digitalWrite(PIN_LED_DATA, LOW);

  Serial.begin(115200);

  // 電池の節約: 無線は使わない
  WiFi.mode(WIFI_OFF);
  btStop();
  setCpuFrequencyMhz(80);

  ledcSetup(AUDIO_LEDC_CH, 1000, 8);
  ledcAttachPin(PIN_AUDIO, AUDIO_LEDC_CH);
  ledcWrite(AUDIO_LEDC_CH, 0);

  btnLight.begin();
  btnMusic.begin();

  FastLED.addLeds<WS2812B, PIN_LED_DATA, GRB>(leds, NUM_LEDS);
  FastLED.setBrightness(LED_BRIGHTNESS);
  FastLED.setMaxPowerInVoltsAndMilliamps(5, LED_MAX_MA);
  FastLED.clear();

  prefs.begin("xmas", false);
  loadState();
  random16_set_seed((uint16_t)esp_random());

  Serial.println();
  Serial.println("E001 Christmas tree");
  Serial.printf("LED %d, effect %s, %s\n", NUM_LEDS, EFFECTS[effectIndex].name,
                ledsOn ? "ON" : "OFF");
  Serial.println("keys: l/L = LIGHT short/long, m/M = MUSIC short/long");
}

void loop() {
  uint32_t now = millis();

  switch (btnLight.update(now)) {
    case BtnEvent::Short: onLightShort(); break;
    case BtnEvent::Long: onLightLong(); break;
    default: break;
  }
  switch (btnMusic.update(now)) {
    case BtnEvent::Short: onMusicShort(); break;
    case BtnEvent::Long: onMusicLong(); break;
    default: break;
  }
  handleSerial();

  if (player.update(now)) {
    Serial.println("MUSIC: end");
    updatePower();
  }

  // LED は約 60 フレーム/秒
  static uint32_t lastFrame = 0;
  if (ledsOn && now - lastFrame >= 16) {
    lastFrame = now;
    set5V(true);
    EFFECTS[effectIndex].fn(now);
    FastLED.show();
  }

  delay(1);
}
