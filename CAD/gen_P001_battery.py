# -*- coding: utf-8 -*-
"""P001_9V電池（仮・簡略形状）を空の新規デザインに生成する（Fusion 内部で実行）。

006P（IEC 6LR61）の規格の最大寸法からの簡略形状。メーカーの正式データではない。
原点＝端子と反対の端面の下面中心。長さ方向 +Y（端子が +Y）、厚さ方向 +Z、幅方向 X。
"""
import json
import adsk.core, adsk.fusion
import xmas_base_common as X
from xmas_base_common import c, P, JOIN, NEWB, POS

PARAMS = [
    ('battery_length', '48.5 mm', '全長（端子を含む）。IEC 6LR61 の最大値。M006の battery_length と揃える。', True),
    ('battery_terminal_height', '2.1 mm', '端子が本体の端面から出る高さ（概略値）。', False),
    ('battery_body_length', 'battery_length - battery_terminal_height', '本体の長さ（派生）。', False),
    ('battery_width', '26.5 mm', '幅。IEC 6LR61 の最大値。', True),
    ('battery_height', '17.5 mm', '厚さ。IEC 6LR61 の最大値。', True),
    ('battery_corner_radius', '2 mm', '長手方向の角の丸み（概略値）。', False),
    ('battery_terminal_pitch', '12.7 mm', '＋端子と－端子の中心の間隔。', False),
    ('battery_terminal_pos_diameter', '5.7 mm', '＋端子（丸い凸）の直径（概略値）。', False),
    ('battery_terminal_neg_diameter', '8 mm', '－端子（六角の受け）を円で表した直径（概略値）。', False),
]


def build():
    doc, comp = c.new_part('P001_9V電池')
    for n, e, cm, fav in PARAMS:
        P(comp, n, e, cm, fav=fav)
    # 本体：XZ 平面に断面（角丸長方形）を描き +Y へ押し出す
    s = c.sketch(comp, '本体断面', base_plane=comp.xZConstructionPlane)
    m = X.sketch_map(s)
    cx, cy = X.to_sketch(m, 'X', '0 mm', 'Z', 'battery_height / 2')
    w, h = ('battery_width', 'battery_height') if m['X'][0] == 'x' else ('battery_height', 'battery_width')
    X.rounded_rect(s, w, h, 'battery_corner_radius', cx, cy)
    i = comp.features.extrudeFeatures.createInput(s.profiles.item(0), NEWB)
    ext = adsk.fusion.DistanceExtentDefinition.create(c.value('battery_body_length'))
    # XZ 平面の法線は Fusion では -Y のことがあるので、向きは結果で確かめて合わせる
    i.setOneSideExtent(ext, POS)
    f = comp.features.extrudeFeatures.add(i); f.name = '本体_押し出し'
    if f.bodies.item(0).boundingBox.maxPoint.y < 0.1:
        f.deleteMe()
        i = comp.features.extrudeFeatures.createInput(s.profiles.item(0), NEWB)
        i.setOneSideExtent(ext, adsk.fusion.ExtentDirections.NegativeExtentDirection)
        f = comp.features.extrudeFeatures.add(i); f.name = '本体_押し出し'
    f.bodies.item(0).name = '9V電池'
    # 端子：本体の端面（y = battery_body_length）に円を2つ
    s = c.sketch(comp, '端子', 'battery_body_length', base_plane=comp.xZConstructionPlane, force_offset=True)
    m = X.sketch_map(s); r = X.Reg()
    for xs, d in (('battery_terminal_pitch / 2', 'battery_terminal_pos_diameter'),
                  ('-battery_terminal_pitch / 2', 'battery_terminal_neg_diameter')):
        sx, sy = X.to_sketch(m, 'X', xs, 'Z', 'battery_height / 2')
        X.circle(s, r, sx, sy, d)
    dirn = POS if m.get('Y', ('', 1))[1] > 0 else adsk.fusion.ExtentDirections.NegativeExtentDirection
    # 平面の法線が +Y なら POS
    pl = s.referencePlane
    nrm = adsk.fusion.ConstructionPlane.cast(pl).geometry.normal if adsk.fusion.ConstructionPlane.cast(pl) else None
    dirn = POS if (nrm is None or nrm.y > 0) else adsk.fusion.ExtentDirections.NegativeExtentDirection
    X.extrude(comp, X.profiles(s), 'battery_terminal_height', JOIN, '端子_押し出し', direction=dirn)
    X.hide_sketches(comp)
    comp.attributes.add('xmas', 'design_info', json.dumps({
        'part': 'P001_9V電池', 'kind': '購入品の仮の簡略形状（006P / IEC 6LR61 の最大寸法）。メーカーの正式データではない。',
        'origin': '端子と反対の端面の下面中心。端子が +Y。',
        'use': 'AS001 で M006_底蓋_9V電池 の位置決めリブの間に置く。'}, ensure_ascii=False))
    return doc, comp


def main():
    doc, comp = build()
    bb = comp.bRepBodies.item(0).boundingBox
    print(json.dumps(c.inspect_component(comp), ensure_ascii=False))
    print('bb mm', [round(v * 10, 2) for v in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z, bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)])
