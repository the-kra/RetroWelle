"""Rendert zwei vertonte Erklaervideos (hochkant 1080 x 1920):

  docs/reel_senden.mp4      Teil 1: Schwingung, Modulation (AM/FM), Rolle der Amplitude, Abstrahlung
  docs/reel_empfangen.mp4   Teil 2: Antenne, Schwingkreis, Begrenzer, Demodulator, Lautsprecher

Aufruf:  python tools/reel.py            beide Videos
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


# ------------------------------------------------------------------ Teil 1: Senden
def s_titel(d, t, a):
    signet(d, t, a)
    text(d, "Wie kommt Musik\ndurch die Luft?", 980, 80, CREME, a)
    text(d, "Teil 1: So sendet ein UKW-Sender", 1250, 44, GOLD, a)
    marke(d, a)


def s_schwingung(d, t, a):
    kopf(d, 1, "Im Sender-Chip schwingt\neine Spannung", a)
    linie(d, [(x, 960 - 190 * math.sin(2 * math.pi * (x / 400 - t * 0.9))) for x in XS], GOLD, 12, a)
    linie(d, [(40, 960), (W - 40, 960)], CREME, 2, a * 0.3)
    y = 1260
    linie(d, [(340, y), (740, y)], CREME, 4, a)
    for x, s in ((340, 1), (740, -1)):
        linie(d, [(x + 22 * s, y - 16), (x, y), (x + 22 * s, y + 16)], CREME, 4, a)
    text(d, "eine Welle = 3,41 m", y + 24, 40, CREME, a)
    text(d, "87,9 Millionen Mal pro Sekunde", 1540, 50, GOLD, a)
    text(d, "Das ist die Trägerwelle", 1620, 44, CREME, a)


def s_am(d, t, a):
    kopf(d, 2, "Wie kommt die Musik\nauf die Welle?", a)
    text(d, "Ton", 610, 40, GRUEN, a)
    linie(d, [(x, 760 - 70 * ton(x, t)) for x in XS], GRUEN, 9, a)
    text(d, "Idee 1: die Höhe ändern", 930, 42, CREME, a)
    linie(d, [(x, 1170 - 95 * (1 + 0.65 * ton(x, t)) * math.sin(2 * math.pi * x / 34)) for x in XS], GOLD, 5, a)
    linie(d, [(x, 1170 - 95 * (1 + 0.65 * ton(x, t))) for x in XS], GRUEN, 3, a * 0.7)
    text(d, "Amplitudenmodulation = AM\n(Mittelwelle)", 1400, 44, CREME, a)
    text(d, "UKW macht es anders", 1580, 52, GOLD, a)


def s_fm(d, t, a):
    kopf(d, 3, "UKW verschiebt\ndie Frequenz", a)
    text(d, "Ton", 610, 40, GRUEN, a)
    linie(d, [(x, 790 - 90 * ton(x, t)) for x in XS], GRUEN, 10, a)
    text(d, "Funkwelle", 990, 40, GOLD, a)
    linie(d, [(x, 1210 - 130 * fm(x, t)) for x in XS], GOLD, 7, a)
    text(d, "Höhe bleibt gleich –\nmal enger, mal weiter", 1440, 44, CREME, a)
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
    kopf(d, 4, "Und die Höhe\nder Welle?", a)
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
    kopf(d, 5, "Der Draht\nstrahlt ab", a)
    geraet(d, t, a, radio=0.25, ringe=1.0, magnet=1.0)
    text(d, "elektrisches Feld", 700, 40, GOLD, a)
    text(d, "magnetisches Feld", 1410, 40, BLAU, a)
    text(d, "Ladungen pendeln im Draht –\nbeide Felder wandern als Funkwelle davon", 1520, 40, CREME, a)


def s_schluss(d, t, a):
    text(d, "15 cm Draht.", 560, 96, CREME, a)
    text(d, "Mehr ist die Sendeantenne nicht.", 720, 50, GOLD, a)
    linie(d, [(x, 1010 - 40 * math.exp(-((x - 540) / 380) ** 2) * math.sin(2 * math.pi * (x / 150 - t * 0.6))) for x in range(140, 941, 4)], GOLD, 9, a)
    text(d, "Teil 2: Was das Radio\ndaraus macht", 1200, 56, CREME, a)
    marke(d, a)


# ------------------------------------------------------------------ Teil 2: Empfangen
def e_titel(d, t, a):
    signet(d, t, a)
    text(d, "Wie wird aus der\nFunkwelle wieder Musik?", 980, 72, CREME, a)
    text(d, "Teil 2: So empfängt ein UKW-Radio", 1250, 44, GOLD, a)
    marke(d, a)


def e_antenne(d, t, a):
    kopf(d, 1, "Die Welle trifft\ndie Antenne", a)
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
    text(d, "Das Feld schiebt die Elektronen –\nes entsteht Wechselspannung und Strom", 1500, 40, CREME, a)
    text(d, "nur ein paar Millionstel Volt", 1620, 44, GOLD, a)


def e_schwingkreis(d, t, a):
    kopf(d, 2, "Ein Schwingkreis\nwählt den Sender", a)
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
    kopf(d, 3, "Verstärken und\nabschneiden", a)
    abschneiden(d, t, a, "verstärkt, mit Störungen in der Höhe", "oben und unten abgeschnitten")
    text(d, "Die Frequenz bleibt erhalten –\nund damit die Musik", 1460, 44, CREME, a)
    text(d, "Darum rauscht UKW so wenig", 1620, 48, GOLD, a)


def e_demodulator(d, t, a):
    kopf(d, 4, "Der Demodulator misst\ndie Frequenz", a)
    text(d, "Funkwelle", 610, 40, GOLD, a)
    linie(d, [(x, 800 - 110 * fm(x, t)) for x in XS], GOLD, 6, a)
    n = len(XS)
    k = int(n * min(1.0, 0.25 + t / 6))
    text(d, "Ton", 1010, 40, GRUEN, a)
    linie(d, [(x, 1200 - 100 * ton(x, t)) for x in list(XS)[:max(2, k)]], GRUEN, 10, a)
    text(d, "eng = Spannung rauf\nweit = Spannung runter", 1440, 44, CREME, a)
    text(d, "Der Ton ist wieder da", 1620, 50, GOLD, a)


def e_lautsprecher(d, t, a):
    kopf(d, 5, "Verstärker und\nLautsprecher", a)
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
    "senden": [
        (s_titel, "Wie kommt Musik durch die Luft in ein altes Radio? Teil eins: So sendet ein UKW-Sender."),
        (s_schwingung, "Im Sender-Chip schwingt eine Spannung. Sehr schnell: fast achtundachtzig Millionen Mal pro Sekunde. Das ist die Trägerwelle."),
        (s_am, "Jetzt muss die Musik auf diese Welle. Man könnte die Welle im Takt der Musik höher und niedriger machen. Das heißt Amplitudenmodulation, wie bei der Mittelwelle. UKW macht es anders."),
        (s_fm, "Bei UKW bleibt die Höhe der Welle gleich. Die Musik verschiebt stattdessen die Frequenz: Mal liegen die Wellen enger, mal weiter auseinander. Das ist Frequenzmodulation, kurz F M."),
        (s_amplitude, "Und die Höhe, also die Amplitude? Sie trägt keine Musik. Sie bestimmt nur, wie stark der Sender ist und wie weit er reicht. Ganz ohne geht es also nicht. Aber Störungen, die an der Höhe zupfen, schneidet das Radio einfach ab."),
        (s_abstrahlen, "Die fertige Welle läuft in ein Stück Draht. Dort pendeln Ladungen hin und her. Um den Draht entstehen ein elektrisches und ein magnetisches Feld. Beide lösen sich ab und wandern gemeinsam als Funkwelle davon."),
        (s_schluss, "Fünfzehn Zentimeter Draht. Mehr ist die Sendeantenne nicht. Im zweiten Teil: was das Radio daraus macht."),
    ],
    "empfangen": [
        (e_titel, "Teil zwei. Wie wird aus einer Funkwelle wieder Musik?"),
        (e_antenne, "Die Funkwelle trifft die Antenne des Radios. Ihr Feld schiebt die Elektronen im Metallstab hin und her. So entstehen wieder eine Wechselspannung und ein Strom. Winzig klein: nur ein paar Millionstel Volt."),
        (e_schwingkreis, "In der Luft sind viele Sender gleichzeitig. Ein Schwingkreis aus Spule und Kondensator sucht einen davon aus. Er schwingt nur bei seiner eigenen Frequenz mit. Am Drehknopf stellst du sie ein."),
        (e_begrenzer, "Dann wird das Signal verstärkt und oben und unten abgeschnitten. Störungen sitzen in der Höhe der Welle. Die Musik steckt in der Frequenz, und die bleibt erhalten. Darum rauscht UKW so wenig."),
        (e_demodulator, "Der Demodulator misst, wie schnell die Welle gerade schwingt. Schnell heißt: Spannung rauf. Langsam heißt: Spannung runter. Und schon ist der Ton wieder da."),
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
    mitte = len(szenen) - 2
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
