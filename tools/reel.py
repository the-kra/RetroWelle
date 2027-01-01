"""Rendert das Erklaervideo "Wie kommt die Musik ins alte Radio?" (hochkant 1080 x 1920, 40 s, ohne Ton).

Aufruf:  python tools/reel.py     (braucht Pillow, matplotlib nur fuer die Schriftdatei, und ffmpeg im Pfad)
Ausgabe: docs/antenne_reel.mp4 und docs/antenne_reel.jpg (Vorschaubild)
"""
import math
import subprocess
from pathlib import Path

import matplotlib
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS, DAUER, S = 1080, 1920, 30, 40.0, 2          # S = Ueberabtastung fuer glatte Kanten
BG, CREME, GOLD, ROT, GRUEN, DGRUEN, PCB, CHROM = (47, 59, 44), (239, 226, 196), (200, 164, 82), (224, 112, 90), (138, 154, 120), (94, 107, 82), (31, 107, 58), (201, 204, 208)
FONT = str(Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans-Bold.ttf")
_fonts = {}


def font(size):
    if size not in _fonts:
        _fonts[size] = ImageFont.truetype(FONT, size * S)
    return _fonts[size]


def mix(farbe, a):
    a = max(0.0, min(1.0, a))
    return tuple(int(BG[i] + (farbe[i] - BG[i]) * a) for i in range(3))


def text(d, zeilen, y, size, farbe, a=1.0, abstand=1.25):
    for i, z in enumerate(zeilen.split("\n")):
        f = font(size)
        b = d.textlength(z, font=f)
        d.text((W * S / 2 - b / 2, (y + i * size * abstand) * S), z, font=f, fill=mix(farbe, a))


def linie(d, pts, farbe, breite, a=1.0):
    d.line([(x * S, y * S) for x, y in pts], fill=mix(farbe, a), width=int(breite * S), joint="curve")


def kreis(d, x, y, r, farbe, a=1.0, rand=0):
    box = [(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S]
    if rand:
        d.ellipse(box, outline=mix(farbe, a), width=int(rand * S))
    else:
        d.ellipse(box, fill=mix(farbe, a))


def kasten(d, x0, y0, x1, y1, r, farbe, a=1.0, rand=None):
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=mix(farbe, a),
                        outline=mix(rand, a) if rand else None, width=4 * S if rand else 0)


def schritt(d, nr, a):
    kreis(d, W / 2, 210, 58, GOLD, a)
    f = font(64)
    b = d.textlength(str(nr), font=f)
    d.text((W * S / 2 - b / 2, (210 - 38) * S), str(nr), font=f, fill=mix(BG, 1) if a > 0.5 else mix(GOLD, a))


def titel(d, t, a):
    r = 190
    kreis(d, W / 2, 640, r, GOLD, a, rand=22)
    pts = []
    for i in range(241):
        x = (-0.66 + 1.32 * i / 240) * r
        pts.append((W / 2 + x, 640 - 0.52 * r * math.exp(-(x / (0.36 * r)) ** 2) * math.cos(2 * math.pi * x / (0.40 * r) - t * 3)))
    linie(d, pts, CREME, 22, a)
    text(d, "Wie kommt die Musik\nins alte Radio?", 980, 76, CREME, a)
    text(d, "UKW-Antenne in 40 Sekunden", 1250, 44, GOLD, a)
    text(d, "RETROWELLE", 1640, 56, CREME, a)
    text(d, "by kranzlab", 1720, 36, GOLD, a)


def schwingung(d, t, a):
    schritt(d, 1, a)
    text(d, "Der Sender-Chip macht\neine Schwingung", 330, 66, CREME, a)
    linie(d, [(x, 960 - 190 * math.sin(2 * math.pi * (x / 400 - t * 0.9))) for x in range(40, W - 39, 4)], GOLD, 12, a)
    linie(d, [(40, 960), (W - 40, 960)], CREME, 2, a * 0.3)
    y = 1260
    linie(d, [(340, y), (740, y)], CREME, 4, a)
    for x, s in ((340, 1), (740, -1)):
        linie(d, [(x + 22 * s, y - 16), (x, y), (x + 22 * s, y + 16)], CREME, 4, a)
    text(d, "eine Welle = 3,41 m", y + 24, 40, CREME, a)
    text(d, "87,9 Millionen Mal pro Sekunde", 1560, 50, GOLD, a)
    text(d, "das sind 87,9 MHz", 1640, 44, CREME, a)


def modulation(d, t, a):
    schritt(d, 2, a)
    text(d, "Die Musik verstellt\ndie Frequenz ein bisschen", 330, 62, CREME, a)
    u = lambda x: x / 900 - t * 0.22
    text(d, "Ton", 640, 40, GRUEN, a)
    linie(d, [(x, 820 - 90 * math.sin(2 * math.pi * u(x))) for x in range(40, W - 39, 4)], GRUEN, 10, a)
    text(d, "Funkwelle", 1010, 40, GOLD, a)
    linie(d, [(x, 1230 - 130 * math.sin(2 * math.pi * x / 64 - 5.5 * math.cos(2 * math.pi * u(x)))) for x in range(40, W - 39, 2)], GOLD, 7, a)
    text(d, "Die Höhe bleibt gleich,\nder Abstand der Wellen ändert sich", 1480, 42, CREME, a)
    text(d, "Frequenzmodulation = FM", 1640, 52, GOLD, a)


def geraet(d, t, a, radio=1.0, ringe=1.0, empfang=0.0):
    sx0, sx1, sy0, sy1 = 150, 930, 1300, 1390
    dx0, dxe, dy = 770, 300, 1316
    for i in range(6):                                       # Feld breitet sich aus
        rad = (t * 70 + i * 110) % 660
        al = a * ringe * (1 - rad / 660) * 0.85
        if al > 0.02:
            box = [((dx0 + dxe) / 2 - 240 - rad) * S, (dy - rad * 0.8) * S, ((dx0 + dxe) / 2 + 240 + rad) * S, (dy + rad * 0.8) * S]
            d.arc(box, 180, 360, fill=mix(GOLD, al), width=6 * S)
    kasten(d, 185, 800, 895, sy0, 70, mix(GRUEN, 0.55), a * radio, rand=GRUEN)
    kasten(d, 240, 990, 730, 1240, 30, mix(CREME, 0.45), a * radio)
    kreis(d, 760, 960, 74, CREME, a * radio)
    kreis(d, 760, 960, 52, GOLD, a * radio)
    ax, ay0, ay1 = 935, 1180, 640                            # Teleskopantenne
    linie(d, [(ax, ay0), (ax, ay1)], CHROM, 9, a * radio)
    if empfang > 0:
        pts = [(ax + 26 * empfang * (i / 50) * math.sin(i * 0.8 - t * 7), ay0 + (ay1 - ay0) * i / 50) for i in range(51)]
        linie(d, pts, ROT, 6, a * empfang)
        for i in range(3):                                   # Lautsprecher
            q = (t * 0.9 + i / 3) % 1
            r = 40 + q * 120
            d.arc([(485 - r) * S, (1115 - r) * S, (485 + r) * S, (1115 + r) * S], -38, 38, fill=mix(CREME, a * empfang * (1 - q)), width=7 * S)
    kasten(d, sx0, sy0, sx1, sy1, 16, DGRUEN, a, rand=GRUEN)
    d.rectangle([610 * S, 1362 * S, 870 * S, 1372 * S], fill=mix(PCB, a))
    d.rectangle([790 * S, 1348 * S, 826 * S, 1362 * S], fill=mix((20, 20, 20), a))
    linie(d, [(dx0, 1362), (dx0, dy), (dxe, dy)], ROT, 9, a)
    ph = math.sin(t * 4)
    for i in range(9):                                       # Ladungen pendeln
        s = (i + 0.5) / 9
        kreis(d, dx0 - (dx0 - dxe) * s + 22 * (1 - s) * ph, dy, 7, CREME, a)
    kreis(d, dxe, dy, 9 + 10 * abs(math.cos(t * 4)), ROT if math.cos(t * 4) > 0 else (120, 170, 220), a)


def draht(d, t, a):
    schritt(d, 3, a)
    text(d, "Im Draht pendeln Ladungen\nhin und her", 330, 62, CREME, a)
    geraet(d, t, a, radio=0.3, ringe=1.0)
    text(d, "Antennendraht, 15 cm", 1420, 40, ROT, a)
    text(d, "Um den Draht entsteht ein Feld,\ndas sich ausbreitet", 1560, 46, GOLD, a)


def empfang(d, t, a):
    schritt(d, 4, a)
    text(d, "Die Antenne des Radios\nfängt das Feld auf", 330, 62, CREME, a)
    geraet(d, t, a, radio=1.0, ringe=0.8, empfang=1.0)
    text(d, "Für das Radio ist das\nein ganz normaler Sender", 1560, 46, GOLD, a)


def schluss(d, t, a):
    text(d, "15 cm Draht.", 620, 96, CREME, a)
    text(d, "Mehr ist die Antenne nicht.", 780, 58, GOLD, a)
    linie(d, [(x, 1050 - 40 * math.exp(-((x - 540) / 380) ** 2) * math.sin(2 * math.pi * (x / 150 - t * 0.6))) for x in range(140, 941, 4)], GOLD, 9, a)
    text(d, "RETROWELLE", 1240, 72, CREME, a)
    text(d, "by kranzlab", 1340, 40, GOLD, a)
    text(d, "the-kra.github.io/RetroWelle", 1560, 40, CREME, a)


SZENEN = [(0, 5, titel), (5, 12, schwingung), (12, 20, modulation), (20, 28, draht), (28, 35, empfang), (35, 40, schluss)]


def bild(t):
    img = Image.new("RGB", (W * S, H * S), BG)
    d = ImageDraw.Draw(img)
    for t0, t1, fn in SZENEN:
        if t0 <= t < t1:
            a = min(1.0, (t - t0) / 0.5, (t1 - t) / 0.5) if fn is not schluss else min(1.0, (t - t0) / 0.5)
            fn(d, t - t0, max(0.0, a))
    return img.reduce(S)


def main():
    ziel = ROOT / "docs" / "antenne_reel.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", "-preset", "slow", "-movflags", "+faststart", str(ziel)],
                          stdin=subprocess.PIPE)
    n = int(DAUER * FPS)
    for i in range(n):
        ff.stdin.write(bild(i / FPS).tobytes())
    ff.stdin.close()
    ff.wait()
    bild(30.5).save(ROOT / "docs" / "antenne_reel.jpg", quality=85)
    print("geschrieben:", ziel, "%d Bilder" % n)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2 and sys.argv[1] == "probe":           # einzelne Bilder zur Kontrolle: reel.py probe 2 8 16 24 31 38
        for t in sys.argv[2:]:
            bild(float(t)).save("/private/tmp/claude-501/s/649581506438/scratchpad/reel_%s.jpg" % t, quality=80)
    else:
        main()
