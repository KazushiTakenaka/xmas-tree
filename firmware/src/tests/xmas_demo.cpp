// E001 デモ: 「おめでとうクリスマス（We Wish You a Merry Christmas）」を鳴らし、LED を音に合わせて光らせる
//
// 書き込み: pio run -e xmas_demo -t upload   →   pio device monitor（115200bps）
//
// 光り方
//   - 音が鳴るたびに、LED の先頭から「音の高さ」に比例した長さまでが光る（高い音ほど長い）
//   - 色は 1 音ごとに 赤 → 緑 → 金 と変わる。鳴った瞬間が一番明るく、音の長さの間に暗くなる
//   - 光の先端に白いきらめき。小節の頭（1 拍目）は少し明るく
//   - 休符は暗くなるだけ。最後の長い音は虹
//   - 曲の間（2 秒）は、赤と緑がゆっくり明滅して待つ
//
// シリアルから送るキー: s = 止める / 再開   + / - = 音量   b = LED の明るさを切り替える

#include <Arduino.h>
#include <FastLED.h>
#include <WiFi.h>

#include "config.h"
#include "melodies.h"

constexpr uint32_t GAP_MS = 2000;      // 曲が終わってから次に鳴らすまで
constexpr int PICKUP_16TH = 4;         // 弱起（最初の G5 の 4 分音符）
constexpr int MEASURE_16TH = 12;       // 3/4 拍子 = 16 分音符 12 個

static const Song& SONG_ = SONGS[1];   // We Wish You a Merry Christmas

static CRGB leds[NUM_LEDS];

static const CRGB NOTE_COLORS[] = {CRGB::Red, CRGB::Green, CRGB(255, 150, 10)};
constexpr int NUM_NOTE_COLORS = sizeof(NOTE_COLORS) / sizeof(NOTE_COLORS[0]);

// ---------------------------------------------------------------------
// 音
// ---------------------------------------------------------------------
static uint8_t volume = AUDIO_VOLUME;

static void tone(uint16_t freq) {
  if (freq == 0) {
    ledcWrite(AUDIO_LEDC_CH, 0);
  } else {
    ledcSetup(AUDIO_LEDC_CH, freq, 8);
    ledcWrite(AUDIO_LEDC_CH, volume);
  }
}

// ---------------------------------------------------------------------
// 再生の状態
// ---------------------------------------------------------------------
enum class State { Playing, Gap, Stopped };
static State state = State::Gap;
static uint32_t stateStart = 0;

static uint16_t noteIndex = 0;
static uint32_t noteStart = 0;
static uint32_t noteLen = 0;
static bool toneOn = false;
static uint16_t pos16th = 0;   // 曲の頭からの位置（16 分音符）

// 今の音の光
static CRGB noteColor = CRGB::Black;
static int noteBar = 0;        // 光る長さ（LED の数）
static uint8_t noteBoost = 0;  // 小節の頭は明るく
static bool finale = false;    // 最後の音（虹）

// 曲の中の最低音・最高音（光る長さの計算に使う）
static uint16_t minFreq = 0xFFFF, maxFreq = 0;

static void findRange() {
  for (uint16_t i = 0; i < SONG_.count; i++) {
    uint16_t f = SONG_.notes[i].freq;
    if (f == 0) continue;
    minFreq = min(minFreq, f);
    maxFreq = max(maxFreq, f);
  }
}

// 音の高さ → 光る長さ。低い音で全体の 1/4、高い音で全部（音程は対数なので log で割り当てる）
static int barFor(uint16_t f) {
  float r = (maxFreq > minFreq) ? logf((float)f / minFreq) / logf((float)maxFreq / minFreq) : 1.0f;
  int n = (int)(NUM_LEDS * (0.25f + 0.75f * r) + 0.5f);
  return constrain(n, 1, NUM_LEDS);
}

static void startNote(uint32_t now) {
  const Note& n = SONG_.notes[noteIndex];
  noteStart = now;
  noteLen = (uint32_t)n.len * SONG_.msPer16th;
  tone(n.freq);
  toneOn = n.freq != 0;

  finale = (noteIndex == SONG_.count - 1);
  if (n.freq != 0) {
    noteColor = NOTE_COLORS[noteIndex % NUM_NOTE_COLORS];
    noteBar = barFor(n.freq);
    bool downbeat = pos16th >= PICKUP_16TH && (pos16th - PICKUP_16TH) % MEASURE_16TH == 0;
    noteBoost = downbeat ? 255 : 200;
  } else {
    noteBar = 0;
  }
}

static void startSong(uint32_t now) {
  state = State::Playing;
  stateStart = now;
  digitalWrite(PIN_AMP_SD, HIGH);
  delay(10);  // アンプの立ち上がり待ち
  noteIndex = 0;
  pos16th = 0;
  Serial.printf("play: %s\n", SONG_.name);
  startNote(millis());
}

static void endSong(uint32_t now) {
  tone(0);
  digitalWrite(PIN_AMP_SD, LOW);
  state = State::Gap;
  stateStart = now;
  Serial.println("end");
}

// 戻り値: 曲が終わったら true
static bool updateSong(uint32_t now) {
  uint32_t t = now - noteStart;
  // 音の終わり 12% を切って、同じ音が続いても区切れて聞こえるようにする
  if (toneOn && t >= noteLen * 88 / 100) {
    tone(0);
    toneOn = false;
  }
  if (t >= noteLen) {
    pos16th += SONG_.notes[noteIndex].len;
    if (++noteIndex >= SONG_.count) return true;
    startNote(now);
  }
  return false;
}

// ---------------------------------------------------------------------
// LED
// ---------------------------------------------------------------------
static void drawPlaying(uint32_t now) {
  uint32_t t = now - noteStart;
  // 鳴った瞬間が一番明るく、音の長さの間に 1/4 まで暗くなる
  uint8_t prog = (uint8_t)min<uint32_t>(255, t * 255 / max<uint32_t>(noteLen, 1));
  uint8_t level = scale8(noteBoost, 255 - scale8(prog, 190));

  // 前の音の光は早めに消していく
  fadeToBlackBy(leds, NUM_LEDS, 40);

  if (finale) {
    // 最後の音: 虹が流れながら全体に広がる
    int n = max(1, (int)((uint32_t)NUM_LEDS * min<uint32_t>(t * 3, noteLen) / max<uint32_t>(noteLen, 1)));
    uint8_t delta = max(1, 256 / NUM_LEDS);
    fill_rainbow(leds, n, (uint8_t)(now / 4), delta);
    return;
  }
  if (noteBar == 0) return;  // 休符

  for (int i = 0; i < noteBar; i++) {
    CRGB c = noteColor;
    c.nscale8_video(level);
    leds[i] = c;
  }
  // 先端の白いきらめき（鳴った直後だけ）
  if (t < 120) leds[noteBar - 1] = CRGB::White;
}

static void drawGap(uint32_t now) {
  // 赤と緑がゆっくり入れ替わる、暗めの明滅
  uint8_t v = scale8(sin8((uint8_t)(now / 8)), 60);
  bool redFirst = (now / 2000) % 2;
  for (int i = 0; i < NUM_LEDS; i++) {
    CRGB c = ((i % 2) == redFirst) ? CRGB::Red : CRGB::Green;
    c.nscale8_video(v);
    leds[i] = c;
  }
}

// ---------------------------------------------------------------------
static void handleSerial(uint32_t now) {
  while (Serial.available()) {
    int c = Serial.read();
    switch (c) {
      case 's':
        if (state == State::Stopped) {
          digitalWrite(PIN_EN_5V, HIGH);
          delay(5);
          state = State::Gap;
          stateStart = now - GAP_MS;  // すぐ鳴らす
          Serial.println("start");
        } else {
          if (state == State::Playing) endSong(now);
          state = State::Stopped;
          FastLED.clear(true);
          digitalWrite(PIN_EN_5V, LOW);
          Serial.println("stopped (s = start)");
        }
        break;
      case '+':
      case '-':
        volume = (c == '+') ? min(128, volume + 16) : max(0, volume - 16);
        Serial.printf("volume %u / 128\n", volume);
        break;
      case 'b': {
        static const uint8_t LEVELS[] = {32, 64, LED_BRIGHTNESS, 160};
        static int li = 2;
        li = (li + 1) % 4;
        FastLED.setBrightness(LEVELS[li]);
        Serial.printf("LED brightness %u / 255\n", LEVELS[li]);
        break;
      }
    }
  }
}

void setup() {
  pinMode(PIN_EN_5V, OUTPUT);
  digitalWrite(PIN_EN_5V, LOW);
  pinMode(PIN_AMP_SD, OUTPUT);
  digitalWrite(PIN_AMP_SD, LOW);
  pinMode(PIN_LED_DATA, OUTPUT);
  digitalWrite(PIN_LED_DATA, LOW);

  Serial.begin(115200);
  WiFi.mode(WIFI_OFF);
  btStop();

  ledcSetup(AUDIO_LEDC_CH, 1000, 8);
  ledcAttachPin(PIN_AUDIO, AUDIO_LEDC_CH);
  ledcWrite(AUDIO_LEDC_CH, 0);

  FastLED.addLeds<WS2812B, PIN_LED_DATA, GRB>(leds, NUM_LEDS);
  FastLED.setBrightness(LED_BRIGHTNESS);
  FastLED.setMaxPowerInVoltsAndMilliamps(5, LED_MAX_MA);
  FastLED.clear();

  // 5V（LED・アンプ・U6）はデモの間ずっと入れておく
  digitalWrite(PIN_EN_5V, HIGH);
  delay(5);
  FastLED.show();

  findRange();

  Serial.println();
  Serial.println("E001 Merry Christmas demo");
  Serial.println("keys: s = stop/start, +/- = volume, b = LED brightness");
  stateStart = millis() - GAP_MS + 500;  // 0.5 秒後に鳴らし始める
}

void loop() {
  uint32_t now = millis();
  handleSerial(now);

  switch (state) {
    case State::Playing:
      if (updateSong(now)) endSong(now);
      break;
    case State::Gap:
      if (now - stateStart >= GAP_MS) startSong(now);
      break;
    case State::Stopped:
      delay(10);
      return;
  }

  static uint32_t lastFrame = 0;
  if (now - lastFrame >= 16) {  // 約 60 フレーム/秒
    lastFrame = now;
    if (state == State::Playing) drawPlaying(now);
    else drawGap(now);
    FastLED.show();
  }
  delay(1);
}
