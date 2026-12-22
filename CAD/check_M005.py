# -*- coding: utf-8 -*-
"""M005 の点の内外判定と、基板・部品の外形（概略）との干渉チェック。Fusion 内部で実行（読取のみ）。"""
import json
import adsk.core, adsk.fusion

# 基板上の背の高い部品の概略外形（基板座標 mm、z は基板上面から）。高さは推定を含む。
# (名前, 形, 中心x, 中心y, 幅x, 奥行y or 直径, 高さ)
PARTS = [
    ('C1 電解100uF', 'cyl', 31.0, 11.0, 8.0, None, 12.5),
    ('C19 電解470uF', 'cyl', 41.5, 11.0, 8.0, None, 12.5),
    ('J2 XH2P+プラグ', 'box', 23.0, 3.4, 7.5, 5.75, 14.0),
    ('J1 XH2P+プラグ', 'box', 31.5, 3.4, 7.5, 5.75, 14.0),
    ('J5 XH3P+プラグ', 'box', 41.5, 3.4, 10.0, 5.75, 14.0),
    ('J7 XH3P+プラグ', 'box', 3.3, 24.5, 5.75, 10.0, 14.0),
    ('BZ1 ブザー', 'cyl', 12.5, 21.5, 12.0, None, 8.5),
    ('U5 ESP32', 'box', 31.0, 44.0, 18.0, 25.5, 3.2),
    ('J3 USB-C', 'box', 58.3, 27.0, 7.4, 9.0, 3.3),
    ('SW1 RESET', 'box', 11.5, 38.8, 6.0, 6.0, 5.0),
    ('SW2 BOOT', 'box', 45.5, 28.0, 6.0, 6.0, 5.0),
    ('J4 ヘッダ', 'box', 11.5, 33.2, 15.3, 2.6, 8.5),
]


def run_check():
    app = adsk.core.Application.get()
    d = adsk.fusion.Design.cast(app.activeProduct)
    comp = d.rootComponent
    body = comp.bRepBodies.item(0)
    pv = lambda n: d.userParameters.itemByName(n).value * 10
    tb = adsk.fusion.TemporaryBRepManager.get()
    P3 = adsk.core.Point3D.create
    x0, y0, zt, zb = pv('pcb_x0'), pv('pcb_y0'), pv('pcb_top_z'), pv('pcb_bottom_z')
    out = {'params': {n: round(pv(n), 3) for n in ('base_outer_length', 'base_outer_width', 'base_height', 'pcb_x0', 'pcb_y0', 'pcb_top_z', 'plate_bottom_z')}}

    def inside(x, y, z):
        r = body.pointContainment(P3(x / 10, y / 10, z / 10))
        return {0: 'in', 1: 'on', 2: 'out'}.get(r, r)

    pitch = pv('button_pitch'); bz = pv('button_center_height'); Li = pv('base_inner_length'); Wo = pv('base_outer_length')
    probes = {
        'USB開口の中心(out)': inside(Li / 2 + 1, y0 + pv('usb_y_on_pcb'), zt + pv('usb_center_above_pcb')),
        'U字すき間(out)': inside(-Wo / 2 + 0.3, pitch / 2 + pv('button_tab_width') / 2 + 0.4, bz),
        '板ばね(in)': inside(-Wo / 2 + 0.6, pitch / 2, bz + 3),
        '板ばね内側の薄肉部(out)': inside(-Li / 2 - 0.4, pitch / 2, bz + 6),
        '突起(in)': inside(-Li / 2 + pv('button_nub_reach') - 0.2, pitch / 2, bz),
        '突起の先の外(out)': inside(-Li / 2 + pv('button_nub_reach') + 0.2, pitch / 2, bz),
        '溝(out)': inside(0, 29, pv('base_height') - 1),
        '溝の内側の板(in)': inside(0, 26.5, pv('base_height') - 1),
        '配線穴(out)': inside(0, 0, pv('base_height') - 1),
        '基板柱のインサート穴(out)': inside(x0 + 4, y0 + 4, zt + 3),
        '基板柱のインサート穴の奥(in)': inside(x0 + 4, y0 + 4, zt + 7),
        '底蓋柱のインサート穴(out)': inside(-(Li / 2 - pv('lid_boss_inset')), -(pv('base_inner_width') / 2 - pv('lid_boss_inset')), 3),
        '底蓋柱のインサート穴の奥(in)': inside(-(Li / 2 - pv('lid_boss_inset')), -(pv('base_inner_width') / 2 - pv('lid_boss_inset')), 7),
    }
    out['probes'] = probes

    def box(cx, cy, cz0, wx, wy, h):
        ob = adsk.core.OrientedBoundingBox3D.create(P3(cx / 10, cy / 10, (cz0 + h / 2) / 10),
            adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0), wx / 10, wy / 10, h / 10)
        return tb.createBox(ob)

    def cyl(cx, cy, cz0, dia, h):
        return tb.createCylinderOrCone(P3(cx / 10, cy / 10, cz0 / 10), dia / 20, P3(cx / 10, cy / 10, (cz0 + h) / 10), dia / 20)

    tools = [('基板', box(x0 + 31, y0 + 25, zb, 62, 50, 1.6)),
             ('基板裏のリード', box(x0 + 31, y0 + 25, zb - 2, 62 - 1, 50 - 1, 2)),
             ('ESP32アンテナ部', box(x0 + 31, y0 + 50 + 6.75 / 2, zt, 18, 6.75, 3.2))]
    for n, k, x, y, a, b, h in PARTS:
        tools.append((n, cyl(x0 + x, y0 + y, zt, a, h) if k == 'cyl' else box(x0 + x, y0 + y, zt, a, b, h)))
    for i, (hx, hy) in enumerate(((4, 4), (58, 4), (4, 46), (58, 46))):
        tools.append((f'基板ねじ頭{i+1}', cyl(x0 + hx, y0 + hy, zb - 3, 5.5, 3)))
    inter = {}
    for n, t in tools:
        b = tb.copy(body)
        tb.booleanOperation(b, t, adsk.fusion.BooleanTypes.IntersectionBooleanType)
        inter[n] = round(b.volume * 1000, 3)
    out['interference_mm3'] = inter
    # 部品上端と上の板の下面のすき間
    out['top_gap_min_mm'] = round(pv('plate_bottom_z') - (zt + max(p[6] for p in PARTS)), 2)
    return out
