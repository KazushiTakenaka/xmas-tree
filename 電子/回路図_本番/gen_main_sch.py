# -*- coding: utf-8 -*-
"""E001 クリスマスツリー制御基板 回路図（EAGLE 9.6 形式 .sch, 2 シート）を生成する。線でつないだ図面版。
使い方: python gen_main_sch.py <出力.sch> <ネットリスト.csv> <BOM.csv> [プレビュー画像の接頭辞]
  回路（部品・接続）       : circuit.py
  配置・配線（このファイル）: 座標は G（2.54mm）単位。w() で線、gnd() で▼、pwr() で電源記号、tag() でタグ
  作図エンジン             : sch_draw.py（kairo-sekkei スキル同梱。図形のつながりを circuit.py と照合してから出力する）
  シンボル・パッケージ     : lib_xmas.py / pkgs_xmas.py
"""
import sys, csv, re
import xml.etree.ElementTree as ET
import circuit as C
import lib_xmas as LX
import sch_draw as SD

V, H = "R270", "R0"          # 2端子部品の向き。V: 縦（1番ピンが上）、H: 横（1番ピンが左）


def build():
    ic_xml, pas_xml, sup_xml = LX.library_xml(LX.IC_LIB), LX.library_xml(LX.PAS_LIB), LX.supply_library()
    libs = SD.Libs([ET.fromstring(ic_xml), ET.fromstring(pas_xml), ET.fromstring(sup_xml)])
    # sch_draw は lib_of["hutzper_pcb"] を「IC ライブラリ」として扱う（本体の横断チェック・文字位置）
    lib_of = {"hutzper_pcb": LX.IC_LIB, C.IC: LX.IC_LIB, C.PAS: LX.PAS_LIB}
    D = SD.Drawing(libs, C.parts, C.conn, C.NC, LX.SUPPLY_LIB, lib_of)
    D.frame_origin = LX.FRAME_ORIGIN
    draw_sheet1(D)
    draw_sheet2(D)
    return D, [ic_xml, pas_xml, sup_xml]


def notes(D, x, y, lines, head=None):
    if head:
        D.note(x, y, head, 2.54)
        y -= 2
    for i, t in enumerate(lines):
        D.note(x, y - i * 1.6, t, 1.778)


def q_txt(x, y):
    return [("NAME", x + 2, y + 0.3, 1.778, "bottom-left"), ("VALUE", x + 2, y - 0.3, 1.524, "top-left")]


# ====================================================================== SHEET 1: 電源・LED・音声
def draw_sheet1(D):
    D.sheet(C.S1, "")
    pl, w, gnd, pwr, tag = D.place, D.w, D.gnd, D.pwr, D.tag

    # ---- 電池入力・逆接保護・USB 給電 OR
    pl("J1", 6, 100, "MR0")
    pl("J2", 6, 90, "MR0")
    w("J1.1", ("h", 12), ("v", 90), "J2.1")
    gnd("J1.2")
    pl("D1", 20, 88, H)
    w("J2.2", "D1.A")
    w("D1.C", ("h", 46))
    for n, x in (("C1", 28), ("C2", 34), ("C3", 40)):
        pl(n, x, 86, V)
        gnd(n + (".-" if n == "C1" else ".2"))
    pl("D2", 20, 80, H)
    tag("USB_VBUS", "D2.A", d=3)
    w("D2.C", ("h", 24), ("v", 88))
    D.frame(0, 60, 44, 112, "電池入力・逆接保護・USB給電")

    # ---- DC-DC: VIN 母線 x=46
    w((46, 72), (46, 104))
    pwr("VIN", (46, 104))
    # U1 5V（EN_5V で ON/OFF）
    pl("U1", 70, 104, txt=[("NAME", 70, 104.5, 1.778, "bottom-left"), ("VALUE", 72.5, 104.5, 1.778, "bottom-left")])
    w((46, 102), "U1.VIN")
    pl("C12", 52, 100, V, txt=("l", None))
    gnd("C12.2")
    w("U1.EN", ("h", 60))
    tag("EN_5V", (60, 98), dirn="L")
    pl("R5", 64, 96, V)
    gnd("R5.2")
    pl("C4", 84, 102, V)
    w("U1.BST", ("h", 82), ("v", 104), "C4.1")
    pl("L1", 90, 100, H)
    w("U1.SW", "L1.1")
    w("U1.FB", ("h", 94), ("v", 100))
    w("L1.2", ("h", 112))
    for n, x in (("C5", 98), ("C6", 104)):
        pl(n, x, 98, V)
        gnd(n + ".2")
    pwr("+5V", (112, 100))
    gnd("U1.GND")
    # U2 3.3V（EN は VIN に直結＝常時 ON）
    pl("U2", 70, 74, txt=[("NAME", 70, 74.5, 1.778, "bottom-left"), ("VALUE", 72.5, 74.5, 1.778, "bottom-left")])
    w((46, 72), "U2.VIN")
    w("U2.EN", ("h", 64), ("v", 72))
    for n, x in (("C7", 52), ("C8", 58)):
        pl(n, x, 70, V)
        gnd(n + ".2")
    pl("C9", 84, 72, V)
    w("U2.BST", ("h", 82), ("v", 74), "C9.1")
    pl("L2", 90, 70, H)
    w("U2.SW", "L2.1")
    # FB 分圧（R22 上・R23 下）と R22 並列の C31。FB3 は y=66 の横線
    w("U2.FB", ("h", 86), ("v", 66), ("h", 100))
    pl("R23", 90, 64, V)
    gnd("R23.2", d=0)  # 1G 出すと▼が下の枠線にかかる
    pl("C31", 94, 68, V)
    pl("R22", 100, 68, V)
    w("L2.2", ("h", 113))
    for n, x in (("C10", 106), ("C11", 111)):
        pl(n, x, 68, V)
        gnd(n + ".2")
    pwr("+3V3", (113, 70))
    gnd("U2.GND")
    D.frame(44, 60, 118, 112, "DC-DC 5V (AP63205) / 3.3V (AP63200)")
    notes(D, 120, 108, [
        "9V電池 → 外付け電源SW(J2) → D1 → VIN。",
        "USB給電時は D2 経由で VIN に供給（ダイオードOR）。",
        "U1(5V) は ESP32 の IO27 (EN_5V) で ON/OFF。",
        "  LED・アンプの待機電流を切って電池を節約。",
        "  R5 で既定 OFF。",
        "U2(3.3V) は EN=VIN で常時 ON。",
        "USB のみ給電時は VIN≒4.6V。5V 出力は",
        "  ドロップアウトで約 4.3V（書込み・動作確認用）。",
        "U2 は可変出力の AP63200。R22/R23 で 3.3V:",
        "  0.8V×(1+196k/62k)=3.33V（DS41326 表1）。",
        "L1/L2 は 5x5mm フットプリントに 4x4mm 品。",
    ], head="電源")

    # ---- LED 出力
    pl("U6", 22, 40, txt=[("NAME", 28.5, 29.6, 1.778, "top-left"), ("VALUE", 28.5, 28.6, 1.778, "top-left")])
    w("U6.A", ("h", 13))
    tag("LED_DATA_3V3", (13, 38), dirn="L")
    pl("R8", 17, 36, V)
    gnd("R8.2")
    gnd("U6.OE#")
    gnd("U6.GND")
    pl("J5", 52, 40)
    w("U6.VCC", ("v", 48), ("h", 47), ("v", 40), "J5.1")
    pwr("+5V", (27, 48))
    pl("C18", 31, 46, V)
    gnd("C18.2")
    pl("C19", 41, 46, V)
    gnd("C19.-")
    pl("R9", 39, 38, H)
    w("U6.Y", "R9.1")
    w("R9.2", "J5.2")
    gnd("J5.3")
    D.frame(0, 4, 60, 54, "LED出力 (WS2812B 10〜30個)")
    notes(D, 2, 14, ["U6: 3.3V→5V レベル変換（WS2812B の VIH=0.7×VDD=3.5V 対策）。",
                     "R8: 起動中のデータ線を Low に固定。C19: LED 突入電流用、J5 の直近に置く。",
                     "電流目安 30個×60mA=1.8A（全白最大）。FW で輝度上限（〜30%）を設定。"])

    # ---- 音声
    pl("R10", 76, 40, H)
    tag("AUDIO_PWM", (72, 40), dirn="L")
    w((72, 40), "R10.1")
    pl("C20", 82, 38, V)
    pl("R11", 88, 40, H)
    w("R10.2", "R11.1")
    gnd("C20.2")
    pl("R12", 94, 38, V)
    pl("C21", 100, 40, H)
    w("R11.2", "C21.1")
    gnd("R12.2")
    pl("U7", 112, 42)
    w("C21.2", "U7.IN+")
    pl("C22", 106, 36, V)
    w("U7.IN-", "C22.1")
    gnd("C22.2")
    w("U7.SD#", ("h", 109), ("v", 28), ("h", 100))
    tag("AMP_SD", (100, 28), dirn="L")
    pl("R13", 103, 26, V)
    gnd("R13.2")
    w("U7.VDD", ("v", 48), ("h", 134))
    pwr("+5V", (118, 48))
    for n, x in (("C24", 128), ("C23", 134)):
        pl(n, x, 46, V)
        gnd(n + ".2")
    gnd("U7.GND")
    pl("BZ1", 144, 39, V)
    w("U7.VO+", ("h", 140), ("v", 41), "BZ1.+")
    w("U7.VO-", ("h", 138), ("v", 37), "BZ1.-")
    D.frame(62, 4, 164, 54, "音声 (PWM → RCフィルタ → PAM8302A → ブザー)")
    notes(D, 64, 14, ["R10/C20: 1次LPF (fc≈16kHz) で PWM キャリアを除去。R11/R12: 1/11 減衰（音量は R11 で調整）。",
                      "AMP_SD が Low（既定、R13）でアンプ停止。C21/C22: DC カット。",
                      "BZ1: マグネチックブザー CEM-1203(42)（φ12, 外部駆動, 定格 3.5Vo-p・動作 3〜5Vo-p, 2048Hz, 42Ω）を BTL 出力で直接駆動。"])


# ====================================================================== SHEET 2: USB・MCU
def draw_sheet2(D):
    D.sheet(C.S2, "")
    pl, w, gnd, pwr, tag, nc = D.place, D.w, D.gnd, D.pwr, D.tag, D.ncmark

    # ---- USB-C / ESD / FT231XS
    pl("J3", 6, 100, txt=[("NAME", 6, 103.3, 1.778, "bottom-left"), ("VALUE", 6, 101.4, 1.778, "bottom-left")])
    pl("U3", 29, 95, txt=[("NAME", 35, 87.3, 1.778, "top-center"), ("VALUE", 35, 86.2, 1.524, "top-center")])
    pl("U4", 51, 98)
    # D+ は y=96、D- は y=88 を一直線に。U3 は間から当てる。U4 の手前に 27Ω と 47pF（DS 図6.2）
    pl("R18", 43, 96, H)
    pl("R19", 43, 88, H, txt=("d", None))
    w("J3.D+@A6", "R18.1")
    w("J3.D+@B6", ("h", 17), ("v", 96))
    w("J3.D-@B7", "R19.1")
    w("J3.D-@A7", ("h", 17), ("v", 88))
    w("R18.2", "U4.USBDP")
    w("R19.2", "U4.USBDM")
    pl("C27", 47, 94, V)
    gnd("C27.2")
    pl("C28", 47, 86, V)
    gnd("C28.2")
    tag("USB_VBUS", "J3.VBUS", d=3)
    tag("USB_VBUS", "U3.VBUS", d=2)
    pl("R1", 26, 82, V)
    pl("R2", 20, 80, V)
    w("J3.CC1", "R1.1")
    w("J3.CC2", "R2.1")
    gnd("R1.2")
    gnd("R2.2")
    w("J3.GND", ("v", 73), ("h", 12))
    w("J3.SHIELD", ("v", 73))
    gnd((10, 73))
    gnd("U3.GND")
    # RESET#: VBUS を 4.7k/10k で分圧（USB 未接続時は D+ のプルアップを切る。DS 図6.2）
    pl("R20", 42, 80, H)
    pl("R21", 46, 78, V)
    tag("USB_VBUS", "R20.1", d=2)
    w("R20.2", "U4.RESET#")
    gnd("R21.2")
    # 電源: VCC・3V3OUT・VCCIO を +3V3 に（VCC=3.3V のときは 3V3OUT も 3.3V を入れる）
    w("U4.VCCIO", ("v", 106), ("h", 27))
    w("U4.3V3OUT", ("v", 106))
    w("U4.VCC", ("v", 106))
    pwr("+3V3", (27, 106))
    for n, x in (("C30", 29), ("C13", 35), ("C14", 41), ("C29", 47)):
        pl(n, x, 104, V)
        gnd(n + ".2")
    gnd("U4.GND")
    for p in ("CTS#", "DSR#", "DCD#", "RI#", "CBUS0", "CBUS1", "CBUS2", "CBUS3"):
        nc("U4." + p)
    D.frame(0, 64, 68, 112, "USB-C / USB-UART (FT231XS)")

    # ---- 自動書込み回路（DTR/RTS → EN/IO0）
    pl("R3", 78, 101, H)
    pl("Q1", 86, 101, txt=q_txt(86, 101))
    pl("R4", 78, 89, H)
    pl("Q2", 86, 89, txt=q_txt(86, 89))
    w("U4.DTR#", ("h", 66), ("v", 101), "R3.1")
    w("R3.2", "Q1.B")
    w((66, 96), ("v", 85), ("h", 86), "Q2.E")
    w("U4.RTS#", ("h", 70), ("v", 89), "R4.1")
    w("R4.2", "Q2.B")
    w("Q1.E", ("v", 97), ("h", 70), ("v", 94))

    # ---- ESP32
    pl("U5", 110, 108, txt=[("NAME", 118, 87, 1.778, "bottom-center"), ("VALUE", 118, 86, 1.4, "top-center")])
    w("Q1.C", "U5.EN")
    pl("C17", 94, 102, V)
    gnd("C17.2")
    pl("SW1", 99, 102, V)
    gnd("SW1.2")
    pl("R6", 104, 106, V)
    pwr("+3V3", "R6.1")
    w("Q2.C", "U5.IO0")
    pl("R7", 90, 94, V)
    pwr("+3V3", "R7.1")
    pl("SW2", 102, 90, V)
    gnd("SW2.2")
    w("U4.TXD", "U5.RXD0/IO3")
    w("U4.RXD", "U5.TXD0/IO1")
    pwr("+3V3", "U5.3V3")
    gnd("U5.GND")
    for (part, pin) in sorted(C.NC):
        if part == "U5":
            nc("U5." + pin)
    # モジュール直近のパスコン
    pwr("+3V3", (76, 76))
    w((76, 76), (88, 76))
    for n, x in (("C15", 82), ("C16", 88)):
        pl(n, x, 74, V)
        gnd(n + ".2")
    D.frame(68, 58, 128, 112, "自動書込み / ESP32-WROOM-32E")

    # ---- 出力タグ・MODE ボタン・拡張
    tag("LED_DATA_3V3", "U5.IO4", d=3)
    tag("AUDIO_PWM", "U5.IO25", d=3)
    tag("AMP_SD", "U5.IO26", d=3)
    tag("EN_5V", "U5.IO27", d=3)
    tag("BTN_LIGHT", "U5.IO13", d=3)
    tag("BTN_MUSIC", "U5.IO14", d=3)
    pl("J4", 150, 76)
    for io, pin in (("IO32", 2), ("IO33", 3), ("IO21", 4), ("IO22", 5)):
        w("U5." + io, "J4.%d" % pin)
    pwr("+3V3", "J4.1", d=2)
    gnd("J4.6")
    D.frame(128, 58, 164, 112, "出力 / 拡張")

    # ---- 外付けボタン（ユニバーサル基板のボタン 2 個を J7 につなぐ）
    for tg, y, rp, c, rs in (("BTN_LIGHT", 46, "R14", "C25", "R16"), ("BTN_MUSIC", 36, "R15", "C26", "R17")):
        pl(rp, 84, y + 2, V)
        pl(c, 89, y - 2, V)
        pl(rs, 96, y, H)
        w((78, y), rs + ".1")
        tag(tg, (78, y), dirn="L")
        pwr("+3V3", rp + ".1")
        gnd(c + ".2")
    pl("J7", 108, 46)
    w("R16.2", "J7.1")
    w("R17.2", ("h", 102), ("v", 44), "J7.2")
    gnd("J7.3")
    D.frame(72, 24, 116, 56, "外付けボタン (LIGHT / MUSIC)")

    notes(D, 2, 52, [
        "書込み: FT231XS の DTR/RTS で Q1/Q2 が EN・IO0 を制御（esptool 標準回路）。SW1=RESET、SW2=BOOT。",
        "U4 FT231XS: データシート図6.2 の自己給電構成。VCC=3V3OUT=VCCIO=+3.3V、RESET# は VBUS を R20/R21 で分圧、",
        "  D+/D- に 27Ω と 47pF。MTP の電力設定は FT_PROG で自己給電（0mA）に書き換える。",
        "USB: CC1/CC2 を 5.1kΩ で GND に落として 5V 給電を受ける（USB2.0 デバイス）。U3 で D+/D- の ESD 保護。",
        "IO 割り当て: IO4=LEDデータ、IO25=音声PWM、IO26=アンプSD、IO27=5V電源EN、",
        "  IO13=LIGHTボタン、IO14=MUSICボタン、IO32/IO33/IO21/IO22=拡張ヘッダ J4。",
        "ボタン: J7（XH 3P）にユニバーサル基板のボタン 2 個をつなぐ。押すと Low。R16/R17 は外部配線の保護。",
        "  LIGHT=ツリーの光り方を切替、MUSIC=ブザーの曲を切替。IO13/IO14 は RTC GPIO で、スリープからの復帰にも使える。",
        "ストラッピングピン IO2/IO12/IO15/IO5 は未接続（IO12 は起動時 Low が必須）。× は未接続ピン。",
        "タグ（旗形）は同じ名前のネットでシート間をつなぐ。名前の後ろの数字はシートと座標。",
    ], head="メモ")


POWER_NETS = {"VIN", "+5V", "GND", "SW5", "BAT+", "BAT_SW"}     # 旧版と同じ（power クラス）


def main(out_sch, out_net, out_bom, prev=None):
    D, lib_xml = build()
    errs, warns = D.check()
    for w_ in warns:
        print("warn:", w_)
    if errs:
        print("\n".join(errs))
        if prev:
            SD.preview(D, prev)
        raise SystemExit("%d errors" % len(errs))
    SD.emit(D, out_sch, lib_xml, POWER_NETS, "E001 クリスマスツリー制御基板 (generated by gen_main_sch.py)")
    # power クラスの線幅は DRC の最小値になる。基板はパッドの出口や GND のビア落としを 0.25mm まで細くしているので
    # 0.25mm にする（太さ 0.8mm は配線プログラムの cfg.json 側で指定している）。sch_draw.py は変えない
    s = open(out_sch, encoding="utf-8").read()
    s = s.replace('name="power" width="0.8"', 'name="power" width="0.25"')
    open(out_sch, "w", encoding="utf-8").write(s)
    if prev:
        print(SD.preview(D, prev))
    nets = {}
    for (pn, pin), n in C.conn.items():
        nets.setdefault(n, []).append((pn, pin))
    with open(out_net, "w", encoding="utf-8-sig", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["ネット", "部品", "ピン", "シート"])
        for n in sorted(nets):
            for pn, pin in sorted(nets[n]):
                wr.writerow([n, pn, pin, D.parts[pn]["sheet"]])
    # BOM（旧 E001_BOM.csv と同じ形式: 同じ部品をまとめる）
    rows = {}
    for p in C.parts:
        lib, sym, prefix, desc, devs = LX.DEV[p["ds"]]
        k = (p["ds"], p["value"], devs[p["dev"]][0], p["mpn"])
        rows.setdefault(k, [[], p["note"], desc])[0].append(p["name"])

    def sk(k):
        m = re.match(r"([A-Z]+)(\d+)", rows[k][0][0])
        return (m.group(1), int(m.group(2)))
    with open(out_bom, "w", encoding="utf-8-sig", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["Qty", "Refs", "Value", "Type", "Package", "MPN", "Note"])
        for k in sorted(rows, key=sk):
            refs, note, desc = rows[k]
            wr.writerow([len(refs), " ".join(refs), k[1], desc, k[2], k[3], note])
    print("parts", len(C.parts), "supply symbols", len(D.supparts), "nets", len(nets))


if __name__ == "__main__":
    main(*sys.argv[1:5])
