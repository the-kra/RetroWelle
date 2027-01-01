"""3D-Szenen fuer die Projektseite: Sockel mit Kofferradio obendrauf und Explosionsansicht.

Aufruf:  python gehaeuse/szene.py      (gleiche Pakete wie sockel.py)

Ausgabe:
  docs/sockel_radio.glb           Sockel mit einem vereinfachten Kofferradio (Vorbild: Ingelen UKW, salbeigruen)
  docs/explosion.glb              Boden, Platine, Antennendraht und Oberteil auseinandergezogen
  gehaeuse/output/mit_radio.png   Bild dazu
  docs/mit_radio.png              dasselbe Bild fuer die Seite

Das Radio ist ein Anschauungsmodell nach Foto, keine Vermessung des Originals.
"""
import shutil
import sys
from pathlib import Path

import numpy as np
import trimesh
from shapely import affinity
from shapely.geometry import Point, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sockel as so           # noqa: E402
import zeichen as zc          # noqa: E402

DOCS = HERE.parent / "docs"
B, T, H = 240.0, 110.0, 26.0
DUNKELGRUEN, CHROM, MESSING, SCHWARZ, ROT, PCB = "#5E6B52", "#C9CCD0", "#A8905A", "#2B2B2B", "#B5412E", "#1F6B3A"


def radio(z0):
    """Vereinfachtes Kofferradio, steht auf z0. Liefert [(name, koerper, farbe)]."""
    rb, rh, rt = 226.0, 158.0, 78.0                     # Breite, Hoehe, Tiefe
    zm = z0 + 3 + rh / 2
    yv = -rt / 2
    teile = []
    teile.append(("radio_gehaeuse", so.nach_vorne(zc.rundrechteck(rb, rh, 30, 0, zm), yv, -yv), zc.GRUEN))
    naht = zc.rundrechteck(rb + 2.4, rh + 2.4, 31, 0, zm).difference(zc.rundrechteck(rb - 1, rh - 1, 29.5, 0, zm))
    teile.append(("radio_zierleiste", so.nach_vorne(naht, 6, 10), zc.GOLD))
    fuesse = [so.zyl(sx * 80, sy * 24, 10, z0, z0 + 3.5) for sx in (-1, 1) for sy in (-1, 1)]
    teile.append(("radio_fuesse", trimesh.util.concatenate(fuesse), DUNKELGRUEN))
    # Frontblende mit Lautsprechergitter
    gx, gz = -6.0, zm - 14.0
    rahmen = zc.rundrechteck(186, 104, 20, gx, gz)
    feld = zc.rundrechteck(168, 76, 14, gx, gz + 8)
    teile.append(("radio_blende", so.nach_vorne(rahmen.difference(feld), yv - 2.0, yv + 0.5), MESSING))
    teile.append(("radio_gitter", so.nach_vorne(feld, yv - 1.0, yv + 0.5), "#E3D3AE"))
    stege = unary_union([box(gx - 80, gz + 8 + dz - 1.7, gx + 80, gz + 8 + dz + 1.7) for dz in np.arange(-31.5, 32, 7.0)])
    luecken = unary_union([box(gx + dx - 0.6, gz - 40, gx + dx + 0.6, gz + 60) for dx in np.arange(-66, 67, 22.0)])
    teile.append(("radio_stege", so.nach_vorne(stege.intersection(feld.buffer(-2)).difference(luecken), yv - 2.2, yv - 0.9), zc.CREME))
    name, _ = zc.text("INGELEN", 7.0, 1.1)
    teile.append(("radio_name", so.nach_vorne(affinity.translate(name, gx, gz - 47.5), yv - 2.5, yv - 1.9), SCHWARZ))
    ukw, _ = zc.text("UKW", 8.0, 0.25)
    teile.append(("radio_ukw", so.nach_vorne(affinity.translate(ukw, -62, zm + 55), yv - 0.8, yv + 0.5), zc.GOLD))
    # Skala rechts oben
    sx, sz = 58.0, zm + 34.0
    teile.append(("radio_skalenring", so.nach_vorne(Point(sx, sz).buffer(33, 24), yv - 5.0, yv + 0.5), "#F4EBD3"))
    teile.append(("radio_skala", so.nach_vorne(Point(sx, sz).buffer(25, 24), yv - 6.0, yv - 4.9), zc.GOLD))
    striche = unary_union([affinity.rotate(box(sx - 0.5, sz + 17, sx + 0.5, sz + 23.5), w, origin=(sx, sz)) for w in range(-140, 141, 20)])
    teile.append(("radio_skalenstriche", so.nach_vorne(striche, yv - 6.5, yv - 5.9), SCHWARZ))
    zeiger = affinity.rotate(box(sx - 0.9, sz - 22, sx + 0.9, sz + 22), 28, origin=(sx, sz))
    teile.append(("radio_zeiger", so.nach_vorne(zeiger, yv - 7.0, yv - 5.9), SCHWARZ))
    teile.append(("radio_knopf", so.nach_vorne(Point(sx, sz).buffer(10, 24), yv - 15.0, yv - 5.9), CHROM))
    # Tragegriff und Teleskopantenne
    bogen = zc.rundrechteck(176, 64, 30, 0, z0 + 3 + rh - 12).difference(zc.rundrechteck(166, 54, 25, 0, z0 + 3 + rh - 12))
    bogen = bogen.intersection(box(-120, z0 + 3 + rh - 0.5, 120, z0 + rh + 60))
    teile.append(("radio_griff", so.nach_vorne(bogen, -7, 7), DUNKELGRUEN))
    ant = [so.zyl(rb / 2 + 5, 22, d, a, b) for d, a, b in ((5, z0 + 40, z0 + 150), (3.6, z0 + 150, z0 + 215), (2.4, z0 + 215, z0 + 265))]
    teile.append(("radio_antenne", trimesh.util.concatenate(ant), CHROM))
    return teile


def sockel_teile(hub_ober=0.0, hub_platine=0.0, draht=False):
    ober, creme, gold, ecken = so.oberteil(B, T, H)
    bod = so.boden(B, T, ecken)
    plat = so.platine(T)
    for m in (ober, creme, gold):
        m.apply_translation((0, 0, hub_ober))
    plat.apply_translation((0, 0, hub_platine))
    teile = [("oberteil", ober, zc.GRUEN), ("einlage_creme", creme, zc.CREME), ("einlage_gold", gold, zc.GOLD),
             ("boden", bod, DUNKELGRUEN), ("platine", plat, PCB)]
    if draht:                                           # Sendeantenne: Draht in der Rinne unter der Decke
        zi = H - so.DECKE - 1.2 + hub_ober
        d = so.quader(-B / 2 + 24, B / 2 - 24, -T / 2 + 24.7, -T / 2 + 25.9, zi, zi + 1.2)
        teile.append(("antennendraht", d, ROT))
    return teile


def glb(teile, pfad):
    szene = trimesh.Scene()
    for name, m, farbe in teile:
        c = m.copy()
        c.visual = trimesh.visual.ColorVisuals(c, face_colors=[int(farbe[i:i + 2], 16) for i in (1, 3, 5)] + [255])
        c.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, (1, 0, 0)))      # glTF: y nach oben
        c.apply_scale(0.001)
        szene.add_geometry(c, node_name=name)
    szene.export(pfad)
    print("geschrieben:", pfad)


def main():
    komplett = sockel_teile() + radio(H)
    glb(komplett, DOCS / "sockel_radio.glb")
    glb(sockel_teile(hub_ober=60.0, hub_platine=22.0, draht=True), DOCS / "explosion.glb")
    bild = so.OUT / "mit_radio.png"
    so.vorschau([(m, f) for _, m, f in komplett], bild, azim=-66, elev=14, titel="")
    shutil.copy(bild, DOCS / "mit_radio.png")


if __name__ == "__main__":
    main()
