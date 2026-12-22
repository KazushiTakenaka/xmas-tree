# -*- coding: utf-8 -*-
"""新しい回路定義 (circuit.py) と、生成した .sch が、旧 gen_schematic.py と同じ回路かを照合する。
使い方: python check_vs_old.py <生成した.sch>
- 部品（名前・deviceset・device・値）とネット（ピン単位）を比べる
- ESP32 の GND@1/@15/@38/@39 は新版で 1 ピン "GND"（パッド 1 15 38 39）にまとめたので読み替える
- .sch 側は、ネットの pinref をパッドに展開して、旧版のピン→パッドと比べる（フットプリント上のつながりで照合）
"""
import os, sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import gen_schematic as OLD          # noqa: E402
sys.path.insert(0, HERE)
import circuit as C                  # noqa: E402


def old_pad_nets():
    """旧版: (部品, パッド) -> ネット"""
    out = {}
    for name, ds, device, value, x, y, pn, mpn, note in OLD.PARTS:
        con = OLD.DEVS[ds]["devices"][device][1]
        for pin, net in pn.items():
            for pad in con[pin].split():
                out[(name, pad)] = net
    return out


def sch_pad_nets(path):
    root = ET.parse(path).getroot()
    sch = root.find("drawing/schematic")
    con = {}
    for lib in sch.find("libraries"):
        for d in lib.find("devicesets"):
            for dev in d.find("devices"):
                cs = dev.find("connects")
                if cs is None:
                    continue
                con[(lib.get("name"), d.get("name"), dev.get("name"))] = {c.get("pin"): c.get("pad") for c in cs}
    parts = {p.get("name"): p for p in sch.find("parts")}
    out = {}
    for sh in sch.find("sheets"):
        for net in sh.find("nets"):
            for pr in net.iter("pinref"):
                p = parts[pr.get("part")]
                k = (p.get("library"), p.get("deviceset"), p.get("device"))
                if k not in con:
                    continue          # 電源記号
                for pad in con[k][pr.get("pin")].split():
                    key = (pr.get("part"), pad)
                    assert out.get(key, net.get("name")) == net.get("name"), (key, out[key], net.get("name"))
                    out[key] = net.get("name")
    return out, parts


def main(sch):
    errs = []
    old_parts = {p[0]: p for p in OLD.PARTS}
    new_parts = {p["name"]: p for p in C.parts}
    if set(old_parts) != set(new_parts):
        errs.append("parts differ: old only %s, new only %s" % (sorted(set(old_parts) - set(new_parts)),
                                                                 sorted(set(new_parts) - set(old_parts))))
    for n in set(old_parts) & set(new_parts):
        o, p = old_parts[n], new_parts[n]
        if (o[1], o[2], o[3]) != (p["ds"], p["dev"], p["value"]):
            errs.append("part %s: old %s new %s" % (n, (o[1], o[2], o[3]), (p["ds"], p["dev"], p["value"])))
    old = old_pad_nets()
    new, sparts = sch_pad_nets(sch)
    for k in sorted(set(old) | set(new)):
        if old.get(k) != new.get(k):
            errs.append("pad %s.%s: old %s, sch %s" % (k[0], k[1], old.get(k), new.get(k)))
    # 部品の値も .sch で確認
    for n, p in new_parts.items():
        sp = sparts.get(n)
        if sp is None or sp.get("value") != p["value"]:
            errs.append("sch part %s value %s" % (n, None if sp is None else sp.get("value")))
    print("\n".join(errs) if errs else "OK: %d parts, %d pads, %d nets match the old circuit"
          % (len(new_parts), len(old), len(set(old.values()))))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
