# -*- coding: utf-8 -*-
"""締結を M3キャップボルト＋ヒートインサート から なべ頭タッピングねじ 呼び3（ST2.9相当）×8 に変える。

Fusion 内部で実行。既存の穴フィーチャーの式と名前を変え、履歴は保つ。
  m005(): M005_角型台座 の柱の下穴（底蓋4本・基板4本）をタッピングねじ用にする
  lid():  アクティブな M006/M007 の座ぐりを、なべ頭に合わせる
寸法の仮の出典: ISO 7049 ST2.9（頭の径 dk 5.6 mm、頭の高さ k 2.4 mm）。採用したカタログ品で確認する。
"""
import json
import adsk.core, adsk.fusion
import xmas_base_common as X
from xmas_base_common import P


def _active(names):
    app = adsk.core.Application.get()
    des = adsk.fusion.Design.cast(app.activeProduct)
    assert app.activeDocument.name in names, app.activeDocument.name
    return app, des, des.rootComponent


def _set(des, name, expr, comment=None):
    p = des.userParameters.itemByName(name)
    p.expression = expr
    if comment: p.comment = comment


def _rename(comp, old, new):
    for s in comp.sketches:
        if old in s.name: s.name = s.name.replace(old, new)
    for pl in comp.constructionPlanes:
        if old in pl.name: pl.name = pl.name.replace(old, new)
    for h in comp.features.holeFeatures:
        if old in h.name: h.name = h.name.replace(old, new)


def m005():
    app, des, comp = _active(('M005_角型台座',))
    if des.userParameters.itemByName('tapping_pilot_diameter'):
        raise RuntimeError('すでに変更済み')
    P(comp, 'screw_length', '8 mm', 'なべ頭タッピングねじの呼び長さ（頭の下から先端）。呼び3（ST2.9相当）×8。底蓋・基板とも同じねじ。', fav=True)
    P(comp, 'tapping_pilot_diameter', '2.5 mm', 'タッピングねじ呼び3（ST2.9相当）の下穴径。PLA/PETGでの試作値。締めにくい・割れるときは大きく、緩いときは小さくする。', fav=True)
    P(comp, 'pilot_depth_margin', '2 mm', 'ねじの先端より下穴を深くする量（切り粉の逃げ）。')
    P(comp, 'lid_screw_engagement', 'screw_length - ( 3 mm - 2 mm )', '底蓋のねじが柱にねじ込まれる長さ（派生）。底蓋の厚さ3 mmから座ぐり深さ2 mmを引いた残り1 mmを貫く。M006/M007の lid_thickness・screw_counterbore_depth と揃える。')
    P(comp, 'lid_pilot_depth', 'lid_screw_engagement + pilot_depth_margin', '底蓋を留める柱の下穴の深さ（派生）。')
    P(comp, 'pcb_pilot_depth', 'screw_length - pcb_thickness + pilot_depth_margin', '基板を留める柱の下穴の深さ（派生）。ねじは基板を貫いてから柱に入る。')
    _set(des, 'pcb_screw_head_diameter', '5.6 mm',
         '基板を留めるなべ頭タッピングねじの頭の径（ISO 7049 ST2.9の最大値、仮）。4本目の底蓋固定柱をこの頭の真下から外すための値。')
    for h in comp.features.holeFeatures:
        if 'インサート下穴' not in h.name:
            continue
        h.holeDiameter.expression = 'tapping_pilot_diameter'
        adsk.fusion.DistanceExtentDefinition.cast(h.extentDefinition).distance.expression = 'lid_pilot_depth' if h.name.startswith('底蓋固定') else 'pcb_pilot_depth'
    _rename(comp, 'インサート下穴', 'タッピング下穴')
    for n in ('insert_pilot_diameter', 'insert_hole_depth'):
        p = des.userParameters.itemByName(n)
        if p.dependentParameters.count == 0 and p.isDeletable:
            p.deleteMe()
    a = comp.attributes.itemByName('xmas', 'design_info')
    info = json.loads(a.value)
    info['mates'] = {
        'M001_ツリー外殻': '上面の環状溝に差し込む',
        'E001基板': '4本の柱の下穴に、なべ頭タッピングねじ 呼び3×8 で下から留める（部品面が上）',
        'M006/M007底蓋': '4本の柱の下穴に、底蓋の下から なべ頭タッピングねじ 呼び3×8。3本は角の全高の柱、+X-Yの1本は基板ねじを避けて+Xの壁ぎわ（Y=lid_boss_side_y）の短い柱'}
    info.pop('inserts', None)
    info['screws'] = 'なべ頭タッピングねじ 呼び3（ST2.9相当）×8 を8本（底蓋4・基板4）。下穴φ2.5は試作値。'
    info['unconfirmed'] = [u for u in info.get('unconfirmed', []) if 'インサート' not in u] + ['タッピングねじの下穴径（試作で調整）']
    a.value = json.dumps(info, ensure_ascii=False)
    _report(des, comp)


def lid():
    app, des, comp = _active(('M006_底蓋_9V電池', 'M007_底蓋_単4電池4本'))
    if des.userParameters.itemByName('screw_head_height'):
        raise RuntimeError('すでに変更済み')
    _set(des, 'screw_nominal_diameter', '3 mm', 'なべ頭タッピングねじの呼び径（呼び3、ST2.9相当）。')
    _set(des, 'screw_head_diameter', '5.6 mm', 'なべ頭タッピングねじの頭の径（ISO 7049 ST2.9の最大値、仮）。採用品で確認する。')
    P(comp, 'screw_head_height', '2.4 mm', 'なべ頭タッピングねじの頭の高さ（ISO 7049 ST2.9の最大値、仮）。座ぐりから出る量の確認用。')
    _set(des, 'screw_counterbore_depth', '2 mm', '座ぐり深さ。底蓋の下に1 mm残す。なべ頭（高さ2.4 mm）は0.4 mm出るので、それより高いゴム足を貼る。')
    _rename(comp, 'ボルト穴', 'ねじ穴')
    _set(des, 'lid_boss_side_y', '-17.7 mm', 'M005の4本目の底蓋固定柱（+Xの壁ぎわ、基板ねじを避けた位置）の中心のY位置と揃える。')
    a = comp.attributes.itemByName('xmas', 'design_info')
    info = json.loads(a.value)
    info['mates'] = {'M005_角型台座': '下面に当て、なべ頭タッピングねじ 呼び3（ST2.9相当）×8 を4本で台座の柱の下穴へ留める'}
    a.value = json.dumps(info, ensure_ascii=False)
    _report(des, comp)


def _report(des, comp):
    tl = des.timeline
    bad = [tl.item(i).name for i in range(tl.count) if tl.item(i).healthState != 0]
    holes = [(h.name, h.holeDiameter.expression, round(h.holeDiameter.value * 10, 2),
              (adsk.fusion.DistanceExtentDefinition.cast(h.extentDefinition).distance.expression
               if adsk.fusion.DistanceExtentDefinition.cast(h.extentDefinition) else '貫通'))
             for h in comp.features.holeFeatures]
    print(json.dumps({'doc': des.parentDocument.name, 'unhealthy': bad, 'holes': holes,
                      'fully': all(s.isFullyConstrained for s in comp.sketches),
                      'bodies': comp.bRepBodies.count, 'vol': round(comp.bRepBodies.item(0).volume * 1000, 1)},
                     ensure_ascii=False))
