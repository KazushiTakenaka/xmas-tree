# -*- coding: utf-8 -*-
"""底蓋の固定ネジを3本→4本にする（Fusion 内部で実行。既存の履歴の末尾に追加する）。

+X-Y の角は基板（E003）の取付ネジ（基板座標で(58,4)、台座座標で(30.5,-25)）の真下にあり、
全高の柱を立てると基板にぶつかり、基板ネジも締められない。そこで 4 本目は
+X の内壁ぎわ、基板ネジの頭から lid_boss_tool_gap 離した位置に、基板の下で止まる短い柱にする。
  m005(): M005_角型台座 に短い柱とインサート下穴を追加
  lid():  アクティブな M006/M007 底蓋に 4 本目のボルト穴を追加（M007 はリブを柱の横で切り欠く）
  as001(): AS001 に 4 本目のボルトを挿入して底蓋に固定
"""
import json
import adsk.core, adsk.fusion
import xmas_base_common as X
from xmas_base_common import c, P, JOIN, CUT, POS, native_hole

LX = 'base_inner_length / 2 - lid_boss_inset'


def _active():
    app = adsk.core.Application.get()
    des = adsk.fusion.Design.cast(app.activeProduct)
    return app, des, des.rootComponent


def _info(comp, key, value):
    a = comp.attributes.itemByName('xmas', 'design_info')
    info = json.loads(a.value)
    info.update(value) if key is None else info.__setitem__(key, value)
    a.value = json.dumps(info, ensure_ascii=False)


def m005():
    app, des, comp = _active()
    assert app.activeDocument.name == 'M005_角型台座'
    if des.userParameters.itemByName('lid_boss_side_y'):
        raise RuntimeError('すでに追加済み')
    P(comp, 'pcb_screw_head_diameter', '5.5 mm', '基板を留めるM3×6（ISO 4762）の頭の径。4本目の底蓋固定柱をこの頭の真下から外すための値。')
    P(comp, 'lid_boss_tool_gap', '1 mm', '基板ネジの頭と4本目の底蓋固定柱のすき間（上から見た距離）。基板ネジを下から締める工具の通り道。')
    P(comp, 'lid_boss_side_y',
      'pcb_y0 + pcb_hole_inset + pcb_screw_head_diameter / 2 + lid_boss_tool_gap + lid_boss_diameter / 2',
      '4本目の底蓋固定柱（+Xの壁ぎわ）の中心のY位置（派生）。+X-Yの角は基板ネジの真下なので、そこから+Yへずらす。M006/M007と揃える。')
    P(comp, 'lid_boss_short_gap', '3 mm', '4本目の底蓋固定柱の上端と基板の下面のすき間。基板裏のリード（約2 mm）より大きくする。')
    P(comp, 'lid_boss_short_height', 'battery_zone_height - lid_boss_short_gap', '4本目の底蓋固定柱の高さ（派生）。基板の下で止める。')

    s = c.sketch(comp, '底蓋固定柱_基板下'); r = X.Reg()
    X.circle(s, r, LX, 'lid_boss_side_y', 'lid_boss_diameter')
    if not s.isFullyConstrained: raise RuntimeError('柱のスケッチが完全拘束ではありません')
    X.extrude(comp, X.profiles(s), 'lid_boss_short_height', JOIN, '底蓋固定柱_基板下_押し出し')
    native_hole(comp, name='底蓋固定_背面右インサート下穴', diameter='insert_pilot_diameter', x=LX, y='lid_boss_side_y',
                z='0 mm', depth='insert_hole_depth', reverse=True)
    X.hide_sketches(comp)
    _info(comp, None, {'mates': {
        'M001_ツリー外殻': '上面の環状溝に差し込む', 'E001基板': '4本の柱にM3インサートとM3×6で下から留める（部品面が上）',
        'M006/M007底蓋': '4本の柱にM3インサート、底蓋の下からM3×6。3本は角の全高の柱、+X-Yの1本は基板ネジを避けて+Xの壁ぎわ（Y=lid_boss_side_y）の短い柱'}})
    print(json.dumps(c.inspect_component(comp), ensure_ascii=False))


def lid():
    app, des, comp = _active()
    name = app.activeDocument.name
    assert name in ('M006_底蓋_9V電池', 'M007_底蓋_単4電池4本')
    if des.userParameters.itemByName('lid_boss_side_y'):
        raise RuntimeError('すでに追加済み')
    P(comp, 'lid_boss_side_y', '-17.75 mm', 'M005の4本目の底蓋固定柱（+Xの壁ぎわ、基板ネジを避けた位置）の中心のY位置と揃える。')
    if name.startswith('M007'):
        P(comp, 'lid_boss_diameter', '7 mm', 'M005の底蓋固定柱の直径と揃える。リブの切り欠きに使う。')
        P(comp, 'lid_boss_rib_clearance', '1 mm', 'M005の4本目の底蓋固定柱と、電池位置決めリブの切り欠きの端のすき間。')
        # +X のリブの外面は柱から0.15 mmしか離れないので、柱の横だけリブを切り欠く
        s = c.sketch(comp, '電池リブ切り欠き_底蓋固定柱'); r = X.Reg()
        xi = 'battery_center_x + battery_width / 2 + battery_clearance'
        xo = 'battery_center_x + battery_width / 2 + battery_clearance + battery_guide_thickness'
        h = 'lid_boss_diameter / 2 + lid_boss_rib_clearance'
        X.poly(s, [(xi, f'lid_boss_side_y - ({h})'), (xo, f'lid_boss_side_y - ({h})'),
                   (xo, f'lid_boss_side_y + {h}'), (xi, f'lid_boss_side_y + {h}')], r)
        if not s.isFullyConstrained: raise RuntimeError('切り欠きのスケッチが完全拘束ではありません')
        X.extrude(comp, X.profiles(s), 'battery_guide_height', CUT, '電池リブ切り欠き_切り取り')
    native_hole(comp, name='ボルト穴_背面右', diameter='screw_hole_diameter', x=LX, y='lid_boss_side_y', z='-lid_thickness',
                kind='counterbore', recess_diameter='screw_counterbore_diameter',
                recess_depth='screw_counterbore_depth', reverse=True)
    X.hide_sketches(comp)
    _info(comp, 'mates', {'M005_角型台座': '下面に当て、M3×6（ISO 4762）4本で台座のインサートへ留める'})
    print(json.dumps(c.inspect_component(comp), ensure_ascii=False))


def as001():
    app, des, root = _active()
    assert app.activeDocument.name.startswith('AS001_クリスマスツリー')
    if root.asBuiltJoints.itemByName('ボルト4_底蓋_座ぐり固定'):
        raise RuntimeError('すでに追加済み')
    base = [o for o in root.occurrences if o.name.startswith('M005_角型台座')][0]
    lid = [o for o in root.occurrences if o.name.startswith('M006_底蓋')][0]
    bolts = sorted([o for o in root.occurrences if o.name.startswith('六角穴付ボルト_ISO4762_M3x6')], key=lambda o: o.name)
    ref = bolts[2]  # (lx, ly) の底蓋ボルト。向き・高さを流用する
    bp = base.component.parentDesign.userParameters
    x = bp.itemByName('base_inner_length').value / 2 - bp.itemByName('lid_boss_inset').value
    y = bp.itemByName('lid_boss_side_y').value
    t = ref.transform2.copy(); tr = t.translation
    t.translation = adsk.core.Vector3D.create(x, y, tr.z)
    o = root.occurrences.addByInsert(ref.documentReference.dataFile, t, True)
    i = root.asBuiltJoints.createInput(o, lid, None)
    i.setAsRigidJointMotion()
    j = root.asBuiltJoints.add(i); j.name = 'ボルト4_底蓋_座ぐり固定'
    print(o.name, [round(v * 10, 2) for v in o.transform2.translation.asArray()], j.name)
