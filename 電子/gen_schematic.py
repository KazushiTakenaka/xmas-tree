# -*- coding: utf-8 -*-
"""
クリスマスツリー制御基板 回路図ジェネレータ
ESP32-WROOM-32E(16MB) + WS2812B(5V) + PAM8302A スピーカーアンプ + CH340C USB書込み
9V電池 -> AP63205(5V/2A) , AP63203(3.3V/2A)

出力: E001_クリスマスツリー制御基板.sch (EAGLE 9 XML / Fusion Electronics 取込み可)
      E001_BOM.csv
"""
import math
import os
from xml.sax.saxutils import escape

G = 2.54  # grid
HERE = os.path.dirname(os.path.abspath(__file__))
SCH_NAME = "E001_クリスマスツリー制御基板.sch"


def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


# ---------------------------------------------------------------- packages
class Pkg:
    def __init__(self, name, desc=""):
        self.name, self.desc, self.items, self.pads = name, desc, [], []

    def smd(self, n, x, y, dx, dy, rot=0):
        self.pads.append(n)
        r = f' rot="R{rot}"' if rot else ""
        self.items.append(f'<smd name="{n}" x="{f(x)}" y="{f(y)}" dx="{f(dx)}" dy="{f(dy)}" layer="1"{r}/>')

    def pad(self, n, x, y, drill, dia=None, shape=None):
        self.pads.append(n)
        d = f' diameter="{f(dia)}"' if dia else ""
        s = f' shape="{shape}"' if shape else ""
        self.items.append(f'<pad name="{n}" x="{f(x)}" y="{f(y)}" drill="{f(drill)}"{d}{s}/>')

    def hole(self, x, y, drill):
        self.items.append(f'<hole x="{f(x)}" y="{f(y)}" drill="{f(drill)}"/>')

    def rect_outline(self, w, h, layer=21, cx=0.0, cy=0.0):
        x1, x2, y1, y2 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
        for a, b, c, d in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
            self.items.append(f'<wire x1="{f(a)}" y1="{f(b)}" x2="{f(c)}" y2="{f(d)}" width="0.127" layer="{layer}"/>')

    def names(self, y):
        self.items.append(f'<text x="0" y="{f(y + 0.6)}" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>')
        self.items.append(f'<text x="0" y="{f(-y - 0.6)}" size="0.8" layer="27" align="top-center">&gt;VALUE</text>')

    def xml(self):
        return (f'<package name="{self.name}"><description>{escape(self.desc)}</description>'
                + "".join(self.items) + "</package>")


PKGS = {}


def two_pad_smd(name, pitch, dx, dy, body_w, body_h, desc):
    p = Pkg(name, desc)
    p.smd("1", -pitch / 2, 0, dx, dy)
    p.smd("2", pitch / 2, 0, dx, dy)
    p.rect_outline(body_w, body_h, 51)
    p.names(body_h / 2)
    PKGS[name] = p


two_pad_smd("R0603", 1.6, 0.9, 1.0, 1.6, 0.8, "0603 (1608 metric)")
two_pad_smd("C0603", 1.6, 0.9, 1.0, 1.6, 0.8, "0603 (1608 metric)")
two_pad_smd("C0805", 1.9, 1.1, 1.4, 2.0, 1.25, "0805 (2012 metric)")
two_pad_smd("C1206", 3.0, 1.2, 1.8, 3.2, 1.6, "1206 (3216 metric)")
two_pad_smd("L5050", 3.7, 1.6, 4.4, 5.0, 5.0, "5x5mm シールドパワーインダクタ (例 SWPA5040S / 74438357047)。※採用品のデータシートで要確認")

p = Pkg("SMA", "DO-214AC (SMA)  pad1=A, pad2=C(カソード帯)")
p.smd("A", -2.0, 0, 2.5, 1.7)
p.smd("C", 2.0, 0, 2.5, 1.7)
p.rect_outline(4.3, 2.6, 51)
p.items.append('<wire x1="1.2" y1="-1.3" x2="1.2" y2="1.3" width="0.3" layer="21"/>')
p.names(1.3)
PKGS["SMA"] = p

p = Pkg("CPOL_RADIAL_D8_P3.5", "電解コンデンサ ラジアル φ8 P3.5mm  pad1=+")
p.pad("+", -1.75, 0, 0.9, 1.6, "square")
p.pad("-", 1.75, 0, 0.9, 1.6)
p.items.append('<circle x="0" y="0" radius="4.1" width="0.127" layer="21"/>')
p.items.append('<text x="-3.2" y="1.2" size="1" layer="21">+</text>')
p.names(4.1)
PKGS["CPOL_RADIAL_D8_P3.5"] = p

p = Pkg("SOT-23", "SOT-23-3")
p.smd("1", -0.95, -1.1, 0.6, 1.0)
p.smd("2", 0.95, -1.1, 0.6, 1.0)
p.smd("3", 0, 1.1, 0.6, 1.0)
p.rect_outline(2.9, 1.3, 51)
p.names(1.8)
PKGS["SOT-23"] = p

p = Pkg("SOT-23-5", "SOT-23-5 (DBV)")
for i, x in enumerate((-0.95, 0, 0.95)):
    p.smd(str(i + 1), x, -1.25, 0.6, 1.1)
p.smd("4", 0.95, 1.25, 0.6, 1.1)
p.smd("5", -0.95, 1.25, 0.6, 1.1)
p.rect_outline(2.9, 1.6, 51)
p.items.append('<circle x="-1.6" y="-1.6" radius="0.15" width="0.3" layer="21"/>')
p.names(2.0)
PKGS["SOT-23-5"] = p

p = Pkg("SOT-23-6", "SOT-23-6 / TSOT-26")
for i, x in enumerate((-0.95, 0, 0.95)):
    p.smd(str(i + 1), x, -1.25, 0.6, 1.1)
for i, x in enumerate((0.95, 0, -0.95)):
    p.smd(str(i + 4), x, 1.25, 0.6, 1.1)
p.rect_outline(2.9, 1.6, 51)
p.items.append('<circle x="-1.6" y="-1.6" radius="0.15" width="0.3" layer="21"/>')
p.names(2.0)
PKGS["SOT-23-6"] = p

p = Pkg("SOIC-16", "SOIC-16 3.9mm body, 1.27mm pitch")
for i in range(8):
    p.smd(str(i + 1), -4.445 + i * 1.27, -2.7, 0.6, 1.55)
    p.smd(str(16 - i), -4.445 + i * 1.27, 2.7, 0.6, 1.55)
p.rect_outline(9.9, 3.9, 51)
p.items.append('<circle x="-4.4" y="-0.9" radius="0.3" width="0.2" layer="21"/>')
p.names(3.6)
PKGS["SOIC-16"] = p

p = Pkg("MSOP-8", "MSOP-8 3x3mm, 0.65mm pitch")
for i in range(4):
    p.smd(str(i + 1), -0.975 + i * 0.65, -2.2, 0.42, 1.4)
    p.smd(str(8 - i), -0.975 + i * 0.65, 2.2, 0.42, 1.4)
p.rect_outline(3.0, 3.0, 51)
p.items.append('<circle x="-1.0" y="-0.9" radius="0.2" width="0.2" layer="21"/>')
p.names(3.0)
PKGS["MSOP-8"] = p


def thru_row(name, n, pitch, drill, dia, desc, body_h=5.75):
    p = Pkg(name, desc)
    x0 = -(n - 1) * pitch / 2
    for i in range(n):
        p.pad(str(i + 1), x0 + i * pitch, 0, drill, dia, "square" if i == 0 else None)
    p.rect_outline((n - 1) * pitch + pitch + 2.4, body_h, 21)
    p.names(body_h / 2)
    PKGS[name] = p


thru_row("JST_XH_2P", 2, 2.5, 1.0, 1.7, "JST XH 2ピン トップ (B2B-XH-A)")
thru_row("JST_XH_3P", 3, 2.5, 1.0, 1.7, "JST XH 3ピン トップ (B3B-XH-A)")
thru_row("JST_PH_2P", 2, 2.0, 0.8, 1.3, "JST PH 2ピン トップ (B2B-PH-K-S)", 4.5)
thru_row("HDR_1X6", 6, 2.54, 1.0, 1.7, "ピンヘッダ 1x6 2.54mm", 2.54)

p = Pkg("BUZZER_D12_P7.6", "マグネチックブザー φ12mm リード2本 ピッチ7.6mm φ0.6 (SGNU UGCM12xx 系)")
p.pad("+", -3.8, 0, 0.9, 1.6, "square")
p.pad("-", 3.8, 0, 0.9, 1.6)
p.items.append('<circle x="0" y="0" radius="6.0" width="0.127" layer="21"/>')
p.items.append('<text x="-3.8" y="1.4" size="1.0" layer="21" align="bottom-center">+</text>')
p.names(6.0)
PKGS["BUZZER_D12_P7.6"] = p

p = Pkg("TACT_6X6_THT", "タクトスイッチ 6x6mm THT 4ピン (1-2 / 3-4 内部接続)")
for n, x, y in (("1", -3.25, 2.25), ("2", 3.25, 2.25), ("3", -3.25, -2.25), ("4", 3.25, -2.25)):
    p.pad(n, x, y, 1.0, 1.8)
p.rect_outline(6.0, 6.0, 21)
p.items.append('<circle x="0" y="0" radius="1.75" width="0.127" layer="21"/>')
p.names(3.0)
PKGS["TACT_6X6_THT"] = p

p = Pkg("USB_C_HRO_TYPE-C-31-M-12",
        "USB Type-C 16pin 受電/USB2.0 (HRO TYPE-C-31-M-12 相当)。※暫定フットプリント: PCB化前に必ずメーカー推奨ランドで差替/検証")
for n, x, w in (("A1B12", -3.2, 0.6), ("A4B9", -2.4, 0.6), ("B8", -1.75, 0.3), ("A5", -1.25, 0.3),
                ("B7", -0.75, 0.3), ("A6", -0.25, 0.3), ("A7", 0.25, 0.3), ("B6", 0.75, 0.3),
                ("A8", 1.25, 0.3), ("B5", 1.75, 0.3), ("B4A9", 2.4, 0.6), ("B1A12", 3.2, 0.6)):
    p.smd(n, x, 3.4, w, 1.45)
p.hole(-2.89, 2.33, 0.65)
p.hole(2.89, 2.33, 0.65)
for n, x, y in (("S1", -4.32, 2.81), ("S2", 4.32, 2.81), ("S3", -4.32, -1.37), ("S4", 4.32, -1.37)):
    p.pad(n, x, y, 0.6, 1.1, "long")
p.rect_outline(8.94, 7.3, 51, 0, 0.6)
p.names(4.4)
PKGS["USB_C_HRO_TYPE-C-31-M-12"] = p

p = Pkg("ESP32-WROOM-32E",
        "ESP32-WROOM-32E 18x25.5mm モジュール。※暫定フットプリント: PCB化前にEspressif推奨ランドパターンで必ず差替/検証")
for i in range(14):
    y = 6.51 - i * 1.27
    p.smd(str(i + 1), -8.75, y, 1.5, 0.9)
    p.smd(str(38 - i), 8.75, y, 1.5, 0.9)
for i in range(10):
    p.smd(str(15 + i), -5.715 + i * 1.27, -12.5, 0.9, 1.5)
p.smd("39", -1.5, -2.3, 3.7, 3.7)
p.rect_outline(18.0, 25.5, 51)
p.items.append('<wire x1="-9" y1="7.25" x2="9" y2="7.25" width="0.127" layer="51"/>')
p.items.append('<text x="0" y="9.5" size="1.2" layer="51" align="center">ANTENNA</text>')
p.items.append('<rectangle x1="-9" y1="7.25" x2="9" y2="12.75" layer="41"/>')
p.items.append('<rectangle x1="-9" y1="7.25" x2="9" y2="12.75" layer="42"/>')
p.names(12.75)
PKGS["ESP32-WROOM-32E"] = p


# ---------------------------------------------------------------- symbols
class Sym:
    def __init__(self, name):
        self.name, self.items, self.pins = name, [], {}

    def pin(self, n, x, y, rot, length="short", vis="pad", direction="pas"):
        # outward direction from connection point
        out = {0: (-1, 0), 180: (1, 0), 90: (0, -1), 270: (0, 1)}[rot]
        self.pins[n] = (x, y, out)
        r = f' rot="R{rot}"' if rot else ""
        self.items.append(f'<pin name="{escape(n)}" x="{f(x)}" y="{f(y)}" visible="{vis}" length="{length}" direction="{direction}"{r}/>')

    def w(self, x1, y1, x2, y2, width=0.254, curve=None):
        c = f' curve="{curve}"' if curve else ""
        self.items.append(f'<wire x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}" width="{width}" layer="94"{c}/>')

    def box(self, x1, y1, x2, y2, width=0.254):
        for a, b, c, d in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
            self.w(a, b, c, d, width)

    def t(self, x, y, s, size=1.778, layer=95, align=None):
        a = f' align="{align}"' if align else ""
        self.items.append(f'<text x="{f(x)}" y="{f(y)}" size="{size}" layer="{layer}"{a}>{escape(s)}</text>')

    def xml(self):
        return f'<symbol name="{self.name}">' + "".join(self.items) + "</symbol>"


SYMS = {}


def two_pin(name, draw, pins=("1", "2")):
    s = Sym(name)
    s.pin(pins[0], -5.08, 0, 0, vis="off")
    s.pin(pins[1], 5.08, 0, 180, vis="off")
    draw(s)
    s.t(-2.54, 2.032, ">NAME", layer=95)
    s.t(-2.54, -3.81, ">VALUE", layer=96)
    SYMS[name] = s


two_pin("R", lambda s: s.box(-2.54, -0.889, 2.54, 0.889))


def _cap(s, pol=False):
    s.w(-2.54, 0, -0.508, 0, 0.1524)
    s.w(0.508, 0, 2.54, 0, 0.1524)
    s.w(-0.508, -1.778, -0.508, 1.778, 0.4064)
    if pol:
        s.w(0.762, -1.778, 0.762, 1.778, 0.4064, curve=None)
        s.w(0.508, 0, 0.762, 0, 0.1524)
        s.t(-2.286, 0.508, "+", 1.27, 94)
    else:
        s.w(0.508, -1.778, 0.508, 1.778, 0.4064)


two_pin("C", lambda s: _cap(s))
two_pin("CPOL", lambda s: _cap(s, True), pins=("+", "-"))


def _ind(s):
    for i in range(4):
        x = -2.54 + i * 1.27
        s.w(x, 0, x + 1.27, 0, 0.254, curve="-180")


two_pin("L", _ind)


def _diode(s):
    s.w(-2.54, 0, -1.27, 0, 0.1524)
    s.w(1.27, 0, 2.54, 0, 0.1524)
    s.w(-1.27, 1.27, 1.27, 0)
    s.w(1.27, 0, -1.27, -1.27)
    s.w(-1.27, -1.27, -1.27, 1.27)
    s.w(1.27, 1.27, 1.27, -1.27)
    s.w(1.27, 1.27, 1.778, 1.27)
    s.w(1.778, 1.27, 1.778, 0.762)
    s.w(1.27, -1.27, 0.762, -1.27)
    s.w(0.762, -1.27, 0.762, -0.762)


two_pin("D_SCHOTTKY", _diode, pins=("A", "C"))


def _sw(s):
    s.w(-2.54, 0, -1.778, 0, 0.1524)
    s.w(1.778, 0, 2.54, 0, 0.1524)
    s.w(-1.778, 0, 1.524, 1.524)
    s.w(0, 0.762, 0, 2.54, 0.1524)
    s.w(-1.016, 2.54, 1.016, 2.54)


two_pin("TACT", _sw)


def _buzzer(s):
    s.w(-2.54, 0, 2.54, 0, 0.254)
    s.w(-2.54, 0, 2.54, 0, 0.254, curve="-180")
    s.t(-4.572, 0.508, "+", 1.27, 94)


two_pin("BUZZER", _buzzer, pins=("+", "-"))

s = Sym("NPN")
s.pin("B", -5.08, 0, 0, vis="pin")
s.pin("C", 2.54, 5.08, 270, vis="pin")
s.pin("E", 2.54, -5.08, 90, vis="pin")
s.w(-2.54, 0, 0, 0, 0.1524)
s.w(0, -1.905, 0, 1.905, 0.4064)
s.w(0, 0.762, 2.54, 2.54, 0.1524)
s.w(0, -0.762, 2.54, -2.54, 0.1524)
s.w(2.54, -2.54, 1.524, -2.54, 0.1524)
s.w(2.54, -2.54, 2.032, -1.651, 0.1524)
s.items.append('<circle x="1.27" y="0" radius="3.0" width="0.1524" layer="94"/>')
s.t(5.08, 1.27, ">NAME")
s.t(5.08, -1.27, ">VALUE", layer=96)
SYMS["NPN"] = s


def box_sym(name, left, right, half_w=7.62, vis="both", nc=()):
    """left/right: list of pin names (None = spacer)."""
    n = max(len(left), len(right))
    if n % 2 == 0:
        n += 1
    s = Sym(name)
    top = (n - 1) // 2 * G
    for i, pn in enumerate(left):
        if pn:
            s.pin(pn, -half_w - G, top - i * G, 0, vis=vis, direction="nc" if pn in nc else "pas")
    for i, pn in enumerate(right):
        if pn:
            s.pin(pn, half_w + G, top - i * G, 180, vis=vis, direction="nc" if pn in nc else "pas")
    s.box(-half_w, top + G, half_w, top - n * G, 0.4064)
    s.t(-half_w, top + G + 0.762, ">NAME")
    s.t(-half_w, top - n * G - 2.54, ">VALUE", layer=96)
    SYMS[name] = s
    return s


box_sym("CONN_2", ["1", "2"], [], 2.54, vis="pad")
box_sym("CONN_3", ["1", "2", "3"], [], 2.54, vis="pad")
box_sym("CONN_6", ["1", "2", "3", "4", "5", "6"], [], 2.54, vis="pad")
box_sym("AP6320X", ["VIN", "EN", None, "GND"], ["BST", "SW", None, "FB"], 7.62, vis="pin")
box_sym("USB_C_PWR_USB2", ["VBUS", "CC1", "CC2", "D+@A6", "D+@B6", "D-@A7", "D-@B7", "SHIELD", "GND"], [], 7.62, vis="pin")
box_sym("USBLC6-2SC6", ["I/O1@1", "I/O2@3", None, "GND"], ["I/O1@6", "I/O2@4", None, "VBUS"], 7.62, vis="both")
box_sym("CH340C", ["VCC", "V3", "UD+", "UD-", None, "GND"],
        ["TXD", "RXD", "DTR#", "RTS#", "CTS#", "DSR#", "RI#", "DCD#", "R232"], 7.62, vis="both",
        nc=("CTS#", "DSR#", "RI#", "DCD#", "R232"))
ESP_L = ["3V3", "EN", "IO0", None, "IO36/VP", "IO39/VN", "IO34", "IO35", "IO32", "IO33", "IO25", "IO26", "IO27",
         "IO14", "IO12", "IO13", "IO15", None, "GND@1", "GND@15", "GND@38", "GND@39"]
ESP_R = ["TXD0/IO1", "RXD0/IO3", None, "IO2", "IO4", "IO5", "IO16", "IO17", "IO18", "IO19", "IO21", "IO22", "IO23"]
box_sym("ESP32-WROOM-32E", ESP_L, ESP_R, 12.7, vis="both")
box_sym("74AHCT1G125", ["A", "OE#", None, "GND"], ["Y", None, None, "VCC"], 5.08, vis="both")
box_sym("PAM8302A", ["IN+", "IN-", "SD#", None, "GND"], ["VO+", "VO-", None, None, "VDD"], 7.62, vis="both")

# ---------------------------------------------------------------- devices
DEVS = {}  # deviceset -> dict(prefix, symbol, devices{name: (pkg, {pin: pads})}, desc)


def dev(ds, prefix, sym, devices, desc=""):
    DEVS[ds] = dict(prefix=prefix, sym=sym, devices=devices, desc=desc)


dev("R", "R", "R", {"0603": ("R0603", {"1": "1", "2": "2"})}, "抵抗")
dev("C", "C", "C", {k: ("C" + k, {"1": "1", "2": "2"}) for k in ("0603", "0805", "1206")}, "セラミックコンデンサ")
dev("CPOL", "C", "CPOL", {"RAD8": ("CPOL_RADIAL_D8_P3.5", {"+": "+", "-": "-"})}, "電解コンデンサ")
dev("L", "L", "L", {"5050": ("L5050", {"1": "1", "2": "2"})}, "パワーインダクタ")
dev("D_SCHOTTKY", "D", "D_SCHOTTKY", {"SMA": ("SMA", {"A": "A", "C": "C"})}, "ショットキーダイオード")
dev("TACT", "SW", "TACT", {"6X6": ("TACT_6X6_THT", {"1": "1 2", "2": "3 4"})}, "タクトスイッチ")
dev("NPN", "Q", "NPN", {"SOT23": ("SOT-23", {"B": "1", "E": "2", "C": "3"})}, "NPNトランジスタ")
dev("CONN_2", "J", "CONN_2", {"XH": ("JST_XH_2P", {"1": "1", "2": "2"}),
                              "PH": ("JST_PH_2P", {"1": "1", "2": "2"})}, "2ピンコネクタ")
dev("BUZZER", "BZ", "BUZZER", {"UGCM1205X": ("BUZZER_D12_P7.6", {"+": "+", "-": "-"})},
    "マグネチックブザー 外部駆動 φ12mm 5V 2.4kHz")
dev("CONN_3", "J", "CONN_3", {"XH": ("JST_XH_3P", {"1": "1", "2": "2", "3": "3"})}, "3ピンコネクタ")
dev("CONN_6", "J", "CONN_6", {"HDR": ("HDR_1X6", {str(i): str(i) for i in range(1, 7)})}, "1x6ピンヘッダ")
dev("AP6320X", "U", "AP6320X", {"TSOT26": ("SOT-23-6", {"FB": "1", "EN": "2", "VIN": "3", "GND": "4", "SW": "5", "BST": "6"})},
    "Diodes AP6320x 同期整流降圧DC-DC 3.8-32V入力 2A (AP63205=5V固定, AP63203=3.3V固定)")
dev("USB_C", "J", "USB_C_PWR_USB2", {"HRO31M12": ("USB_C_HRO_TYPE-C-31-M-12", {
    "VBUS": "A4B9 B4A9", "GND": "A1B12 B1A12", "CC1": "A5", "CC2": "B5", "D+@A6": "A6", "D+@B6": "B6",
    "D-@A7": "A7", "D-@B7": "B7", "SHIELD": "S1 S2 S3 S4"})}, "USB Type-C レセプタクル (USB2.0)")
dev("USBLC6-2SC6", "U", "USBLC6-2SC6", {"SOT23-6": ("SOT-23-6", {
    "I/O1@1": "1", "GND": "2", "I/O2@3": "3", "I/O2@4": "4", "VBUS": "5", "I/O1@6": "6"})}, "USB ESD保護 (ST)")
dev("CH340C", "U", "CH340C", {"SOIC16": ("SOIC-16", {
    "GND": "1", "TXD": "2", "RXD": "3", "V3": "4", "UD+": "5", "UD-": "6", "CTS#": "9", "DSR#": "10",
    "RI#": "11", "DCD#": "12", "DTR#": "13", "RTS#": "14", "R232": "15", "VCC": "16"})},
    "WCH CH340C USB-UARTブリッジ (水晶内蔵)")
ESP_PADS = {"GND@1": "1", "3V3": "2", "EN": "3", "IO36/VP": "4", "IO39/VN": "5", "IO34": "6", "IO35": "7",
            "IO32": "8", "IO33": "9", "IO25": "10", "IO26": "11", "IO27": "12", "IO14": "13", "IO12": "14",
            "GND@15": "15", "IO13": "16", "IO15": "23", "IO2": "24", "IO0": "25", "IO4": "26", "IO16": "27",
            "IO17": "28", "IO5": "29", "IO18": "30", "IO19": "31", "IO21": "33", "RXD0/IO3": "34",
            "TXD0/IO1": "35", "IO22": "36", "IO23": "37", "GND@38": "38", "GND@39": "39"}
dev("ESP32-WROOM-32E", "U", "ESP32-WROOM-32E", {"N16": ("ESP32-WROOM-32E", ESP_PADS)},
    "Espressif ESP32-WROOM-32E-N16 (16MB Flash)。pad17-22,32はNC")
dev("74AHCT1G125", "U", "74AHCT1G125", {"DBV": ("SOT-23-5", {"OE#": "1", "A": "2", "GND": "3", "Y": "4", "VCC": "5"})},
    "シングルバッファ 3.3V→5Vレベル変換 (TTL入力)")
dev("PAM8302A", "U", "PAM8302A", {"MSOP8": ("MSOP-8", {"SD#": "1", "IN+": "3", "IN-": "4", "VO+": "5", "VDD": "6",
                                                       "GND": "7", "VO-": "8"})},
    "Diodes PAM8302A 2.5W モノラルD級アンプ (pin2=NC)")

# ---------------------------------------------------------------- parts & placement
PARTS = []  # (name, deviceset, device, value, x, y, {pin: net}, mpn, note)


def P(name, ds, device, value, x, y, nets, mpn="", note=""):
    PARTS.append((name, ds, device, value, x, y, nets, mpn, note))


def two(name, ds, device, value, x, y, n1, n2, mpn="", note=""):
    sym = DEVS[ds]["sym"]
    p1, p2 = list(SYMS[sym].pins.keys())[:2]
    P(name, ds, device, value, x, y, {p1: n1, p2: n2}, mpn, note)


SECTIONS = []  # (title, x1, y1, x2, y2, notes[])


def section(title, x1, y1, x2, y2, notes=()):
    SECTIONS.append((title, x1, y1, x2, y2, list(notes)))


# ===== 1. 電源 ===== (x 0..200, y 160..280)
section("1. 電源 9V電池 → 5V / 3.3V", 0, 160, 205, 285, [
    "9V電池 → 外付け電源SW(J2) → D1 → VIN。USB給電時は D2 経由で VIN に供給(ダイオードOR)",
    "U1(5V)はESP32のIO27(EN_5V)でON/OFF: LED/アンプ待機電流を遮断し電池を節約。R5で既定OFF",
    "USBのみ給電時は VIN≒4.6V となり、5V出力はドロップアウトで約4.3V(書込み/動作確認用)",
])
P("J1", "CONN_2", "XH", "BAT 9V", 22.86, 264.16, {"1": "BAT+", "2": "GND"}, "B2B-XH-A", "9V電池スナップ接続")
P("J2", "CONN_2", "XH", "POWER SW", 22.86, 243.84, {"1": "BAT+", "2": "BAT_SW"}, "B2B-XH-A", "外付け電源スイッチ(パネル取付)")
two("D1", "D_SCHOTTKY", "SMA", "SS34", 22.86, 223.52, "BAT_SW", "VIN", "SS34 (40V 3A)", "逆接保護/OR")
two("C1", "CPOL", "RAD8", "100uF/16V", 22.86, 210.82, "VIN", "GND", "", "電池内部抵抗対策のバルク")
two("C2", "C", "1206", "10uF/25V", 22.86, 198.12, "VIN", "GND", "X5R/X7R 25V")
two("C3", "C", "0603", "100nF", 22.86, 185.42, "VIN", "GND")

P("U1", "AP6320X", "TSOT26", "AP63205WU-7", 101.6, 264.16,
  {"VIN": "VIN", "EN": "EN_5V", "GND": "GND", "BST": "BST5", "SW": "SW5", "FB": "+5V"}, "AP63205WU-7", "5V 2A")
two("C4", "C", "0603", "100nF", 165.1, 271.78, "BST5", "SW5", "", "ブートストラップ")
two("L1", "L", "5050", "4.7uH", 165.1, 259.08, "SW5", "+5V", "Isat≥3A", "要データシート確認")
two("C5", "C", "0805", "22uF/10V", 165.1, 246.38, "+5V", "GND")
two("C6", "C", "0805", "22uF/10V", 165.1, 233.68, "+5V", "GND")
two("R5", "R", "0603", "100k", 63.5, 243.84, "EN_5V", "GND", "", "5V既定OFF")

P("U2", "AP6320X", "TSOT26", "AP63203WU-7", 101.6, 210.82,
  {"VIN": "VIN", "EN": "VIN", "GND": "GND", "BST": "BST3", "SW": "SW3", "FB": "+3V3"}, "AP63203WU-7", "3.3V 2A")
two("C7", "C", "1206", "10uF/25V", 63.5, 223.52, "VIN", "GND", "X5R/X7R 25V")
two("C8", "C", "0603", "100nF", 63.5, 210.82, "VIN", "GND")
two("C9", "C", "0603", "100nF", 165.1, 218.44, "BST3", "SW3", "", "ブートストラップ")
two("L2", "L", "5050", "3.9uH", 165.1, 205.74, "SW3", "+3V3", "Isat≥3A", "要データシート確認")
two("C10", "C", "0805", "22uF/10V", 165.1, 193.04, "+3V3", "GND")
two("C11", "C", "0805", "22uF/10V", 165.1, 180.34, "+3V3", "GND")
two("C12", "C", "1206", "10uF/25V", 63.5, 264.16, "VIN", "GND", "X5R/X7R 25V", "U1入力")

# ===== 2. USB / 書込み =====
section("2. USB-C / USB-UART / 自動書込み回路", 215, 160, 430, 285, [
    "CC1/CC2 5.1kΩ プルダウンで5V給電を受ける(USB2.0デバイス)",
    "Q1/Q2: DTR/RTS による EN/IO0 自動制御 (esptool標準回路)",
])
P("J3", "USB_C", "HRO31M12", "USB-C", 243.84, 254.0,
  {"VBUS": "USB_VBUS", "CC1": "CC1", "CC2": "CC2", "D+@A6": "USB_DP", "D+@B6": "USB_DP", "D-@A7": "USB_DN",
   "D-@B7": "USB_DN", "SHIELD": "GND", "GND": "GND"}, "TYPE-C-31-M-12 (HRO)")
two("R1", "R", "0603", "5.1k", 243.84, 223.52, "CC1", "GND")
two("R2", "R", "0603", "5.1k", 243.84, 210.82, "CC2", "GND")
two("D2", "D_SCHOTTKY", "SMA", "SS14", 243.84, 198.12, "USB_VBUS", "VIN", "SS14 (40V 1A)", "USB→VIN")
P("U3", "USBLC6-2SC6", "SOT23-6", "USBLC6-2SC6", 243.84, 182.88,
  {"I/O1@1": "USB_DP", "I/O1@6": "USB_DP", "I/O2@3": "USB_DN", "I/O2@4": "USB_DN", "VBUS": "USB_VBUS", "GND": "GND"},
  "USBLC6-2SC6")
P("U4", "CH340C", "SOIC16", "CH340C", 330.2, 259.08,
  {"VCC": "+3V3", "V3": "+3V3", "UD+": "USB_DP", "UD-": "USB_DN", "GND": "GND", "TXD": "U0RXD", "RXD": "U0TXD",
   "DTR#": "DTR", "RTS#": "RTS"}, "CH340C", "VCC=3.3V時はV3をVCCに接続")
two("C13", "C", "0603", "100nF", 312.42, 228.6, "+3V3", "GND", "", "U4 VCC")
two("C14", "C", "0603", "100nF", 312.42, 215.9, "+3V3", "GND", "", "U4 V3")
P("Q1", "NPN", "SOT23", "MMBT3904", 381.0, 223.52, {"B": "Q1_B", "C": "EN", "E": "RTS"}, "MMBT3904")
P("Q2", "NPN", "SOT23", "MMBT3904", 381.0, 190.5, {"B": "Q2_B", "C": "IO0", "E": "DTR"}, "MMBT3904")
two("R3", "R", "0603", "10k", 342.9, 223.52, "DTR", "Q1_B")
two("R4", "R", "0603", "10k", 342.9, 190.5, "RTS", "Q2_B")

# ===== 3. ESP32 =====
section("3. ESP32-WROOM-32E (16MB)", 0, 0, 205, 150, [
    "IO4=LEDデータ, IO25=音声PWM(DAC兼用可), IO26=アンプSD, IO27=5V電源EN, IO13=MODEボタン",
    "MODE: 押すとLow。IO13はRTC GPIOのため長押しでディープスリープ→押下で復帰も可能",
    "ストラッピングピン IO2/IO12/IO15/IO5 は未接続(IO12は起動時Lowが必須)",
])
two("R14", "R", "0603", "10k", 30.48, 40.64, "+3V3", "BTN_MODE", "", "MODEプルアップ")
two("C25", "C", "0603", "100nF", 30.48, 27.94, "BTN_MODE", "GND", "", "チャタリング対策(τ=1ms)")
two("SW3", "TACT", "6X6", "MODE", 93.98, 40.64, "BTN_MODE", "GND", "", "基板上ボタン")
P("J7", "CONN_2", "XH", "MODE BTN", 93.98, 25.4, {"1": "BTN_MODE", "2": "GND"}, "B2B-XH-A",
  "外付けボタン用(ツリー台座に取付時) SW3と並列")
P("U5", "ESP32-WROOM-32E", "N16", "ESP32-WROOM-32E-N16", 71.12, 86.36,
  {"3V3": "+3V3", "EN": "EN", "IO0": "IO0", "IO32": "EXP_IO32", "IO33": "EXP_IO33", "IO25": "AUDIO_PWM",
   "IO26": "AMP_SD", "IO27": "EN_5V", "GND@1": "GND", "GND@15": "GND", "GND@38": "GND", "GND@39": "GND",
   "TXD0/IO1": "U0TXD", "RXD0/IO3": "U0RXD", "IO4": "LED_DATA_3V3", "IO21": "EXP_IO21", "IO22": "EXP_IO22",
   "IO13": "BTN_MODE"},
  "ESP32-WROOM-32E-N16")
two("C15", "C", "0805", "22uF/10V", 157.48, 132.08, "+3V3", "GND", "", "モジュール直近")
two("C16", "C", "0603", "100nF", 157.48, 119.38, "+3V3", "GND", "", "モジュール直近")
two("R6", "R", "0603", "10k", 157.48, 99.06, "+3V3", "EN")
two("C17", "C", "0603", "1uF", 157.48, 86.36, "EN", "GND", "", "EN遅延")
two("SW1", "TACT", "6X6", "RESET", 157.48, 73.66, "EN", "GND")
two("R7", "R", "0603", "10k", 157.48, 53.34, "+3V3", "IO0")
two("SW2", "TACT", "6X6", "BOOT", 157.48, 40.64, "IO0", "GND")
P("J4", "CONN_6", "HDR", "EXPANSION", 157.48, 17.78,
  {"1": "+3V3", "2": "EXP_IO32", "3": "EXP_IO33", "4": "EXP_IO21", "5": "EXP_IO22", "6": "GND"}, "", "拡張(ボタン/センサ/I2C等)")

# ===== 4. LED =====
section("4. アドレサブルLED (WS2812B 10〜30個)", 215, 80, 430, 150, [
    "U6: 3.3V→5V レベル変換 (WS2812BのVIH=0.7×VDD=3.5V対策)",
    "電流目安: 30個×60mA=1.8A(全白最大)。9V電池のためFW側で輝度上限(〜30%)を設定すること",
])
P("U6", "74AHCT1G125", "DBV", "74AHCT1G125", 254.0, 127.0,
  {"A": "LED_DATA_3V3", "OE#": "GND", "GND": "GND", "Y": "LED_DATA_5V", "VCC": "+5V"}, "SN74AHCT1G125DBVR")
two("C18", "C", "0603", "100nF", 330.2, 93.98, "+5V", "GND", "", "U6 VCC")
two("R8", "R", "0603", "100k", 254.0, 101.6, "LED_DATA_3V3", "GND", "", "起動中のデータ線固定")
two("R9", "R", "0603", "330", 330.2, 129.54, "LED_DATA_5V", "LED_DIN", "", "ダンピング抵抗")
P("J5", "CONN_3", "XH", "LED", 401.32, 127.0, {"1": "+5V", "2": "LED_DIN", "3": "GND"}, "B3B-XH-A", "WS2812Bストリップへ")
two("C19", "CPOL", "RAD8", "470uF/10V", 330.2, 106.68, "+5V", "GND", "", "LED突入電流用 J5直近")

# ===== 5. Audio =====
section("5. スピーカー (PWM → RCフィルタ → PAM8302A)", 215, 0, 430, 72, [
    "R10/C20: 1次LPF(fc≈16kHz)でPWMキャリアを除去, R11/R12: 1/11減衰(音量調整はR11で変更)",
    "AMP_SD Low(既定)でアンプ停止。BZ1: マグネチックブザー UGCM1205X (φ12, 5V, 2.4kHz共振)",
])
two("R10", "R", "0603", "1k", 243.84, 55.88, "AUDIO_PWM", "AUD_LPF")
two("C20", "C", "0603", "10nF", 243.84, 43.18, "AUD_LPF", "GND")
two("R11", "R", "0603", "10k", 243.84, 30.48, "AUD_LPF", "AUD_ATT", "", "音量調整")
two("R12", "R", "0603", "1k", 243.84, 17.78, "AUD_ATT", "GND")
two("C21", "C", "0603", "1uF", 299.72, 55.88, "AUD_ATT", "AMP_INP", "", "DCカット")
two("C22", "C", "0603", "1uF", 299.72, 43.18, "AMP_INN", "GND", "", "DCカット")
two("R13", "R", "0603", "100k", 299.72, 30.48, "AMP_SD", "GND", "", "既定シャットダウン")
P("U7", "PAM8302A", "MSOP8", "PAM8302AAYCR", 360.68, 45.72,
  {"IN+": "AMP_INP", "IN-": "AMP_INN", "SD#": "AMP_SD", "GND": "GND", "VO+": "SPK+", "VO-": "SPK-", "VDD": "+5V"},
  "PAM8302AAYCR")
P("BZ1", "BUZZER", "UGCM1205X", "UGCM1205X", 408.94, 50.8, {"+": "SPK+", "-": "SPK-"}, "SGNU UGCM1205X",
  "マグネチックブザー φ12 5V 2.4kHz 外部駆動")
two("C23", "C", "0805", "10uF/10V", 360.68, 15.24, "+5V", "GND", "", "U7 VDD")
two("C24", "C", "0603", "100nF", 299.72, 17.78, "+5V", "GND", "", "U7 VDD")


# ---------------------------------------------------------------- build xml
def build():
    lib = ['<library name="xmas_tree"><description>クリスマスツリー制御基板用 埋込みライブラリ</description><packages>']
    lib += [p.xml() for p in PKGS.values()]
    lib.append("</packages><symbols>")
    lib += [s.xml() for s in SYMS.values()]
    lib.append("</symbols><devicesets>")
    for ds, d in DEVS.items():
        lib.append(f'<deviceset name="{escape(ds)}" prefix="{d["prefix"]}" uservalue="yes">'
                   f'<description>{escape(d["desc"])}</description>'
                   f'<gates><gate name="G$1" symbol="{d["sym"]}" x="0" y="0"/></gates><devices>')
        sym_pins = set(SYMS[d["sym"]].pins)
        for dn, (pk, con) in d["devices"].items():
            assert set(con) == sym_pins, (ds, sym_pins ^ set(con))
            pads = set()
            for v in con.values():
                pads |= set(v.split())
            assert pads <= set(PKGS[pk].pads), (ds, pads - set(PKGS[pk].pads))
            cx = "".join(f'<connect gate="G$1" pin="{escape(pn)}" pad="{pd}"/>' for pn, pd in con.items())
            lib.append(f'<device name="{dn}" package="{pk}"><connects>{cx}</connects>'
                       f'<technologies><technology name=""/></technologies></device>')
        lib.append("</devices></deviceset>")
    lib.append("</devicesets></library>")

    parts_xml, inst_xml = [], []
    nets = {}
    for name, ds, device, value, x, y, pn, mpn, note in PARTS:
        attrs = ""
        if mpn:
            attrs += f'<attribute name="MPN" value="{escape(mpn)}"/>'
        if note:
            attrs += f'<attribute name="NOTE" value="{escape(note)}"/>'
        parts_xml.append(f'<part name="{name}" library="xmas_tree" deviceset="{escape(ds)}" device="{device}" '
                         f'value="{escape(value)}">{attrs}</part>')
        inst_xml.append(f'<instance part="{name}" gate="G$1" x="{f(x)}" y="{f(y)}"/>')
        sym = SYMS[DEVS[ds]["sym"]]
        for pin, net in pn.items():
            assert pin in sym.pins, (name, pin)
            px, py, (ox, oy) = sym.pins[pin]
            nets.setdefault(net, []).append((name, pin, x + px, y + py, ox, oy))

    net_xml = []
    stub = 2 * G
    for net, refs in sorted(nets.items()):
        segs = []
        for part, pin, x, y, ox, oy in refs:
            x2, y2 = x + ox * stub, y + oy * stub
            rot = {(-1, 0): ' rot="R180"', (1, 0): "", (0, 1): ' rot="R90"', (0, -1): ' rot="R270"'}[(ox, oy)]
            segs.append(f'<segment><pinref part="{part}" gate="G$1" pin="{escape(pin)}"/>'
                        f'<wire x1="{f(x)}" y1="{f(y)}" x2="{f(x2)}" y2="{f(y2)}" width="0.1524" layer="91"/>'
                        f'<label x="{f(x2)}" y="{f(y2)}" size="1.778" layer="95"{rot}/></segment>')
        cls = "1" if net in ("VIN", "+5V", "GND", "SW5", "BAT+", "BAT_SW") else "0"
        net_xml.append(f'<net name="{escape(net)}" class="{cls}">' + "".join(segs) + "</net>")

    plain = []
    for title, x1, y1, x2, y2, notes in SECTIONS:
        for a, b, c, d in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
            plain.append(f'<wire x1="{f(a)}" y1="{f(b)}" x2="{f(c)}" y2="{f(d)}" width="0.3048" layer="97" style="shortdash"/>')
        plain.append(f'<text x="{f(x1 + 2.54)}" y="{f(y2 - 6.35)}" size="3.81" layer="97" ratio="12">{escape(title)}</text>')
        for i, n in enumerate(notes):
            plain.append(f'<text x="{f(x1 + 2.54)}" y="{f(y1 + 2.54 + (len(notes) - 1 - i) * 3.81)}" size="2.1" layer="97">{escape(n)}</text>')
    plain.append('<text x="0" y="295" size="5.08" layer="97" ratio="12">E001 クリスマスツリー制御基板  ESP32-WROOM-32E / WS2812B / Speaker</text>')
    plain.append('<text x="0" y="289" size="2.54" layer="97">電源: 9V電池  |  5V: AP63205 (LED・アンプ)  |  3.3V: AP63203 (ESP32・CH340C)  |  2026-11-07 rev.A</text>')

    layers = [(1, "Top", 4), (16, "Bottom", 1), (17, "Pads", 2), (18, "Vias", 2), (19, "Unrouted", 6),
              (20, "Dimension", 24), (21, "tPlace", 7), (22, "bPlace", 7), (23, "tOrigins", 15), (24, "bOrigins", 15),
              (25, "tNames", 7), (26, "bNames", 7), (27, "tValues", 7), (28, "bValues", 7), (29, "tStop", 7),
              (30, "bStop", 7), (31, "tCream", 7), (32, "bCream", 7), (35, "tGlue", 7), (36, "bGlue", 7),
              (39, "tKeepout", 4), (40, "bKeepout", 1), (41, "tRestrict", 4), (42, "bRestrict", 1),
              (43, "vRestrict", 2), (44, "Drills", 7), (45, "Holes", 7), (46, "Milling", 3), (47, "Measures", 7),
              (48, "Document", 7), (49, "Reference", 7), (51, "tDocu", 7), (52, "bDocu", 7),
              (88, "SimResults", 9), (89, "SimProbes", 9), (90, "Modules", 5), (91, "Nets", 2), (92, "Busses", 1),
              (93, "Pins", 2), (94, "Symbols", 4), (95, "Names", 7), (96, "Values", 7), (97, "Info", 7),
              (98, "Guide", 6), (99, "SpiceOrder", 7)]
    lx = "".join(f'<layer number="{n}" name="{nm}" color="{c}" fill="1" visible="yes" active="yes"/>'
                 for n, nm, c in layers)

    xml = ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE eagle SYSTEM "eagle.dtd">\n<eagle version="9.6.2">'
           '<drawing><settings><setting alwaysvectorfont="no"/><setting verticaltext="up"/></settings>'
           '<grid distance="0.1" unitdist="inch" unit="inch" style="lines" multiple="1" display="no" altdistance="0.01" altunitdist="inch" altunit="inch"/>'
           f'<layers>{lx}</layers><schematic xreflabel="%F%N/%S.%C%R" xrefpart="/%S.%C%R">'
           f'<libraries>{"".join(lib)}</libraries><attributes/><variantdefs/>'
           '<classes><class number="0" name="default" width="0.254" drill="0"/>'
           '<class number="1" name="power" width="0.8" drill="0"/></classes>'
           f'<parts>{"".join(parts_xml)}</parts>'
           f'<sheets><sheet><plain>{"".join(plain)}</plain><instances>{"".join(inst_xml)}</instances>'
           f'<busses/><nets>{"".join(net_xml)}</nets></sheet></sheets></schematic></drawing></eagle>\n')
    return xml, nets


def bom():
    rows = {}
    for name, ds, device, value, x, y, pn, mpn, note in PARTS:
        pkg = DEVS[ds]["devices"][device][0]
        key = (ds, value, pkg, mpn)
        rows.setdefault(key, [[], note])[0].append(name)
    lines = ["Qty,Refs,Value,Type,Package,MPN,Note"]

    def sk(k):
        r = rows[k][0][0]
        i = 0
        while i < len(r) and r[i].isalpha():
            i += 1
        return (r[:i], int(r[i:]))
    for k in sorted(rows, key=sk):
        refs, note = rows[k]
        ds, value, pkg, mpn = k
        lines.append(f'{len(refs)},"{" ".join(refs)}","{value}","{DEVS[ds]["desc"]}","{pkg}","{mpn}","{note}"')
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    xml, nets = build()
    with open(os.path.join(HERE, SCH_NAME), "w", encoding="utf-8") as fp:
        fp.write(xml)
    with open(os.path.join(HERE, "E001_BOM.csv"), "w", encoding="utf-8-sig") as fp:
        fp.write(bom())
    # net report (single-pin nets = likely mistakes)
    for n, refs in sorted(nets.items()):
        mark = "  <-- 1pin!" if len(refs) < 2 else ""
        print(f"{n:14s} {', '.join(r[0] + '.' + r[1] for r in refs)}{mark}")
    print("parts:", len(PARTS))
