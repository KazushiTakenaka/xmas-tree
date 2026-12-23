# xmas-tree（E001 クリスマスツリー）

3D プリントのツリーに LED テープとスピーカーを入れ、ESP32 で光らせて曲を鳴らすクリスマスツリー。
ケース（3D プリント）・制御基板・ファームウェアをすべてこのリポジトリに入れている。

- 光り方 10 種類、クリスマスの曲など 10 曲（どれも著作権の切れた曲）
- モードは 3 つ: **光だけ / 音だけ / 光と音**（曲に合わせて LED が光る）
- 外付けのボタン 2 個（LIGHT / MUSIC）で操作。設定は電源を切っても残る
- 電源は 9V 電池か USB-C（単 4 電池 4 本用の底蓋もある）

使い方は **[取扱説明書（Web ページ）](https://kazushitakenaka.github.io/xmas-tree/取扱説明書/)** を見てください。

![回路図 1 枚目](電子/回路図_本番/sheet1.png)

## フォルダ構成

| 場所 | 中身 |
|---|---|
| `M00x_*.stl` / `.3mf` | 3D プリントの部品（下の表） |
| `CAD/` | 台座・底蓋などを作る・調べる Python スクリプト（Fusion の中で実行。別に用意した補助ライブラリ `fusion_parts` を使う） |
| `firmware/` | ESP32 のプログラム（PlatformIO）→ [firmware/README.md](firmware/README.md) |
| `電子/回路図_本番/` | 回路図（Fusion Electronics / EAGLE 形式 .sch）とネットリスト・BOM → [README](電子/回路図_本番/README.md) |
| `電子/基板_本番/` | 基板（.brd、62×50mm・2 層）とコネクタの説明 → [README](電子/基板_本番/README.md) |
| `電子/発注/` | ガーバー、JLCPCB 実装用の BOM・CPL、秋月の注文リスト → [README](電子/発注/README.md) |
| `取扱説明書/` | 取扱説明書（HTML）→ [Web ページで開く](https://kazushitakenaka.github.io/xmas-tree/取扱説明書/) |

## 3D プリント部品

| ファイル | 部品 |
|---|---|
| `M001_ツリー外殻` | ツリーの外殻 |
| `M004_星` | てっぺんの星 |
| `M005_角型台座` | 台座（中に基板と電池が入る。上にツリー外殻を差し込む） |
| `M006_底蓋_9V電池` | 底蓋（9V 電池用） |
| `M007_底蓋_単4電池4本` | 底蓋（単 4 電池 4 本用） |

使う底蓋は、M006 か M007 のどちらか一方。

## 電子回路

- マイコン: ESP32-WROOM-32E-N16
- USB シリアル: FTDI FT231XS（USB-C。ボタンを押さずに書き込める）
- 電源: 9V 電池 → AP63205（5V）/ AP63200（3.3V）。USB-C からも動く
- LED: アドレス指定できる LED テープ（80 個）、5V にレベル変換（74AHCT1G125）
- 音: PWM → D 級アンプ PAM8302

**基板は Rev5 を使う**（ガーバーは `電子/発注/E001_xmas_Rev5_gerber.zip`）。Rev4 は 3.3V レギュレータが違う古い版。

## ファームウェアの書き込み

[PlatformIO](https://platformio.org/) が必要。USB-C をつないで:

```
cd firmware
pio run -t upload
pio device monitor      # 115200bps
```

ライブラリ（FastLED）は最初のビルドで自動で入る。LED の数・明るさ・音量は `firmware/include/config.h` で変える。
くわしくは [firmware/README.md](firmware/README.md)。

## ライセンス

[MIT License](LICENSE)。ケースのデータ・回路図・基板・プログラムのどれも、自由に使って、改造して、配ってかまいません。
