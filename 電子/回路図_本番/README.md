# E001 回路図（線でつないだ版）

回路図スキル（kairo-sekkei）の作図ルールで描き直した回路図。回路は旧 `../gen_schematic.py`（rev.A + BZ1）がもと。2026-11-13 に MODE ボタン（SW3 + J7 2P）を外付けボタン 2 個（J7 XH 3P：1=LIGHT/IO13、2=MUSIC/IO14、3=GND）に変更したため、`check_vs_old.py` はその差分を出す。

## 変更履歴
- 2026-11-27（Rev5）: U2 の AP63203WU-7（3.3V 固定）がどこも在庫 0 のため、同じピンの可変出力品 AP63200WU-7 に変更。
  - FB に分圧 R22 196k（+3V3→FB3）・R23 62k（FB3→GND）、R22 と並列に C31 100pF。0.8V×(1+196/62)=3.33V
  - L2 4.7µH → 6.8µH（Coilcraft XAL4030-682MEC）。AP63200 は 500kHz（AP63203 は 1.1MHz）
  - 定数はすべて DS41326 Rev.3-2 の表1（3.3V: R1=196k、R2=62k、L=6.8µH、C1=10µF、C2=2×22µF、C3=100nF、C4=100pF）。C7・C10・C11・C9 は今のままで表どおり
  - J3 の型番を GCT USB4105-GF-A → HRO TYPE-C-31-M-12 に（JLCPCB で USB4105 が選べなかったため）。フットプリントは同じ（推奨ランドが同じ）
- 2026-11-22: 入手性のため部品を差し替え（秋月・Mouser で揃えるため）。
  - U4 CH340C → FTDI FT231XS（SSOP-20）。データシート DS_FT231X v1.2 図6.2 の自己給電構成。R18/R19 27Ω、C27/C28 47pF、R20/R21（VBUS 検出 4.7k/10k → RESET#）、C29 100nF（3V3OUT）、C30 4.7uF を追加
  - J3 HRO TYPE-C-31-M-12 → GCT USB4105-GF-A（メーカー推奨ランド。パッドの位置は HRO と同じ）
  - BZ1 UGCM1205X → Same Sky CEM-1203(42)（外部駆動、ピン間隔 6.5mm）
  - `check_vs_old.py` の差分には、この変更分も出る

## ファイル
- `circuit.py` … 部品と接続の定義（回路を変えるときはここ）
- `gen_main_sch.py` … 配置・配線（座標は G = 2.54mm 単位）
- `lib_xmas.py` … シンボル・デバイス、`pkgs_xmas.py` … パッケージ（旧版と同一）
- `sch_draw.py` … 作図エンジン（スキル同梱、変更しない）
- `check_vs_old.py` … 旧回路とパッド単位で照合
- 出力: `E001_クリスマスツリー制御基板.sch`、`E001_ネットリスト.csv`、`E001_BOM.csv`、`sheet1.png` / `sheet2.png`（Fusion で書き出した確認画像）

## 再生成
```
uv run -q --with matplotlib python gen_main_sch.py E001_クリスマスツリー制御基板.sch E001_ネットリスト.csv E001_BOM.csv preview_sheet
python check_vs_old.py E001_クリスマスツリー制御基板.sch
```
回路を意図して変えたら、`check_vs_old.py` の照合は差分として出る（旧版を基準にしているため）。

## シート構成
1. 電源（9V電池 → D1 → VIN、AP63205 5V / AP63200 3.3V）、LED出力、音声
2. USB-C（GCT USB4105）/ FT231XS、自動書込み回路、ESP32、外付けボタン（LIGHT / MUSIC）、拡張ヘッダ

シート間は旗形のタグ（USB_VBUS、EN_5V、LED_DATA_3V3、AUDIO_PWM、AMP_SD）でつなぐ。
