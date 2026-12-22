# -*- coding: utf-8 -*-
"""台座 M005 と底蓋 M006/M007 の組み合わせの干渉と、電池・ボタン基板片の収まりを調べる（読取のみ）。"""
import adsk.core, adsk.fusion

B = adsk.fusion.BooleanTypes


def _doc(name):
    app = adsk.core.Application.get()
    for d in app.documents:
        if d.name.startswith(name):
            return adsk.fusion.Design.cast(d.products.itemByProductType('DesignProductType'))
    raise RuntimeError('開いていません: ' + name)


def run_check(lid_name):
    tb = adsk.fusion.TemporaryBRepManager.get()
    P3 = adsk.core.Point3D.create
    base_d = _doc('M005_角型台座'); lid_d = _doc(lid_name)
    base = base_d.rootComponent.bRepBodies.item(0); lid = lid_d.rootComponent.bRepBodies.item(0)
    pb = lambda n: base_d.userParameters.itemByName(n).value * 10
    pl = lambda n: lid_d.userParameters.itemByName(n).value * 10

    def vol(a, b):
        x = tb.copy(a); tb.booleanOperation(x, b, B.IntersectionBooleanType); return round(x.volume * 1000, 3)

    def box(x0, x1, y0, y1, z0, z1):
        ob = adsk.core.OrientedBoundingBox3D.create(P3((x0 + x1) / 20, (y0 + y1) / 20, (z0 + z1) / 20),
            adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0), (x1 - x0) / 10, (y1 - y0) / 10, (z1 - z0) / 10)
        return tb.createBox(ob)

    out = {}
    # 共通パラメータの一致
    out['params_match'] = {n: (round(pb(n), 3), round(pl(n), 3)) for n in
        ('base_inner_length', 'base_inner_width', 'base_wall', 'base_corner_radius', 'lid_boss_inset', 'button_pitch', 'button_nub_reach')
        if abs(pb(n) - pl(n)) > 1e-6}
    out['lid_vs_base_mm3'] = vol(lid, base)
    # 底蓋の穴と台座の柱の中心が一致するか
    holes = [(h.position.x * 10, h.position.y * 10) for h in lid_d.rootComponent.features.holeFeatures]
    bases = [(h.position.x * 10, h.position.y * 10) for h in base_d.rootComponent.features.holeFeatures if h.position.z < 0.01]
    out['hole_align_max_mm'] = round(max(min(((a - c) ** 2 + (b - d) ** 2) ** 0.5 for c, d in bases) for a, b in holes), 4)

    # 電池の外形
    xc = pl('battery_center_x'); w = pl('battery_width'); L = pl('battery_length'); y0 = pl('battery_y0'); h = pl('battery_height')
    bat = box(xc - w / 2, xc + w / 2, y0, y0 + L, 0, h)
    out['battery_vs_base_mm3'] = vol(bat, base)
    out['battery_vs_lid_mm3'] = vol(bat, lid)
    out['battery_top_gap_to_pcb_leads_mm'] = round(pb('pcb_bottom_z') - 2 - h, 2)
    if lid_name.startswith('M006'):
        snap = box(xc - w / 2, xc + w / 2, y0 + L, y0 + L + 9, 0, h)  # 電池スナップ 約9 mm
        out['snap_vs_base_mm3'] = vol(snap, base); out['snap_vs_lid_mm3'] = vol(snap, lid)
        out['snap_end_to_wall_mm'] = round(pb('base_inner_width') / 2 - (y0 + L + 9), 2)

    # ボタンの基板片（幅15、高さ16）とスイッチ（6×6×3.5の本体＋φ3.5の軸）
    xw = -pb('base_inner_length') / 2; D = pl('button_board_face'); t = pl('perfboard_thickness')
    zc = pb('button_center_height'); hs = pl('button_switch_height')
    res = {}
    for yc in (pb('button_pitch') / 2, -pb('button_pitch') / 2):
        piece = box(xw + D, xw + D + t, yc - 7.5, yc + 7.5, 0, 16)
        body = box(xw + D - 3.5, xw + D, yc - 3, yc + 3, zc - 3, zc + 3)
        stem = tb.createCylinderOrCone(P3((xw + D - 3.5) / 10, yc / 10, zc / 10), 0.175, P3((xw + D - hs) / 10, yc / 10, zc / 10), 0.175)
        legs = box(xw + D + t, xw + D + t + 2.5, yc - 4.3, yc + 4.3, zc - 3.3, zc + 3.3)  # 裏のはんだ・リード
        res[f'y={yc:+.0f}'] = {'piece_vs_lid': vol(piece, lid), 'piece_vs_base': vol(piece, base),
                               'switch_vs_lid': vol(body, lid) + vol(stem, lid), 'switch_vs_base': vol(body, base) + vol(stem, base),
                               'solder_vs_lid': vol(legs, lid)}
    out['buttons'] = res
    # 突起の先端と軸の先端のすき間
    out['nub_to_stem_gap_mm'] = round((D - hs) - pb('button_nub_reach'), 3)
    # 基板片の上端と基板の裏のリード（pcb_bottom_z - 2）の高さの差（基板片の高さ16 mmのとき）
    out['piece16_top_to_pcb_leads_mm'] = round(pb('pcb_bottom_z') - 2 - 16, 2)
    # 溝が基板片を受け止められる幅
    out['perfboard_width_range_mm'] = (round(pl('perfboard_opening_width') + 2, 2), round(pl('perfboard_width_max') - 0.5, 2))
    return out
