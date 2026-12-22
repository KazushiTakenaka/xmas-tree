# -*- coding: utf-8 -*-
"""部品リスト（Excel）を作る。基板の部品は circuit.py から、基板外の部品は下の OFFBOARD から。
使い方: python gen_parts_list.py <出力.xlsx>
"""
import re
import sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

import circuit as C
import lib_xmas as LX

# 汎用部品の仕様（メーカー型番は未定。この仕様で選ぶ）
SPEC = {
    "R": "厚膜チップ抵抗 1% 1/10W",
    "C": "積層セラミック X5R/X7R",
    "CPOL": "アルミ電解 φ8 ピッチ3.5mm",
    "TACT": "タクトスイッチ 6×6mm スルーホール",
    "CONN_6": "ピンヘッダ 1×6 2.54mm",
}
# 発注前に確かめること
CHECK = {
    "L1": "型番未定。5×5mm・Isat≥3A のパワーインダクタを選び、フットプリントを差し替える",
    "L2": "型番未定。5×5mm・Isat≥3A のパワーインダクタを選び、フットプリントを差し替える",
    "U4": "届いたら FT_PROG で電力設定を自己給電（0mA）に書き換える（データシート 6.2）",
    "U5": "フットプリント暫定。Espressif の推奨ランドと照合する",
    "C3": "VIN（9V）側なので耐圧 25V 品を選ぶ",
    "C8": "VIN（9V）側なので耐圧 25V 品を選ぶ",
}

# 基板外の部品（数量は 1 台分）
OFFBOARD = [
    ("JST XH ハウジング 2P", "XHP-2", 2, "J1（電池）・J2（電源スイッチ）の相手側"),
    ("JST XH ハウジング 3P", "XHP-3", 2, "J5（LED）・J7（ボタン）の相手側"),
    ("JST XH コンタクト", "SXH-001T-P0.6", 10, "2P×2＋3P×2 で 10 個。予備を含めて多めに"),
    ("9V 電池スナップ", "", 1, "J1 へ"),
    ("9V 電池", "", 1, "006P"),
    ("電源スイッチ（パネル取付）", "", 1, "J2 へ。電池とボード間を入り切りする"),
    ("押しボタン（モーメンタリ）", "", 2, "LIGHT・MUSIC 用。ユニバーサル基板に載せて J7 へ"),
    ("ユニバーサル基板", "", 1, "ボタン 2 個を載せる"),
    ("WS2812B LED テープ", "", 1, "10〜30 個。5V。J5 へ"),
    ("M3 ネジ", "", 4, "基板の取付穴 φ3.2mm（四隅）"),
    ("M3 スペーサー", "", 4, "高さは台座に合わせて決める"),
    ("電線（AWG24〜26）", "", 1, "コネクタとボタン・スイッチの配線用"),
    ("USB-C ケーブル", "", 1, "書込み・給電用（データ線つき）"),
]


def natural(ref):
    m = re.match(r"([A-Z]+)(\d+)", ref)
    return (m.group(1), int(m.group(2))) if m else (ref, 0)


def board_rows():
    groups = {}
    for p in C.parts:
        dev = LX.DEV[p["ds"]]
        pkg = dev[4][p["dev"]][0]
        kind = SPEC.get(p["ds"], dev[3])
        key = (kind, p["value"], pkg, p["mpn"])
        groups.setdefault(key, []).append(p)
    rows = []
    for (kind, value, pkg, mpn), ps in groups.items():
        ps.sort(key=lambda p: natural(p["name"]))
        refs = [p["name"] for p in ps]
        notes = ["%s: %s" % (p["name"], p["note"]) for p in ps if p["note"]]
        checks = ["%s: %s" % (r, CHECK[r]) for r in refs if r in CHECK]
        rows.append((refs, kind, value, pkg, mpn, " / ".join(notes), " / ".join(checks)))
    order = ["U", "J", "D", "Q", "L", "BZ", "SW", "C", "R"]
    rows.sort(key=lambda r: (order.index(natural(r[0][0])[0]), natural(r[0][0])))
    return rows


def main(out):
    font = "Arial"
    head = Font(name=font, bold=True, color="FFFFFF")
    fill = PatternFill("solid", fgColor="2F5597")
    warn = PatternFill("solid", fgColor="FFF2CC")
    thin = Side(style="thin", color="BFBFBF")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    wrap = Alignment(wrap_text=True, vertical="top")
    wb = Workbook()

    def sheet(ws, title, headers, widths, rows, qty_col, warn_col=None):
        ws["A1"] = title
        ws["A1"].font = Font(name=font, bold=True, size=14)
        for i, (h, w) in enumerate(zip(headers, widths), 1):
            c = ws.cell(row=3, column=i, value=h)
            c.font, c.fill, c.border, c.alignment = head, fill, box, Alignment(vertical="center", wrap_text=True)
            ws.column_dimensions[get_column_letter(i)].width = w
        for r, row in enumerate(rows, 4):
            for i, v in enumerate(row, 1):
                c = ws.cell(row=r, column=i, value=v)
                c.font, c.border, c.alignment = Font(name=font), box, wrap
            if warn_col and row[warn_col - 1]:
                for i in range(1, len(headers) + 1):
                    ws.cell(row=r, column=i).fill = warn
        last = 3 + len(rows)
        q = get_column_letter(qty_col)
        ws.cell(row=last + 1, column=qty_col - 1, value="合計").font = Font(name=font, bold=True)
        c = ws.cell(row=last + 1, column=qty_col, value="=SUM(%s4:%s%d)" % (q, q, last))
        c.font = Font(name=font, bold=True)
        ws.freeze_panes = "A4"
        ws.auto_filter.ref = "A3:%s%d" % (get_column_letter(len(headers)), last)
        return last

    ws = wb.active
    ws.title = "基板の部品"
    rows = []
    for i, (refs, kind, value, pkg, mpn, note, check) in enumerate(board_rows(), 1):
        rows.append((i, " ".join(refs), None, kind, value, pkg, mpn, note, check))
    last = sheet(ws, "E001 クリスマスツリー制御基板 部品リスト（基板に実装する部品・1 台分）",
                 ["No", "部品番号", "数量", "種類・仕様", "値", "パッケージ", "メーカー型番", "用途・メモ", "発注前の確認"],
                 [5, 22, 7, 30, 18, 24, 24, 48, 40], rows, 3, warn_col=9)
    for r in range(4, last + 1):     # 数量 = 部品番号の数（部品番号を消すと数量も変わる）
        ws.cell(row=r, column=3, value='=LEN(TRIM(B%d))-LEN(SUBSTITUTE(TRIM(B%d)," ",""))+1' % (r, r))
        ws.cell(row=r, column=3).font = Font(name=font)
        ws.cell(row=r, column=3).alignment = Alignment(horizontal="center", vertical="top")
    ws.cell(row=last + 3, column=1, value="黄色の行は、発注前に型番やフットプリントを確かめる部品。"
            "メーカー型番が空欄の汎用部品（抵抗・コンデンサなど）は「種類・仕様」と「値」で選ぶ。").font = Font(name=font, italic=True)
    ws.cell(row=last + 4, column=1, value="出典: 回路図_本番/circuit.py（2026-11-22、FT231XS・USB4105・CEM-1203(42) 版）。"
            "gen_parts_list.py で作り直せる。").font = Font(name=font, italic=True)

    ws2 = wb.create_sheet("基板外の部品")
    rows2 = [(i, n, m, q, note) for i, (n, m, q, note) in enumerate(OFFBOARD, 1)]
    last2 = sheet(ws2, "E001 クリスマスツリー 基板外の部品（配線・取付・ボタン・1 台分）",
                  ["No", "品名", "型番の例", "数量", "用途・メモ"], [5, 30, 20, 7, 56], rows2, 4)
    for r in range(4, last2 + 1):
        ws2.cell(row=r, column=4).alignment = Alignment(horizontal="center", vertical="top")
        ws2.cell(row=r, column=4).font = Font(name=font, color="0000FF")
    ws2.cell(row=last2 + 3, column=1, value="数量（青字）は 1 台分の目安。型番が空欄のものは手持ちや好みで選ぶ。").font = Font(name=font, italic=True)
    wb.save(out)
    print("saved", out, "board rows", len(rows), "offboard rows", len(rows2))


if __name__ == "__main__":
    main(sys.argv[1])
