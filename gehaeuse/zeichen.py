"""Gemeinsame 2D-Formen fuer Logo und Gehaeuse: Skalenscheibe, Schriftzug, Welle (shapely, Einheit mm)."""
import math

from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath, text_to_path
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

GRUEN, CREME, GOLD, DUNKEL, ROT = "#8A9A78", "#EFE2C4", "#C8A452", "#2F3B2C", "#B5412E"
FETT = FontProperties(family="DejaVu Sans", weight="bold")
NORMAL = FontProperties(family="DejaVu Sans")


def _glyph(ch, prop):
    polys = []
    for ring in TextPath((0, 0), ch, size=100, prop=prop).to_polygons():
        if len(ring) >= 4:
            p = Polygon(ring).buffer(0)
            if not p.is_empty:
                polys.append(p)
    out = Polygon()
    for p in sorted(polys, key=lambda q: -q.area):        # gerade/ungerade: Loecher in O, R, A ...
        out = out.symmetric_difference(p)
    return out


def text(s, hoehe, sperrung=0.0, prop=FETT, mitte=True):
    """Schriftzug als Flaeche. hoehe = Versalhoehe in mm, sperrung = Zusatzabstand in Versalhoehen."""
    k = hoehe / 72.9                         # DejaVu: Versalhoehe 0,729 em bei size=100
    x, teile = 0.0, []
    for ch in s:
        w = text_to_path.get_text_width_height_descent(ch, prop.copy(), ismath=False)[0] * 100 / prop.get_size_in_points()
        if ch != " ":
            teile.append(affinity.translate(_glyph(ch, prop), x, 0))
        x += w + sperrung * 72.9
    g = affinity.scale(unary_union(teile), k, k, origin=(0, 0))
    breite = (x - sperrung * 72.9) * k
    if mitte:
        g = affinity.translate(g, -breite / 2, 0)
    return g, breite


def scheibe(r):
    """Skalenscheibe wie am alten Radio. Liefert dict mit ring, feld, striche, zeiger, knopf."""
    feld = Point(0, 0).buffer(0.9 * r, 96)
    ring = Point(0, 0).buffer(r, 96).difference(feld)
    striche = []
    for i in range(17):
        a = math.radians(210 - i * 15)
        lang = i % 4 == 0
        r0, r1 = (0.56 if lang else 0.66) * r, 0.80 * r
        striche.append(LineString([(r0 * math.cos(a), r0 * math.sin(a)), (r1 * math.cos(a), r1 * math.sin(a))])
                       .buffer(0.03 * r if lang else 0.022 * r, cap_style=2))
    a = math.radians(62)
    zeiger = LineString([(-0.18 * r * math.cos(a), -0.18 * r * math.sin(a)), (0.8 * r * math.cos(a), 0.8 * r * math.sin(a))]).buffer(0.035 * r, cap_style=1)
    knopf = Point(0, 0).buffer(0.27 * r, 64)
    return {"ring": ring, "feld": feld, "striche": unary_union(striche), "zeiger": zeiger, "knopf": knopf}


def signet(r):
    """Schlichtes Zeichen: duenner Ring mit einem Wellenpaket. Liefert dict mit ring, welle."""
    ring = Point(0, 0).buffer(r, 96).difference(Point(0, 0).buffer(0.88 * r, 96))
    pts = []
    for i in range(241):
        x = (-0.66 + 1.32 * i / 240) * r
        pts.append((x, 0.52 * r * math.exp(-(x / (0.36 * r)) ** 2) * math.cos(2 * math.pi * x / (0.40 * r))))
    return {"ring": ring, "welle": LineString(pts).buffer(0.06 * r, cap_style=1, join_style=1)}


def welle(x0, x1, y, amp, perioden, dicke, ausklingen=True):
    """Sinuswelle als Band; wird nach rechts kleiner (ausklingende Funkwelle)."""
    pts = []
    n = 240
    for i in range(n + 1):
        t = i / n
        a = amp * ((1 - 0.75 * t) if ausklingen else 1.0)
        pts.append((x0 + (x1 - x0) * t, y + a * math.sin(2 * math.pi * perioden * t)))
    return LineString(pts).buffer(dicke / 2, cap_style=1, join_style=1)


def rundrechteck(b, h, r, cx=0.0, cy=0.0):
    return affinity.translate(Polygon([(-b / 2 + r, -h / 2 + r), (b / 2 - r, -h / 2 + r), (b / 2 - r, h / 2 - r), (-b / 2 + r, h / 2 - r)]).buffer(r, 32), cx, cy)
