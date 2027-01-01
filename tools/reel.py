"""Rendert vier vertonte Erklaervideos (hochkant 1080 x 1920) nach docs/reel_1.mp4 ... reel_4.mp4:

  1  Die Traegerwelle: Schwingung, Quarz und Regelschleife, Frequenz einstellen
  2  Die Modulation:   AM und FM, Rolle der Amplitude, Daempfung
  3  Durch die Luft:   Abstrahlung am Draht, Drahtlaenge, Empfang an der Antenne
  4  Im Radio:         Schwingkreis, Empfangsfenster, Begrenzer, Demodulator, Lautsprecher

Aufruf:  python tools/reel.py            alle vier Videos
         python tools/reel.py 2 4        nur diese Teile
         python tools/reel.py probe      nur Einzelbilder in build/reel_probe/ (ohne Stimme)

Stimme: ElevenLabs (Multilingual v2), Schluessel in ~/.elevenlabs_key; die Sprachdateien werden in
tools/stimme/ zwischengespeichert, damit ein neuer Lauf nichts kostet. Braucht Pillow, matplotlib
(nur fuer die Schriftdatei) und ffmpeg.
"""
import hashlib
import json
import math
import subprocess
import sys
import urllib.request
from pathlib import Path

import matplotlib
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS, S = 1080, 1920, 30, 2                       # S = Ueberabtastung fuer glatte Kanten
VOR, NACH = 0.45, 0.7                                  # Luft vor und nach dem Sprechen
BG, CREME, GOLD, ROT, GRUEN, DGRUEN, PCB, CHROM, BLAU, GRAU = ((47, 59, 44), (239, 226, 196), (200, 164, 82), (224, 112, 90), (138, 154, 120),
                                                               (94, 107, 82), (31, 107, 58), (201, 204, 208), (120, 170, 220), (120, 130, 115))
FONT = str(Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans-Bold.ttf")
EL_KEY = Path.home() / ".elevenlabs_key"
EL_STIMME = "XB0fDUnXU5powFXDhCwa"                     # Charlotte
EL_STIL = {"stability": 0.5, "similarity_boost": 0.75, "style": 0.1, "use_speaker_boost": True}
CACHE = ROOT / "tools" / "stimme"
_fonts = {}
NR = [1]                                               # Nummer der laufenden Szene im Kopf


# ------------------------------------------------------------------ Zeichenhilfen
def font(size):
    if size not in _fonts:
        _fonts[size] = ImageFont.truetype(FONT, size * S)
    return _fonts[size]


def mix(farbe, a):
    a = max(0.0, min(1.0, a))
    return tuple(int(BG[i] + (farbe[i] - BG[i]) * a) for i in range(3))


def text(d, zeilen, y, size, farbe, a=1.0, abstand=1.25, x=None):
    for i, z in enumerate(zeilen.split("\n")):
        f = font(size)
        b = d.textlength(z, font=f)
        d.text(((W / 2 if x is None else x) * S - b / 2, (y + i * size * abstand) * S), z, font=f, fill=mix(farbe, a))


def linie(d, pts, farbe, breite, a=1.0):
    d.line([(x * S, y * S) for x, y in pts], fill=mix(farbe, a), width=max(1, int(breite * S)), joint="curve")


def kreis(d, x, y, r, farbe, a=1.0, rand=0):
    box = [(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S]
    if rand:
        d.ellipse(box, outline=mix(farbe, a), width=int(rand * S))
    else:
        d.ellipse(box, fill=mix(farbe, a))


def kasten(d, x0, y0, x1, y1, r, farbe, a=1.0, rand=None):
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=mix(farbe, a) if farbe else None,
                        outline=mix(rand, a) if rand else None, width=4 * S if rand else 0)


def kopf(d, nr, zeilen, a):
    kreis(d, W / 2, 210, 58, GOLD, a)
    f = font(64)
    b = d.textlength(str(nr), font=f)
    d.text((W * S / 2 - b / 2, (210 - 38) * S), str(nr), font=f, fill=mix(BG, 1) if a > 0.5 else mix(GOLD, a))
    text(d, zeilen, 330, 62, CREME, a)


def signet(d, t, a, y=640, r=190):
    kreis(d, W / 2, y, r, GOLD, a, rand=22)
    pts = []
    for i in range(241):
        x = (-0.66 + 1.32 * i / 240) * r
        pts.append((W / 2 + x, y - 0.52 * r * math.exp(-(x / (0.36 * r)) ** 2) * math.cos(2 * math.pi * x / (0.40 * r) - t * 3)))
    linie(d, pts, CREME, 22, a)


def marke(d, a):
    text(d, "RETROWELLE", 1660, 52, CREME, a)
    text(d, "by kranzlab", 1735, 34, GOLD, a)


def u(x, t):                                           # laufender Ton
    return x / 900 - t * 0.22


def ton(x, t):
    return math.sin(2 * math.pi * u(x, t))


def fm(x, t):                                          # Traeger, dessen Frequenz dem Ton folgt (eng = Ton oben)
    return math.sin(2 * math.pi * x / 64 - 5.5 * math.cos(2 * math.pi * u(x, t)))


def stoer(x, t):                                       # Stoerungen, die an der Hoehe zupfen
    return 0.55 * math.sin(x * 0.11 + t * 2.3) * math.sin(x * 0.027 + 1.0) + (0.9 if math.sin(x * 0.041 + t * 1.7) > 0.93 else 0.0)


XS = range(40, W - 39, 2)


def titel(haupt, unter):
    def f(d, t, a):
        signet(d, t, a)
        text(d, haupt, 980, 74, CREME, a)
        text(d, unter, 1250, 44, GOLD, a)
        marke(d, a)
    return f


def schluss(gross, klein, weiter, size=80):
    def f(d, t, a):
        text(d, gross, 540 if size == 80 else 470, size, CREME, a)
        text(d, klein, 800, 48, GOLD, a)
        linie(d, [(x, 1040 - 40 * math.exp(-((x - 540) / 380) ** 2) * math.sin(2 * math.pi * (x / 150 - t * 0.6))) for x in range(140, 941, 4)], GOLD, 9, a)
        text(d, weiter, 1220, 54, CREME, a)
        marke(d, a)
    return f


def pfeil(d, pts, farbe, a):
    linie(d, pts, farbe, 5, a)
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    w = math.atan2(y1 - y0, x1 - x0)
    for dw in (2.6, -2.6):
        linie(d, [(x1, y1), (x1 + 22 * math.cos(w + dw), y1 + 22 * math.sin(w + dw))], farbe, 5, a)


def block(d, x0, y0, x1, y1, zeilen, a, rand=GRUEN, size=38):
    kasten(d, x0, y0, x1, y1, 18, DGRUEN, a, rand=rand)
    n = zeilen.count("\n") + 1
    text(d, zeilen, (y0 + y1) / 2 - n * size * 0.62, size, CREME, a, x=(x0 + x1) / 2)


def s_quarz(d, t, a):
    kopf(d, NR[0], "Ein Quarz gibt\nden Takt", a)
    block(d, 120, 560, 460, 690, "Quarz außen\n24 MHz fest", a, rand=GOLD, size=34)
    linie(d, [(x, 625 - 40 * math.sin(2 * math.pi * (x / 110 - t * 0.8))) for x in range(500, 961, 2)], GOLD, 6, a)
    block(d, 370, 820, 710, 940, "Vergleicher", a)
    block(d, 120, 1080, 460, 1210, "Oszillator\nim Chip", a)
    wackel = 0.22 * math.exp(-t * 0.55) * math.sin(t * 3.2)
    linie(d, [(x, 1145 - 40 * math.sin(2 * math.pi * ((x - 500) / (34 * (1 + wackel)) - t * 2.4))) for x in range(500, 961, 2)], CREME, 5, a)
    pfeil(d, [(290, 690), (290, 760), (540, 760), (540, 820)], GOLD, a)
    pfeil(d, [(200, 1080), (200, 880), (370, 880)], CREME, a)
    pfeil(d, [(620, 940), (620, 1010), (400, 1010), (400, 1080)], ROT, a)
    text(d, "geteilt", 940, 32, CREME, a, x=110)
    text(d, "regelt nach", 990, 34, ROT, a, x=800)
    text(d, "nur Takt, wird nie gesendet", 720, 32, GOLD, a, x=730)
    text(d, "macht den Träger", 1240, 32, CREME, a, x=730)
    text(d, "Die Regelschleife (PLL) hält\nden Oszillator fest", 1370, 44, CREME, a)
    text(d, "Träger so genau wie der Quarz", 1560, 50, GOLD, a)


def s_kanal(d, t, a):
    kopf(d, NR[0], "Der Chip bekommt\ndie Frequenz als Zahl", a)
    q = min(1.0, t / 2.5)
    q = 1 - (1 - q) ** 3
    f = 98.0 + (87.9 - 98.0) * q
    text(d, ("%.1f MHz" % f).replace(".", ","), 560, 96, GOLD, a)
    x0, x1, y = 120, 960, 820
    fx = lambda mhz: x0 + (x1 - x0) * (mhz - 87.5) / 20.5
    linie(d, [(x0, y), (x1, y)], CREME, 4, a)
    for i in range(42):
        mhz = 87.5 + i * 0.5
        linie(d, [(fx(mhz), y), (fx(mhz), y - (26 if i % 5 == 1 else 12))], CREME, 3, a * 0.8)
    for mhz in (88, 93, 98, 103, 108):
        text(d, str(mhz), y + 14, 32, CREME, a * 0.8, x=fx(mhz))
    d.polygon([(fx(f) * S, (y - 34) * S), ((fx(f) - 20) * S, (y - 80) * S), ((fx(f) + 20) * S, (y - 80) * S)], fill=mix(ROT, a))
    block(d, 130, 1030, 430, 1160, "ESP32", a)
    block(d, 650, 1030, 950, 1160, "Sender-Chip\nQN8027", a, rand=GOLD, size=32)
    pfeil(d, [(430, 1095), (650, 1095)], GOLD, a)
    text(d, "Kanal 238", 1030, 32, GOLD, a, x=540)
    text(d, "76 MHz + 238 × 0,05 MHz = 87,9 MHz", 1280, 40, CREME, a)
    text(d, "Zwei Taster stellen um –\nin Schritten von 0,1 MHz", 1420, 44, CREME, a)
    text(d, "87,5 bis 108 MHz", 1600, 52, GOLD, a)


def s_daempf(d, t, a):
    kopf(d, NR[0], "Zu stark?\nDämpfen", a)
    w = lambda x: math.sin(2 * math.pi * x / 44 - 4.5 * math.cos(2 * math.pi * u(x, t)))
    text(d, "vom Sender", 640, 38, CREME, a, x=250)
    text(d, "zur Antenne", 640, 38, CREME, a, x=830)
    linie(d, [(x, 900 - 150 * w(x)) for x in range(50, 441, 2)], GOLD, 6, a)
    block(d, 460, 830, 620, 970, "20 dB", a, rand=GOLD)
    linie(d, [(x, 900 - 15 * w(x)) for x in range(640, 1031, 2)], GOLD, 6, a)
    for x, z in ((250, "Spannung 100 %"), (830, "Spannung 10 %")):
        text(d, z, 1110, 36, CREME, a, x=x)
    text(d, "Leistung 1 %", 1160, 36, CREME, a, x=830)
    text(d, "Nur Widerstände, kein Filter:\nnur die Höhe wird kleiner", 1330, 46, CREME, a)
    text(d, "Abstände gleich – Musik bleibt", 1520, 48, GOLD, a)
    text(d, "Nur die Reichweite sinkt", 1610, 44, CREME, a)


def e_fenster(d, t, a):
    kopf(d, NR[0], "Das Radio hört\nauf ein Fenster", a)
    pos = lambda tt: math.sin(2 * math.pi * 0.32 * tt)
    y = 1000
    linie(d, [(70, y), (1010, y)], CREME, 4, a)
    kasten(d, 390, 640, 690, y, 26, mix(GOLD, 0.16), a, rand=GOLD)
    text(d, "Fenster: 200 kHz", 570, 40, GOLD, a)
    for x in (150, 930):
        linie(d, [(x, y), (x, 800)], GRAU, 12, a)
        text(d, "Nachbar", y + 16, 32, GRAU, a, x=x)
    sx = 540 + 105 * pos(t)
    linie(d, [(sx, y), (sx, 690)], GOLD, 16, a)
    linie(d, [(540, y), (540, y + 26)], CREME, 4, a)
    text(d, "87,9 MHz", y + 34, 36, CREME, a, x=540)
    linie(d, [(140 + i * 4, 1260 - 70 * pos(t - (200 - i) * 4 / 260)) for i in range(201)], GRUEN, 9, a)
    kreis(d, 940, 1260 - 70 * pos(t), 14, GRUEN, a)
    text(d, "Musik", 1140, 36, GRUEN, a, x=190)
    text(d, "Der Sender pendelt im Fenster –\nweniger als ein Tausendstel", 1420, 44, CREME, a)
    text(d, "Das Pendeln ist die Musik", 1600, 52, GOLD, a)


# ------------------------------------------------------------------ Teil 1: Senden
def s_schwingung(d, t, a):
    kopf(d, NR[0], "Ein Oszillator im Chip\nerzeugt den Träger", a)
    linie(d, [(x, 960 - 190 * math.sin(2 * math.pi * (x / 400 - t * 0.9))) for x in XS], GOLD, 12, a)
    linie(d, [(40, 960), (W - 40, 960)], CREME, 2, a * 0.3)
    y = 1260
    linie(d, [(340, y), (740, y)], CREME, 4, a)
    for x, s in ((340, 1), (740, -1)):
        linie(d, [(x + 22 * s, y - 16), (x, y), (x + 22 * s, y + 16)], CREME, 4, a)
    text(d, "eine Welle = 3,41 m", y + 24, 40, CREME, a)
    text(d, "87,9 Millionen Mal pro Sekunde", 1540, 50, GOLD, a)
    text(d, "Die Trägerwelle – noch ohne Musik", 1620, 44, CREME, a)


def zutaten(d, t, a, per):
    """Obere zwei Zeilen der Modulationsbilder: Traeger allein und Musik."""
    text(d, "1  Träger allein", 560, 36, GOLD, a * 0.8)
    linie(d, [(x, 670 - 48 * math.sin(2 * math.pi * x / per)) for x in XS], GOLD, 4, a * 0.6)
    text(d, "2  Musik", 760, 36, GRUEN, a)
    linie(d, [(x, 880 - 55 * ton(x, t)) for x in XS], GRUEN, 9, a)


def s_am(d, t, a):
    kopf(d, NR[0], "Wie kommt die Musik\nauf den Träger?", a)
    zutaten(d, t, a, 34)
    text(d, "Idee: die Musik ändert die Höhe", 975, 36, CREME, a)
    linie(d, [(x, 1200 - 85 * (1 + 0.65 * ton(x, t)) * math.sin(2 * math.pi * x / 34)) for x in XS], GOLD, 5, a)
    linie(d, [(x, 1200 - 85 * (1 + 0.65 * ton(x, t))) for x in XS], GRUEN, 3, a * 0.7)
    text(d, "Amplitudenmodulation = AM\n(Mittelwelle)", 1420, 44, CREME, a)
    text(d, "UKW macht es anders", 1590, 52, GOLD, a)


def s_fm(d, t, a):
    kopf(d, NR[0], "UKW: die Musik verstellt\ndie Frequenz", a)
    zutaten(d, t, a, 64)
    text(d, "3  gesendete Welle = Träger + Musik", 975, 36, CREME, a)
    linie(d, [(x, 1190 - 120 * fm(x, t)) for x in XS], GOLD, 7, a)
    text(d, "Musik oben: enger – Musik unten: weiter\nDie Höhe bleibt gleich", 1420, 40, CREME, a)
    text(d, "Frequenzmodulation = FM", 1600, 52, GOLD, a)


def abschneiden(d, t, a, oben, unten):
    g = 78
    text(d, oben, 540, 40, ROT, a)
    linie(d, [(x, 810 - 80 * (fm(x, t) * (1 + stoer(x, t)))) for x in XS], GOLD, 5, a)
    for yy in (810 - g, 810 + g):
        for x0 in range(40, W - 40, 36):
            linie(d, [(x0, yy), (x0 + 18, yy)], CREME, 3, a * 0.7)
    text(d, unten, 1020, 40, GRUEN, a)
    linie(d, [(x, 1210 - max(-g, min(g, 100 * fm(x, t) * (1 + stoer(x, t)) * 1.6))) for x in XS], GOLD, 5, a)


def s_amplitude(d, t, a):
    kopf(d, NR[0], "Und die Höhe\nder Welle?", a)
    abschneiden(d, t, a, "Störungen zupfen an der Höhe", "Das Radio schneidet sie ab")
    text(d, "Amplitude = Stärke und Reichweite", 1440, 44, CREME, a)
    text(d, "Die Musik steckt in der Frequenz", 1600, 48, GOLD, a)


def geraet(d, t, a, radio=1.0, ringe=1.0, empfang=0.0, magnet=0.0):
    sx0, sx1, sy0, sy1 = 150, 930, 1300, 1390
    dx0, dxe, dy = 770, 300, 1316
    for i in range(6):                                       # elektrisches Feld breitet sich aus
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
    kasten(d, sx0, sy0, sx1, sy1, 16, DGRUEN, a, rand=GRUEN)
    d.rectangle([610 * S, 1362 * S, 870 * S, 1372 * S], fill=mix(PCB, a))
    d.rectangle([790 * S, 1348 * S, 826 * S, 1362 * S], fill=mix((20, 20, 20), a))
    linie(d, [(dx0, 1362), (dx0, dy), (dxe, dy)], ROT, 9, a)
    ph = math.sin(t * 4)
    if magnet > 0:                                           # magnetisches Feld: Ringe um den Draht, staerkster Strom am Fusspunkt
        for xm, st in ((700, 1.0), (580, 0.75), (460, 0.5)):
            r = 34 + 26 * abs(ph) * st
            d.ellipse([(xm - 16) * S, (dy - r) * S, (xm + 16) * S, (dy + r) * S], outline=mix(BLAU, a * magnet * (0.35 + 0.65 * abs(ph))), width=5 * S)
    for i in range(9):                                       # Ladungen pendeln
        s = (i + 0.5) / 9
        kreis(d, dx0 - (dx0 - dxe) * s + 22 * (1 - s) * ph, dy, 7, CREME, a)
    kreis(d, dxe, dy, 9 + 10 * abs(math.cos(t * 4)), ROT if math.cos(t * 4) > 0 else BLAU, a)


def s_abstrahlen(d, t, a):
    kopf(d, NR[0], "Der Draht\nstrahlt ab", a)
    geraet(d, t, a, radio=0.25, ringe=1.0, magnet=1.0)
    text(d, "elektrisches Feld – von der Spannung", 700, 40, GOLD, a)
    text(d, "magnetisches Feld – vom Strom", 1410, 40, BLAU, a)
    text(d, "Beide wechseln, erzeugen sich gegenseitig neu\nund wandern als Funkwelle davon", 1520, 38, CREME, a)


def s_stab(d, t, a):
    kopf(d, NR[0], "Wie lang soll\nder Draht sein?", a)
    x_ende, breite, amp, k = 940, 800, 105, math.pi / 2 / 800     # 800 Pixel = eine Viertelwelle = 85 cm
    ph = math.cos(t * 3.2)
    for y, laenge, titel_, farbe in ((760, 800, "Viertelwelle: 85 cm", GOLD), (1170, 141, "Unser Draht: 15 cm", ROT)):
        text(d, titel_, y - 190, 40, farbe, a)
        for vz in (1, -1):                                        # gestrichelt: die ganze Viertelwelle als Massstab
            for x0 in range(0, breite, 28):
                linie(d, [(x_ende - x, y - vz * amp * math.sin(k * x)) for x in range(x0, min(breite, x0 + 15), 3)], GRAU, 3, a)
        pts = [(x_ende - x, y - amp * math.sin(k * x) * ph) for x in range(0, laenge + 1, 3)]
        d.polygon([(px * S, py * S) for px, py in pts + [(x_ende - laenge, y), (x_ende, y)]], fill=mix(GOLD, a * 0.3))
        linie(d, pts, GOLD, 6, a)
        linie(d, [(x_ende - laenge, y), (x_ende, y)], farbe, 10, a)
        kasten(d, x_ende - laenge - 26, y - 18, x_ende - laenge, y + 18, 5, DGRUEN, a, rand=GRUEN)
    text(d, "Strom", 610, 32, GOLD, a, x=260)
    text(d, "offenes Ende:\nStrom null", 800, 28, CREME, a, x=930)
    text(d, "Sender", 1200, 28, CREME, a, x=700)
    text(d, "λ/4 = 3,41 m : 4 = 85 cm", 1370, 46, CREME, a)
    text(d, "Kurzer Draht: nur ein Stück der Welle", 1480, 40, CREME, a)
    text(d, "strahlt schwach – hier gewollt", 1600, 50, GOLD, a)


# ------------------------------------------------------------------ Teil 2: Empfangen
def e_antenne(d, t, a):
    kopf(d, NR[0], "Die Welle trifft\ndie Antenne", a)
    ax = 700
    for i in range(7):                                       # Wellenfronten von links
        x = 60 + (t * 120 + i * 100) % 640
        al = a * (0.25 + 0.75 * x / 700)
        d.arc([(x - 520) * S, 620 * S, (x + 60) * S, 1340 * S], -32, 32, fill=mix(GOLD, al), width=7 * S)
    linie(d, [(ax, 640), (ax, 1300)], CHROM, 12, a)
    ph = math.sin(t * 5)
    for i in range(8):                                       # Elektronen im Stab
        kreis(d, ax, 700 + i * 78 + 30 * ph, 9, CREME, a)
    kasten(d, ax - 130, 1300, ax + 130, 1420, 18, DGRUEN, a, rand=GRUEN)
    linie(d, [(ax - 100 + i * 4, 1360 - 26 * math.sin(i * 0.5 - t * 9)) for i in range(51)], ROT, 5, a)
    text(d, "Elektronen", 860, 36, CREME, a, x=900)
    text(d, "pendeln", 905, 36, CREME, a, x=900)
    text(d, "Das elektrische Feld schiebt die Elektronen –\nStrom fließt, am Fuß entsteht Spannung", 1500, 38, CREME, a)
    text(d, "nur ein paar Millionstel Volt", 1620, 44, GOLD, a)


def e_schwingkreis(d, t, a):
    kopf(d, NR[0], "Ein Schwingkreis\nwählt den Sender", a)
    for y, per, farbe, al in ((700, 58, GRAU, 0.9), (820, 40, GOLD, 1.0), (940, 27, GRAU, 0.9)):
        linie(d, [(x, y - 38 * math.sin(2 * math.pi * (x / per - t * 1.4))) for x in range(50, 401, 2)], farbe, 6, a * al)
    kasten(d, 430, 690, 650, 950, 22, DGRUEN, a, rand=GOLD)
    for i in range(4):                                       # Spule
        d.arc([(470 + i * 22) * S, 740 * S, (502 + i * 22) * S, 800 * S], 180, 360, fill=mix(CREME, a), width=5 * S)
    linie(d, [(520, 850), (520, 900)], CREME, 6, a)          # Kondensator
    linie(d, [(560, 850), (560, 900)], CREME, 6, a)
    text(d, "L   C", 905, 30, GOLD, a, x=540)
    linie(d, [(x, 820 - 62 * math.sin(2 * math.pi * (x / 40 - t * 1.4))) for x in range(680, 1031, 2)], GOLD, 7, a)
    x0, y0 = 140, 1400                                       # Resonanzkurve
    linie(d, [(x0, y0), (940, y0)], CREME, 3, a * 0.6)
    linie(d, [(x0 + i * 4, y0 - 250 / (1 + ((i * 4 - 400) / 38) ** 2)) for i in range(201)], GOLD, 7, a)
    text(d, "87,9 MHz", 1090, 40, GOLD, a)
    text(d, "andere Sender", y0 + 18, 34, GRAU, a, x=250)
    text(d, "andere Sender", y0 + 18, 34, GRAU, a, x=830)
    text(d, "Er schwingt nur bei seiner Frequenz mit –\nam Drehknopf stellst du sie ein", 1540, 40, CREME, a)


def e_begrenzer(d, t, a):
    kopf(d, NR[0], "Verstärken und\nabschneiden", a)
    abschneiden(d, t, a, "verstärkt, mit Störungen in der Höhe", "oben und unten abgeschnitten")
    text(d, "Die Frequenz bleibt erhalten –\nund damit die Musik", 1460, 44, CREME, a)
    text(d, "Darum rauscht UKW so wenig", 1620, 48, GOLD, a)


def e_demodulator(d, t, a):
    kopf(d, NR[0], "Der Demodulator misst\ndie Frequenz", a)
    text(d, "empfangene Welle = Träger + Musik", 610, 38, GOLD, a)
    linie(d, [(x, 800 - 110 * fm(x, t)) for x in XS], GOLD, 6, a)
    n = len(XS)
    k = int(n * min(1.0, 0.25 + t / 6))
    text(d, "Musik", 1010, 40, GRUEN, a)
    linie(d, [(x, 1200 - 100 * ton(x, t)) for x in list(XS)[:max(2, k)]], GRUEN, 10, a)
    text(d, "eng = Spannung rauf\nweit = Spannung runter", 1440, 44, CREME, a)
    text(d, "Die Musik ist wieder da", 1620, 50, GOLD, a)


def e_lautsprecher(d, t, a):
    kopf(d, NR[0], "Verstärker und\nLautsprecher", a)
    cx, cy = 360, 940
    aus = 18 * math.sin(t * 9)
    d.polygon([((cx - 60) * S, (cy - 70) * S), ((cx + 110 + aus) * S, (cy - 210) * S), ((cx + 110 + aus) * S, (cy + 210) * S), ((cx - 60) * S, (cy + 70) * S)], fill=mix(CREME, a * 0.85))
    kasten(d, cx - 150, cy - 80, cx - 60, cy + 80, 12, DGRUEN, a, rand=GRUEN)
    for i in range(4):
        q = (t * 0.9 + i / 4) % 1
        r = 240 + q * 380
        d.arc([(cx + 40 - r) * S, (cy - r) * S, (cx + 40 + r) * S, (cy + r) * S], -30, 30, fill=mix(GOLD, a * (1 - q)), width=9 * S)
    linie(d, [(x, 1330 - 70 * ton(x, t * 2)) for x in XS], GRUEN, 9, a)
    text(d, "Die Membran bewegt die Luft", 1480, 46, CREME, a)
    text(d, "Du hörst Musik", 1600, 56, GOLD, a)


def e_schluss(d, t, a):
    for i, (z, f) in enumerate((("Schwingen", CREME), ("Verschieben", CREME), ("Abstrahlen", CREME), ("Auffangen", CREME), ("Zurückrechnen", CREME))):
        al = a * max(0.0, min(1.0, (t - 0.3 - i * 0.9) / 0.4))
        text(d, z, 420 + i * 120, 70, f, al)
    text(d, "Das ist UKW.", 1140, 84, GOLD, a)
    linie(d, [(x, 1370 - 40 * math.exp(-((x - 540) / 380) ** 2) * math.sin(2 * math.pi * (x / 150 - t * 0.6))) for x in range(140, 941, 4)], GOLD, 9, a)
    marke(d, a)


REELS = {
    "1": [
        (titel("Wie kommt Musik\ndurch die Luft?", "Teil 1 von 4: Die Trägerwelle"),
         "Wie kommt Musik durch die Luft in ein altes Radio? Teil eins von vier: die Trägerwelle."),
        (s_schwingung, "Im Sender-Chip sitzt ein Oszillator. Er erzeugt eine Spannung, die sehr schnell schwingt: fast achtundachtzig Millionen Mal pro Sekunde. Das ist die Trägerwelle, kurz Träger. Noch ganz ohne Musik."),
        (s_quarz, "Woher kommt diese Frequenz? Außen am Chip sitzt ein Quarz. Er schwingt sehr genau, aber nur mit vierundzwanzig Megahertz. Gesendet wird er nie, er gibt nur den Takt. Der Oszillator im Chip ist verstellbar, aber ungenau. Eine Regelschleife vergleicht beide ständig und regelt nach. So wird der Träger so genau wie der Quarz."),
        (s_kanal, "Welche Frequenz es sein soll, sagt der Mikrocontroller dem Chip als Zahl. Kanal zweihundertachtunddreißig ergibt siebenundachtzig Komma neun Megahertz. Mit zwei Tastern stellst du sie in kleinen Schritten um."),
        (schluss("Die Trägerwelle\nsteht.", "87,9 MHz, genau wie der Quarz", "Teil 2: Die Musik\nkommt dazu"),
         "Die Trägerwelle steht. Im nächsten Teil kommt die Musik dazu."),
    ],
    "2": [
        (titel("Wie kommt die Musik\nauf den Träger?", "Teil 2 von 4: Die Modulation"),
         "Teil zwei von vier: die Modulation. Wie kommt die Musik auf den Träger?"),
        (s_am, "Jetzt muss die Musik auf den Träger. Oben siehst du den Träger allein, darunter die Musik. Man könnte den Träger im Takt der Musik höher und niedriger machen. Das heißt Amplitudenmodulation, wie bei der Mittelwelle. UKW macht es anders."),
        (s_fm, "Bei UKW bleibt die Höhe gleich. Die Musik verstellt stattdessen die Frequenz des Trägers. Ist die Spannung der Musik gerade oben, schwingt er schneller, und die Wellen liegen enger. Ist sie unten, schwingt er langsamer, und die Wellen liegen weiter. Das Ergebnis ist die gesendete Welle: Träger und Musik in einem. Das ist Frequenzmodulation, kurz F M."),
        (s_amplitude, "Und die Höhe, also die Amplitude? Sie trägt keine Musik. Sie bestimmt nur, wie stark der Sender ist und wie weit er reicht. Ganz ohne geht es also nicht. Aber Störungen, die an der Höhe zupfen, schneidet das Radio einfach ab."),
        (s_daempf, "Ist der Sender zu stark, dämpft man ihn mit drei Widerständen. Das ist kein Filter: Widerstände behandeln alle Frequenzen gleich. Sie machen nur die Höhe der Welle kleiner. Die Abstände bleiben gleich, und damit auch die Musik."),
        (schluss("Frequenz = Musik", "Amplitude = Reichweite", "Teil 3: Ab in die Luft"),
         "Die Frequenz trägt die Musik. Die Amplitude bestimmt die Reichweite. Im nächsten Teil geht es in die Luft."),
    ],
    "3": [
        (titel("Vom Draht durch\ndie Luft zur Antenne", "Teil 3 von 4: Senden und Auffangen"),
         "Teil drei von vier: vom Draht durch die Luft zur Antenne."),
        (s_abstrahlen, "Die gesendete Welle, also Träger samt Musik, läuft in ein Stück Draht. Die Wechselspannung treibt dort Ladungen hin und her, es fließt ein Wechselstrom. Die Spannung erzeugt ein elektrisches Feld, der Strom ein magnetisches. Beide wechseln ständig, erzeugen sich gegenseitig neu und wandern so gemeinsam als Funkwelle davon."),
        (s_stab, "Wie lang soll der Draht sein? Am offenen Ende kann kein Strom fließen. Von dort zurück wächst der Strom wie ein Stück Sinuswelle. Nach einer Viertelwelle, das sind bei uns fünfundachtzig Zentimeter, ist er am größten. So lang strahlt ein Draht am besten. Unser Draht hat nur fünfzehn Zentimeter. Er nutzt nur ein kleines Stück der Welle und strahlt viel schwächer. Genau das wollen wir, denn das Radio steht direkt darüber."),
        (e_antenne, "Die Funkwelle trifft die Antenne des Radios. Ihr elektrisches Feld schiebt die Elektronen im Metallstab hin und her. So fließt wieder ein Wechselstrom, und am Fuß der Antenne entsteht eine Wechselspannung. Winzig klein: nur ein paar Millionstel Volt."),
        (schluss("Strom und Spannung\n→ zwei Felder →\nStrom und Spannung", "15 cm Draht genügen zum Senden", "Teil 4: Was das Radio\ndaraus macht", size=64),
         "Aus Strom und Spannung im Draht werden zwei Felder. Und aus den Feldern werden in der Antenne wieder Strom und Spannung. Im letzten Teil: was das Radio daraus macht."),
    ],
    "4": [
        (titel("Wie wird aus Spannung\nwieder Musik?", "Teil 4 von 4: Im Radio"),
         "Teil vier von vier: im Radio. Wie wird aus der Spannung wieder Musik?"),
        (e_schwingkreis, "In der Luft sind viele Sender gleichzeitig. Ein Schwingkreis aus Spule und Kondensator sucht einen davon aus. Er schwingt nur bei seiner eigenen Frequenz mit. Am Drehknopf stellst du sie ein."),
        (e_fenster, "Aber die Frequenz des Senders pendelt doch? Ja, nur ganz wenig: weniger als ein Tausendstel. Das Radio hört nicht auf einen Punkt, sondern auf ein Fenster. Der Sender pendelt darin hin und her, und genau dieses Pendeln ist die Musik."),
        (e_begrenzer, "Dann wird das Signal verstärkt und oben und unten abgeschnitten. Störungen sitzen in der Höhe der Welle. Die Musik steckt in der Frequenz, und die bleibt erhalten. Darum rauscht UKW so wenig."),
        (e_demodulator, "Der Demodulator misst, wie schnell die Welle gerade schwingt. Schnell heißt: Spannung rauf. Langsam heißt: Spannung runter. Der Träger fällt dabei weg, übrig bleibt die Musik."),
        (e_lautsprecher, "Der Tonverstärker macht daraus genug Strom für den Lautsprecher. Die Membran bewegt die Luft. Und du hörst Musik."),
        (e_schluss, "Schwingen, verschieben, abstrahlen, auffangen, zurückrechnen. Das ist UKW. RetroWelle, bei Kranzlab."),
    ],
}


# ------------------------------------------------------------------ Stimme und Schnitt
def lauf(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def stimme(texte, i):
    """Sprachdatei fuer Satz i (mit Nachbarsaetzen als Kontext). Liefert Pfad zur MP3."""
    t = texte[i]
    ziel = CACHE / (hashlib.sha1(("%s|%s|%s" % (EL_STIMME, EL_STIL, t)).encode()).hexdigest()[:16] + ".mp3")
    CACHE.mkdir(exist_ok=True)
    if not ziel.exists():
        daten = json.dumps({"text": t, "model_id": "eleven_multilingual_v2", "language_code": "de",
                            "previous_text": texte[i - 1] if i else "", "next_text": texte[i + 1] if i + 1 < len(texte) else "",
                            "voice_settings": EL_STIL}).encode()
        req = urllib.request.Request("https://api.elevenlabs.io/v1/text-to-speech/%s?output_format=mp3_44100_128" % EL_STIMME, data=daten, method="POST",
                                     headers={"xi-api-key": EL_KEY.read_text().strip(), "Content-Type": "application/json"})
        ziel.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    return ziel


def laenge(pfad):
    return float(lauf(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(pfad)]).strip())


def bild(szenen, grenzen, t):
    img = Image.new("RGB", (W * S, H * S), BG)
    d = ImageDraw.Draw(img)
    for (fn, _), (t0, t1) in zip(szenen, grenzen):
        if t0 <= t < t1:
            letzte = t1 == grenzen[-1][1]
            a = min(1.0, (t - t0) / 0.4) if letzte else min(1.0, (t - t0) / 0.4, (t1 - t) / 0.4)
            NR[0] = grenzen.index((t0, t1))
            fn(d, t - t0, max(0.0, a))
    return img.reduce(S)


def render(name):
    szenen = REELS[name]
    texte = [s[1] for s in szenen]
    tmp = ROOT / "build" / "reel"
    tmp.mkdir(parents=True, exist_ok=True)
    grenzen, teile, t = [], [], 0.0
    for i in range(len(szenen)):
        mp3 = stimme(texte, i)
        dauer = VOR + laenge(mp3) + NACH + (1.5 if i == len(szenen) - 1 else 0.0)
        wav = tmp / ("%s_%02d.wav" % (name, i))
        lauf(["ffmpeg", "-y", "-v", "error", "-i", str(mp3), "-af", "adelay=%d:all=1,apad,loudnorm=I=-16:TP=-1.5" % int(VOR * 1000),
              "-t", "%.3f" % dauer, "-ar", "48000", "-ac", "2", str(wav)])
        teile.append(wav)
        grenzen.append((t, t + dauer))
        t += dauer
    liste = tmp / (name + ".txt")
    liste.write_text("".join("file '%s'\n" % p for p in teile))
    ton_wav = tmp / (name + ".wav")
    lauf(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(liste), "-c", "copy", str(ton_wav)])
    ziel = ROOT / "docs" / ("reel_%s.mp4" % name)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                           "-i", str(ton_wav), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", "-preset", "slow", "-c:a", "aac", "-b:a", "128k",
                           "-shortest", "-movflags", "+faststart", str(ziel)], stdin=subprocess.PIPE)
    n = int(t * FPS)
    for i in range(n):
        ff.stdin.write(bild(szenen, grenzen, i / FPS).tobytes())
    ff.stdin.close()
    ff.wait()
    mitte = 2
    bild(szenen, grenzen, (grenzen[mitte][0] + grenzen[mitte][1]) / 2).save(ROOT / "docs" / ("reel_%s.jpg" % name), quality=85)
    print("geschrieben: %s  %.1f s, %d Szenen" % (ziel, t, len(szenen)))


def probe():
    ziel = ROOT / "build" / "reel_probe"
    ziel.mkdir(parents=True, exist_ok=True)
    for name, szenen in REELS.items():
        grenzen = [(i * 8.0, i * 8.0 + 8.0) for i in range(len(szenen))]
        reihe = [bild(szenen, grenzen, i * 8.0 + 4.0).reduce(3) for i in range(len(szenen))]
        blatt = Image.new("RGB", (sum(b.width for b in reihe), reihe[0].height), BG)
        x = 0
        for b in reihe:
            blatt.paste(b, (x, 0))
            x += b.width
        blatt.save(ziel / (name + ".jpg"), quality=80)
        print("Probe:", ziel / (name + ".jpg"))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "probe":
        probe()
    else:
        for n in (sys.argv[1:] or list(REELS)):
            render(n)
