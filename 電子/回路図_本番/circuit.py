# -*- coding: utf-8 -*-
"""E001 クリスマスツリー制御基板 の回路定義（部品・接続）。図面の描き方は gen_main_sch.py 側。
部品を足す・つなぎ替えるときはここを直し、gen_main_sch.py の配置・配線も合わせる。
内容は旧 gen_schematic.py（rev.A + BZ1）と同じ。照合は check_vs_old.py。
"""
IC, PAS = "ic", "pas"       # 回路側のライブラリ名（gen_main_sch.py で xmas_ic / xmas_pas に対応づける）
S1, S2 = "1 電源・LED・音声", "2 USB・MCU"
SHEETS = [S1, S2]

parts = []      # dict(name, lib, ds, dev, value, sheet, desc, mpn)
conn = {}       # (part, pin) -> net
NC = set()      # (part, pin) 意図的に未接続

PIN12 = {"CPOL": ("+", "-"), "D_SCHOTTKY": ("A", "C"), "BUZZER": ("+", "-")}


def P(name, lib, ds, dev, value, sheet, pins, mpn="", note="", nc=()):
    desc = " / ".join(x for x in (("MPN " + mpn) if mpn else "", note) if x)
    parts.append(dict(name=name, lib=lib, ds=ds, dev=dev, value=value, sheet=sheet, desc=desc, mpn=mpn, note=note))
    for pin, net in pins.items():
        conn[(name, pin)] = net
    for pin in nc:
        NC.add((name, pin))


def two(name, ds, dev, value, sheet, n1, n2, mpn="", note=""):
    p1, p2 = PIN12.get(ds, ("1", "2"))
    P(name, PAS, ds, dev, value, sheet, {p1: n1, p2: n2}, mpn, note)


# =============================================================== SHEET 1: 電源
two("D1", "D_SCHOTTKY", "SMA", "SS34", S1, "BAT_SW", "VIN", "SS34 (40V 3A)", "逆接保護/OR")
P("J1", PAS, "CONN_2", "XH", "BAT 9V", S1, {"1": "BAT+", "2": "GND"}, "B2B-XH-A", "9V電池スナップ接続")
P("J2", PAS, "CONN_2", "XH", "POWER SW", S1, {"1": "BAT+", "2": "BAT_SW"}, "B2B-XH-A", "外付け電源スイッチ(パネル取付)")
two("C1", "CPOL", "RAD8", "100uF/16V", S1, "VIN", "GND", "", "電池内部抵抗対策のバルク")
two("C2", "C", "1206", "10uF/25V", S1, "VIN", "GND", "X5R/X7R 25V")
two("C3", "C", "0603", "100nF", S1, "VIN", "GND")
two("D2", "D_SCHOTTKY", "SMA", "SS14", S1, "USB_VBUS", "VIN", "SS14 (40V 1A)", "USB→VIN")

P("U1", IC, "AP6320X", "TSOT26", "AP63205WU-7", S1,
  {"VIN": "VIN", "EN": "EN_5V", "GND": "GND", "BST": "BST5", "SW": "SW5", "FB": "+5V"}, "AP63205WU-7", "5V 2A")
two("C12", "C", "1206", "10uF/25V", S1, "VIN", "GND", "X5R/X7R 25V", "U1入力")
two("R5", "R", "0603", "100k", S1, "EN_5V", "GND", "", "5V既定OFF")
two("C4", "C", "0603", "100nF", S1, "BST5", "SW5", "", "ブートストラップ")
two("L1", "L", "5050", "4.7uH", S1, "SW5", "+5V", "Würth 74438357047", "WE-MAPI 4030 Isat 4.15A RDC 44mΩ。AP63205 DS 表3")
two("C5", "C", "0805", "22uF/10V", S1, "+5V", "GND")
two("C6", "C", "0805", "22uF/10V", S1, "+5V", "GND")

# Rev5（2026-11-27）: AP63203WU-7 が入手できないため、同じピンの可変出力品 AP63200WU-7（500kHz、軽負荷 PFM）に変更。
# 出力電圧は FB の分圧で決める。定数は DS41326 表1 の 3.3V（R1=196k、R2=62k、L=6.8µH、C4=100pF）
P("U2", IC, "AP6320X", "TSOT26", "AP63200WU-7", S1,
  {"VIN": "VIN", "EN": "VIN", "GND": "GND", "BST": "BST3", "SW": "SW3", "FB": "FB3"}, "AP63200WU-7", "3.3V 2A（R22/R23 で設定）")
two("R22", "R", "0603", "196k", S1, "+3V3", "FB3", "", "U2 FB 上側。Vout=0.8V×(1+R22/R23)=3.33V（DS41326 表1 R1）")
two("R23", "R", "0603", "62k", S1, "FB3", "GND", "", "U2 FB 下側（DS41326 表1 R2）")
two("C31", "C", "0603", "100pF", S1, "+3V3", "FB3", "", "R22 と並列のフィードフォワード（DS41326 表1 C4）")
two("C7", "C", "1206", "10uF/25V", S1, "VIN", "GND", "X5R/X7R 25V")
two("C8", "C", "0603", "100nF", S1, "VIN", "GND")
two("C9", "C", "0603", "100nF", S1, "BST3", "SW3", "", "ブートストラップ")
two("L2", "L", "5050", "6.8uH", S1, "SW3", "+3V3", "Coilcraft XAL4030-682MEC",
    "AP63200 3.3V は DS41326 表1 で 6.8µH。4×4mm、Isat 3.6A")
two("C10", "C", "0805", "22uF/10V", S1, "+3V3", "GND")
two("C11", "C", "0805", "22uF/10V", S1, "+3V3", "GND")

# =============================================================== SHEET 1: LED
P("U6", IC, "74AHCT1G125", "DBV", "74AHCT1G125", S1,
  {"A": "LED_DATA_3V3", "OE#": "GND", "GND": "GND", "Y": "LED_DATA_5V", "VCC": "+5V"}, "SN74AHCT1G125DBVR")
two("C18", "C", "0603", "100nF", S1, "+5V", "GND", "", "U6 VCC")
two("R8", "R", "0603", "100k", S1, "LED_DATA_3V3", "GND", "", "起動中のデータ線固定")
two("R9", "R", "0603", "330", S1, "LED_DATA_5V", "LED_DIN", "", "ダンピング抵抗")
P("J5", PAS, "CONN_3", "XH", "LED", S1, {"1": "+5V", "2": "LED_DIN", "3": "GND"}, "B3B-XH-A", "WS2812Bストリップへ")
two("C19", "CPOL", "RAD8", "470uF/10V", S1, "+5V", "GND", "", "LED突入電流用 J5直近")

# =============================================================== SHEET 1: 音声
two("R10", "R", "0603", "1k", S1, "AUDIO_PWM", "AUD_LPF")
two("C20", "C", "0603", "10nF", S1, "AUD_LPF", "GND")
two("R11", "R", "0603", "10k", S1, "AUD_LPF", "AUD_ATT", "", "音量調整")
two("R12", "R", "0603", "1k", S1, "AUD_ATT", "GND")
two("C21", "C", "0603", "1uF", S1, "AUD_ATT", "AMP_INP", "", "DCカット")
two("C22", "C", "0603", "1uF", S1, "AMP_INN", "GND", "", "DCカット")
two("R13", "R", "0603", "100k", S1, "AMP_SD", "GND", "", "既定シャットダウン")
P("U7", IC, "PAM8302A", "MSOP8", "PAM8302AASCR", S1,
  {"IN+": "AMP_INP", "IN-": "AMP_INN", "SD#": "AMP_SD", "GND": "GND", "VO+": "SPK+", "VO-": "SPK-", "VDD": "+5V"},
  "PAM8302AASCR")
P("BZ1", PAS, "BUZZER", "CEM1203", "CEM-1203(42)", S1, {"+": "SPK+", "-": "SPK-"}, "Same Sky CEM-1203(42)",
  "マグネチックブザー φ12 外部駆動 定格3.5Vo-p(動作3-5Vo-p) 2048Hz 42Ω ピッチ6.5mm")
two("C23", "C", "0805", "10uF/10V", S1, "+5V", "GND", "", "U7 VDD")
two("C24", "C", "0603", "100nF", S1, "+5V", "GND", "", "U7 VDD")

# =============================================================== SHEET 2: USB / 書込み
P("J3", IC, "USB_C", "USB4105", "USB-C", S2,
  {"VBUS": "USB_VBUS", "CC1": "CC1", "CC2": "CC2", "D+@A6": "USB_DP", "D+@B6": "USB_DP", "D-@A7": "USB_DN",
   "D-@B7": "USB_DN", "SHIELD": "GND", "GND": "GND"}, "TYPE-C-31-M-12 (HRO)", "GCT USB4105-GF-A とランド共通")
two("R1", "R", "0603", "5.1k", S2, "CC1", "GND")
two("R2", "R", "0603", "5.1k", S2, "CC2", "GND")
P("U3", IC, "USBLC6-2SC6", "SOT23-6", "USBLC6-2SC6", S2,
  {"I/O1@1": "USB_DP", "I/O1@6": "USB_DP", "I/O2@3": "USB_DN", "I/O2@4": "USB_DN", "VBUS": "USB_VBUS", "GND": "GND"},
  "USBLC6-2SC6")
# U4 FT231XS: データシート DS_FT231X v1.2 図6.2「自己給電構成」どおり。VCC=+3.3V のときは 3V3OUT も 3.3V を入れる（表3.4 注）
P("U4", IC, "FT231XS", "SSOP20", "FT231XS", S2,
  {"VCC": "+3V3", "3V3OUT": "+3V3", "VCCIO": "+3V3", "USBDP": "FT_DP", "USBDM": "FT_DN", "RESET#": "FT_RST",
   "GND": "GND", "TXD": "U0RXD", "RXD": "U0TXD", "DTR#": "DTR", "RTS#": "RTS"}, "FT231XS-U",
  "自己給電構成(DS 図6.2)。VCC=3V3OUT=VCCIO=+3.3V",
  nc=("CTS#", "DSR#", "DCD#", "RI#", "CBUS0", "CBUS1", "CBUS2", "CBUS3"))
two("R18", "R", "0603", "27", S2, "USB_DP", "FT_DP", "", "DS 図6.2")
two("R19", "R", "0603", "27", S2, "USB_DN", "FT_DN", "", "DS 図6.2")
two("C27", "C", "0603", "47pF", S2, "FT_DP", "GND", "", "DS 図6.2")
two("C28", "C", "0603", "47pF", S2, "FT_DN", "GND", "", "DS 図6.2")
two("R20", "R", "0603", "4.7k", S2, "USB_VBUS", "FT_RST", "", "VBUS検出 DS 図6.2")
two("R21", "R", "0603", "10k", S2, "FT_RST", "GND", "", "VBUS検出 DS 図6.2")
two("C13", "C", "0603", "100nF", S2, "+3V3", "GND", "", "U4 VCC")
two("C14", "C", "0603", "100nF", S2, "+3V3", "GND", "", "U4 VCCIO")
two("C29", "C", "0603", "100nF", S2, "+3V3", "GND", "", "U4 3V3OUT")
two("C30", "C", "0603", "4.7uF", S2, "+3V3", "GND", "10V以上", "U4 VCC (DS 図6.2)")
P("Q1", PAS, "NPN", "SOT23", "MMBT3904", S2, {"B": "Q1_B", "C": "EN", "E": "RTS"}, "MMBT3904")
P("Q2", PAS, "NPN", "SOT23", "MMBT3904", S2, {"B": "Q2_B", "C": "IO0", "E": "DTR"}, "MMBT3904")
two("R3", "R", "0603", "10k", S2, "DTR", "Q1_B")
two("R4", "R", "0603", "10k", S2, "RTS", "Q2_B")

# =============================================================== SHEET 2: ESP32
P("U5", IC, "ESP32-WROOM-32E", "N16", "ESP32-WROOM-32E-N16", S2,
  {"3V3": "+3V3", "EN": "EN", "IO0": "IO0", "IO32": "EXP_IO32", "IO33": "EXP_IO33", "IO25": "AUDIO_PWM",
   "IO26": "AMP_SD", "IO27": "EN_5V", "GND": "GND", "TXD0/IO1": "U0TXD", "RXD0/IO3": "U0RXD", "IO4": "LED_DATA_3V3",
   "IO21": "EXP_IO21", "IO22": "EXP_IO22", "IO13": "BTN_LIGHT", "IO14": "BTN_MUSIC"}, "ESP32-WROOM-32E-N16",
  nc=("IO2", "IO5", "IO12", "IO15", "IO16", "IO17", "IO18", "IO19", "IO23", "IO34", "IO35", "IO36/VP", "IO39/VN"))
two("C15", "C", "0805", "22uF/10V", S2, "+3V3", "GND", "", "モジュール直近")
two("C16", "C", "0603", "100nF", S2, "+3V3", "GND", "", "モジュール直近")
two("R6", "R", "0603", "10k", S2, "+3V3", "EN")
two("C17", "C", "0603", "1uF", S2, "EN", "GND", "", "EN遅延")
P("SW1", PAS, "TACT", "6X6", "RESET", S2, {"1": "EN", "2": "GND"})
two("R7", "R", "0603", "10k", S2, "+3V3", "IO0")
P("SW2", PAS, "TACT", "6X6", "BOOT", S2, {"1": "IO0", "2": "GND"})
# 外付けボタン 2 個（ユニバーサル基板に載せて J7 へ。押すと Low）
two("R14", "R", "0603", "10k", S2, "+3V3", "BTN_LIGHT", "", "LIGHTプルアップ")
two("C25", "C", "0603", "100nF", S2, "BTN_LIGHT", "GND", "", "チャタリング対策(τ=1ms)")
two("R16", "R", "0603", "1k", S2, "BTN_LIGHT", "BTN_LIGHT_EXT", "", "外部配線の保護")
two("R15", "R", "0603", "10k", S2, "+3V3", "BTN_MUSIC", "", "MUSICプルアップ")
two("C26", "C", "0603", "100nF", S2, "BTN_MUSIC", "GND", "", "チャタリング対策(τ=1ms)")
two("R17", "R", "0603", "1k", S2, "BTN_MUSIC", "BTN_MUSIC_EXT", "", "外部配線の保護")
P("J7", PAS, "CONN_3", "XH", "BUTTONS", S2, {"1": "BTN_LIGHT_EXT", "2": "BTN_MUSIC_EXT", "3": "GND"}, "B3B-XH-A",
  "外付けボタン 1=LIGHT(ツリーの光り方) 2=MUSIC(ブザーの曲) 3=GND")
P("J4", PAS, "CONN_6", "HDR", "EXPANSION", S2,
  {"1": "+3V3", "2": "EXP_IO32", "3": "EXP_IO33", "4": "EXP_IO21", "5": "EXP_IO22", "6": "GND"}, "", "拡張(ボタン/センサ/I2C等)")
