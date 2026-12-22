// 曲データ（どれも著作権の切れた曲: 作曲者の没後 70 年以上、または作者不詳の民謡・伝承曲）
// 長さは 16 分音符 = 1 で数える（4 分音符 = 4）。音の高さ 0 は休符。
// ブザー CEM-1203(42) の共振は 2048Hz なので、5〜6 オクターブ目（500〜1800Hz）で書いている。
// メロディは聞き覚えから書いたもの。おかしい所があれば直す。
#pragma once
#include <stdint.h>

struct Note {
  uint16_t freq;  // Hz（0 = 休符）
  uint8_t len;    // 16 分音符の数
};

struct Song {
  const char* name;
  const Note* notes;
  uint16_t count;
  uint16_t msPer16th;  // テンポ（16 分音符 1 つの長さ [ms]）
};

// 音の高さ [Hz]（S = シャープ）
constexpr uint16_t REST = 0;
constexpr uint16_t N_C5 = 523, N_CS5 = 554, N_D5 = 587, N_DS5 = 622, N_E5 = 659, N_F5 = 698;
constexpr uint16_t N_FS5 = 740, N_G5 = 784, N_GS5 = 831, N_A5 = 880, N_AS5 = 932, N_B5 = 988;
constexpr uint16_t N_C6 = 1047, N_CS6 = 1109, N_D6 = 1175, N_DS6 = 1245, N_E6 = 1319, N_F6 = 1397;
constexpr uint16_t N_FS6 = 1480, N_G6 = 1568, N_GS6 = 1661, N_A6 = 1760, N_AS6 = 1865, N_B6 = 1976;
constexpr uint16_t N_C7 = 2093;

// =====================================================================
// クリスマスの歌
// =====================================================================

// ジングルベル（サビ）
const Note JINGLE_BELLS[] = {
  {N_E6, 4}, {N_E6, 4}, {N_E6, 8},
  {N_E6, 4}, {N_E6, 4}, {N_E6, 8},
  {N_E6, 4}, {N_G6, 4}, {N_C6, 6}, {N_D6, 2},
  {N_E6, 16},
  {N_F6, 4}, {N_F6, 4}, {N_F6, 6}, {N_F6, 2},
  {N_F6, 4}, {N_E6, 4}, {N_E6, 4}, {N_E6, 2}, {N_E6, 2},
  {N_E6, 4}, {N_D6, 4}, {N_D6, 4}, {N_E6, 4},
  {N_D6, 8}, {N_G6, 8},
  {N_E6, 4}, {N_E6, 4}, {N_E6, 8},
  {N_E6, 4}, {N_E6, 4}, {N_E6, 8},
  {N_E6, 4}, {N_G6, 4}, {N_C6, 6}, {N_D6, 2},
  {N_E6, 16},
  {N_F6, 4}, {N_F6, 4}, {N_F6, 6}, {N_F6, 2},
  {N_F6, 4}, {N_E6, 4}, {N_E6, 4}, {N_E6, 2}, {N_E6, 2},
  {N_G6, 4}, {N_G6, 4}, {N_F6, 4}, {N_D6, 4},
  {N_C6, 16},
};

// おめでとうクリスマス（We Wish You a Merry Christmas）3/4 拍子
const Note WE_WISH[] = {
  {N_G5, 4},
  {N_C6, 4}, {N_C6, 2}, {N_D6, 2}, {N_C6, 2}, {N_B5, 2},
  {N_A5, 4}, {N_A5, 4}, {N_A5, 4},
  {N_D6, 4}, {N_D6, 2}, {N_E6, 2}, {N_D6, 2}, {N_C6, 2},
  {N_B5, 4}, {N_G5, 4}, {N_G5, 4},
  {N_E6, 4}, {N_E6, 2}, {N_F6, 2}, {N_E6, 2}, {N_D6, 2},
  {N_C6, 4}, {N_A5, 4}, {N_G5, 2}, {N_G5, 2},
  {N_A5, 4}, {N_D6, 4}, {N_B5, 4},
  {N_C6, 12},
};

// きよしこの夜（グルーバー、1818）6/8 拍子
const Note SILENT_NIGHT[] = {
  {N_G5, 3}, {N_A5, 1}, {N_G5, 2}, {N_E5, 6},
  {N_G5, 3}, {N_A5, 1}, {N_G5, 2}, {N_E5, 6},
  {N_D6, 4}, {N_D6, 2}, {N_B5, 6},
  {N_C6, 4}, {N_C6, 2}, {N_G5, 6},
  {N_A5, 4}, {N_A5, 2}, {N_C6, 3}, {N_B5, 1}, {N_A5, 2},
  {N_G5, 3}, {N_A5, 1}, {N_G5, 2}, {N_E5, 6},
  {N_A5, 4}, {N_A5, 2}, {N_C6, 3}, {N_B5, 1}, {N_A5, 2},
  {N_G5, 3}, {N_A5, 1}, {N_G5, 2}, {N_E5, 6},
  {N_D6, 4}, {N_D6, 2}, {N_F6, 3}, {N_D6, 1}, {N_B5, 2},
  {N_C6, 6}, {N_E6, 6},
  {N_C6, 3}, {N_G5, 1}, {N_E5, 2}, {N_G5, 3}, {N_F5, 1}, {N_D5, 2},
  {N_C5, 12},
};

// もろびとこぞりて（Joy to the World、L. メイソン編、1839）ニ長調
const Note JOY_TO_THE_WORLD[] = {
  {N_D6, 4}, {N_CS6, 3}, {N_B5, 1}, {N_A5, 6}, {N_G5, 2},
  {N_FS5, 4}, {N_E5, 4}, {N_D5, 6},
  {N_A5, 2}, {N_B5, 6}, {N_B5, 2}, {N_CS6, 6}, {N_CS6, 2}, {N_D6, 6},
  {N_D6, 2}, {N_D6, 2}, {N_CS6, 2}, {N_B5, 2}, {N_A5, 2}, {N_A5, 3}, {N_G5, 1}, {N_FS5, 2},
  {N_D6, 2}, {N_D6, 2}, {N_CS6, 2}, {N_B5, 2}, {N_A5, 2}, {N_A5, 3}, {N_G5, 1}, {N_FS5, 2},
  {N_FS5, 2}, {N_FS5, 2}, {N_FS5, 2}, {N_FS5, 1}, {N_FS5, 1}, {N_G5, 2}, {N_A5, 6},
  {N_G5, 1}, {N_FS5, 1}, {N_E5, 2}, {N_E5, 2}, {N_E5, 1}, {N_E5, 1}, {N_FS5, 2}, {N_G5, 6},
  {N_FS5, 1}, {N_E5, 1}, {N_D5, 2}, {N_D6, 4}, {N_B5, 2}, {N_A5, 3}, {N_G5, 1},
  {N_FS5, 2}, {N_G5, 2}, {N_FS5, 4}, {N_E5, 4},
  {N_D5, 12},
};

// ひいらぎかざろう（Deck the Halls、ウェールズ民謡）ト長調
const Note DECK_THE_HALLS[] = {
  // Deck the halls with boughs of holly, fa la la la la la la la la
  {N_D6, 6}, {N_C6, 2}, {N_B5, 4}, {N_A5, 4}, {N_G5, 4}, {N_A5, 4}, {N_B5, 4}, {N_G5, 4},
  {N_A5, 2}, {N_B5, 2}, {N_C6, 2}, {N_A5, 2}, {N_B5, 6}, {N_A5, 2}, {N_G5, 4}, {N_FS5, 4}, {N_G5, 8},
  // 'Tis the season to be jolly
  {N_D6, 6}, {N_C6, 2}, {N_B5, 4}, {N_A5, 4}, {N_G5, 4}, {N_A5, 4}, {N_B5, 4}, {N_G5, 4},
  {N_A5, 2}, {N_B5, 2}, {N_C6, 2}, {N_A5, 2}, {N_B5, 6}, {N_A5, 2}, {N_G5, 4}, {N_FS5, 4}, {N_G5, 8},
  // Don we now our gay apparel
  {N_A5, 6}, {N_B5, 2}, {N_C6, 4}, {N_A5, 4}, {N_B5, 6}, {N_C6, 2}, {N_D6, 4}, {N_A5, 4},
  {N_B5, 2}, {N_CS6, 2}, {N_D6, 4}, {N_E6, 2}, {N_FS6, 2}, {N_G6, 4}, {N_FS6, 4}, {N_E6, 4}, {N_D6, 8},
  // Troll the ancient Yuletide carol
  {N_D6, 6}, {N_C6, 2}, {N_B5, 4}, {N_A5, 4}, {N_G5, 4}, {N_A5, 4}, {N_B5, 4}, {N_G5, 4},
  {N_E6, 2}, {N_E6, 2}, {N_E6, 2}, {N_E6, 2}, {N_D6, 6}, {N_C6, 2}, {N_B5, 4}, {N_A5, 4}, {N_G5, 8},
};

// =====================================================================
// 童謡
// =====================================================================

// きらきら星（フランス民謡）
const Note TWINKLE[] = {
  {N_C6, 4}, {N_C6, 4}, {N_G6, 4}, {N_G6, 4}, {N_A6, 4}, {N_A6, 4}, {N_G6, 8},
  {N_F6, 4}, {N_F6, 4}, {N_E6, 4}, {N_E6, 4}, {N_D6, 4}, {N_D6, 4}, {N_C6, 8},
  {N_G6, 4}, {N_G6, 4}, {N_F6, 4}, {N_F6, 4}, {N_E6, 4}, {N_E6, 4}, {N_D6, 8},
  {N_G6, 4}, {N_G6, 4}, {N_F6, 4}, {N_F6, 4}, {N_E6, 4}, {N_E6, 4}, {N_D6, 8},
  {N_C6, 4}, {N_C6, 4}, {N_G6, 4}, {N_G6, 4}, {N_A6, 4}, {N_A6, 4}, {N_G6, 8},
  {N_F6, 4}, {N_F6, 4}, {N_E6, 4}, {N_E6, 4}, {N_D6, 4}, {N_D6, 4}, {N_C6, 8},
};

// かえるの合唱（ドイツ民謡）
const Note KAERU[] = {
  {N_C6, 4}, {N_D6, 4}, {N_E6, 4}, {N_F6, 4}, {N_E6, 4}, {N_D6, 4}, {N_C6, 8},
  {N_E6, 4}, {N_F6, 4}, {N_G6, 4}, {N_A6, 4}, {N_G6, 4}, {N_F6, 4}, {N_E6, 8},
  {N_C6, 4}, {REST, 4}, {N_C6, 4}, {REST, 4}, {N_C6, 4}, {REST, 4}, {N_C6, 4}, {REST, 4},
  {N_C6, 2}, {N_C6, 2}, {N_D6, 2}, {N_D6, 2}, {N_E6, 2}, {N_E6, 2}, {N_F6, 2}, {N_F6, 2},
  {N_E6, 4}, {N_D6, 4}, {N_C6, 8},
};

// ちょうちょう（ドイツ民謡）
const Note CHOUCHOU[] = {
  // ちょうちょう ちょうちょう なのはにとまれ
  {N_G6, 2}, {N_E6, 2}, {N_E6, 4}, {N_F6, 2}, {N_D6, 2}, {N_D6, 4},
  {N_C6, 2}, {N_D6, 2}, {N_E6, 2}, {N_F6, 2}, {N_G6, 2}, {N_G6, 2}, {N_G6, 4},
  // なのはにあいたら さくらにとまれ
  {N_G6, 2}, {N_E6, 2}, {N_E6, 2}, {N_E6, 2}, {N_F6, 2}, {N_D6, 2}, {N_D6, 2}, {N_D6, 2},
  {N_C6, 2}, {N_E6, 2}, {N_G6, 2}, {N_G6, 2}, {N_E6, 2}, {N_E6, 2}, {N_E6, 4},
  // さくらのはなの はなからはなへ
  {N_D6, 2}, {N_D6, 2}, {N_D6, 2}, {N_D6, 2}, {N_D6, 2}, {N_E6, 2}, {N_F6, 4},
  {N_E6, 2}, {N_E6, 2}, {N_E6, 2}, {N_E6, 2}, {N_E6, 2}, {N_F6, 2}, {N_G6, 4},
  // とまれよあそべ あそべよとまれ
  {N_G6, 2}, {N_E6, 2}, {N_E6, 2}, {N_E6, 2}, {N_F6, 2}, {N_D6, 2}, {N_D6, 2}, {N_D6, 2},
  {N_C6, 2}, {N_E6, 2}, {N_G6, 2}, {N_G6, 2}, {N_E6, 2}, {N_E6, 2}, {N_E6, 4},
};

// メリーさんのひつじ（L. メイソン、1830 年代）
const Note MARY_LAMB[] = {
  {N_E6, 4}, {N_D6, 4}, {N_C6, 4}, {N_D6, 4}, {N_E6, 4}, {N_E6, 4}, {N_E6, 8},
  {N_D6, 4}, {N_D6, 4}, {N_D6, 8}, {N_E6, 4}, {N_G6, 4}, {N_G6, 8},
  {N_E6, 4}, {N_D6, 4}, {N_C6, 4}, {N_D6, 4}, {N_E6, 4}, {N_E6, 4}, {N_E6, 4}, {N_E6, 4},
  {N_D6, 4}, {N_D6, 4}, {N_E6, 4}, {N_D6, 4}, {N_C6, 16},
};

// ロンドン橋（イギリス民謡）
const Note LONDON_BRIDGE[] = {
  {N_G6, 3}, {N_A6, 1}, {N_G6, 2}, {N_F6, 2}, {N_E6, 2}, {N_F6, 2}, {N_G6, 4},
  {N_D6, 2}, {N_E6, 2}, {N_F6, 4}, {N_E6, 2}, {N_F6, 2}, {N_G6, 4},
  {N_G6, 3}, {N_A6, 1}, {N_G6, 2}, {N_F6, 2}, {N_E6, 2}, {N_F6, 2}, {N_G6, 4},
  {N_D6, 4}, {N_G6, 4}, {N_E6, 2}, {N_C6, 6},
};

#define SONG(name, arr, tempo) {name, arr, sizeof(arr) / sizeof(arr[0]), tempo}

const Song SONGS[] = {
  SONG("Jingle Bells", JINGLE_BELLS, 110),
  SONG("We Wish You a Merry Christmas", WE_WISH, 100),
  SONG("Silent Night", SILENT_NIGHT, 140),
  SONG("Joy to the World", JOY_TO_THE_WORLD, 120),
  SONG("Deck the Halls", DECK_THE_HALLS, 90),
  SONG("Twinkle Twinkle Little Star", TWINKLE, 130),
  SONG("Kaeru no Gassho", KAERU, 120),
  SONG("Chouchou", CHOUCHOU, 110),
  SONG("Mary Had a Little Lamb", MARY_LAMB, 110),
  SONG("London Bridge", LONDON_BRIDGE, 110),
};
constexpr int NUM_SONGS = sizeof(SONGS) / sizeof(SONGS[0]);
