"""Erzeugt das Schaltbild RetroWelle.kicad_sch aus der Bauteiltabelle in dieser Datei.

Aufruf:  python3 tools/gen_sch.py            (schreibt RetroWelle.kicad_sch und RetroWelle.kicad_pro)

Jeder Anschluss bekommt eine kurze Leitung mit Netznamen; gleiche Namen sind verbunden.
Aenderungen an der Schaltung nur hier machen, dann neu erzeugen.
"""
import json
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import Q, dump, find, findall          # noqa: E402
import symlib                                    # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = "RetroWelle"
G = 2.54
NS = uuid.UUID("6f1d3c2a-5b7e-4a70-9d55-0a1b2c3d4e5f")


def uid(key):
    return str(uuid.uuid5(NS, key))


ROOT_UUID = uid("root")

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
HDR = "Connector_PinHeader_2.54mm:PinHeader_1x%02d_P2.54mm_Vertical"

PARTS = []      # (ref, lib_id, value, footprint, x, y, {pin: netz | None})
TEXTS = []


def part(ref, lib_id, value, fp, gx, gy, nets):
    PARTS.append((ref, lib_id, value, fp, round(gx * G, 2), round(gy * G, 2), nets))


def two(ref, kind, value, fp, gx, gy, n1, n2):
    part(ref, "Device:" + kind, value, fp, gx, gy, {"1": n1, "2": n2})


def row(gx, gy, items, step=5):
    for i, (ref, kind, value, fp, n1, n2) in enumerate(items):
        two(ref, kind, value, fp, gx + i * step, gy, n1, n2)


def heading(s, gx, gy):
    TEXTS.append((s, gx * G, gy * G, 2.5))


# ---------------------------------------------------------------- Versorgung: USB-C, Sicherung, 3,3 V
heading("Versorgung: USB-C 5 V  ->  3,3 V (digital) und 3,3 V A (Audio/HF, ueber Ferrit)", 6, 5)
part("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
     12, 22, {"A4": "VUSB", "A1": "GND", "SH": "GND", "A5": "CC1", "B5": "CC2",
              "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DM", "B7": "USB_DM", "A8": None, "B8": None})
row(32, 16, [
    ("F1", "Fuse", "500mA", "Fuse:Fuse_1206_3216Metric", "VUSB", "VBUS"),
    ("R1", "R", "5k1", R0603, "CC1", "GND"),
    ("R2", "R", "5k1", R0603, "CC2", "GND"),
    ("C1", "C", "10u", C0805, "VBUS", "GND"),
])
part("U4", "Regulator_Linear:AMS1117-3.3", "AMS1117-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", 58, 16,
     {"3": "VBUS", "2": "+3V3", "1": "GND"})
row(68, 16, [
    ("C2", "C", "22u", C0805, "+3V3", "GND"),
    ("C3", "C", "100n", C0603, "+3V3", "GND"),
    ("FB1", "FerriteBead", "600R", "Inductor_SMD:L_0805_2012Metric", "+3V3", "+3V3A"),
    ("C4", "C", "10u", C0805, "+3V3A", "GND"),
])
for i, n in enumerate(("VUSB", "VBUS", "GND", "+3V3A")):
    part("#FLG%d" % (i + 1), "power:PWR_FLAG", "PWR_FLAG", "", 92 + 5 * i, 18, {"1": n})

# ---------------------------------------------------------------- USB-Seriell-Wandler mit Auto-Reset
heading("USB-Programmierschnittstelle (CH340C) mit automatischem Reset/Boot", 6, 36)
part("U5", "Interface_USB:CH340C", "CH340C", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", 20, 50,
     {"16": "+3V3", "4": "+3V3", "1": "GND", "5": "USB_DP", "6": "USB_DM", "2": "ESP_RX", "3": "ESP_TX",
      "13": "DTR", "14": "RTS", "9": None, "10": None, "11": None, "12": None, "15": None})
row(38, 50, [
    ("C5", "C", "100n", C0603, "+3V3", "GND"),
    ("R3", "R", "10k", R0603, "DTR", "Q1_B"),
    ("R4", "R", "10k", R0603, "RTS", "Q2_B"),
    ("R5", "R", "10k", R0603, "+3V3", "EN"),
    ("C6", "C", "1u", C0603, "EN", "GND"),
])
part("Q1", "Transistor_BJT:MMBT3904", "MMBT3904", "Package_TO_SOT_SMD:SOT-23", 70, 44, {"1": "Q1_B", "2": "RTS", "3": "EN"})
part("Q2", "Transistor_BJT:MMBT3904", "MMBT3904", "Package_TO_SOT_SMD:SOT-23", 70, 58, {"1": "Q2_B", "2": "DTR", "3": "IO0"})
SW = "Button_Switch_SMD:SW_SPST_B3U-1000P"
part("SW1", "Switch:SW_Push", "RESET", SW, 86, 44, {"1": "EN", "2": "GND"})
part("SW2", "Switch:SW_Push", "BOOT", SW, 86, 58, {"1": "IO0", "2": "GND"})

# ---------------------------------------------------------------- ESP32: WLAN, AirPlay, Bluetooth
heading("ESP32-WROOM-32E: WLAN / AirPlay / Bluetooth -> I2S", 100, 5)
ESP = {"2": "+3V3", "[1,15,38,39]": "GND", "3": "EN", "25": "IO0", "35": "ESP_TX", "34": "ESP_RX",
       "33": "SDA", "36": "SCL", "11": "I2S_BCK", "10": "I2S_WS", "12": "I2S_DO", "16": "DAC_MUTE",
       "26": "LED", "8": "BTN_A", "9": "BTN_B"}
for p in ("4", "5", "6", "7", "13", "14", "23", "24", "27", "28", "29", "30", "31", "37"):
    ESP[p] = None
part("U1", "RF_Module:ESP32-WROOM-32E", "ESP32-WROOM-32E-N8R2", "RF_Module:ESP32-WROOM-32E", 124, 28, ESP)
row(104, 56, [
    ("C7", "C", "22u", C0805, "+3V3", "GND"),
    ("C8", "C", "100n", C0603, "+3V3", "GND"),
    ("R6", "R", "4k7", R0603, "+3V3", "SDA"),
    ("R7", "R", "4k7", R0603, "+3V3", "SCL"),
    ("R8", "R", "470R", R0603, "LED", "LED_A"),
])
part("D1", "Device:LED", "ON AIR rot", "LED_THT:LED_D3.0mm_Horizontal_O1.27mm_Z2.0mm", 136, 58, {"1": "GND", "2": "LED_A"})
part("J2", "Connector_Generic:Conn_01x04", "OLED I2C", HDR % 4, 150, 24, {"1": "GND", "2": "+3V3", "3": "SCL", "4": "SDA"})
part("J3", "Connector_Generic:Conn_01x04", "Taster/Drehgeber", HDR % 4, 150, 40, {"1": "GND", "2": "+3V3", "3": "BTN_A", "4": "BTN_B"})

# ---------------------------------------------------------------- Audio-DAC
heading("Stereo-DAC PCM5102A, Filter und Abschwaecher (2,1 Veff -> ca. 1 Vss fuer den Sender)", 6, 70)
part("U2", "Audio:PCM5102A", "PCM5102A", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm", 22, 88,
     {"20": "+3V3", "8": "+3V3A", "1": "+3V3A", "3": "GND", "9": "GND", "19": "GND",
      "13": "I2S_BCK", "14": "I2S_DO", "15": "I2S_WS", "12": "GND", "16": "GND", "10": "GND", "11": "GND",
      "17": "DAC_MUTE", "2": "CAPP", "4": "CAPM", "5": "VNEG", "18": "LDOO", "6": "DAC_L", "7": "DAC_R"})
row(42, 80, [
    ("R9", "R", "10k", R0603, "+3V3", "DAC_MUTE"),
    ("C9", "C", "2u2", C0603, "CAPP", "CAPM"),
    ("C10", "C", "2u2", C0603, "GND", "VNEG"),
    ("C11", "C", "10u", C0805, "LDOO", "GND"),
    ("C12", "C", "100n", C0603, "+3V3", "GND"),
    ("C13", "C", "100n", C0603, "+3V3A", "GND"),
    ("C14", "C", "100n", C0603, "+3V3A", "GND"),
    ("C15", "C", "10u", C0805, "+3V3A", "GND"),
])
row(42, 98, [
    ("R10", "R", "470R", R0603, "DAC_L", "LINE_L"),
    ("C16", "C", "2n2", C0603, "LINE_L", "GND"),
    ("R11", "R", "10k", R0603, "LINE_L", "ATT_L"),
    ("R12", "R", "2k2", R0603, "ATT_L", "GND"),
    ("C17", "C", "4u7", C0805, "ATT_L", "FM_L"),
    ("R13", "R", "470R", R0603, "DAC_R", "LINE_R"),
    ("C18", "C", "2n2", C0603, "LINE_R", "GND"),
    ("R14", "R", "10k", R0603, "LINE_R", "ATT_R"),
    ("R15", "R", "2k2", R0603, "ATT_R", "GND"),
    ("C19", "C", "4u7", C0805, "ATT_R", "FM_R"),
])
part("J4", "Connector_Generic:Conn_01x04", "Line-Out", HDR % 4, 90, 82, {"1": "LINE_L", "2": "GND", "3": "GND", "4": "LINE_R"})

# ---------------------------------------------------------------- UKW-Sender
heading("UKW-Sender QN8027 (I2C 0x2C), Daempfungsglied, Antenne", 98, 70)
symlib_qn = symlib.custom(NAME + ":QN8027", "U",
                          [(2, "XTAL1", "passive"), (1, "XTAL2", "passive"), (10, "ALI", "passive"), (9, "ARI", "passive"), (4, "GND", "power_in")],
                          [(3, "VCC", "power_in"), (8, "VIO", "power_in"), (6, "SCL", "passive"), (7, "SDA", "passive"), (5, "RFO", "passive")])
part("U3", NAME + ":QN8027", "QN8027", "Package_SO:MSOP-10_3x3mm_P0.5mm", 112, 80,
     {"1": "XT2", "2": "XT1", "3": "+3V3A", "4": "GND", "5": "RFO", "6": "SCL", "7": "SDA", "8": "+3V3",
      "9": "FM_R", "10": "FM_L"})
part("Y1", "Device:Crystal_GND24", "24MHz 20pF", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", 132, 78, {"1": "XT1", "3": "XT2", "2": "GND"})
row(100, 93, [
    ("C20", "C", "20p", C0603, "XT1", "GND"),
    ("C21", "C", "20p", C0603, "XT2", "GND"),
    ("C22", "C", "10u", C0805, "+3V3A", "GND"),
    ("C23", "C", "1n", C0603, "+3V3A", "GND"),
    ("C24", "C", "10n", C0603, "+3V3", "GND"),
    ("L1", "L", "150nH", "Inductor_SMD:L_0603_1608Metric", "RFO", "GND"),
    ("C25", "C", "1n", C0603, "RFO", "RF1"),
    ("R16", "R", "62R", R0603, "ATT_IN", "GND"),
    ("R17", "R", "240R", R0603, "ATT_IN", "ATT_OUT"),
    ("R18", "R", "62R", R0603, "ATT_OUT", "GND"),
])
part("J5", "Connector_Generic:Conn_01x01", "Antennendraht", "Connector_Wire:SolderWire-0.5sqmm_1x01_D0.9mm_OD2.1mm", 152, 76, {"1": "ANT"})
part("J6", "Connector:Conn_Coaxial", "U.FL Messen", "Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical", 152, 84, {"1": "ANT", "2": "GND"})

# Umgehung des Daempfungsglieds zum Messen: Schiebeschalter DPDT trennt das Daempfungsglied beidseitig ab
heading("Daempfung in Stufen: SW3 = 20 dB, SW4 = 10 dB  ->  0 / 10 / 20 / 30 dB", 128, 49)
DPDT = "Button_Switch_SMD:SW_DPDT_CK_JS202011JCQN"
part("SW3", "Switch:SW_Slide_DPDT", "20dB / 0dB", DPDT, 150, 54,
     {"2": "RF1", "1": "ATT_IN", "3": "RF_BYP", "5": "RF2", "4": "ATT_OUT", "6": "RF_BYP"})
part("SW4", "Switch:SW_Slide_DPDT", "10dB / 0dB", DPDT, 150, 62,
     {"2": "RF2", "1": "ATT2_IN", "3": "RF_BYP2", "5": "ANT", "4": "ATT2_OUT", "6": "RF_BYP2"})
row(100, 103, [
    ("R19", "R", "100R", R0603, "ATT2_IN", "GND"),
    ("R20", "R", "75R", R0603, "ATT2_IN", "ATT2_OUT"),
    ("R21", "R", "100R", R0603, "ATT2_OUT", "GND"),
])

NOTES = [
    ("Sendeleistung: QN8027 liefert 83-120 dBuV. R16-R18 = 20 dB, R19-R21 = 10 dB (Pi-Glieder, 50 Ohm), damit mit kurzer Drahtantenne", 6, 110),
    ("die in der EU fuer UKW-Kleinstsender erlaubten 50 nW ERP eingehalten werden. Antenne: 10-20 cm Draht im Sockel.", 6, 112),
    ("SW3/SW4 schalten die Stufen einzeln ab. Weniger als 20 dB nur zum Messen an J6 oder wenn die Messung 50 nW ERP bestaetigt.", 6, 114),
    ("I2S: BCK=IO26, WS=IO25, DATA=IO27 | I2C: SDA=IO21, SCL=IO22 | ON AIR=IO4 | DAC-Mute=IO13 | Taster=IO32/IO33", 100, 67.5),
]

OUT_DIR = {0: (-1, 0, 180), 180: (1, 0, 0), 90: (0, 1, 270), 270: (0, -1, 90)}


def fnt(size=1.27, just=None, hide=False):
    e = ["effects", ["font", ["size", size, size]]]
    if just:
        e.append(["justify"] + just)
    if hide:
        e.append(["hide", "yes"])
    return e


def build():
    libsyms = {}
    items = []
    for ref, lib_id, value, fp, x, y, nets in PARTS:
        if lib_id not in libsyms:
            lib, name = lib_id.split(":")
            libsyms[lib_id] = symlib_qn if lib == NAME else symlib.load(lib, name)
        sym = libsyms[lib_id]
        plist = symlib.pins(sym)
        xs = [p[2] for p in plist]
        ys = [p[3] for p in plist]
        small = len(plist) <= 2 or lib_id.startswith("power:")
        if lib_id.startswith("power:"):
            rpos, vpos, rj = (x, y - 5.08), (x, y - 3.3), None
        elif small and max(xs) - min(xs) < 0.1:       # senkrechter Zweipol
            rpos, vpos, rj = (x + 2.0, y - 1.1), (x + 2.0, y + 1.1), ["left"]
        else:
            if any(p[4] == 270 for p in plist):        # Anschluesse oben: Text links neben den Koerper
                rpos, vpos, rj = (x + min(xs) + 2.0, y - max(ys) - 1.3), (x + min(xs) + 2.0, y - max(ys) + 0.5), ["right"]
            else:
                top = y - max(ys) - 2.54
                rpos, vpos, rj = (x + min(xs) + 2.54, top - 2.6), (x + min(xs) + 2.54, top - 0.8), ["left"]
        s = ["symbol", ["lib_id", Q(lib_id)], ["at", x, y, 0], ["unit", 1], ["exclude_from_sim", "no"],
             ["in_bom", "no" if ref.startswith("#") else "yes"], ["on_board", "yes"], ["dnp", "no"], ["uuid", Q(uid("sym" + ref))],
             ["property", Q("Reference"), Q(ref), ["at", rpos[0], rpos[1], 0], fnt(just=rj, hide=ref.startswith("#"))],
             ["property", Q("Value"), Q(value), ["at", vpos[0], vpos[1], 0], fnt(just=rj)],
             ["property", Q("Footprint"), Q(fp), ["at", x, y, 0], fnt(hide=True)],
             ["property", Q("Datasheet"), Q(""), ["at", x, y, 0], fnt(hide=True)],
             ["instances", ["project", Q(NAME), ["path", Q("/" + ROOT_UUID), ["reference", Q(ref)], ["unit", 1]]]]]
        items.append(s)
        seen = set()
        for num, pname, px, py, ang, typ, hidden in plist:
            if num not in nets:
                if typ == "no_connect" or hidden:
                    continue
                raise SystemExit("%s: Anschluss %s (%s) ist nicht belegt" % (ref, num, pname))
            seen.add(num)
            sx, sy = round(x + px, 2), round(y - py, 2)
            net = nets[num]
            if net is None:
                items.append(["no_connect", ["at", sx, sy], ["uuid", Q(uid("nc%s.%s" % (ref, num)))]])
                continue
            if lib_id.startswith("power:"):
                dx, dy, la = 0, 1, 270
            else:
                dx, dy, la = OUT_DIR[ang]
            ex, ey = round(sx + dx * G, 2), round(sy + dy * G, 2)
            items.append(["wire", ["pts", ["xy", sx, sy], ["xy", ex, ey]], ["stroke", ["width", 0], ["type", "default"]],
                          ["uuid", Q(uid("w%s.%s" % (ref, num)))]])
            just = ["left", "bottom"] if la in (0, 90) else ["right", "bottom"]
            items.append(["label", Q(net), ["at", ex, ey, la], fnt(just=just), ["uuid", Q(uid("l%s.%s" % (ref, num)))]])
        missing = set(nets) - seen
        if missing:
            raise SystemExit("%s: unbekannte Anschluesse %s" % (ref, sorted(missing)))
    for i, (s, x, y, size) in enumerate(TEXTS):
        items.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", x, y, 0], fnt(size, ["left", "bottom"]), ["uuid", Q(uid("t%d" % i))]])
    for i, (s, gx, gy) in enumerate(NOTES):
        items.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", gx * G, gy * G, 0], fnt(1.5, ["left", "bottom"]), ["uuid", Q(uid("n%d" % i))]])

    out = ["(kicad_sch", "(version 20250114)", '(generator "eeschema")', '(generator_version "9.0")',
           '(uuid "%s")' % ROOT_UUID, '(paper "A3")',
           '(title_block (title "RetroWelle - Streaming-Empfaenger mit UKW-Sender") (rev "1.2") (company "kranzlab")'
           ' (comment 1 "WLAN / AirPlay / Bluetooth  ->  UKW 87,5-108 MHz fuer alte Radios")'
           ' (comment 2 "Erzeugt mit tools/gen_sch.py - nicht von Hand aendern"))',
           "(lib_symbols"]
    out += ["  " + dump(s) for s in libsyms.values()]
    out.append(")")
    out += [dump(i) for i in items]
    out.append('(sheet_instances (path "/" (page "1")))')
    out.append("(embedded_fonts no)")
    out.append(")")
    open(os.path.join(ROOT, NAME + ".kicad_sch"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    pro = {"meta": {"filename": NAME + ".kicad_pro", "version": 1},
           "board": {"design_settings": {"rules": {
               "min_clearance": 0.15, "min_through_hole_diameter": 0.2, "min_hole_clearance": 0.15,
               "min_copper_edge_clearance": 0.3, "min_resolved_spokes": 1, "min_track_width": 0.2, "min_via_diameter": 0.45}}},
           "net_settings": {"classes": [{"name": "Default", "clearance": 0.15, "track_width": 0.25,
                                         "via_diameter": 0.6, "via_drill": 0.3}]},
           "sheets": [[ROOT_UUID, "Root"]]}
    open(os.path.join(ROOT, NAME + ".kicad_pro"), "w", encoding="utf-8").write(json.dumps(pro, indent=2) + "\n")
    print("Schaltbild geschrieben:", len(PARTS), "Symbole")


if __name__ == "__main__":
    build()
