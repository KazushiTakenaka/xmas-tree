// E001 クリスマスツリー制御基板 の設定
// ピンは 電子/回路図_本番/E001_ネットリスト.csv による
#pragma once

// ---- ピン ----
constexpr int PIN_LED_DATA  = 4;   // LED_DATA_3V3 → U6(74AHCT1G125) → J5-2
constexpr int PIN_EN_5V     = 27;  // U1(5V) の EN。R5 で既定 OFF。HIGH で LED・アンプ・U6 に 5V
constexpr int PIN_AUDIO     = 25;  // AUDIO_PWM → R10/C20 LPF → R11/R12 → U7(PAM8302)
constexpr int PIN_AMP_SD    = 26;  // U7 の SD#。R13 で既定 OFF。HIGH でアンプ動作
constexpr int PIN_BTN_LIGHT = 13;  // J7-1。R14 で 3.3V へプルアップ、押すと LOW
constexpr int PIN_BTN_MUSIC = 14;  // J7-2。R15 で 3.3V へプルアップ、押すと LOW

// ---- LED ----
constexpr int NUM_LEDS = 80;              // つないだ LED の数（2026-12-20 に 30 → 80）
constexpr uint8_t LED_BRIGHTNESS = 96;    // 0〜255（全体の明るさ）
// LED の電流の上限 [mA]。FastLED が明るさを自動で下げてこの値に収める。
// 80 個を全部白で最大にすると約 4.8A になるが、9V 電池・USB の D2（1A）を考えて 600mA に抑える
constexpr uint32_t LED_MAX_MA = 600;

// ---- 音 ----
constexpr int AUDIO_LEDC_CH = 0;          // LEDC チャンネル
constexpr uint8_t AUDIO_VOLUME = 128;     // デューティ 0〜128（128=50% が最大）。小さくすると音が小さくなる

// ---- ボタン ----
constexpr uint32_t BTN_DEBOUNCE_MS = 30;
constexpr uint32_t BTN_LONG_MS     = 800; // これ以上押し続けると長押し
