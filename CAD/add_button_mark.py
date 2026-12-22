# -*- coding: utf-8 -*-
"""M005_角型台座 の正面（-X）のボタンの板ばねの外面に、ボタンと分かる丸い突起を付ける。

Fusion 内部で実行し、既存の履歴の末尾に追加する。押す位置（button_center_height）に合わせる。
"""
import json
import adsk.core, adsk.fusion
import xmas_base_common as X
from xmas_base_common import c, P, JOIN, NEG


def main():
    app = adsk.core.Application.get()
    des = adsk.fusion.Design.cast(app.activeProduct)
    comp = des.rootComponent
    assert app.activeDocument.name.startswith('M005_角型台座')
    if des.userParameters.itemByName('button_mark_diameter'):
        raise RuntimeError('すでに追加済み')
    P(comp, 'button_mark_diameter', '6 mm', '押す板の外面の目印の突起の直径。指で触ってボタンと分かる大きさ。押す板の幅（button_tab_width）より小さくする。')
    P(comp, 'button_mark_height', '1 mm', '目印の突起の外面からの高さ。')
    P(comp, 'button_mark_fillet', '0.5 mm', '目印の突起の先端の角の丸み。button_mark_height 以下にする。')

    s = c.sketch(comp, 'ボタン目印突起', '-(base_outer_length / 2)', base_plane=comp.yZConstructionPlane, force_offset=True)
    m = X.sketch_map(s); r = X.Reg()
    for sign in ('+', '-'):
        sx, sy = X.to_sketch(m, 'Y', f'( {sign}button_pitch / 2 )', 'Z', 'button_center_height')
        X.circle(s, r, sx, sy, 'button_mark_diameter')
    ext = X.extrude(comp, X.profiles(s), 'button_mark_height', JOIN, 'ボタン目印突起_押し出し', direction=NEG)

    # 先端の円周の稜線（-X 側の端面の輪郭）を丸める
    edges = adsk.core.ObjectCollection.create()
    for f in ext.endFaces:
        for e in f.edges:
            edges.add(e)
    fi = comp.features.filletFeatures.createInput()
    fi.edgeSetInputs.addConstantRadiusEdgeSet(edges, adsk.core.ValueInput.createByString('button_mark_fillet'), True)
    fil = comp.features.filletFeatures.add(fi); fil.name = 'ボタン目印突起_丸め'
    s.isVisible = False

    a = comp.attributes.itemByName('xmas', 'design_info')
    info = json.loads(a.value)
    info['buttons'] += ' 外面の押す位置に目印の突起（φbutton_mark_diameter、高さbutton_mark_height）。'
    a.value = json.dumps(info, ensure_ascii=False)

    print(json.dumps({'sketch_fully_constrained': s.isFullyConstrained, 'end_edges': edges.count,
                      'bodies': comp.bRepBodies.count,
                      'warnings': [(des.timeline.item(i).name, des.timeline.item(i).errorOrWarningMessage)
                                   for i in range(des.timeline.count)
                                   if des.timeline.item(i).healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState]},
                     ensure_ascii=False))
