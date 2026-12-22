// E001 クリスマスツリー制御基板 ファームウェア（v2、2026-12-20）
//
// モードは 3 つ: 光だけ / 音だけ / 光と音（LED が曲に合わせて光る）
//
// LIGHT ボタン（J7-1 / IO13）: 短押し = 次の光り方         長押し = 次のモード
// MUSIC ボタン（J7-2 / IO14）: 短押し = 次の曲             長押し = 停止（どちらかのボタンで再開）
//   ・「光だけ」で MUSIC の短押し、「音だけ」で LIGHT の短押しは何もしない
//   ・モードを変えると、光は白の点滅、音は「ピッ」で、モードの番号（1〜3）の回数だけ知らせる
// シリアル（115200bps）: l / L = LIGHT の短押し / 長押し、m / M = MUSIC の短押し / 長押し
//
// 曲は同じ曲をくり返す（1 曲終わると 2 秒あけて同じ曲をもう一度）。次の曲へは MUSIC の短押しだけで進む。
// モード・光り方・曲は不揮発メモリに保存し、次に電源を入れたときに戻す。
// 5V（U1）は停止中は切る。アンプは曲が鳴っている間だけ入れる。

#include <Arduino.h>
#include <FastLED.h>
#include <Preferences.h>
#include <WiFi.h>

#include "config.h"
#include "melodies.h"

constexpr uint32_t SONG_GAP_MS = 2000;  // 曲と曲の間

// =====================================================================
// モード
// =====================================================================
enum class Mode : uint8_t { Light, Sound, Both };
constexpr int NUM_MODES = 3;
static const char* const MODE_NAMES[] = {"1 Light", "2 Sound", "3 Light+Sound"};

static Mode mode = Mode::Both;
static bool standby = false;

static bool modeHasLight() { return mode != Mode::Sound; }
static bool modeHasSound() { return mode != Mode::Light; }

// =====================================================================
// 5V 電源
// =====================================================================
static bool power5vOn = false;

static void set5V(bool on) {
  if (on == power5vOn) return;
  if (on) {
    digitalWrite(PIN_EN_5V, HIGH);
    delay(5);  // AP63205 のソフトスタート待ち
  } else {
    // データ線は送信していない間 LOW なので、電源の切れた U6 に High は入らない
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
  bool stable = false;  // true = 押されている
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
static void tone(uint16_t freq) {
  if (freq == 0) {
    ledcWrite(AUDIO_LEDC_CH, 0);
  } else {
    ledcSetup(AUDIO_LEDC_CH, freq, 8);
    ledcWrite(AUDIO_LEDC_CH, AUDIO_VOLUME);
  }
}

static void ampOn() {
  set5V(true);
  digitalWrite(PIN_AMP_SD, HIGH);
  delay(10);  // アンプの立ち上がり待ち
}

static void ampOff() {
  tone(0);
  digitalWrite(PIN_AMP_SD, LOW);
}

struct Player {
  const Song* song = nullptr;
  uint16_t index = 0;
  uint32_t noteStart = 0;
  uint32_t noteLen = 0;
  bool toneOn = false;
  uint16_t minFreq = 0, maxFreq = 0;  // 曲の中の最低音・最高音（光の計算に使う）

  bool playing() const { return song != nullptr; }
  const Note& note() const { return song->notes[index]; }
  bool lastNote() const { return index == song->count - 1; }

  void startNote(uint32_t now) {
    const Note& n = note();
    noteStart = now;
    noteLen = (uint32_t)n.len * song->msPer16th;
    tone(n.freq);
    toneOn = n.freq != 0;
  }

  void play(const Song& s) {
    ampOn();
    song = &s;
    index = 0;
    minFreq = 0xFFFF;
    maxFreq = 0;
    for (uint16_t i = 0; i < s.count; i++) {
      uint16_t f = s.notes[i].freq;
      if (f == 0) continue;
      minFreq = min(minFreq, f);
      maxFreq = max(maxFreq, f);
    }
    startNote(millis());
  }

  void stop() {
    ampOff();
    song = nullptr;
    toneOn = false;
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

  // 音の高さを 0（曲の最低音）〜 1（最高音）に。音程は対数なので log で割り当てる
  float pitch01(uint16_t f) const {
    if (maxFreq <= minFreq) return 1.0f;
    return logf((float)f / minFreq) / logf((float)maxFreq / minFreq);
  }
};

static Player player;
static int songIndex = 0;          // 次に鳴らす曲 / 鳴っている曲
static uint32_t songGapStart = 0;  // 曲が終わった時刻（次の曲までの待ち）

// =====================================================================
// LED: 光だけのモードの光り方
// =====================================================================
static CRGB leds[NUM_LEDS];

static const CRGB XMAS_COLORS[] = {CRGB::Red, CRGB::Green, CRGB(255, 160, 20), CRGB::White};
constexpr int NUM_XMAS_COLORS = sizeof(XMAS_COLORS) / sizeof(XMAS_COLORS[0]);

// 赤・緑・金・白がランダムにまたたく
static void fxTwinkle(uint32_t) {
  fadeToBlackBy(leds, NUM_LEDS, 12);
  // LED の数に合わせて、またたく数を増やす
  for (int k = 0; k < NUM_LEDS / 30 + 1; k++) {
    if (random8() < 80) leds[random16(NUM_LEDS)] = XMAS_COLORS[random8(NUM_XMAS_COLORS)];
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
  for (int k = 0; k < NUM_LEDS / 30 + 1; k++) {
    if (random8() < 50) leds[random16(NUM_LEDS)] = CRGB::White;
  }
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

// 流れ星: 青白い光が尾を引いて、先頭から末尾へ流れる（約 2 秒で 1 本、少し間をあけて次）
static void fxMeteor(uint32_t now) {
  fadeToBlackBy(leds, NUM_LEDS, 40);  // 尾の長さはこの消え方で決まる（約 10 個）
  const int span = NUM_LEDS + 20;     // 末尾を過ぎてから次が出るまでの間
  int head = (int)((now / 25) % span);
  if (head < NUM_LEDS) leds[head] = CRGB(200, 220, 255);
  for (int i = 0; i < NUM_LEDS; i++) leds[i] |= CRGB(0, 0, 6);  // うっすら夜空
}

// 塗り替え: 赤 → 緑 → 金 → 白 の順に、先頭から 1 個ずつ色が入れ替わる
static void fxWipe(uint32_t now) {
  const uint32_t step = 40;  // 1 個ぶん進む時間 [ms]
  uint32_t cycle = now / (step * NUM_LEDS);
  int pos = (int)((now / step) % NUM_LEDS);
  CRGB cur = XMAS_COLORS[cycle % NUM_XMAS_COLORS];
  CRGB prev = XMAS_COLORS[(cycle + NUM_XMAS_COLORS - 1) % NUM_XMAS_COLORS];
  for (int i = 0; i < NUM_LEDS; i++) leds[i] = i <= pos ? cur : prev;
}

// オーナメント: 暖かい白の中に、赤・緑・金の飾り玉が 5 個おきに並び、それぞれゆっくり明滅する
static void fxOrnament(uint32_t now) {
  const CRGB warm(60, 36, 10);
  for (int i = 0; i < NUM_LEDS; i++) {
    if (i % 5 == 2) {
      CRGB c = XMAS_COLORS[(i / 5) % 3];  // 赤・緑・金
      c.nscale8_video(120 + scale8(sin8((uint8_t)(now / 8 + i * 37)), 135));
      leds[i] = c;
    } else {
      leds[i] = warm;
    }
  }
}

// オーロラ: 緑 → 青 → 紫 の光が、ゆっくりゆらめきながら流れる
static void fxAurora(uint32_t now) {
  for (int i = 0; i < NUM_LEDS; i++) {
    uint8_t hue = 96 + scale8(inoise8(i * 30, now / 6), 100);    // 96 = 緑 〜 196 = 紫
    uint8_t v = 30 + scale8(inoise8(i * 20 + 5000, now / 4), 225);
    leds[i] = CHSV(hue, 230, v);
  }
}

struct Effect {
  const char* name;
  void (*fn)(uint32_t now);
};

static const Effect EFFECTS[] = {
  {"Twinkle", fxTwinkle}, {"Rainbow", fxRainbow}, {"Candle", fxCandle},   {"Snow", fxSnow},
  {"Chase", fxChase},     {"Breath", fxBreath},   {"Meteor", fxMeteor},   {"Wipe", fxWipe},
  {"Ornament", fxOrnament}, {"Aurora", fxAurora},
};
constexpr int NUM_EFFECTS = sizeof(EFFECTS) / sizeof(EFFECTS[0]);

static int effectIndex = 0;

// =====================================================================
// LED: 光と音のモード（曲に合わせて光る）
// =====================================================================
static const CRGB NOTE_COLORS[] = {CRGB::Red, CRGB::Green, CRGB(255, 150, 10)};
constexpr int NUM_NOTE_COLORS = sizeof(NOTE_COLORS) / sizeof(NOTE_COLORS[0]);

static const char* const SYNC_NAMES[] = {"Bar", "Sparkle", "Pulse"};
constexpr int NUM_SYNCS = 3;
static int syncIndex = 0;
static uint32_t syncNoteStart = 0;  // 新しい音が鳴ったかを見分ける

static void drawSync(uint32_t now) {
  const Note& n = player.note();
  uint32_t t = now - player.noteStart;
  bool onset = player.noteStart != syncNoteStart;
  syncNoteStart = player.noteStart;

  // 鳴った瞬間が一番明るく、音の長さの間に 1/4 まで暗くなる
  uint8_t prog = (uint8_t)min<uint32_t>(255, t * 255 / max<uint32_t>(player.noteLen, 1));
  uint8_t level = 255 - scale8(prog, 190);

  // 最後の音は、どの光り方でも虹が広がる
  if (player.lastNote() && n.freq != 0) {
    fadeToBlackBy(leds, NUM_LEDS, 40);
    uint32_t len = max<uint32_t>(player.noteLen, 1);
    int k = max(1, (int)((uint32_t)NUM_LEDS * min<uint32_t>(t * 3, len) / len));
    fill_rainbow(leds, k, (uint8_t)(now / 4), max(1, 256 / NUM_LEDS));
    return;
  }

  float p = n.freq ? player.pitch01(n.freq) : 0.0f;
  switch (syncIndex) {
    case 0: {  // Bar: 高い音ほど長く光る。色は 1 音ごとに 赤 → 緑 → 金
      fadeToBlackBy(leds, NUM_LEDS, 40);
      if (n.freq == 0) break;
      int bar = constrain((int)(NUM_LEDS * (0.25f + 0.75f * p) + 0.5f), 1, NUM_LEDS);
      CRGB c = NOTE_COLORS[player.index % NUM_NOTE_COLORS];
      c.nscale8_video(level);
      fill_solid(leds, bar, c);
      if (t < 120) leds[bar - 1] = CRGB::White;  // 先端のきらめき
      break;
    }
    case 1: {  // Sparkle: 鳴るたびにあちこちが光る。色は音の高さ（低い = 赤 → 高い = 緑）
      fadeToBlackBy(leds, NUM_LEDS, 18);
      if (!onset || n.freq == 0) break;
      int k = NUM_LEDS / 10 + n.len * NUM_LEDS / 80;
      for (int i = 0; i < k; i++) leds[random16(NUM_LEDS)] = CHSV((uint8_t)(p * 96), 255, 255);
      break;
    }
    default: {  // Pulse: 全体が音に合わせて明滅する。色は音の高さ
      if (n.freq == 0) {
        fadeToBlackBy(leds, NUM_LEDS, 30);
        break;
      }
      fill_solid(leds, NUM_LEDS, CHSV((uint8_t)(p * 96), 255, level));
      break;
    }
  }
}

// 曲と曲の間: 暗めのまたたき
static void drawSongGap(uint32_t) {
  fadeToBlackBy(leds, NUM_LEDS, 10);
  if (random8() < 60) {
    CRGB c = XMAS_COLORS[random8(NUM_XMAS_COLORS)];
    c.nscale8_video(80);
    leds[random16(NUM_LEDS)] = c;
  }
}

// =====================================================================
// 状態の保存
// =====================================================================
static Preferences prefs;

static void saveState() {
  prefs.putUChar("mode", (uint8_t)mode);
  prefs.putUChar("effect", (uint8_t)effectIndex);
  prefs.putUChar("sync", (uint8_t)syncIndex);
  prefs.putUChar("song", (uint8_t)songIndex);
}

static void loadState() {
  uint8_t m = prefs.getUChar("mode", (uint8_t)Mode::Both);
  mode = m < NUM_MODES ? (Mode)m : Mode::Both;
  effectIndex = prefs.getUChar("effect", 0) % NUM_EFFECTS;
  syncIndex = prefs.getUChar("sync", 0) % NUM_SYNCS;
  songIndex = prefs.getUChar("song", 0) % NUM_SONGS;
}

// =====================================================================
// 操作
// =====================================================================
static void playSong(int i) {
  songIndex = i;
  FastLED.clear();
  player.play(SONGS[songIndex]);
  Serial.printf("MUSIC: %d/%d %s\n", songIndex + 1, NUM_SONGS, SONGS[songIndex].name);
}

// 次の曲を delayMs 後に鳴らす
static void scheduleSong(uint32_t delayMs) {
  songGapStart = millis() - SONG_GAP_MS + delayMs;
}

// モードの番号（1〜3）の回数だけ、光は白の点滅、音は「ピッ」で知らせる
static void indicateMode() {
  int n = (int)mode + 1;
  bool light = modeHasLight(), sound = modeHasSound();
  set5V(true);
  if (sound) ampOn();
  for (int i = 0; i < n; i++) {
    if (light) {
      fill_solid(leds, NUM_LEDS, CRGB(60, 60, 60));
      FastLED.show();
    }
    if (sound) tone(N_A6);
    delay(120);
    tone(0);
    FastLED.clear(true);
    delay(180);
  }
  ampOff();
}

static void setMode(Mode m) {
  player.stop();
  FastLED.clear(true);
  mode = m;
  saveState();
  Serial.printf("MODE: %s\n", MODE_NAMES[(int)mode]);
  indicateMode();
  if (modeHasSound()) scheduleSong(500);
}

static void enterStandby() {
  player.stop();
  FastLED.clear(true);  // 消してから 5V を切る
  set5V(false);
  standby = true;
  Serial.println("STOP (press any button to resume)");
}

static void leaveStandby() {
  standby = false;
  set5V(true);
  FastLED.show();
  Serial.printf("RESUME: %s\n", MODE_NAMES[(int)mode]);
  if (modeHasSound()) scheduleSong(300);
}

static void onLightShort() {
  if (mode == Mode::Light) {
    effectIndex = (effectIndex + 1) % NUM_EFFECTS;
    FastLED.clear();
    saveState();
    Serial.printf("LIGHT: %s\n", EFFECTS[effectIndex].name);
  } else if (mode == Mode::Both) {
    syncIndex = (syncIndex + 1) % NUM_SYNCS;
    FastLED.clear();
    saveState();
    Serial.printf("LIGHT: sync %s\n", SYNC_NAMES[syncIndex]);
  } else {
    Serial.println("LIGHT: (no light in Sound mode)");
  }
}

static void onLightLong() { setMode((Mode)(((int)mode + 1) % NUM_MODES)); }

static void onMusicShort() {
  if (!modeHasSound()) {
    Serial.println("MUSIC: (no sound in Light mode)");
    return;
  }
  // 曲が鳴っていても、曲の間でも、すぐに次の曲
  playSong((songIndex + 1) % NUM_SONGS);
  saveState();
}

static void onMusicLong() { enterStandby(); }

static void handleButton(BtnEvent e, void (*onShort)(), void (*onLong)()) {
  if (e == BtnEvent::None) return;
  if (standby) {  // 停止中はどちらのボタンでも再開するだけ
    leaveStandby();
    return;
  }
  if (e == BtnEvent::Short) onShort();
  else onLong();
}

static void handleSerial() {
  while (Serial.available()) {
    switch (Serial.read()) {
      case 'l': handleButton(BtnEvent::Short, onLightShort, onLightLong); break;
      case 'L': handleButton(BtnEvent::Long, onLightShort, onLightLong); break;
      case 'm': handleButton(BtnEvent::Short, onMusicShort, onMusicLong); break;
      case 'M': handleButton(BtnEvent::Long, onMusicShort, onMusicLong); break;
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

  // 5V を入れて、まず LED を全部消す
  set5V(true);
  FastLED.show();

  Serial.println();
  Serial.println("E001 Christmas tree v2");
  Serial.printf("LED %d, mode %s, light %s, sync %s, song %s\n", NUM_LEDS, MODE_NAMES[(int)mode],
                EFFECTS[effectIndex].name, SYNC_NAMES[syncIndex], SONGS[songIndex].name);
  Serial.println("LIGHT: short = next light, long = next mode");
  Serial.println("MUSIC: short = next song,  long = stop (any button resumes)");
  Serial.println("keys: l/L = LIGHT short/long, m/M = MUSIC short/long");

  if (modeHasSound()) scheduleSong(1000);
}

void loop() {
  uint32_t now = millis();

  handleButton(btnLight.update(now), onLightShort, onLightLong);
  handleButton(btnMusic.update(now), onMusicShort, onMusicLong);
  handleSerial();

  if (standby) {
    delay(5);
    return;
  }
  now = millis();  // ボタンの処理（モードの合図など）で時間が進んでいることがある

  // 曲: 終わったら 2 秒あけて同じ曲をもう一度（次の曲へはボタンで進む）
  if (modeHasSound()) {
    if (player.playing()) {
      if (player.update(now)) {
        Serial.println("MUSIC: end (repeat)");
        songGapStart = now;
      }
    } else if (now - songGapStart >= SONG_GAP_MS) {
      playSong(songIndex);
    }
  }

  // LED は約 60 フレーム/秒
  static uint32_t lastFrame = 0;
  if (modeHasLight() && now - lastFrame >= 16) {
    lastFrame = now;
    set5V(true);
    if (mode == Mode::Light) {
      EFFECTS[effectIndex].fn(now);
    } else if (player.playing()) {
      drawSync(now);
    } else {
      drawSongGap(now);
    }
    FastLED.show();
  }

  delay(1);
}
