# -*- coding: utf-8 -*-
"""E001 のパッケージ（フットプリント）定義。旧 gen_schematic.py と同一の内容（PCB のランドは変えていない）。"""
from xml.sax.saxutils import escape

G = 2.54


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

    def pad(self, n, x, y, drill, dia=None, shape=None, rot=0):
        self.pads.append(n)
        d = f' diameter="{f(dia)}"' if dia else ""
        s = f' shape="{shape}"' if shape else ""
        r = f' rot="R{rot}"' if rot else ""
        self.items.append(f'<pad name="{n}" x="{f(x)}" y="{f(y)}" drill="{f(drill)}"{d}{s}{r}/>')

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

# FT231XS: データシート DS_FT231X v1.2 §9.1「本体 8.66 x 3.91mm、端子込み 8.66 x 5.99mm、0.635mm ピッチ」（QSOP-20 相当）。
# ランドは QSOP-20 の一般的な寸法（0.40 x 1.50mm、列の中心間 5.40mm）。pin1 は左下、上の列は 20 → 11。
p = Pkg("SSOP-20", "SSOP-20 (QSOP) 150mil 本体 8.66x3.91mm, 0.635mm ピッチ (FTDI FT231XS)")
for i in range(10):
    p.smd(str(i + 1), -2.8575 + i * 0.635, -2.7, 0.4, 1.5)
    p.smd(str(20 - i), -2.8575 + i * 0.635, 2.7, 0.4, 1.5)
p.rect_outline(8.66, 3.91, 51)
p.items.append('<circle x="-3.6" y="-1.1" radius="0.25" width="0.2" layer="21"/>')
p.names(3.5)
PKGS["SSOP-20"] = p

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

# Same Sky CEM-1203(42) 図面: φ12.0 x H8.5、ピン 2-φ0.6±0.1、ピッチ 6.5mm（+ と - の表示あり）
p = Pkg("BUZZER_D12_P6.5", "マグネチックブザー φ12mm ピン2本 ピッチ6.5mm φ0.6 (Same Sky CEM-1203(42))")
p.pad("+", -3.25, 0, 0.9, 1.6, "square")
p.pad("-", 3.25, 0, 0.9, 1.6)
p.items.append('<circle x="0" y="0" radius="6.0" width="0.127" layer="21"/>')
p.items.append('<text x="-3.25" y="1.4" size="1.0" layer="21" align="bottom-center">+</text>')
p.names(6.0)
PKGS["BUZZER_D12_P6.5"] = p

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

# GCT USB4105-GF-A 図面 (Rev B4) の推奨ランド。座標は HRO 版と同じ基準（信号パッドの中心 y=3.4）に合わせた。
#   信号パッド 12 個: 長さ 1.15、幅 0.60（A1/B12・A4/B9 の 4 個）/ 0.30（8 個）、中心 x は ±0.25/0.75/1.25/1.75/2.40/3.20
#   位置決め穴 2-φ0.65（めっきなし）: x=±2.89、前側シェル足の中心から 3.68
#   シェル足 4 個（x=±4.32）: 後側 ランド 1.00x2.10 / 長穴 0.60x1.70、前側 ランド 1.00x1.80 / 長穴 0.60x1.40、前後の間隔 4.18
#   信号パッドの中心と前側シェル足の中心の間隔 4.75 は、図の寸法から求めた値（KiCad の USB4105 フットプリントと同じ）
#   長穴は丸穴 φ0.6 のパッド＋ミリング層 (46) の長円で表す
p = Pkg("USB_C_GCT_USB4105",
        "USB Type-C 16pin USB2.0 GCT USB4105-GF-A (メーカー推奨ランド Rev B4)")
for n, x, w in (("A1B12", -3.2, 0.6), ("A4B9", -2.4, 0.6), ("B8", -1.75, 0.3), ("A5", -1.25, 0.3),
                ("B7", -0.75, 0.3), ("A6", -0.25, 0.3), ("A7", 0.25, 0.3), ("B6", 0.75, 0.3),
                ("A8", 1.25, 0.3), ("B5", 1.75, 0.3), ("B4A9", 2.4, 0.6), ("B1A12", 3.2, 0.6)):
    p.smd(n, x, 3.4, w, 1.15)
_yf = 3.4 - 4.75            # 前側シェル足の中心
_yr = _yf + 4.18            # 後側シェル足の中心
_yh = _yf + 3.68            # 位置決め穴
p.hole(-2.89, _yh, 0.65)
p.hole(2.89, _yh, 0.65)
for n, x, y, ln, sl in (("S1", -4.32, _yr, 2.1, 1.7), ("S2", 4.32, _yr, 2.1, 1.7),
                        ("S3", -4.32, _yf, 1.8, 1.4), ("S4", 4.32, _yf, 1.8, 1.4)):
    # long パッドは 長さ=2×直径。直径 1.0 → 2.0（後側 2.1・前側 1.8 に近い値）。R90 で縦向き
    p.pad(n, x, y, 0.6, 1.0, "long", 90)
    h = (sl - 0.6) / 2
    for a, b, c, d, cv in ((x - 0.3, y - h, x - 0.3, y + h, None), (x - 0.3, y + h, x + 0.3, y + h, -180),
                           (x + 0.3, y + h, x + 0.3, y - h, None), (x + 0.3, y - h, x - 0.3, y - h, -180)):
        cc = f' curve="{cv}"' if cv else ""
        p.items.append(f'<wire x1="{f(a)}" y1="{f(b)}" x2="{f(c)}" y2="{f(d)}" width="0" layer="46"{cc}/>')
p.rect_outline(8.94, 7.35, 51, 0, _yf + 4.18 + 0.57 - 7.35 / 2 + 0.6)
p.names(4.4)
PKGS["USB_C_GCT_USB4105"] = p

p = Pkg("ESP32-WROOM-32E",
        "ESP32-WROOM-32E 18x25.5mm モジュール。パッド位置は Espressif の STEP（ESP32-WROOM-32E-N16）と照合済み（2026-11-25）")
# 側面の 1 番ピンは Y=+5.26（モジュール上端から 7.49mm）。以前は +6.51 で 1 ピッチ分アンテナ側にずれていた
for i in range(14):
    y = 5.26 - i * 1.27
    p.smd(str(i + 1), -8.75, y, 1.5, 0.9)
    p.smd(str(38 - i), 8.75, y, 1.5, 0.9)
for i in range(10):
    p.smd(str(15 + i), -5.715 + i * 1.27, -12.5, 0.9, 1.5)
p.smd("39", -1.5, -2.46, 3.7, 3.7)
p.rect_outline(18.0, 25.5, 51)
p.items.append('<wire x1="-9" y1="7.25" x2="9" y2="7.25" width="0.127" layer="51"/>')
p.items.append('<text x="0" y="9.5" size="1.2" layer="51" align="center">ANTENNA</text>')
p.items.append('<rectangle x1="-9" y1="7.25" x2="9" y2="12.75" layer="41"/>')
p.items.append('<rectangle x1="-9" y1="7.25" x2="9" y2="12.75" layer="42"/>')
p.names(12.75)
PKGS["ESP32-WROOM-32E"] = p
