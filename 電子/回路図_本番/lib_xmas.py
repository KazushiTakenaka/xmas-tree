# -*- coding: utf-8 -*-
"""E001 クリスマスツリー制御基板 用ライブラリ（gen_main_sch.py から import）。
- パッケージ: pkgs_xmas.py（旧 gen_schematic.py と同一。フットプリントは変えていない）
- シンボル  : 回路図スキル(kairo-sekkei)の作図ルールで描き直し（ピン 2G 間隔、電源は上・GND は下）
- xmas_ic（IC・モジュール・USB-C）/ xmas_pas（受動部品・コネクタ）/ xmas_supply（GND・電源記号・図枠）
"""
import re
from xml.sax.saxutils import escape
from pkgs_xmas import PKGS, f

G = 2.54
IC_LIB, PAS_LIB, SUPPLY_LIB = "xmas_ic", "xmas_pas", "xmas_supply"


def q(s):
    return escape(s, {'"': "&quot;"})


def W(x1, y1, x2, y2, w=0.254, layer=94, curve=None):
    c = ' curve="%s"' % f(float(curve)) if curve is not None else ""
    return '<wire x1="%s" y1="%s" x2="%s" y2="%s" width="%s" layer="%d"%s/>' % (
        f(float(x1)), f(float(y1)), f(float(x2)), f(float(y2)), f(float(w)), layer, c)


# ====================================================================== IC シンボル
# name -> (幅G, 高さG, [(ピン, 辺, 位置G)])  辺 L/R は y(<=0)、T/B は x(>=0)。原点は本体の左上。
IC = {
    "AP6320X": (10, 10, [("VIN", "L", -2), ("EN", "L", -6), ("BST", "R", -2), ("SW", "R", -4), ("FB", "R", -6),
                        ("GND", "B", 5)]),
    "USB_C_PWR_USB2": (8, 24, [("VBUS", "R", -2), ("D+@A6", "R", -4), ("D+@B6", "R", -6), ("D-@A7", "R", -10),
                               ("D-@B7", "R", -12), ("CC1", "R", -16), ("CC2", "R", -18), ("GND", "B", 2), ("SHIELD", "B", 6)]),
    # D+ の線（上）と D- の線（下）の間に置き、上下のピンを線に直接当てる
    "USBLC6-2SC6": (12, 6, [("I/O1@1", "T", 3), ("I/O1@6", "T", 9), ("I/O2@3", "B", 3), ("I/O2@4", "B", 9),
                            ("VBUS", "L", -3), ("GND", "R", -3)]),
    # FT231XS: USB は左、UART は右（DTR/RTS/TXD/RXD の位置は旧 CH340C と同じ）、未使用ピンは右下に 1G で詰める
    "FT231XS": (13, 28, [("USBDP", "L", -2), ("USBDM", "L", -10), ("RESET#", "L", -18),
                         ("DTR#", "R", -2), ("RTS#", "R", -4), ("TXD", "R", -16), ("RXD", "R", -18)] +
                [(n, "R", -20 - i) for i, n in enumerate(
                    ["CTS#", "DSR#", "DCD#", "RI#", "CBUS0", "CBUS1", "CBUS2", "CBUS3"])] +
                [("VCC", "T", 5), ("3V3OUT", "T", 7), ("VCCIO", "T", 9), ("GND", "B", 6)]),
    "ESP32-WROOM-32E": (16, 46, [("3V3", "T", 8), ("GND", "B", 8),
                                 ("EN", "L", -4), ("IO0", "L", -16), ("RXD0/IO3", "L", -26), ("TXD0/IO1", "L", -28)] +
                        [(n, "L", -32 - i) for i, n in enumerate(
                            ["IO2", "IO5", "IO12", "IO15", "IO16", "IO17", "IO18", "IO19", "IO23",
                             "IO34", "IO35", "IO36/VP", "IO39/VN"])] +
                        [("IO4", "R", -6), ("IO25", "R", -10), ("IO26", "R", -12), ("IO27", "R", -16), ("IO13", "R", -22), ("IO14", "R", -24),
                         ("IO32", "R", -34), ("IO33", "R", -36), ("IO21", "R", -38), ("IO22", "R", -40)]),
    "74AHCT1G125": (10, 10, [("A", "L", -2), ("OE#", "L", -6), ("Y", "R", -2), ("VCC", "T", 5), ("GND", "B", 5)]),
    "PAM8302A": (12, 12, [("IN+", "L", -2), ("IN-", "L", -4), ("SD#", "L", -8), ("VO+", "R", -2), ("VO-", "R", -4),
                          ("VDD", "T", 6), ("GND", "B", 6)]),
}


def ic_symbol(name):
    w, h, pins = IC[name]
    o = [W(*seg, w=0.4064) for seg in ((0, 0, w * G, 0), (w * G, 0, w * G, -h * G), (w * G, -h * G, 0, -h * G), (0, -h * G, 0, 0))]
    o.append('<text x="0" y="%s" size="1.778" layer="95">&gt;NAME</text>' % f(1.5 * G))
    o.append('<text x="0" y="%s" size="1.778" layer="96">&gt;VALUE</text>' % f(-h * G - 2.2 * G))
    seen = set()
    for (pn, side, off) in pins:
        assert pn not in seen, pn
        seen.add(pn)
        x, y, rot = {"L": (-1, off, "R0"), "R": (w + 1, off, "R180"), "T": (off, 1, "R270"), "B": (off, -h - 1, "R90")}[side]
        o.append('<pin name="%s" x="%s" y="%s" length="short" direction="pas" visible="pin" rot="%s"/>'
                 % (q(pn), f(float(x * G)), f(float(y * G)), rot))
    return "\n".join(o)


# ====================================================================== 受動部品・コネクタ
PSYM = {}


def two(name, p1, p2, body):
    """2 端子: ピンは ±2G、本体は ±1G。"""
    s = list(body)
    s.append('<text x="-2.54" y="2.54" size="1.778" layer="95">&gt;NAME</text>')
    s.append('<text x="-2.54" y="-4.318" size="1.778" layer="96">&gt;VALUE</text>')
    s.append('<pin name="%s" x="-5.08" y="0" length="short" direction="pas" visible="off"/>' % q(p1))
    s.append('<pin name="%s" x="5.08" y="0" length="short" direction="pas" visible="off" rot="R180"/>' % q(p2))
    PSYM[name] = "\n".join(s)


two("R", "1", "2", [W(-2.54, 0.889, 2.54, 0.889), W(2.54, 0.889, 2.54, -0.889), W(2.54, -0.889, -2.54, -0.889),
                    W(-2.54, -0.889, -2.54, 0.889)])
two("C", "1", "2", [W(-2.54, 0, -0.508, 0, 0.1524), W(0.508, 0, 2.54, 0, 0.1524), W(-0.508, 1.524, -0.508, -1.524, 0.4064),
                    W(0.508, 1.524, 0.508, -1.524, 0.4064)])
two("CPOL", "+", "-", [W(-2.54, 0, -0.508, 0, 0.1524), W(0.762, 0, 2.54, 0, 0.1524), W(-0.508, 1.524, -0.508, -1.524, 0.4064),
                       W(0.762, 1.524, 0.762, -1.524, 0.4064), '<text x="-2.032" y="0.508" size="1.27" layer="94">+</text>'])
two("L", "1", "2", [W(-2.54 + i * 1.27, 0, -1.27 + i * 1.27, 0, 0.254, 94, -180) for i in range(4)])
two("D", "A", "C", [W(-2.54, 0, -1.27, 0, 0.1524), W(1.27, 0, 2.54, 0, 0.1524), W(-1.27, 1.27, -1.27, -1.27),
                    W(-1.27, 1.27, 1.27, 0), W(1.27, 0, -1.27, -1.27), W(1.27, 1.27, 1.27, -1.27),
                    W(1.27, 1.27, 1.778, 1.27), W(1.778, 1.27, 1.778, 0.762),
                    W(1.27, -1.27, 0.762, -1.27), W(0.762, -1.27, 0.762, -0.762)])
two("SW", "1", "2", [W(-2.54, 0, -1.778, 0, 0.1524), W(-1.778, 0, 1.778, 1.27), W(1.778, 0, 2.54, 0, 0.1524),
                     '<circle x="-1.778" y="0" radius="0.254" width="0.1524" layer="94"/>',
                     '<circle x="1.778" y="0" radius="0.254" width="0.1524" layer="94"/>'])
two("BUZZER", "+", "-", [W(-2.54, 0, -1.524, 0, 0.1524), W(1.524, 0, 2.54, 0, 0.1524), W(-1.524, 0, 1.524, 0, 0.254),
                         W(-1.524, 0, 1.524, 0, 0.254, 94, -180),
                         '<text x="-2.54" y="0.508" size="1.27" layer="94">+</text>'])


def conn(name, n):
    """コネクタ: ピンは左、2G ピッチ、1 番ピンが上 (y=0)。MR0 で右向き。"""
    pitch = 5.08
    bot = -(n - 1) * pitch - 2.54
    s = [W(0, 2.54, 5.08, 2.54), W(5.08, 2.54, 5.08, bot), W(5.08, bot, 0, bot), W(0, bot, 0, 2.54),
         '<text x="0" y="3.81" size="1.778" layer="95">&gt;NAME</text>',
         '<text x="0" y="%s" size="1.778" layer="96">&gt;VALUE</text>' % f(bot - 2.54)]
    for i in range(n):
        s.append('<pin name="%d" x="-2.54" y="%s" length="short" direction="pas" visible="pin"/>' % (i + 1, f(float(-i * pitch))))
    PSYM[name] = "\n".join(s)


for _n in (2, 3, 6):
    conn("CONN_%d" % _n, _n)

# NPN: B (-3G, 0) 左, C (0, +3G) 上, E (0, -3G) 下
PSYM["NPN"] = "\n".join([
    W(-2.54, -1.905, -2.54, 1.905, 0.4064),
    W(-2.54, 0.762, 0, 2.54, 0.1524), W(0, 2.54, 0, 5.08, 0.1524),
    W(-2.54, -0.762, 0, -2.54, 0.1524), W(0, -2.54, 0, -5.08, 0.1524),
    '<polygon width="0.1524" layer="94"><vertex x="0" y="-2.54"/><vertex x="-1.27" y="-2.286"/><vertex x="-0.635" y="-1.524"/></polygon>',
    '<circle x="-1.016" y="0" radius="3.302" width="0.1524" layer="94"/>',
    '<text x="2.54" y="1.27" size="1.778" layer="95">&gt;NAME</text>',
    '<text x="2.54" y="-1.27" size="1.778" layer="96">&gt;VALUE</text>',
    '<pin name="B" x="-7.62" y="0" length="middle" direction="pas" visible="off"/>',
    '<pin name="C" x="0" y="7.62" length="short" direction="pas" visible="off" rot="R270"/>',
    '<pin name="E" x="0" y="-7.62" length="short" direction="pas" visible="off" rot="R90"/>'])

# ====================================================================== devicesets
# name -> (ライブラリ, シンボル, 接頭辞, 説明, {device: (パッケージ, {ピン: パッド})})
DEV = {
    "R": (PAS_LIB, "R", "R", "抵抗", {"0603": ("R0603", {"1": "1", "2": "2"})}),
    "C": (PAS_LIB, "C", "C", "セラミックコンデンサ", {k: ("C" + k, {"1": "1", "2": "2"}) for k in ("0603", "0805", "1206")}),
    "CPOL": (PAS_LIB, "CPOL", "C", "電解コンデンサ", {"RAD8": ("CPOL_RADIAL_D8_P3.5", {"+": "+", "-": "-"})}),
    "L": (PAS_LIB, "L", "L", "パワーインダクタ", {"5050": ("L5050", {"1": "1", "2": "2"})}),
    "D_SCHOTTKY": (PAS_LIB, "D", "D", "ショットキーダイオード", {"SMA": ("SMA", {"A": "A", "C": "C"})}),
    "TACT": (PAS_LIB, "SW", "SW", "タクトスイッチ", {"6X6": ("TACT_6X6_THT", {"1": "1 2", "2": "3 4"})}),
    "NPN": (PAS_LIB, "NPN", "Q", "NPNトランジスタ", {"SOT23": ("SOT-23", {"B": "1", "E": "2", "C": "3"})}),
    "BUZZER": (PAS_LIB, "BUZZER", "BZ", "マグネチックブザー 外部駆動 φ12mm 3.5Vo-p 2048Hz 42Ω",
               {"CEM1203": ("BUZZER_D12_P6.5", {"+": "+", "-": "-"})}),
    "CONN_2": (PAS_LIB, "CONN_2", "J", "2ピンコネクタ", {"XH": ("JST_XH_2P", {"1": "1", "2": "2"}),
                                                         "PH": ("JST_PH_2P", {"1": "1", "2": "2"})}),
    "CONN_3": (PAS_LIB, "CONN_3", "J", "3ピンコネクタ", {"XH": ("JST_XH_3P", {"1": "1", "2": "2", "3": "3"})}),
    "CONN_6": (PAS_LIB, "CONN_6", "J", "1x6ピンヘッダ", {"HDR": ("HDR_1X6", {str(i): str(i) for i in range(1, 7)})}),
    "AP6320X": (IC_LIB, "AP6320X", "U", "Diodes AP6320x 同期整流降圧DC-DC 3.8-32V入力 2A (AP63205=5V固定, AP63203=3.3V固定, AP63200=可変・FB 0.8V)",
                {"TSOT26": ("SOT-23-6", {"FB": "1", "EN": "2", "VIN": "3", "GND": "4", "SW": "5", "BST": "6"})}),
    "USB_C": (IC_LIB, "USB_C_PWR_USB2", "J", "USB Type-C レセプタクル (USB2.0)", {"USB4105": ("USB_C_GCT_USB4105", {
        "VBUS": "A4B9 B4A9", "GND": "A1B12 B1A12", "CC1": "A5", "CC2": "B5", "D+@A6": "A6", "D+@B6": "B6",
        "D-@A7": "A7", "D-@B7": "B7", "SHIELD": "S1 S2 S3 S4"})}),
    "USBLC6-2SC6": (IC_LIB, "USBLC6-2SC6", "U", "USB ESD保護 (ST)", {"SOT23-6": ("SOT-23-6", {
        "I/O1@1": "1", "GND": "2", "I/O2@3": "3", "I/O2@4": "4", "VBUS": "5", "I/O1@6": "6"})}),
    # ピン→パッドは DS_FT231X v1.2 §3.2（SSOP-20）。GND は 6 と 16 の 2 パッドを 1 ピンにまとめた
    "FT231XS": (IC_LIB, "FT231XS", "U", "FTDI FT231XS USB-UARTブリッジ (水晶内蔵, フルハンドシェイク)", {"SSOP20": ("SSOP-20", {
        "DTR#": "1", "RTS#": "2", "VCCIO": "3", "RXD": "4", "RI#": "5", "GND": "6 16", "DSR#": "7", "DCD#": "8",
        "CTS#": "9", "CBUS2": "10", "USBDP": "11", "USBDM": "12", "3V3OUT": "13", "RESET#": "14", "VCC": "15",
        "CBUS1": "17", "CBUS0": "18", "CBUS3": "19", "TXD": "20"})}),
    # GND は 4 パッド (1/15/38/39) を 1 ピンにまとめた（接続は旧版と同じ）
    "ESP32-WROOM-32E": (IC_LIB, "ESP32-WROOM-32E", "U", "Espressif ESP32-WROOM-32E-N16 (16MB Flash)。pad17-22,32はNC",
                        {"N16": ("ESP32-WROOM-32E", {
                            "GND": "1 15 38 39", "3V3": "2", "EN": "3", "IO36/VP": "4", "IO39/VN": "5", "IO34": "6",
                            "IO35": "7", "IO32": "8", "IO33": "9", "IO25": "10", "IO26": "11", "IO27": "12", "IO14": "13",
                            "IO12": "14", "IO13": "16", "IO15": "23", "IO2": "24", "IO0": "25", "IO4": "26", "IO16": "27",
                            "IO17": "28", "IO5": "29", "IO18": "30", "IO19": "31", "IO21": "33", "RXD0/IO3": "34",
                            "TXD0/IO1": "35", "IO22": "36", "IO23": "37"})}),
    "74AHCT1G125": (IC_LIB, "74AHCT1G125", "U", "シングルバッファ 3.3V→5Vレベル変換 (TTL入力)",
                    {"DBV": ("SOT-23-5", {"OE#": "1", "A": "2", "GND": "3", "Y": "4", "VCC": "5"})}),
    "PAM8302A": (IC_LIB, "PAM8302A", "U", "Diodes PAM8302A 2.5W モノラルD級アンプ (pin2=NC)",
                 {"MSOP8": ("MSOP-8", {"SD#": "1", "IN+": "3", "IN-": "4", "VO+": "5", "VDD": "6", "GND": "7", "VO-": "8"})}),
}


def _sym_xml(lib, sym):
    return ic_symbol(sym) if lib == IC_LIB else PSYM[sym]


def _sym_pins(lib, sym):
    if lib == IC_LIB:
        return {p[0] for p in IC[sym][2]}
    return set(re.findall(r'<pin name="([^"]+)"', PSYM[sym]))


def library_xml(lib):
    used_syms, used_pkgs, dss = [], [], []
    for ds, (l, sym, prefix, desc, devs) in DEV.items():
        if l != lib:
            continue
        if sym not in used_syms:
            used_syms.append(sym)
        d = ['<deviceset name="%s" prefix="%s" uservalue="yes">' % (q(ds), prefix), '<description>%s</description>' % q(desc),
             '<gates>\n<gate name="G$1" symbol="%s" x="0" y="0"/>\n</gates>\n<devices>' % q(sym)]
        pins = _sym_pins(lib, sym)
        for dn, (pk, con) in devs.items():
            assert set(con) == pins, (ds, set(con) ^ pins)
            pads = set(x for v in con.values() for x in v.split())
            assert pads <= set(PKGS[pk].pads), (ds, pads - set(PKGS[pk].pads))
            if pk not in used_pkgs:
                used_pkgs.append(pk)
            d.append('<device name="%s" package="%s">\n<connects>' % (q(dn), q(pk)))
            d += ['<connect gate="G$1" pin="%s" pad="%s"/>' % (q(pn), pd) for pn, pd in con.items()]
            d.append('</connects>\n<technologies>\n<technology name=""/>\n</technologies>\n</device>')
        d.append('</devices>\n</deviceset>')
        dss += d
    o = ['<library name="%s">' % lib, '<description>E001 クリスマスツリー制御基板 (%s)</description>' % lib, '<packages>']
    o += [PKGS[p].xml() for p in used_pkgs]
    o.append('</packages>\n<symbols>')
    o += ['<symbol name="%s">\n%s\n</symbol>' % (q(s), _sym_xml(lib, s)) for s in used_syms]
    o.append('</symbols>\n<devicesets>')
    o += dss
    o.append('</devicesets>\n</library>')
    return "\n".join(o)


# ====================================================================== GND・電源記号・図枠
SUPPLY_NETS = ["GND", "+3V3", "+5V", "VIN"]
FRAME_W, FRAME_H = 170, 118     # G (約 A3)
FRAME_ORIGIN = (-4, -4)


def supply_library():
    o = ['<library name="%s">' % SUPPLY_LIB, '<description>GND・電源記号と図枠</description>', '<packages>\n</packages>', '<symbols>']
    for n in SUPPLY_NETS:
        o.append('<symbol name="%s">' % q(n))
        if n == "GND":
            o.append('<wire x1="0" y1="0" x2="0" y2="-1.27" width="0.1524" layer="94"/>')
            o.append('<polygon width="0.1524" layer="94"><vertex x="-1.905" y="-1.27"/><vertex x="1.905" y="-1.27"/>'
                     '<vertex x="0" y="-3.302"/></polygon>')
        else:
            o.append('<wire x1="0" y1="0" x2="0" y2="1.27" width="0.1524" layer="94"/>')
            o.append('<wire x1="-1.905" y1="1.27" x2="1.905" y2="1.27" width="0.4064" layer="94"/>')
            o.append('<text x="0" y="1.905" size="1.778" layer="96" align="bottom-center">%s</text>' % q(n))
        o.append('<pin name="%s" x="0" y="0" visible="off" length="point" direction="sup"/>' % q(n))
        o.append('</symbol>')
    o.append('<symbol name="FRAME">\n<frame x1="0" y1="0" x2="%s" y2="%s" columns="8" rows="5" layer="94"/>\n</symbol>'
             % (f(FRAME_W * G), f(FRAME_H * G)))
    o.append('</symbols>\n<devicesets>')
    for n in SUPPLY_NETS:
        o.append('<deviceset name="%s" prefix="%s">' % (q(n), "GND" if n == "GND" else "SUPPLY"))
        o.append('<gates>\n<gate name="G$1" symbol="%s" x="0" y="0"/>\n</gates>' % q(n))
        o.append('<devices>\n<device name="">\n<technologies>\n<technology name=""/>\n</technologies>\n</device>\n</devices>\n</deviceset>')
    o.append('<deviceset name="FRAME" prefix="FRAME">\n<description>図枠 %d x %d G (約 A3)</description>' % (FRAME_W, FRAME_H))
    o.append('<gates>\n<gate name="G$1" symbol="FRAME" x="0" y="0"/>\n</gates>')
    o.append('<devices>\n<device name="">\n<technologies>\n<technology name=""/>\n</technologies>\n</device>\n</devices>\n</deviceset>')
    o.append('</devicesets>\n</library>')
    return "\n".join(o)
