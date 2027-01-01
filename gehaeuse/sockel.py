#!/usr/bin/env python
"""
RetroWelle-Sockel: flaches Gehaeuse, auf das das alte Radio gestellt wird
=========================================================================
Die Platine liegt im Sockel, die Sendeantenne (Draht) laeuft direkt unter der Deckflaeche -
also wenige Zentimeter unter dem Radio. So reicht die erlaubte Kleinstleistung sicher aus.

  Oberteil  240 x 110 x 26 mm, Salbeigruen, oben gefast; wird mit der Deckflaeche auf dem Druckbett gedruckt
            Front mit buendigen Einlagen (0,8 mm): Skalenscheibe + Schriftzug in Gold, Ziergitter + Lampe in Creme
            hinten Fenster fuer USB-C, innen Halter fuer die ON-AIR-LED (3 mm) und Rinne fuer den Antennendraht
  Boden     Platte mit 4 Saeulen fuer die Platine (M3 selbstschneidend) und 4 Senkschrauben M3x10 ins Oberteil

Ausgabe in gehaeuse/output:
  oberteil_3farbig.3mf   ein Objekt mit 3 Teilen (Gruen / Creme / Gold) fuer Bambu Studio
  oberteil.stl, einlage_creme.stl, einlage_gold.stl, boden.stl
  sockel.glb             zusammengebaut und eingefaerbt (3D-Betrachter)
  vorschau.png

Aufruf:  python gehaeuse/sockel.py [--breite 240] [--tiefe 110] [--hoehe 26]
Braucht: trimesh, manifold3d, shapely, matplotlib, numpy (pip install -r gehaeuse/requirements.txt)
"""
import argparse
import sys
import zipfile
from pathlib import Path

import numpy as np
import trimesh
from shapely import affinity
from shapely.geometry import Point, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import zeichen as zc          # noqa: E402

OUT = HERE / "output"
WAND, DECKE, BODEN, FASE = 2.4, 2.4, 2.4, 1.5
SPIEL = 0.3                   # Boden zu Innenwand
EINLAGE = 0.8
# Platine (tools/gen_pcb.py): 86 x 54 mm, Loecher und USB-C bezogen auf die hintere linke Ecke
PCB_B, PCB_T, PCB_D = 86.0, 54.0, 1.6
PCB_LOECHER = [(17.5, 4.0), (82.5, 3.5), (17.5, 50.0), (82.5, 50.5)]
PCB_USB_X = 44.0
SAEULE = 5.0                  # Platine steht so hoch ueber dem Boden
USB_B, USB_H, USB_MITTE = 13.0, 7.6, 1.6      # Fenster; Buchsenmitte ueber der Platinenoberseite
LED_D = 3.2


def ext(poly, z0, z1):
    m = trimesh.creation.extrude_polygon(poly, z1 - z0)
    m.apply_translation((0, 0, z0))
    return m


def zyl(x, y, d, z0, z1, n=48):
    return ext(Point(x, y).buffer(d / 2, n // 4), z0, z1)


def quader(x0, x1, y0, y1, z0, z1):
    return ext(box(x0, y0, x1, y1), z0, z1)


def union(ms):
    return trimesh.boolean.union(list(ms), engine="manifold")


def diff(a, bs):
    return trimesh.boolean.difference([a] + list(bs), engine="manifold")


def nach_vorne(poly_xz, y0, y1):
    """Flaeche in der x-z-Ebene als Koerper von y0 bis y1 (Blick von vorne: x nach rechts, z nach oben)."""
    teile = []
    for p in getattr(poly_xz, "geoms", [poly_xz]):
        if p.is_empty or p.area < 1e-4:
            continue
        m = trimesh.creation.extrude_polygon(p, y1 - y0)
        v = m.vertices.copy()
        m.vertices = np.column_stack([v[:, 0], y0 + v[:, 2], v[:, 1]])
        m.invert()
        teile.append(m)
    return trimesh.util.concatenate(teile)


def achse_y(x, z, d, y0, y1):
    return nach_vorne(Point(x, z).buffer(d / 2, 12), y0, y1)


def front_motiv(B, H):
    """Einlagen der Front als Flaechen (x, z). Liefert (creme, gold, led_x, led_z)."""
    zm = H / 2
    xr = B / 2 - 14.0                               # so weit ist die Front eben
    s = zc.scheibe(8.5)
    t = lambda g: affinity.translate(g, -xr + 9.5, zm)
    zeiger = s["zeiger"].buffer(0.15)
    gold = [t(s["ring"]), t(zeiger), t(s["knopf"])]
    creme = [t(s["feld"].difference(unary_union([s["striche"].buffer(0.15), zeiger.buffer(0.35), s["knopf"].buffer(0.35)])))]
    wort, bw = zc.text("RETROWELLE", 7.0, 0.16, mitte=False)
    x0 = -xr + 24.0
    gold.append(affinity.translate(wort, x0, zm - 1.2))
    klein, bk = zc.text("by kranzlab", 3.4, 0.12, mitte=False)
    creme.append(affinity.translate(klein, x0 + 0.4, zm - 7.4))
    creme.append(zc.welle(x0 + bk + 5.0, x0 + bw, zm - 5.7, 1.5, 4.5, 0.9))
    # Ziergitter rechts mit Lampe
    g0, g1 = x0 + bw + 9.0, xr
    led_x = g1 - 9.0
    stege = [box(g0 + 0.75, zm + dz - 0.01, g1 - 0.75, zm + dz + 0.01).buffer(0.75, 8) for dz in (-6.5, -3.9, -1.3, 1.3, 3.9, 6.5)]
    gitter = unary_union(stege).difference(Point(led_x, zm).buffer(6.2, 24))
    creme += [gitter, Point(led_x, zm).buffer(3.5, 24)]
    gold.append(Point(led_x, zm).buffer(5.0, 24).difference(Point(led_x, zm).buffer(4.1, 24)))
    assert g1 - g0 > 40, "Front zu schmal fuer Schriftzug und Gitter"
    return unary_union(creme), unary_union(gold), led_x, zm


def oberteil(B, T, H):
    R = 12.0
    aussen = trimesh.util.concatenate([ext(zc.rundrechteck(B, T, R), 0, H - FASE),
                                       ext(zc.rundrechteck(B - 2 * FASE, T - 2 * FASE, R - FASE), H - 0.01, H)]).convex_hull
    innen = ext(zc.rundrechteck(B - 2 * WAND, T - 2 * WAND, R - WAND), -1, H - DECKE)
    zi = H - DECKE                                   # Unterseite der Decke
    plus, minus = [], [innen]
    ecken = [(sx * (B / 2 - WAND - 5.5), sy * (T / 2 - WAND - 5.5)) for sx in (-1, 1) for sy in (-1, 1)]
    dome = [zyl(x, y, 9.0, BODEN, zi + 0.2) for x, y in ecken]
    loecher = [zyl(x, y, 2.6, BODEN - 1, BODEN + 14) for x, y in ecken]
    yv = -T / 2                                      # Front
    creme2d, gold2d, led_x, led_z = front_motiv(B, H)
    # LED-Halter: Steg von der Decke bis unter die LED, Bohrung bis hinter die Creme-Einlage
    halter = quader(led_x - 3.6, led_x + 3.6, yv + WAND - 0.2, yv + WAND + 6.0, led_z - 3.6, zi + 0.2)
    led_loch = achse_y(led_x, led_z, LED_D, yv + EINLAGE, yv + WAND + 7.0)
    # Antennenrinne unter der Decke (Draht einlegen, mit einem Tropfen Kleber sichern)
    rinne = [quader(-B / 2 + 22, B / 2 - 22, y - 0.5, y + 0.5, zi - 2.0, zi + 0.2) for y in (yv + 24.0, yv + 26.6)]
    # USB-C-Fenster hinten
    usb_z = BODEN + SAEULE + PCB_D + USB_MITTE
    usb = quader(-USB_B / 2, USB_B / 2, T / 2 - WAND - 1, T / 2 + 1, usb_z - USB_H / 2, usb_z + USB_H / 2)
    koerper = diff(aussen, minus)
    koerper = union([koerper, halter] + dome + rinne)
    schnitt = [nach_vorne(unary_union([creme2d, gold2d]).buffer(0.02), yv - 1.0, yv + EINLAGE)]
    koerper = diff(koerper, loecher + [led_loch, usb] + schnitt)
    creme = nach_vorne(creme2d, yv, yv + EINLAGE)
    gold = nach_vorne(gold2d, yv, yv + EINLAGE)
    return koerper, creme, gold, ecken


def pcb_pos(T):
    """Platinenecke hinten links (x, y): USB-C mittig, Hinterkante 0,6 mm vor der Innenwand."""
    return -PCB_USB_X, T / 2 - WAND - 0.6


def boden(B, T, ecken):
    platte = ext(zc.rundrechteck(B - 2 * WAND - 2 * SPIEL, T - 2 * WAND - 2 * SPIEL, 12.0 - WAND - SPIEL), 0, BODEN)
    px, py = pcb_pos(T)
    plus, minus = [platte], []
    for bx, by in PCB_LOECHER:
        x, y = px + bx, py - by
        plus.append(zyl(x, y, 7.0, BODEN - 0.1, BODEN + SAEULE))
        minus.append(zyl(x, y, 2.6, 1.0, BODEN + SAEULE + 1))
    for x, y in ecken:                               # Senkschrauben M3 ins Oberteil
        minus.append(zyl(x, y, 3.4, -1, BODEN + 1))
        kegel = trimesh.creation.cone(radius=3.3, height=3.3, sections=48)
        kegel.apply_transform(trimesh.transformations.rotation_matrix(np.pi, (1, 0, 0)))
        kegel.apply_translation((x, y, 1.65 + 1.65 - 0.05))
        minus.append(kegel)
    for sx in (-1, 1):                               # Vertiefungen fuer Gummifuesse 12 mm
        for sy in (-1, 1):
            minus.append(zyl(sx * (B / 2 - 32), sy * (T / 2 - 20), 12.6, -1, 0.8))
    return diff(union(plus), minus)


def platine(T):
    px, py = pcb_pos(T)
    z0 = BODEN + SAEULE
    teile = [quader(px, px + PCB_B, py - PCB_T, py, z0, z0 + PCB_D),
             quader(px + 7.2, px + 32.8, py - 39, py - 21, z0 + PCB_D, z0 + PCB_D + 3.1),       # ESP32
             quader(px + 39.5, px + 48.5, py - 7.4, py + 0.4, z0 + PCB_D, z0 + PCB_D + 3.2)]    # USB-C
    return trimesh.util.concatenate(teile)


def schreibe_3mf(teile, pfad, name):
    xml = ['<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="de-DE" '
           'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Title">%s</metadata><resources>' % name]
    for i, (n, m) in enumerate(teile, start=1):
        xml.append('<object id="%d" name="%s" type="model"><mesh><vertices>' % (i, n))
        xml += ['<vertex x="%.4f" y="%.4f" z="%.4f"/>' % tuple(v) for v in m.vertices]
        xml.append("</vertices><triangles>")
        xml += ['<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(f) for f in m.faces]
        xml.append("</triangles></mesh></object>")
    gid = len(teile) + 1
    xml.append('<object id="%d" name="%s" type="model"><components>' % (gid, name))
    xml += ['<component objectid="%d"/>' % i for i in range(1, gid)]
    xml.append('</components></object></resources><build><item objectid="%d"/></build></model>' % gid)
    with zipfile.ZipFile(pfad, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", "".join(xml))


def vorschau(teile, pfad, azim=-62, elev=24, titel=""):
    """Einfaches Bild: Dreiecke nach Tiefe sortiert, flach schattiert."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    a, e = np.radians(azim), np.radians(elev)
    blick = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])          # zum Betrachter
    rechts = np.cross((0, 0, 1), blick)
    rechts /= np.linalg.norm(rechts)
    hoch = np.cross(blick, rechts)
    licht = np.array([-0.35, -0.6, 0.72])
    licht /= np.linalg.norm(licht)
    polys, farben, tiefe = [], [], []
    for m, farbe in teile:
        v, f = trimesh.remesh.subdivide_to_size(m.vertices, m.faces, max_edge=4.0)     # kleine Dreiecke sortieren sauber
        tri = v[f]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
        sicht = n @ blick > 0
        tri, n = tri[sicht], n[sicht]
        hell = 0.45 + 0.55 * np.clip(n @ licht, 0, 1)
        rgb = np.array(matplotlib.colors.to_rgb(farbe))
        polys.append(np.stack([tri @ rechts, tri @ hoch], axis=-1))
        farben.append(np.clip(rgb[None, :] * hell[:, None], 0, 1))
        tiefe.append((tri @ blick).mean(axis=1))
    polys, farben, tiefe = np.concatenate(polys), np.concatenate(farben), np.concatenate(tiefe)
    o = np.argsort(tiefe)
    fig, ax = plt.subplots(figsize=(12, 6.2), dpi=150)
    ax.add_collection(PolyCollection(polys[o], facecolors=farben[o], edgecolors=farben[o], linewidths=0.15))
    ax.autoscale()
    ax.set_aspect("equal")
    ax.axis("off")
    if titel:
        ax.set_title(titel, fontsize=13, color="#2F3B2C")
    fig.savefig(pfad, bbox_inches="tight", facecolor="#F6F1E4")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--breite", type=float, default=240.0)
    ap.add_argument("--tiefe", type=float, default=110.0)
    ap.add_argument("--hoehe", type=float, default=26.0)
    a = ap.parse_args()
    B, T, H = a.breite, a.tiefe, a.hoehe
    OUT.mkdir(exist_ok=True)
    ober, creme, gold, ecken = oberteil(B, T, H)
    bod = boden(B, T, ecken)
    for name, m in (("oberteil", ober), ("einlage_creme", creme), ("einlage_gold", gold), ("boden", bod)):
        print("%-14s wasserdicht: %s  Volumen %.1f cm3" % (name, m.is_watertight, abs(m.volume) / 1000))
    # Drucklage: Deckflaeche auf dem Bett
    dreh = trimesh.transformations.rotation_matrix(np.pi, (1, 0, 0), (0, 0, H / 2))
    druck = []
    for name, m in (("Oberteil_Gruen", ober), ("Einlage_Creme", creme), ("Einlage_Gold", gold)):
        d = m.copy()
        d.apply_transform(dreh)
        druck.append((name, d))
    schreibe_3mf(druck, OUT / "oberteil_3farbig.3mf", "RetroWelle Sockel Oberteil")
    druck[0][1].export(OUT / "oberteil.stl")
    druck[1][1].export(OUT / "einlage_creme.stl")
    druck[2][1].export(OUT / "einlage_gold.stl")
    bod.export(OUT / "boden.stl")
    # zusammengebaut
    szene = trimesh.Scene()
    for name, m, farbe in (("oberteil", ober, zc.GRUEN), ("creme", creme, zc.CREME), ("gold", gold, zc.GOLD),
                           ("boden", bod, "#5E6B52"), ("platine", platine(T), "#1F6B3A")):
        c = m.copy()
        c.visual = trimesh.visual.ColorVisuals(c, face_colors=[int(farbe[i:i + 2], 16) for i in (1, 3, 5)] + [255])
        c.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, (1, 0, 0)))      # glTF: y nach oben
        c.apply_scale(0.001)
        szene.add_geometry(c, node_name=name)
    szene.export(OUT / "sockel.glb")
    vorschau([(ober, zc.GRUEN), (creme, zc.CREME), (gold, zc.GOLD)], OUT / "vorschau.png", titel="RetroWelle-Sockel  %g x %g x %g mm" % (B, T, H))
    offen = ober.copy()
    offen.apply_translation((0, 0, 42))
    c2, g2 = creme.copy(), gold.copy()
    c2.apply_translation((0, 0, 42))
    g2.apply_translation((0, 0, 42))
    vorschau([(offen, zc.GRUEN), (c2, zc.CREME), (g2, zc.GOLD), (bod, "#5E6B52"), (platine(T), "#1F6B3A")],
             OUT / "vorschau_offen.png", azim=118, elev=28, titel="Boden mit Platine, Oberteil abgehoben (Blick von hinten)")
    print("fertig:", OUT)


if __name__ == "__main__":
    main()
