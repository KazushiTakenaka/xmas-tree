# -*- coding: utf-8 -*-
"""JLCPCB で実装してもらう部品の LCSC 番号（JLCPCB Part #）。gen_jlc_bom.py と gen_mouser_bom.py が使う。

ここに載っている部品は JLCPCB が付ける → Mouser・秋月の BOM からは外れる。
ここに無い部品（スルーホール部品）と JLC_DNP の部品は手はんだ → Mouser の BOM に入る。
在庫・種類は 2026-11-27 に JLCPCB の部品検索で確認（basic = Basic 部品、pref = Preferred Extended、ext = Extended）。
"""

# (deviceset, value) -> (LCSC 番号, 型番, 種類, 確認時点の在庫)
JLC_GENERIC = {
    ("R", "5.1k"): ("C23186", "0603WAF5101T5E", "basic", 17449801),
    ("R", "10k"): ("C25804", "0603WAF1002T5E", "basic", 39846791),
    ("R", "100k"): ("C25803", "0603WAF1003T5E", "basic", 12037856),
    ("R", "330"): ("C23138", "0603WAF3300T5E", "basic", 2285817),
    ("R", "1k"): ("C21190", "0603WAF1001T5E", "basic", 37611638),
    ("R", "27"): ("C25190", "0603WAF270JT5E", "pref", 684475),
    ("R", "4.7k"): ("C23162", "0603WAF4701T5E", "basic", 18007653),
    ("C", "100nF"): ("C14663", "CC0603KRX7R9BB104（50V X7R）", "basic", 42276421),
    ("C", "10nF"): ("C57112", "0603B103K500NT（50V X7R）", "basic", 4144288),
    ("C", "1uF"): ("C15849", "CL10A105KB8NNNC（50V X5R）", "basic", 11259982),
    ("C", "47pF"): ("C1671", "CL10C470JB8NNNC（50V C0G）", "basic", 1041712),
    ("C", "4.7uF"): ("C19666", "CL10A475KO8NNNC（16V X5R）", "basic", 2927817),
    ("C", "22uF/10V"): ("C45783", "CL21A226MAQNNNE（0805 25V X5R）", "basic", 4431112),
    ("C", "10uF/10V"): ("C15850", "CL21A106KAYNNNE（0805 25V X5R）", "basic", 9167103),
    ("C", "10uF/25V"): ("C13585", "CL31A106KBHNNNE（1206 50V X5R）", "basic", 3711553),
    ("L", "4.7uH"): ("C6707914", "Würth 74438357047", "ext", 935),
    # Rev5: L2 は AP63200（500kHz）の DS41326 表1 で 6.8µH。4×4mm、Isat 3.6A
    ("L", "6.8uH"): ("C3040663", "Coilcraft XAL4030-682MEC", "ext", 2320),
    ("R", "196k"): ("C22930", "0603WAF1963T5E", "ext", 39613),
    ("R", "62k"): ("C23221", "0603WAF6202T5E", "pref", 165839),
    ("C", "100pF"): ("C14858", "CL10C101JB8NNNC（50V C0G）", "basic", 5353277),
    ("NPN", "MMBT3904"): ("C20526", "MMBT3904（CJ）", "basic", 3988888),
    # SSA34-E3/61T（Vishay、C466998）でもよいが Extended。MDD の SS34 は SMA の Basic 部品
    ("D_SCHOTTKY", "SS34"): ("C8678", "SS34（MDD、SMA）", "basic", 2204524),
    ("D_SCHOTTKY", "SS14"): ("C2480", "SS14（MDD、SMA）", "basic", 1045616),
}
# 部品名 -> (LCSC 番号, 型番, 種類, 確認時点の在庫)
JLC_BYREF = {
    "U1": ("C2071056", "AP63205WU-7", "ext", 30167),
    # Rev5: AP63203WU-7 は在庫 0（JLCPCB・Mouser・Digi-Key とも、2026-11-27）のため、同じピンの可変出力品に変更
    "U2": ("C2071868", "AP63200WU-7", "ext", 5202),
    "U3": ("C7519", "USBLC6-2SC6（ST）", "ext", 32958),
    "U4": ("C132160", "FT231XS-R", "ext", 5799),
    "U5": ("C701343", "ESP32-WROOM-32E-N16", "ext", 20971),
    "U6": ("C7484", "SN74AHCT1G125DBVR", "ext", 22011),
    "U7": ("C113367", "PAM8302AASCR", "ext", 19486),
    # USB4105-GF-A（C3020560）が注文で選べなかったため、HRO TYPE-C-31-M-12 に変更（2026-11-27）。
    # 推奨ランドが今のフットプリント（GCT 推奨ランド）と同じ: 信号パッド 0.5 ピッチ・長さ約 1.15、位置決め穴 ±2.89、
    # シェル足 ±4.32・後 0.6×1.7／前 0.6×1.4・前後の間隔 4.18（HRO 図面 TYPE-C-31-M-12 で確認。位置決め穴は図面 φ0.60、基板は φ0.65）
    "J3": ("C165948", "TYPE-C-31-M-12（HRO）", "ext", 404582),
    # 2026-11-28: ブザーは秋月に合うもの（外部駆動・ピッチ 6.5mm）が無い。LCSC で別に買うと送料が別になるため、
    # JLCPCB の THT 実装（手はんだ料金）で付けてもらう
    "BZ1": ("C3812098", "CEM-1203(42)", "ext", 63),
}
# JLCPCB に載せずに手はんだにする部品（gen_mouser_bom.py の手配先へ回る）
# 2026-11-28: U4 FT231XS-R は秋月（106713）のほうが安く、U5 ESP32 は手持ちがあるので自分で付ける
JLC_DNP = {"U4", "U5"}


def jlc(part):
    """JLCPCB が付ける部品なら (LCSC 番号, 型番, 種類, 在庫)、手はんだなら None"""
    if part["name"] in JLC_DNP:
        return None
    return JLC_BYREF.get(part["name"]) or JLC_GENERIC.get((part["ds"], part["value"]))
