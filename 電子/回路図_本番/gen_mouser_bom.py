# -*- coding: utf-8 -*-
"""Mouser 発注用 BOM（CSV）を作る。基板の部品は circuit.py から、相手側コネクタは OFFBOARD から。
JLCPCB で実装してもらう部品（jlc_parts.py）は外す。残るのは手はんだの部品だけ。
秋月電子で買う部品（AKIZUKI）も Mouser の BOM から外し、同じフォルダの E001_秋月_部品.csv に出す（無ければ作らない）。

使い方: python gen_mouser_bom.py <出力.csv> [台数=5]
Mouser の「BOM ツール」に CSV をアップロードすると、メーカー型番（Mfr Part Number）で照合される。
"""
import csv
import math
import re
import sys
from collections import OrderedDict

import circuit as C
from jlc_parts import jlc

out = sys.argv[1]
SETS = int(sys.argv[2]) if len(sys.argv) > 2 else 5

# (deviceset, value) -> (メーカー, 型番, 説明)
GENERIC = {
    ("R", "5.1k"): ("YAGEO", "RC0603FR-075K1L", "厚膜チップ抵抗 0603 5.1kΩ 1%"),
    ("R", "100k"): ("YAGEO", "RC0603FR-07100KL", "厚膜チップ抵抗 0603 100kΩ 1%"),
    ("R", "330"): ("YAGEO", "RC0603FR-07330RL", "厚膜チップ抵抗 0603 330Ω 1%"),
    ("R", "1k"): ("YAGEO", "RC0603FR-071KL", "厚膜チップ抵抗 0603 1kΩ 1%"),
    ("R", "10k"): ("YAGEO", "RC0603FR-0710KL", "厚膜チップ抵抗 0603 10kΩ 1%"),
    ("R", "27"): ("YAGEO", "RC0603FR-0727RL", "厚膜チップ抵抗 0603 27Ω 1%"),
    ("R", "4.7k"): ("YAGEO", "RC0603FR-074K7L", "厚膜チップ抵抗 0603 4.7kΩ 1%"),
    # GRM188R71H104KA93D・GRM188R61E105KA12D は Mouser で入荷待ち → 秋月で買える同じ 0603（1608）品に替えた
    ("C", "100nF"): ("Murata", "GCM188L81H104KA57", "積層セラミック 0603 100nF 50V X8L"),
    ("C", "10nF"): ("Murata", "GRM188R71H103KA01D", "積層セラミック 0603 10nF 50V X7R"),
    ("C", "1uF"): ("Murata", "GRM188B31E105KA75", "積層セラミック 0603 1µF 25V B（X5R 相当）"),
    ("C", "47pF"): ("Murata", "GRM1885C1H470JA01D", "積層セラミック 0603 47pF 50V C0G"),
    ("C", "4.7uF"): ("Murata", "GRM188R61A475KE15D", "積層セラミック 0603 4.7µF 10V X5R"),
    # GRM21BR61A226ME44L は Mouser で入荷待ち → 秋月の 25V 品（同じ 0805/2012）
    ("C", "22uF/10V"): ("Murata", "GRM21BR61E226ME44", "積層セラミック 0805 22µF 25V X5R（回路の 10V 以上）"),
    ("C", "10uF/10V"): ("Murata", "GRM21BR61A106KE19L", "積層セラミック 0805 10µF 10V X5R"),
    ("C", "10uF/25V"): ("Murata", "GRM31CR71E106KA12L", "積層セラミック 1206 10µF 25V X7R"),
    # EEU-FR1V101 は Mouser に無かったため FC シリーズ（Mouser 667-EEU-FC1V101、φ8×11）
    # 2026-11-28: C1・C19 は秋月で買う（ルビコン）。Mouser なら Panasonic EEU-FC1V101 / EEU-FR1A471（どちらも φ8 ピッチ 3.5mm）
    ("CPOL", "100uF/16V"): ("Rubycon", "50PX100MEFC8X11.5", "アルミ電解 100µF 50V φ8×11.5 ピッチ3.5mm（回路の 16V 以上）"),
    ("CPOL", "470uF/10V"): ("Rubycon", "16WXA470MEFC8X9", "アルミ電解 470µF 16V 低インピーダンス φ8×9 ピッチ3.5mm"),
    ("L", "4.7uH"): ("Würth Elektronik", "74438357047", "パワーインダクタ WE-MAPI 4030 4.7µH Isat 4.15A 44mΩ"),
    ("L", "6.8uH"): ("Coilcraft", "XAL4030-682MEC", "パワーインダクタ XAL4030 6.8µH Isat 3.6A"),
    ("R", "196k"): ("YAGEO", "RC0603FR-07196KL", "厚膜チップ抵抗 0603 196kΩ 1%"),
    ("R", "62k"): ("YAGEO", "RC0603FR-0762KL", "厚膜チップ抵抗 0603 62kΩ 1%"),
    ("C", "100pF"): ("Murata", "GRM1885C1H101JA01D", "積層セラミック 0603 100pF 50V C0G"),
    ("TACT", "RESET"): ("Omron", "B3F-1000", "タクトスイッチ 6×6mm スルーホール"),
    ("TACT", "BOOT"): ("Omron", "B3F-1000", "タクトスイッチ 6×6mm スルーホール"),
    ("CONN_6", "EXPANSION"): ("Würth Elektronik", "61300611121", "ピンヘッダ 1×6 2.54mm ストレート"),
}
# 部品名 -> (メーカー, 型番, 説明)。circuit.py の MPN 欄が型番になっていない部品
BYREF = {
    # SS34-E3/57T は SMC（57T = SMC）でフットプリントに載らない。SMA の 3A 品は SSA34
    "D1": ("Vishay", "SSA34-E3/61T", "ショットキー 40V 3A SMA"),
    "D2": ("Vishay", "SS14-E3/61T", "ショットキー 40V 1A SMA"),
    "Q1": ("onsemi", "MMBT3904LT1G", "NPN トランジスタ SOT-23"),
    "Q2": ("onsemi", "MMBT3904LT1G", "NPN トランジスタ SOT-23"),
    "U1": ("Diodes Inc.", "AP63205WU-7", "降圧 DC-DC 5V 2A TSOT-26"),
    "U2": ("Diodes Inc.", "AP63200WU-7", "降圧 DC-DC 可変 2A TSOT-26（R22/R23 で 3.3V）"),
    "U3": ("STMicroelectronics", "USBLC6-2SC6", "USB ESD 保護 SOT-23-6"),
    # FT231XS-U は Mouser で入荷待ち → 秋月の FT231XS-R（同じ SSOP-20、梱包違い）
    "U4": ("FTDI", "FT231XS-R", "USB-UART SSOP-20（届いたら FT_PROG で自己給電に設定）"),
    "U5": ("Espressif", "ESP32-WROOM-32E-N16", "ESP32 モジュール 16MB Flash"),
    "U6": ("Texas Instruments", "SN74AHCT1G125DBVR", "シングルバッファ（3.3V→5V 変換）SOT-23-5"),
    "U7": ("Diodes Inc.", "PAM8302AASCR", "D級アンプ 2.5W MSOP-8"),
    "J1": ("JST", "B2B-XH-A(LF)(SN)", "XH ヘッダ 2P トップ（電池）"),
    "J2": ("JST", "B2B-XH-A(LF)(SN)", "XH ヘッダ 2P トップ（電源スイッチ）"),
    "J3": ("HRO", "TYPE-C-31-M-12", "USB Type-C レセプタクル USB2.0 16P（GCT USB4105-GF-A と同じランド）"),
    "J5": ("JST", "B3B-XH-A(LF)(SN)", "XH ヘッダ 3P トップ（LED）"),
    "J7": ("JST", "B3B-XH-A(LF)(SN)", "XH ヘッダ 3P トップ（ボタン）"),
    "BZ1": ("Same Sky", "CEM-1203(42)", "マグネチックブザー φ12 外部駆動"),
}
# 基板の外で使う相手側コネクタ（1 台分の数）
OFFBOARD = [
    ("JST", "XHP-2", "XH ハウジング 2P（J1・J2 の相手側）", 2, "-"),
    ("JST", "XHP-3", "XH ハウジング 3P（J5・J7 の相手側）", 2, "-"),
    ("JST", "SXH-001T-P0.6", "XH 圧着コンタクト AWG26-22（2P×2＋3P×2 で 10 個）", 10, "-"),
]


# 秋月電子で買う型番 -> (販売コード, 1 パックの数, 確認時点の価格・税込)。全部「在庫あり」を確認
AKIZUKI = {
    # 2026-11-28 確認。JLCPCB 実装にしたあとで秋月で買うのはこの 2 つ
    "50PX100MEFC8X11.5": ("117905", 1, "1個 ¥20"),
    "16WXA470MEFC8X9": ("108426", 1, "1個 ¥10"),
    "FT231XS-R": ("106713", 1, "1個 ¥370"),  # U4。2026-11-28 確認（在庫 2000）
    # 以下は 2026-11-27 確認。今は JLCPCB が実装するので使わない（手はんだに戻すとき用）
    "GCM188L81H104KA57": ("116143", 40, "40個入 ¥110"),
    "GRM188B31E105KA75": ("130397", 40, "40個入 ¥100"),
    "GRM21BR61E226ME44": ("108240", 10, "10個入 ¥120"),
}
# 秋月の「一括注文」→「スペースorタブ区切り入力フォーム(ブランケットオーダー)」にそのまま貼れる形（1 行に「販売コード 数量」）
AKIZUKI_TXT = "E001_秋月_ブランケットオーダー.txt"

# LCSC（lcsc.com）で買って手はんだする型番 -> (LCSC 番号, 確認時点の在庫)。2026-11-28 確認
# （2026-11-28 時点では BZ1 を JLCPCB で付けるので、jlc_parts.py にある間はここは使われない）
LCSC = {"CEM-1203(42)": ("C3812098", 63)}
LCSC_CSV = "E001_LCSC_部品.csv"

# 手持ちがあるので発注しない型番（2026-11-26: JST XH、2026-11-28: タクトスイッチ・ピンヘッダ・ESP32）
SKIP = {"B2B-XH-A(LF)(SN)", "B3B-XH-A(LF)(SN)", "XHP-2", "XHP-3", "SXH-001T-P0.6",
        "B3F-1000", "61300611121", "ESP32-WROOM-32E-N16"}  # 2026-11-28: ESP32 も手持ち


def spare(ds, n):
    """5 台分に足す予備の数"""
    if ds in ("R", "C"):
        return max(5, math.ceil(n * 0.2))
    if ds in ("D_SCHOTTKY", "NPN") or n <= 0:
        return 2
    if ds == "CPOL":
        return 1
    return 0


def natural(ref):
    m = re.match(r"([A-Z]+)(\d+)", ref)
    return (m.group(1), int(m.group(2)))


rows = OrderedDict()
for p in C.parts:
    if p["lib"] == "xmas_supply" or p["name"].startswith(("GND", "PWR", "FRAME")):
        continue
    ref = p["name"]
    if jlc(p):
        continue  # JLCPCB が実装する
    if ref in BYREF:
        mfr, mpn, desc = BYREF[ref]
    else:
        key = (p["ds"], p["value"])
        assert key in GENERIC, ("型番が決まっていない部品", ref, key)
        mfr, mpn, desc = GENERIC[key]
    r = rows.setdefault(mpn, dict(mfr=mfr, mpn=mpn, desc=desc, ds=p["ds"], refs=[]))
    r["refs"].append(ref)

import os

akizuki = []
lcsc = []
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["No", "Manufacturer", "Mfr Part Number", "Description", "Qty per Board",
                "Order Qty (%d sets + spare)" % SETS, "Refs"])
    no = 0
    for r in sorted(rows.values(), key=lambda r: natural(sorted(r["refs"], key=natural)[0])):
        if r["mpn"] in SKIP:
            continue
        n = len(r["refs"]) * SETS
        refs = sorted(r["refs"], key=natural)
        if r["mpn"] in AKIZUKI:
            akizuki.append((r, len(refs), n + spare(r["ds"], n), refs))
            continue
        if r["mpn"] in LCSC:
            lcsc.append((r, len(refs), n + spare(r["ds"], n), refs))
            continue
        no += 1
        w.writerow([no, r["mfr"], r["mpn"], r["desc"], len(refs), n + spare(r["ds"], n), " ".join(refs)])
    for mfr, mpn, desc, per, refs in OFFBOARD:
        if mpn in SKIP:
            continue
        no += 1
        n = per * SETS
        w.writerow([no, mfr, mpn, desc, per, n + (10 if mpn.startswith("SXH") else 2), "基板外"])
print("lines", no, "->", out)
if no == 0:
    os.remove(out)  # Mouser で買う物がないときはファイルを残さない
    print("mouser: none (removed)", out)

lc_out = os.path.join(os.path.dirname(out), LCSC_CSV)
if not lcsc and os.path.exists(lc_out):
    os.remove(lc_out)  # LCSC で買う物がないときはファイルを残さない
if lcsc:
    with open(lc_out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["No", "LCSC Part #", "Manufacturer", "Mfr Part Number", "Description", "Qty per Board",
                    "Order Qty (%d sets)" % SETS, "確認時点の在庫", "Refs"])
        for i, (r, per, need, refs) in enumerate(lcsc, 1):
            code, stock = LCSC[r["mpn"]]
            w.writerow([i, code, r["mfr"], r["mpn"], r["desc"], per, need, stock, " ".join(refs)])
    print("lcsc", len(lcsc), "->", lc_out)

ak_out = os.path.join(os.path.dirname(out), AKIZUKI_TXT)
if not akizuki:
    print("akizuki: none")
    sys.exit()
with open(ak_out, "w", newline="\r\n", encoding="ascii") as f:
    for r, per, need, refs in akizuki:
        code, pack, price = AKIZUKI[r["mpn"]]
        f.write("%s %d\n" % (code, math.ceil(need / pack)))  # 数量はパック数（秋月は販売単位で数える）
print("akizuki", len(akizuki), "->", ak_out)
