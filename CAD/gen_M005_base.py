# -*- coding: utf-8 -*-
"""M005_角型台座 を空の新規デザインに生成する（Fusion 内部で実行）。

座標: 原点＝台座の下面中心（底蓋の上面と同じ）。+Z が上、+X が USB-C 側（背面）、
-X がボタン側（正面）。上面中央にツリー外殻 M001 を差し込む。
"""
import json
import adsk.core, adsk.fusion
import xmas_base_common as X
from xmas_base_common import c, P, JOIN, CUT, NEWB, POS, NEG, native_hole


PARAMS = [
    # 名前, 式, 説明, お気に入り
    ('base_inner_length', '70 mm', '内側のX方向の長さ。基板62 mm＋USB側すき間＋正面のボタン基板・電池の場所から決めた。M006/M007と揃える。', True),
    ('base_inner_width', '60 mm', '内側のY方向の長さ。基板50 mm＋ESP32アンテナのはみ出し6.75 mm＋すき間。外殻の溝（外径60.4 mm）が上の板に収まる幅でもある。M006/M007と揃える。', True),
    ('base_wall', '2 mm', '側面の壁厚。M006/M007と揃える。', False),
    ('base_corner_radius', '4 mm', '外形の角の丸み（外側）。内側は base_corner_radius - base_wall。基板の角（丸めなし）がUSB側の内側の角に当たらないよう内側を 2.5 mm 以下にする。M006/M007と揃える。', False),
    ('base_outer_length', 'base_inner_length + 2 * base_wall', '外形のX方向（派生）。', False),
    ('base_outer_width', 'base_inner_width + 2 * base_wall', '外形のY方向（派生）。', False),
    ('base_inner_corner_radius', 'base_corner_radius - base_wall', '内側の角の丸み（派生）。正であること。', False),
    # 基板
    ('pcb_length', '62 mm', 'E001基板のX方向の長さ（mech.json）。', False),
    ('pcb_width', '50 mm', 'E001基板のY方向の長さ（mech.json）。', False),
    ('pcb_thickness', '1.6 mm', '基板の厚さ。', False),
    ('pcb_hole_inset', '4 mm', '基板の取付穴の中心の、各辺からの距離（mech.json）。', False),
    ('pcb_gap_usb', '0.5 mm', '基板のUSB側（+X）の辺と内壁のすき間。USB-Cの口を外面に近づけるため小さくする。', False),
    ('pcb_gap_front', '1 mm', '基板の-Y側の辺と内壁のすき間（J1/J2/J5のコネクタ側）。', False),
    ('esp32_antenna_overhang', '6.75 mm', 'ESP32モジュールが基板の+Y辺から外へ出る量（基板README）。内側の幅の確認用。', False),
    ('pcb_x0', 'base_inner_length / 2 - pcb_gap_usb - pcb_length', '基板の-X辺のX位置（派生）。', False),
    ('pcb_y0', '-base_inner_width / 2 + pcb_gap_front', '基板の-Y辺のY位置（派生）。', False),
    # 高さ
    ('battery_zone_height', '22 mm', '底蓋の上面から基板の下面までの高さ。9V電池（高さ17.5 mm）＋基板裏のリード約2 mm＋すき間。', True),
    ('component_clearance', '16 mm', '基板の上面から上の板の下面までの高さ。電解コンデンサ（約12 mm）とXHコネクタに差したプラグ・電線の曲がり。', True),
    ('shell_socket_depth', '4 mm', 'M001の差し込み部の高さと揃える＝溝の深さ。', False),
    ('base_top_thickness', 'shell_socket_depth + 1.5 mm', '上の板の厚さ。外殻を差し込む溝の下に1.5 mm残す。', False),
    ('pcb_bottom_z', 'battery_zone_height', '基板の下面の高さ（派生）。', False),
    ('pcb_top_z', 'battery_zone_height + pcb_thickness', '基板の上面の高さ（派生）。', False),
    ('plate_bottom_z', 'pcb_top_z + component_clearance', '上の板の下面の高さ（派生）。', False),
    ('base_height', 'plate_bottom_z + base_top_thickness', '台座の高さ（底蓋を除く、派生）。', False),
    # 外殻の差し込み溝（M002と同じ）
    ('shell_bottom_diameter', '60 mm', 'M001の下端の外径と揃える。', False),
    ('shell_wall', '2.0 mm', 'M001の壁厚と揃える（差し込み部の厚さ）。', False),
    ('shell_fit_clearance', '0.2 mm', '溝と外殻差し込み部の片側の設計すき間。公差ではない。', False),
    ('shell_fit_compensation', '0 mm', '溝幅の片側の製造補正。正で溝が広がる。初期0。', True),
    ('shell_groove_outer_diameter', 'shell_bottom_diameter + 2 * ( shell_fit_clearance + shell_fit_compensation )', '環状溝の外径（派生）。', False),
    ('shell_groove_inner_diameter', 'shell_bottom_diameter - 2 * shell_wall - 2 * ( shell_fit_clearance + shell_fit_compensation )', '環状溝の内径（派生）。', False),
    ('wire_hole_diameter', '12 mm', '上の板の中央の配線穴。LEDの3本線とXHP-3（9.9×5.75 mm）が通る径。', False),
    # 基板の柱（上の板から下へ）
    ('pcb_boss_diameter', '6.5 mm', '基板を留める柱の直径。基板の穴まわりの銅箔なし範囲φ7 mmより小さくする。', False),
    ('insert_pilot_diameter', '4.0 mm', 'M3ヒートインサートの下穴径。試作値。使うインサートの推奨値に置き換える。M002と同じ。', True),
    ('insert_hole_depth', '6 mm', 'インサート下穴の深さ（長さ5.7 mm程度のインサート用の試作値）。', False),
    # 底蓋を留める柱（角、全高）
    ('lid_boss_diameter', '7 mm', '底蓋を留めるインサートの柱の直径。', False),
    ('lid_boss_inset', '3.25 mm', '柱の中心の、内壁からの距離。柱の半径より小さくして壁とつなぐ。M006/M007と揃える。', False),
    ('pcb_screw_head_diameter', '5.5 mm', '基板を留めるM3×6（ISO 4762）の頭の径。4本目の底蓋固定柱をこの頭の真下から外すための値。', False),
    ('lid_boss_tool_gap', '1 mm', '基板ネジの頭と4本目の底蓋固定柱のすき間（上から見た距離）。基板ネジを下から締める工具の通り道。', False),
    ('lid_boss_side_y', 'pcb_y0 + pcb_hole_inset + pcb_screw_head_diameter / 2 + lid_boss_tool_gap + lid_boss_diameter / 2', '4本目の底蓋固定柱（+Xの壁ぎわ）の中心のY位置（派生）。+X-Yの角は基板ネジの真下なので、そこから+Yへずらす。M006/M007と揃える。', False),
    ('lid_boss_short_gap', '3 mm', '4本目の底蓋固定柱の上端と基板の下面のすき間。基板裏のリード（約2 mm）より大きくする。', False),
    ('lid_boss_short_height', 'battery_zone_height - lid_boss_short_gap', '4本目の底蓋固定柱の高さ（派生）。基板の下で止める。', False),
    # USB-C
    ('usb_y_on_pcb', '27 mm', 'J3（USB4105）の中心の基板上のY座標（board_planned.json）。', False),
    ('usb_center_above_pcb', '1.6 mm', 'USB-Cの口の中心の、基板上面からの高さ（USB4105の高さ約3.2 mmの半分）。', False),
    ('usb_opening_width', '13 mm', 'USB-Cの開口の幅（Y）。プラグの根元（約12×6.5 mm）が入る大きさ。', False),
    ('usb_opening_height', '7.5 mm', 'USB-Cの開口の高さ（Z）。', False),
    ('usb_opening_radius', '2 mm', 'USB-Cの開口の角の丸み。', False),
    # 正面のボタン（壁を切った板ばね）
    ('button_pitch', '22 mm', '2つのボタンの中心の間隔（Y）。M006/M007と揃える。', True),
    ('button_center_height', '10 mm', 'ボタンの押し出し（突起）の中心の高さ（台座の下面＝底蓋の上面から）。M006/M007の基板片の置き方の基準。', True),
    ('button_tab_width', '12 mm', '押す板（板ばね）の幅。', False),
    ('button_tab_below', '5 mm', '押す板の下端の、ボタン中心からの距離（下端が自由端）。', False),
    ('button_tab_above', '11 mm', '押す板の上端（つけ根）の、ボタン中心からの距離。つけ根は基板の下面より下にする。', False),
    ('button_slot_width', '0.8 mm', '押す板のまわりのすき間（U字の切り込み）の幅。', False),
    ('button_tab_thickness', '1.2 mm', '押す板の厚さ。内側から薄くして押す力を軽くする。', False),
    ('button_nub_diameter', '5 mm', '押す板の内側の突起の直径。タクトスイッチの軸（φ3.5程度）より大きくし、位置ずれを許す。', False),
    ('button_nub_reach', '1.5 mm', '突起の先端の、内壁の面からの出っ張り。M006/M007と揃える。', False),
]


def build():
    app = adsk.core.Application.get()
    doc, comp = c.new_part('M005_角型台座')
    des = comp.parentDesign
    for n, e, cm, fav in PARAMS:
        P(comp, n, e, cm, fav=fav)

    # 1. 外形（下面 z=0 から base_height）
    s = c.sketch(comp, '台座外形')
    X.rounded_rect(s, 'base_outer_length', 'base_outer_width', 'base_corner_radius')
    body_feat = X.extrude(comp, s.profiles.item(0), 'base_height', NEWB, '台座_押し出し')
    body = body_feat.bodies.item(0); body.name = '角型台座本体'

    # 2. 内部空洞（下から上の板の下面まで）
    s = c.sketch(comp, '内部空洞')
    X.rounded_rect(s, 'base_inner_length', 'base_inner_width', 'base_inner_corner_radius')
    X.extrude(comp, s.profiles.item(0), 'plate_bottom_z', CUT, '内部空洞_切り取り')

    # 3. 底蓋を留める柱（全高、角に3本。+X-Y の角は基板と基板ネジがあるので、4本目は壁ぎわにずらした短い柱）
    lx = 'base_inner_length / 2 - lid_boss_inset'; ly = 'base_inner_width / 2 - lid_boss_inset'
    lid_pts = [(f'-({lx})', f'-({ly})'), (f'-({lx})', ly), (lx, ly)]
    s = c.sketch(comp, '底蓋固定柱'); r = X.Reg()
    for x, y in lid_pts:
        X.circle(s, r, x, y, 'lid_boss_diameter')
    X.extrude(comp, X.profiles(s), 'plate_bottom_z', JOIN, '底蓋固定柱_押し出し')
    # 4本目（+Xの壁ぎわ、基板ネジを避けた位置。基板の下で止める短い柱）。既存モデルでは履歴の末尾にある
    lid_pts.append((lx, 'lid_boss_side_y'))
    s = c.sketch(comp, '底蓋固定柱_基板下'); r = X.Reg()
    X.circle(s, r, lx, 'lid_boss_side_y', 'lid_boss_diameter')
    X.extrude(comp, X.profiles(s), 'lid_boss_short_height', JOIN, '底蓋固定柱_基板下_押し出し')

    # 4. 基板を留める柱（上の板の下面から基板の上面まで）
    bx0 = 'pcb_x0 + pcb_hole_inset'; bx1 = 'pcb_x0 + pcb_length - pcb_hole_inset'
    by0 = 'pcb_y0 + pcb_hole_inset'; by1 = 'pcb_y0 + pcb_width - pcb_hole_inset'
    pcb_pts = [(bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)]
    s = c.sketch(comp, '基板固定柱', 'pcb_top_z'); r = X.Reg()
    for x, y in pcb_pts:
        X.circle(s, r, x, y, 'pcb_boss_diameter')
    X.extrude(comp, X.profiles(s), 'component_clearance', JOIN, '基板固定柱_押し出し')

    # 5. 外殻の差し込み溝（上面から）
    s = c.sketch(comp, '外殻差し込み溝', 'base_height')
    c.circle(s, '0 mm', '0 mm', 'shell_groove_outer_diameter')
    c.circle(s, '0 mm', '0 mm', 'shell_groove_inner_diameter')
    ring = [s.profiles.item(i) for i in range(s.profiles.count) if s.profiles.item(i).profileLoops.count == 2][0]
    X.extrude(comp, ring, 'shell_socket_depth', CUT, '外殻差し込み溝_切り取り', direction=NEG)

    # 6. USB-C 開口（+X の外面から）
    s = c.sketch(comp, 'USB開口', 'base_outer_length / 2', base_plane=comp.yZConstructionPlane, force_offset=True)
    m = X.sketch_map(s); r = X.Reg()
    cx, cy = X.to_sketch(m, 'Y', 'pcb_y0 + usb_y_on_pcb', 'Z', 'pcb_top_z + usb_center_above_pcb')
    w, h = ('usb_opening_width', 'usb_opening_height') if m['Y'][0] == 'x' else ('usb_opening_height', 'usb_opening_width')
    X.rounded_rect(s, w, h, 'usb_opening_radius', cx, cy)
    X.extrude(comp, s.profiles.item(0), 'base_wall + 1 mm', CUT, 'USB開口_切り取り', direction=NEG)

    # 7. ボタンの板ばね（-X の外面に U 字の切り込み）
    s = c.sketch(comp, 'ボタン板ばね切り込み', '-(base_outer_length / 2)', base_plane=comp.yZConstructionPlane, force_offset=True)
    m = X.sketch_map(s); r = X.Reg()
    for sign in ('+', '-'):
        yc = f'( {sign}button_pitch / 2 )'
        zt = 'button_center_height + button_tab_above'
        zb = 'button_center_height - button_tab_below'
        zbs = f'{zb} - button_slot_width'
        hw = 'button_tab_width / 2'; hs = f'button_tab_width / 2 + button_slot_width'
        pts = [(f'{yc} - ({hs})', zt), (f'{yc} - ({hw})', zt), (f'{yc} - ({hw})', zb), (f'{yc} + ({hw})', zb),
               (f'{yc} + ({hw})', zt), (f'{yc} + ({hs})', zt), (f'{yc} + ({hs})', zbs), (f'{yc} - ({hs})', zbs)]
        X.poly(s, [X.to_sketch(m, 'Y', y, 'Z', z) for y, z in pts], r)
    if not s.isFullyConstrained: raise RuntimeError('U字の切り込みが完全拘束ではありません')
    X.extrude(comp, X.profiles(s), 'base_wall + 1 mm', CUT, 'ボタン板ばね切り込み_切り取り', direction=POS)

    # 8. 板ばねを内側から薄くする
    s = c.sketch(comp, 'ボタン板ばね薄肉', '-(base_inner_length / 2)', base_plane=comp.yZConstructionPlane, force_offset=True)
    m = X.sketch_map(s); r = X.Reg()
    for sign in ('+', '-'):
        yc = f'( {sign}button_pitch / 2 )'
        zt = 'button_center_height + button_tab_above'; zb = 'button_center_height - button_tab_below'
        hw = 'button_tab_width / 2'
        pts = [(f'{yc} - ({hw})', zb), (f'{yc} + ({hw})', zb), (f'{yc} + ({hw})', zt), (f'{yc} - ({hw})', zt)]
        X.poly(s, [X.to_sketch(m, 'Y', y, 'Z', z) for y, z in pts], r)
    if not s.isFullyConstrained: raise RuntimeError('薄肉のスケッチが完全拘束ではありません')
    X.extrude(comp, X.profiles(s), 'base_wall - button_tab_thickness', CUT, 'ボタン板ばね薄肉_切り取り', direction=NEG)

    # 9. 押し出しの突起（板ばねの内面から内側へ）
    s = c.sketch(comp, 'ボタン突起', '-(base_outer_length / 2) + button_tab_thickness', base_plane=comp.yZConstructionPlane, force_offset=True)
    m = X.sketch_map(s); r = X.Reg()
    for sign in ('+', '-'):
        sx, sy = X.to_sketch(m, 'Y', f'( {sign}button_pitch / 2 )', 'Z', 'button_center_height')
        X.circle(s, r, sx, sy, 'button_nub_diameter')
    X.extrude(comp, X.profiles(s), 'base_wall - button_tab_thickness + button_nub_reach', JOIN, 'ボタン突起_押し出し', direction=POS)

    # 9b. 押す板の外面の目印の突起は、既存モデルでは add_button_mark.py で履歴の末尾に追加した
    #     （button_mark_diameter / button_mark_height / button_mark_fillet）。新規生成後に同じスクリプトを実行する。

    # 10. 穴（穴フィーチャー）
    native_hole(comp, name='配線穴', diameter='wire_hole_diameter', z='base_height')
    names = ['底蓋固定_正面右', '底蓋固定_正面左', '底蓋固定_背面左', '底蓋固定_背面右']
    for (x, y), n in zip(lid_pts, names):
        native_hole(comp, name=n + 'インサート下穴', diameter='insert_pilot_diameter', x=x, y=y, z='0 mm',
                    depth='insert_hole_depth', reverse=True)
    names = ['基板固定_正面右', '基板固定_背面右', '基板固定_正面左', '基板固定_背面左']
    for (x, y), n in zip(pcb_pts, names):
        native_hole(comp, name=n + 'インサート下穴', diameter='insert_pilot_diameter', x=x, y=y, z='pcb_top_z',
                    depth='insert_hole_depth', reverse=True)

    X.hide_sketches(comp)
    info = {
        'part': 'M005_角型台座', 'material': '未指定（PLA/PETGを想定。ボタンの板ばねは材料で押す力が変わる）',
        'print_orientation': '上下を逆にして上面（外殻の溝の面）をベッドに置く。柱・壁・板ばねは上の板から積み上がる。',
        'support': 'USB開口の天井（逆さ置きで約13 mmの橋渡し）、板ばね下端の切り込み（約14 mmの橋渡し、0.8 mm）、突起の下側（張り出し2.3 mm）はサポートなしを想定。スライサー・実造形は未確認。',
        'mates': {'M001_ツリー外殻': '上面の環状溝に差し込む', 'E001基板': '4本の柱にM3インサートとM3×6で下から留める（部品面が上）',
                  'M006/M007底蓋': '4本の柱にM3インサート、底蓋の下からM3×6。3本は角の全高の柱、+X-Yの1本は基板ネジを避けて+Xの壁ぎわ（Y=lid_boss_side_y）の短い柱'},
        'inserts': 'M3ヒートインサート 下穴φ4.0×6 は試作値。使うインサートの推奨値に置き換える。',
        'buttons': '正面（-X）の壁に板ばね2枚。内側の突起でタクトスイッチを押す。スイッチの基板片は底蓋の溝に立てる。',
        'unconfirmed': ['電解コンデンサ・XHプラグの実高さ', 'USB-Cプラグの根元の大きさ', '板ばねの押す力', 'インサート下穴'],
    }
    comp.attributes.add('xmas', 'design_info', json.dumps(info, ensure_ascii=False))
    return doc, comp


def main():
    doc, comp = build()
    print(json.dumps(c.inspect_component(comp), ensure_ascii=False))
