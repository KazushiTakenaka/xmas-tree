# -*- coding: utf-8 -*-
"""底蓋のボタン基板片レールを「2枚用（4本）」から「1枚に2つのボタン（外側の2本）」に変える。

アクティブな M006/M007 の 02_基板片レール から、2つのボタンの間にある内側の2本を消す。
外側の2本の溝に、1枚のユニバーサル基板の両端を差し込む。Fusion 内部で実行。
"""
import json
import adsk.core, adsk.fusion

DESC = {
    'perfboard_width_max': '外側の溝の底から、そのボタンの中心までの距離の2倍。入る基板の最大の長さ（Y）は button_pitch + perfboard_width_max（初期40 mm）。',
    'perfboard_opening_width': '外側の溝の手前・奥の縁の、内側の端からそのボタンの中心までの距離の2倍。縁の内側の端の間隔は button_pitch + perfboard_opening_width（初期32 mm）。スイッチ（6×6）と裏のはんだはこの間に置き、基板はこれより4 mm以上長く切る。',
}


def main():
    app = adsk.core.Application.get()
    des = adsk.fusion.Design.cast(app.activeProduct)
    comp = des.rootComponent
    assert app.activeDocument.name in ('M006_底蓋_9V電池', 'M007_底蓋_単4電池4本')
    s = [k for k in comp.sketches if k.name == '02_基板片レール'][0]
    feat = comp.features.extrudeFeatures.itemByName('基板片レール_押し出し')
    lim = 1.0  # cm。内側の2本は |Y| <= 6 mm、外側の2本は |Y| >= 16 mm
    inner = lambda p: abs(p.geometry.y) < lim
    lines = [l for l in s.sketchCurves.sketchLines if inner(l.startSketchPoint) and inner(l.endSketchPoint)]
    if not lines:
        raise RuntimeError('内側のレールが見つかりません（変更済み？）')
    pts = [p for p in s.sketchPoints if inner(p) and p != s.originPoint and not p.geometry.isEqualTo(adsk.core.Point3D.create(0, 0, 0))]
    for l in lines: l.deleteMe()
    for p in pts:
        if p.isValid: p.deleteMe()
    if not s.isFullyConstrained:
        raise RuntimeError('レールのスケッチが完全拘束ではありません')
    # 押し出しの輪郭を、残った2本に付け直す
    tl = des.timeline
    feat.timelineObject.rollTo(True)
    col = adsk.core.ObjectCollection.create()
    for i in range(s.profiles.count): col.add(s.profiles.item(i))
    feat.profile = col
    tl.moveToEnd()
    for n, d in DESC.items():
        des.userParameters.itemByName(n).comment = d
    a = comp.attributes.itemByName('xmas', 'design_info')
    info = json.loads(a.value)
    info['buttons'] = ('2つのタクトスイッチ（中心の間隔 button_pitch）を1枚のユニバーサル基板（厚さ1.6 mm、長さ36～40 mm）に載せ、'
                       'スイッチを壁側に向けて外側の2本の溝に両端を差し込んで立てる。スイッチの中心は基板の下端から button_center_height（M005、10 mm）。')
    a.value = json.dumps(info, ensure_ascii=False)
    bad = [tl.item(i).name for i in range(tl.count) if tl.item(i).healthState != 0]
    print(app.activeDocument.name, 'profiles', s.profiles.count, 'fully', s.isFullyConstrained, 'unhealthy', bad,
          'bodies', comp.bRepBodies.count, 'vol', round(comp.bRepBodies.item(0).volume * 1000, 1))
