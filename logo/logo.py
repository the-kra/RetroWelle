"""Zeichnet das RetroWelle-Logo als SVG (Schrift in Pfade gewandelt, keine Schriftdatei noetig).

Aufruf:  python logo/logo.py     ->  logo/retrowelle_logo.svg, retrowelle_signet.svg, retrowelle_logo_einfarbig.svg
"""
import sys
from pathlib import Path

from shapely import affinity

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gehaeuse"))
import zeichen as z          # noqa: E402


def pfad(geom, farbe, hoehe):
    d = []
    for p in getattr(geom, "geoms", [geom]):
        if p.is_empty:
            continue
        for ring in [p.exterior] + list(p.interiors):
            c = list(ring.coords)
            d.append("M" + " L".join("%.2f %.2f" % (x, hoehe - y) for x, y in c) + " Z")
    return '<path fill="%s" fill-rule="evenodd" d="%s"/>' % (farbe, " ".join(d))


def svg(name, b, h, teile, grund=None):
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %g %g" width="%g" height="%g">' % (b, h, b * 3, h * 3),
           "<title>RetroWelle by kranzlab</title>"]
    out += [pfad(g, f, h) for g, f in teile]
    out.append("</svg>")
    (HERE / name).write_text("\n".join(out), encoding="utf-8")
    print("->", name)


def wortmarke(farbe_wort, farbe_klein, farbe_welle):
    wort, bw = z.text("RETROWELLE", 22, 0.16)
    oben, bo = z.text("UKW  ·  WLAN  ·  AIRPLAY  ·  BLUETOOTH", 5.2, 0.22)
    unten, bu = z.text("by kranzlab", 8.5, 0.10)
    x = 150 + bw / 2
    return [(affinity.translate(wort, x, 62), farbe_wort),
            (affinity.translate(oben, 150 + bo / 2, 98), farbe_klein),
            (z.welle(150, 150 + bw, 42, 7.5, 5.5, 2.6), farbe_welle),
            (affinity.translate(unten, 150 + bw - bu / 2, 16), farbe_klein)], bw


def skala(cx, cy, r, farben):
    s = z.scheibe(r)
    t = lambda g: affinity.translate(g, cx, cy)
    return [(t(s["ring"]), farben["ring"]), (t(s["feld"]), farben["feld"]), (t(s["striche"]), farben["striche"]),
            (t(s["zeiger"]), farben["zeiger"]), (t(s["knopf"]), farben["knopf"]),
            (t(z.scheibe(r * 0.55)["ring"].buffer(0)), farben["striche"])]


def main():
    bunt = {"ring": z.GOLD, "feld": z.CREME, "striche": z.DUNKEL, "zeiger": z.ROT, "knopf": z.GOLD}
    teile, bw = wortmarke(z.CREME, z.GOLD, z.GOLD)
    B, H = 150 + bw + 28, 130
    grund = [(z.rundrechteck(B, H, 22, B / 2, H / 2), z.GRUEN),
             (z.rundrechteck(B - 10, H - 10, 18, B / 2, H / 2).difference(z.rundrechteck(B - 13, H - 13, 16.5, B / 2, H / 2)), z.CREME)]
    svg("retrowelle_logo.svg", B, H, grund + skala(78, 65, 50, bunt) + teile)
    svg("retrowelle_signet.svg", 130, 130, [(z.rundrechteck(130, 130, 26, 65, 65), z.GRUEN)] + skala(65, 65, 50, bunt))
    mono = {k: z.DUNKEL for k in bunt}
    mono["feld"] = "#FFFFFF"
    mono["knopf"] = z.DUNKEL
    teile, _ = wortmarke(z.DUNKEL, z.DUNKEL, z.DUNKEL)
    svg("retrowelle_logo_einfarbig.svg", B, H, skala(78, 65, 50, mono) + teile)


if __name__ == "__main__":
    main()
