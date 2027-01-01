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
B, T, H = 260.0, 110.0, 26.0
RADIO = (240.0, 180.0, 80.0)      # Breite, Hoehe, Tiefe des Kofferradios (Masse von Theo)
DUNKELGRUEN, CHROM, MESSING, SCHWARZ, ROT, PCB = "#5E6B52", "#C9CCD0", "#A8905A", "#2B2B2B", "#B5412E", "#1F6B3A"


def radio(z0):
    """Vereinfachtes Kofferradio, steht auf z0. Liefert [(name, koerper, farbe)]."""
    rb, rt = RADIO[0], RADIO[2]
    rh = RADIO[1] - 3.0                                 # 3 mm davon sind die Fuesse
    zm = z0 + 3 + rh / 2
    yv = -rt / 2
    teile = []
    teile.append(("radio_gehaeuse", so.nach_vorne(zc.rundrechteck(rb, rh, 32, 0, zm), yv, -yv), zc.GRUEN))
    naht = zc.rundrechteck(rb + 2.4, rh + 2.4, 33, 0, zm).difference(zc.rundrechteck(rb - 1, rh - 1, 31.5, 0, zm))
    teile.append(("radio_zierleiste", so.nach_vorne(naht, 6, 10), zc.GOLD))
    fuesse = [so.zyl(sx * 80, sy * 24, 10, z0, z0 + 3.5) for sx in (-1, 1) for sy in (-1, 1)]
    teile.append(("radio_fuesse", trimesh.util.concatenate(fuesse), DUNKELGRUEN))
    # Frontblende mit Lautsprechergitter
    gx, gz = -6.0, zm - 16.0
    rahmen = zc.rundrechteck(198, 116, 22, gx, gz)
    feld = zc.rundrechteck(180, 86, 15, gx, gz + 9)
    teile.append(("radio_blende", so.nach_vorne(rahmen.difference(feld), yv - 2.0, yv + 0.5), MESSING))
    teile.append(("radio_gitter", so.nach_vorne(feld, yv - 1.0, yv + 0.5), "#E3D3AE"))
    stege = unary_union([box(gx - 86, gz + 9 + dz - 1.7, gx + 86, gz + 9 + dz + 1.7) for dz in np.arange(-35.0, 36, 7.0)])
    luecken = unary_union([box(gx + dx - 0.6, gz - 40, gx + dx + 0.6, gz + 60) for dx in np.arange(-66, 67, 22.0)])
    teile.append(("radio_stege", so.nach_vorne(stege.intersection(feld.buffer(-2)).difference(luecken), yv - 2.2, yv - 0.9), zc.CREME))
    name, _ = zc.text("INGELEN", 7.0, 1.1)
    teile.append(("radio_name", so.nach_vorne(affinity.translate(name, gx, gz - 52.5), yv - 2.5, yv - 1.9), SCHWARZ))
    ukw, _ = zc.text("UKW", 8.0, 0.25)
    teile.append(("radio_ukw", so.nach_vorne(affinity.translate(ukw, -66, zm + 63), yv - 0.8, yv + 0.5), zc.GOLD))
    # Skala rechts oben
    sx, sz = 62.0, zm + 38.0
    teile.append(("radio_skalenring", so.nach_vorne(Point(sx, sz).buffer(33, 24), yv - 5.0, yv + 0.5), "#F4EBD3"))
    teile.append(("radio_skala", so.nach_vorne(Point(sx, sz).buffer(25, 24), yv - 6.0, yv - 4.9), zc.GOLD))
    striche = unary_union([affinity.rotate(box(sx - 0.5, sz + 17, sx + 0.5, sz + 23.5), w, origin=(sx, sz)) for w in range(-140, 141, 20)])
    teile.append(("radio_skalenstriche", so.nach_vorne(striche, yv - 6.5, yv - 5.9), SCHWARZ))
    zeiger = affinity.rotate(box(sx - 0.9, sz - 22, sx + 0.9, sz + 22), 28, origin=(sx, sz))
    teile.append(("radio_zeiger", so.nach_vorne(zeiger, yv - 7.0, yv - 5.9), SCHWARZ))
    teile.append(("radio_knopf", so.nach_vorne(Point(sx, sz).buffer(10, 24), yv - 15.0, yv - 5.9), CHROM))
    # Tragegriff und Teleskopantenne
    bogen = zc.rundrechteck(188, 64, 30, 0, z0 + 3 + rh - 12).difference(zc.rundrechteck(178, 54, 25, 0, z0 + 3 + rh - 12))
    bogen = bogen.intersection(box(-120, z0 + 3 + rh - 0.5, 120, z0 + rh + 60))
    teile.append(("radio_griff", so.nach_vorne(bogen, -7, 7), DUNKELGRUEN))
    ant = [so.zyl(rb / 2 + 5, 22, d, a, b) for d, a, b in ((5, z0 + 40, z0 + 150), (3.6, z0 + 150, z0 + 215), (2.4, z0 + 215, z0 + 265))]
    teile.append(("radio_antenne", trimesh.util.concatenate(ant), CHROM))
    return teile


J5 = (66.5, 23.5)            # Loetpunkt des Antennendrahts auf der Platine (tools/gen_pcb.py)


def draht_weg(hub_ober=0.0, hub_platine=0.0, d=1.6):
    """Sendeantenne: vom Loetpunkt J5 hoch unter die Decke, nach vorne zur Rinne und in der Rinne entlang (zusammen ca. 15 cm)."""
    px, py = so.pcb_pos(T)
    x, y = px + J5[0], py - J5[1]
    z0 = so.BODEN + so.SAEULE + so.PCB_D + hub_platine
    zi = H - so.DECKE - 1.4 + hub_ober
    yr = -T / 2 + 25.3
    return trimesh.util.concatenate([so.zyl(x, y, d, z0, zi + d / 2),
                                     so.quader(x - d / 2, x + d / 2, yr - d / 2, y + d / 2, zi - d / 2, zi + d / 2),
                                     so.quader(x - 82, x + d / 2, yr - d / 2, yr + d / 2, zi - d / 2, zi + d / 2)])


def sockel_teile(hub_ober=0.0, hub_platine=0.0, draht=False):
    ober, creme, gold, ecken = so.oberteil(B, T, H)
    bod = so.boden(B, T, ecken)
    plat = so.platine(T)
    for m in (ober, creme, gold):
        m.apply_translation((0, 0, hub_ober))
    plat.apply_translation((0, 0, hub_platine))
    teile = [("oberteil", ober, zc.GRUEN), ("einlage_creme", creme, zc.CREME), ("einlage_gold", gold, zc.GOLD),
             ("boden", bod, DUNKELGRUEN), ("platine", plat, PCB)]
    if draht:
        teile.append(("antennendraht", draht_weg(hub_ober, hub_platine), ROT))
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
    # Antenne erklaert: Sockel ohne Oberteil, Draht sichtbar, Radio an seinem Platz darueber
    ohne = [t for t in sockel_teile(draht=True) if t[0] in ("boden", "platine", "antennendraht")]
    glb(ohne, DOCS / "antenne.glb")          # ohne Radio: sonst verdeckt es Draht und Loetpunkt
    bild = so.OUT / "mit_radio.png"
    so.vorschau([(m, f) for _, m, f in komplett], bild, azim=-66, elev=14, titel="")
    shutil.copy(bild, DOCS / "mit_radio.png")


if __name__ == "__main__":
    main()
