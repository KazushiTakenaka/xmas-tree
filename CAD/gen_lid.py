# -*- coding: utf-8 -*-
"""M006_底蓋_9V電池 / M007_底蓋_単4電池4本 を空の新規デザインに生成する（Fusion 内部で実行）。

座標は M005_角型台座 と同じ（原点＝台座の下面中心＝底蓋の上面）。底蓋は z = -lid_thickness ～ 0。
上面に、ボタンのユニバーサル基板片を立てる溝（レール）と、電池の位置決めリブを付ける。
"""
import json
import adsk.core, adsk.fusion
import xmas_base_common as X
from xmas_base_common import c, P, JOIN, CUT, NEWB, POS, NEG, native_hole

COMMON = [
    ('base_inner_length', '70 mm', 'M005の内側のX方向の長さと揃える。', False),
    ('base_inner_width', '60 mm', 'M005の内側のY方向の長さと揃える。', False),
    ('base_wall', '2 mm', 'M005の壁厚と揃える。', False),
    ('base_corner_radius', '4 mm', 'M005の外形の角の丸みと揃える。', False),
    ('base_outer_length', 'base_inner_length + 2 * base_wall', '外形のX方向（派生）。M005と同じ。', False),
    ('base_outer_width', 'base_inner_width + 2 * base_wall', '外形のY方向（派生）。M005と同じ。', False),
    ('lid_thickness', '3 mm', '底蓋の厚さ。', False),
    ('lid_boss_inset', '3.25 mm', 'M005の底蓋固定柱の中心の、内壁からの距離と揃える。', False),
    ('lid_boss_side_y', '-17.75 mm', 'M005の4本目の底蓋固定柱（+Xの壁ぎわ、基板ネジを避けた位置）の中心のY位置と揃える。', False),
    ('screw_nominal_diameter', '3 mm', 'M3ボルトの呼び径。', False),
    ('screw_clearance', '0.4 mm', 'ボルト通し穴の直径の設計すき間。', False),
    ('screw_compensation', '0 mm', 'ボルト通し穴の直径の製造補正。正で拡大。初期0。', False),
    ('screw_hole_diameter', 'screw_nominal_diameter + screw_clearance + screw_compensation', 'ボルト通し穴の径（派生）。', False),
    ('screw_head_diameter', '5.5 mm', 'ISO 4762 M3の頭の径（基準値）。', False),
    ('screw_head_clearance', '0.5 mm', '座ぐり径の設計すき間。', False),
    ('screw_counterbore_diameter', 'screw_head_diameter + screw_head_clearance', '座ぐり径（派生）。', False),
    ('screw_counterbore_depth', '2 mm', '座ぐり深さ。頭（高さ3 mm）は1 mm出るので、それより高いゴム足を貼る。', False),
    # ボタンの基板片
    ('button_pitch', '22 mm', '2つのボタンの中心の間隔（Y）。M005と揃える。', True),
    ('button_nub_reach', '1.5 mm', 'M005の突起の先端の、内壁の面からの出っ張りと揃える。', False),
    ('button_switch_height', '5 mm', 'タクトスイッチの全高（基板面から軸の先端まで）。6×6 mmの高さ5 mm品を想定。別の高さを使うときはここを変える。', True),
    ('button_nub_gap', '0.3 mm', 'M005の突起とスイッチの軸の先端のすき間。小さいほど押す量が少ない。', False),
    ('button_board_face', 'button_switch_height + button_nub_reach + button_nub_gap', '内壁の面から、基板片のスイッチ側の面までの距離（派生）。', False),
    ('perfboard_thickness', '1.6 mm', 'ユニバーサル基板の厚さ。', False),
    ('perfboard_slot_clearance', '0.4 mm', '溝幅の設計すき間（合計）。公差ではない。', False),
    ('perfboard_slot_compensation', '0 mm', '溝幅の製造補正。正で広がる。初期0。', True),
    ('perfboard_slot_width', 'perfboard_thickness + perfboard_slot_clearance + perfboard_slot_compensation', '基板片を差す溝の幅（派生）。', False),
    ('perfboard_width_max', '18 mm', '外側の溝の底から、そのボタンの中心までの距離の2倍。入る基板の最大の長さ（Y）は button_pitch + perfboard_width_max（初期40 mm）。', False),
    ('perfboard_opening_width', '10 mm', '外側の溝の手前・奥の縁の、内側の端からそのボタンの中心までの距離の2倍。縁の内側の端の間隔は button_pitch + perfboard_opening_width（初期32 mm）。スイッチ（6×6）と裏のはんだはこの間に置き、基板はこれより4 mm以上長く切る。', False),
    ('rail_front', '2 mm', '溝の手前（壁側）の縁の厚さ。', False),
    ('rail_back', '2 mm', '溝の奥の縁の厚さ。', False),
    ('rail_side', '1.5 mm', '溝の底の外側の厚さ。', False),
    ('rail_height', '14 mm', 'レールの高さ。M005の基板の裏（底蓋の上面から22 mm）に当たらない高さにする。', False),
    # 電池
    ('battery_end_gap', '0.5 mm', '電池の-Y端と内壁のすき間。-Y側は壁で止める。', False),
    ('battery_clearance', '0.5 mm', '電池とリブの片側のすき間。', False),
    ('battery_guide_thickness', '1.6 mm', '電池の位置決めリブの厚さ。', False),
    ('battery_guide_height', '6 mm', '電池の位置決めリブの高さ。', False),
    ('battery_guide_end_margin', '4 mm', '横のリブを電池の両端から短くする量（電線や指の逃げ）。', False),
]

VARIANTS = {
    '9V': dict(name='M006_底蓋_9V電池', params=[
        ('battery_length', '48.5 mm', '9V電池（006P/6LR61）の長さ（端子を除く、規格の最大値）。Y方向に置き、+Y側に電池スナップ。', True),
        ('battery_width', '26.5 mm', '9V電池の幅（規格の最大値）。X方向。', True),
        ('battery_height', '17.5 mm', '9V電池の厚さ（規格の最大値）。M005のbattery_zone_heightより約4.5 mm低いこと。', False),
        ('battery_center_x', '2 mm', '電池の中心のX位置。-X側は正面のボタン基板片と電線の場所。', False),
    ], end_rib=False),
    'AAA': dict(name='M007_底蓋_単4電池4本', params=[
        ('battery_length', '53 mm', '単4×4本の電池ボックス（横並び）の長さ。仮の値。使う電池ボックスの実寸に置き換える。Y方向。', True),
        ('battery_width', '47 mm', '電池ボックスの幅。仮の値。X方向。', True),
        ('battery_height', '15 mm', '電池ボックスの高さ。仮の値。M005のbattery_zone_heightより約4 mm以上低いこと。', False),
        ('battery_center_x', '2.5 mm', '電池ボックスの中心のX位置。', False),
    ], end_rib=True, boss_notch=True),
}


def build(variant):
    v = VARIANTS[variant]
    doc, comp = c.new_part(v['name'])
    for n, e, cm, fav in COMMON + v['params']:
        P(comp, n, e, cm, fav=fav)
    P(comp, 'battery_y0', '-base_inner_width / 2 + battery_end_gap', '電池の-Y端のY位置（派生）。')

    # 1. 底蓋
    s = c.sketch(comp, '底蓋外形', '-lid_thickness', force_offset=True)
    X.rounded_rect(s, 'base_outer_length', 'base_outer_width', 'base_corner_radius')
    feat = X.extrude(comp, s.profiles.item(0), 'lid_thickness', NEWB, '底蓋_押し出し')
    feat.bodies.item(0).name = '底蓋本体'

    # 2. ボタンの基板を立てる溝（外側のレール2本）
    s = c.sketch(comp, '基板片レール'); r = X.Reg()
    xw = '( -base_inner_length / 2 )'
    xa = f'{xw} + button_board_face - rail_front'
    xb = f'{xw} + button_board_face'
    xc = f'{xw} + button_board_face + perfboard_slot_width'
    xd = f'{xw} + button_board_face + perfboard_slot_width + rail_back'
    o = 'perfboard_opening_width / 2'; mx = 'perfboard_width_max / 2'; ms = 'perfboard_width_max / 2 + rail_side'
    # 2つのボタンは1枚の基板に載せるので、外側の2本だけ（ボタンの間のレールは置かない）
    for yc, sg in (('( button_pitch / 2 )', '+'), ('( -button_pitch / 2 )', '-')):
        if True:
            pts = [(xa, f'{yc} {sg} {o}'), (xb, f'{yc} {sg} {o}'), (xb, f'{yc} {sg} {mx}'), (xc, f'{yc} {sg} {mx}'),
                   (xc, f'{yc} {sg} {o}'), (xd, f'{yc} {sg} {o}'), (xd, f'{yc} {sg} ({ms})'), (xa, f'{yc} {sg} ({ms})')]
            X.poly(s, pts, r)
    if not s.isFullyConstrained: raise RuntimeError('レールのスケッチが完全拘束ではありません')
    X.extrude(comp, X.profiles(s), 'rail_height', JOIN, '基板片レール_押し出し')

    # 3. 電池の位置決めリブ（左右。単4はさらに+Y端）
    s = c.sketch(comp, '電池位置決めリブ'); r = X.Reg()
    xi = 'battery_width / 2 + battery_clearance'; xo = f'battery_width / 2 + battery_clearance + battery_guide_thickness'
    ya = 'battery_y0 + battery_guide_end_margin'; yb = 'battery_y0 + battery_length - battery_guide_end_margin'
    for sg in ('+', '-'):
        x1 = f'battery_center_x {sg} ({xi})'; x2 = f'battery_center_x {sg} ({xo})'
        X.poly(s, [(x1, ya), (x2, ya), (x2, yb), (x1, yb)], r)
    if v['end_rib']:
        y1 = 'battery_y0 + battery_length + battery_clearance'; y2 = f'{y1} + battery_guide_thickness'
        hx = 'battery_width / 2 - battery_guide_end_margin'
        X.poly(s, [(f'battery_center_x - ({hx})', y1), (f'battery_center_x + ({hx})', y1),
                   (f'battery_center_x + ({hx})', y2), (f'battery_center_x - ({hx})', y2)], r)
    if not s.isFullyConstrained: raise RuntimeError('リブのスケッチが完全拘束ではありません')
    X.extrude(comp, X.profiles(s), 'battery_guide_height', JOIN, '電池位置決めリブ_押し出し')
    if v.get('boss_notch'):
        # +Xのリブの外面はM005の4本目の柱から0.15 mmしか離れないので、柱の横だけ切り欠く
        P(comp, 'lid_boss_diameter', '7 mm', 'M005の底蓋固定柱の直径と揃える。リブの切り欠きに使う。')
        P(comp, 'lid_boss_rib_clearance', '1 mm', 'M005の4本目の底蓋固定柱と、電池位置決めリブの切り欠きの端のすき間。')
        s = c.sketch(comp, '電池リブ切り欠き_底蓋固定柱'); r = X.Reg()
        h = 'lid_boss_diameter / 2 + lid_boss_rib_clearance'
        X.poly(s, [(f'battery_center_x + ({xi})', f'lid_boss_side_y - ({h})'), (f'battery_center_x + ({xo})', f'lid_boss_side_y - ({h})'),
                   (f'battery_center_x + ({xo})', f'lid_boss_side_y + {h}'), (f'battery_center_x + ({xi})', f'lid_boss_side_y + {h}')], r)
        X.extrude(comp, X.profiles(s), 'battery_guide_height', CUT, '電池リブ切り欠き_切り取り')

    # 4. 底蓋を留める穴（下から座ぐり）
    lx = 'base_inner_length / 2 - lid_boss_inset'; ly = 'base_inner_width / 2 - lid_boss_inset'
    for (x, y), n in zip([(f'-({lx})', f'-({ly})'), (f'-({lx})', ly), (lx, ly), (lx, 'lid_boss_side_y')], ['正面右', '正面左', '背面左', '背面右']):
        native_hole(comp, name=f'ボルト穴_{n}', diameter='screw_hole_diameter', x=x, y=y, z='-lid_thickness',
                    kind='counterbore', recess_diameter='screw_counterbore_diameter',
                    recess_depth='screw_counterbore_depth', reverse=True)

    X.hide_sketches(comp)
    info = {
        'part': v['name'], 'material': '未指定（PLA/PETGを想定）',
        'print_orientation': '下面（座ぐりのある面）をベッドに置く。レールとリブは上へ積み上がり、サポート不要の形。スライサー・実造形は未確認。',
        'mates': {'M005_角型台座': '下面に当て、M3×6（ISO 4762）4本で台座のインサートへ留める'},
        'buttons': '2つのタクトスイッチ（中心の間隔 button_pitch）を1枚のユニバーサル基板（厚さ1.6 mm、長さ36～40 mm）に載せ、スイッチを壁側に向けて外側の2本の溝に両端を差し込んで立てる。スイッチの中心は基板の下端から button_center_height（M005、10 mm）。',
        'battery': variant,
        'unconfirmed': ['電池ボックスの実寸（単4）' if variant == 'AAA' else '電池スナップの大きさ', 'タクトスイッチの全高', '溝のはめあい'],
    }
    comp.attributes.add('xmas', 'design_info', json.dumps(info, ensure_ascii=False))
    return doc, comp


def main(variant):
    doc, comp = build(variant)
    print(json.dumps(c.inspect_component(comp), ensure_ascii=False))
