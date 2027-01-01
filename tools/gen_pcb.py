"""Erzeugt die Platine RetroWelle (86 x 54 mm) aus der Netzliste des Schaltbilds.

Aufruf (mit dem Python aus dem KiCad-Paket, siehe Makefile):
  gen_pcb.py place  <netzliste.net> <out.kicad_pcb> <out.dsn>   Bauteile platzieren, DSN fuer den Autorouter
  gen_pcb.py finish <in.kicad_pcb> <in.ses> <out.kicad_pcb>     Leiterbahnen uebernehmen, Masseflaechen fuellen
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
KICAD_APP = os.environ.get("KICAD_APP") or os.path.expanduser("~/Applications/KiCad/KiCad.app")
FPDIR = KICAD_APP + "/Contents/SharedSupport/footprints/"

OX, OY = 100.0, 80.0          # Lage der Platinenecke auf dem Blatt
W, H = 86.0, 54.0             # hinten (USB-C) ist y = 0, vorne (LED) ist y = H
HOLES = [(17.5, 4.0), (W - 3.5, 3.5), (17.5, H - 4.0), (W - 3.5, H - 3.5)]   # links ausserhalb der Antennen-Sperrzone

# ref -> (x, y, Drehung); Position = Ursprung des Footprints
PLACE = {
    # Versorgung
    "J1": (44, 3.1, 180), "R1": (37, 4, 90), "R2": (51, 7.5, 90), "F1": (52.5, 3.5, 0), "C1": (57, 8.5, 90),
    "U4": (64, 8, 0), "C2": (70.5, 6, 90), "C3": (73, 6, 90), "FB1": (71.5, 11.8, 0), "C4": (71.5, 14.5, 0),
    # USB-Seriell
    "U5": (45, 20, 0), "C5": (50.5, 15.5, 90), "R3": (51.8, 19.4, 0), "R4": (51.8, 21.5, 0),
    "Q1": (56.8, 18.5, 0), "Q2": (56.8, 23, 0), "SW1": (28, 5, 0), "SW2": (28, 11, 0),
    # ESP32 (Antenne zeigt nach links)
    "U1": (20, 30, 90), "C7": (17, 42, 0), "C8": (17, 44.5, 0), "R5": (23.5, 5, 90), "C6": (23.5, 9.5, 90),
    "R6": (17.3, 17.5, 90), "R7": (21.1, 17.5, 90), "R8": (30.5, 47, 90), "D1": (24, 47, 0),
    "J2": (81.5, 12, 0), "J3": (77, 12, 0),
    # DAC
    "U2": (40, 46, 180), "R9": (33.5, 45.8, 0), "C11": (33.5, 48, 0), "C12": (34, 50.5, 0),
    "C9": (46, 48, 90), "C10": (48, 48, 90), "C14": (45.5, 51.5, 0), "C15": (49, 51.5, 0), "C13": (46.2, 42.2, 0),
    "R10": (50.5, 41.5, 0), "C16": (53.5, 41.5, 90), "R11": (56, 41.5, 0), "R12": (58.5, 41.5, 90), "C17": (61.5, 41.5, 0),
    "R13": (50.5, 45, 0), "C18": (53.5, 45, 90), "R14": (56, 45, 0), "R15": (58.5, 45, 90), "C19": (61.5, 45, 0),
    "J4": (60, 50.8, 90),
    # UKW-Sender
    "U3": (68, 43.3, 180), "Y1": (74.5, 47.5, 0), "C20": (73, 51, 0), "C21": (76.5, 51, 0),
    "C22": (74.5, 44, 0), "C23": (77.5, 44, 90), "C24": (66.5, 47.2, 0),
    "L1": (72.6, 41.2, 0), "C25": (75.8, 41.2, 0),
    # Umgehungsschalter (um 180 Grad gedreht: Daempfungsglied rechts daneben), Antenne darueber
    "SW3": (76, 29.5, 180), "R16": (82.3, 33.0, 90), "R17": (82.3, 29.5, 90), "R18": (82.3, 26.0, 90),
    "J5": (66.5, 23.5, 0), "J6": (72, 23.8, 0),
}
# bedrahtete Loetstellen: ref -> (Bohrung, Loetauge) in mm
GROSS = {"J2": (1.1, 1.9), "J3": (1.1, 1.9), "J4": (1.1, 1.9), "D1": (1.1, 1.9), "J5": (1.3, 2.8)}
SHOW_REF = ("U", "J", "SW", "D", "Y")
SILK = [  # (Text, x, y, Groesse, Drehung)
    ("RetroWelle", 56.5, 28.5, 2.2, 0), ("by kranzlab  -  v1.1", 56.5, 32, 1.1, 0),
    ("WLAN / AirPlay / Bluetooth -> UKW", 56.5, 34.2, 0.9, 0),
    ("RESET", 33, 5, 0.8, 0), ("BOOT", 33, 11, 0.8, 0), ("USB-C 5V", 44, 10.3, 0.8, 0),
    ("0dB TEST", 73.3, 33.2, 0.8, 0), ("20dB", 79.0, 33.2, 0.8, 0),
    ("ON AIR", 25.3, 43.6, 0.8, 0), ("ANT", 66.5, 21.3, 0.8, 0),
    ("OLED", 81.5, 9.3, 0.8, 0), ("G 3V3 SCL SDA", 84.1, 15.8, 0.8, 90),
    ("TASTER", 76.6, 9.3, 0.8, 0), ("G 3V3 A B", 74.4, 15.8, 0.8, 90),
    ("LINE", 56.6, 50.8, 0.8, 90), ("L", 60, 53.2, 0.8, 0), ("R", 67.62, 53.2, 0.8, 0),
]
BACK = [("kranzlab", W / 2, 18, 5.0), ("RetroWelle", W / 2, 28, 3.2),
        ("Streaming -> UKW 87,5-108 MHz", W / 2, 35, 1.6), ("max. 50 nW ERP  -  5 V USB-C", W / 2, 39, 1.3)]


def place(netfile, out_pcb, out_dsn):
    import pcbnew
    from sexp import parse, find, findall
    MM = pcbnew.FromMM

    def pt(x, y):
        return pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))

    def text(s, x, y, size=1.0, rot=0, back=False):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetLayer(pcbnew.B_SilkS if back else pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
        t.SetTextThickness(MM(size * 0.15))
        t.SetPosition(pt(x, y))
        if back:
            t.SetMirrored(True)
        if rot:
            t.SetTextAngleDegrees(rot)
        board.Add(t)

    net = parse(open(netfile, encoding="utf-8").read())
    board = pcbnew.NewBoard(out_pcb)
    nc = board.GetDesignSettings().m_NetSettings.GetDefaultNetclass()
    nc.SetClearance(MM(0.15))
    nc.SetTrackWidth(MM(0.25))
    nc.SetViaDiameter(MM(0.6))
    nc.SetViaDrill(MM(0.3))

    pinnet = {}
    for n in findall(find(net, "nets"), "net"):
        ni = pcbnew.NETINFO_ITEM(board, str(find(n, "name")[1]))
        board.Add(ni)
        for node in findall(n, "node"):
            pinnet[(str(find(node, "ref")[1]), str(find(node, "pin")[1]))] = ni

    todo = set(PLACE)
    for c in findall(find(net, "components"), "comp"):
        ref = str(find(c, "ref")[1])
        lib, name = str(find(c, "footprint")[1]).split(":")
        fp = pcbnew.FootprintLoad(FPDIR + lib + ".pretty", name)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(str(find(c, "value")[1]))
        fp.SetPath(pcbnew.KIID_PATH("/" + str(find(c, "tstamps")[1]).split()[0]))
        x, y, rot = PLACE[ref]
        todo.discard(ref)
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(rot)
        fp.SetAttributes(fp.GetAttributes() & ~pcbnew.FP_EXCLUDE_FROM_BOM)
        board.Add(fp)
        for pad in fp.Pads():
            ni = pinnet.get((ref, pad.GetNumber()))
            if ni is not None:
                pad.SetNet(ni)
        if ref in GROSS:                       # Loetstellen fuer Handloetung groesser als in der Bibliothek
            bohr, auge = GROSS[ref]
            for pad in fp.Pads():
                if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                    pad.SetDrillSize(pcbnew.VECTOR2I(MM(bohr), MM(bohr)))
                    try:
                        pad.SetSize(pcbnew.F_Cu, pcbnew.VECTOR2I(MM(auge), MM(auge)))
                    except TypeError:
                        pad.SetSize(pcbnew.VECTOR2I(MM(auge), MM(auge)))
        r = fp.Reference()
        r.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8)))
        r.SetTextThickness(MM(0.12))
        if not ref.startswith(SHOW_REF) or ref in ("J2", "J3", "J4", "J5", "J6", "J1", "D1", "SW1", "SW2", "SW3", "Y1", "U3"):
            r.SetVisible(False)
    assert not todo, todo

    for i, (x, y) in enumerate(HOLES):
        fp = pcbnew.FootprintLoad(FPDIR + "MountingHole.pretty", "MountingHole_3.2mm_M3")
        fp.SetFPID(pcbnew.LIB_ID("MountingHole", "MountingHole_3.2mm_M3"))
        fp.SetReference("H%d" % (i + 1))
        fp.SetValue("M3")
        fp.SetPosition(pt(x, y))
        fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        fp.Reference().SetVisible(False)
        board.Add(fp)

    edge = pcbnew.PCB_SHAPE(board)
    edge.SetShape(pcbnew.SHAPE_T_RECT)
    edge.SetStart(pt(0, 0))
    edge.SetEnd(pt(W, H))
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(MM(0.1))
    board.Add(edge)

    for s, x, y, size, rot in SILK:
        text(s, x, y, size, rot)
    for s, x, y, size in BACK:
        text(s, x, y, size, back=True)

    pcbnew.SaveBoard(out_pcb, board)
    print("platziert:", len(board.GetFootprints()), "Footprints | DSN:", pcbnew.ExportSpecctraDSN(board, out_dsn))


def finish(in_pcb, ses, out_pcb):
    import pcbnew
    MM = pcbnew.FromMM
    board = pcbnew.LoadBoard(in_pcb)
    print("SES importiert:", pcbnew.ImportSpecctraSES(board, ses), "| Leiterbahnsegmente:", len(board.GetTracks()))
    # lose Bahnstuecke entfernen, die der Autorouter manchmal stehen laesst
    weg = 0
    for _ in range(20):
        board.BuildConnectivity()
        con = board.GetConnectivity()
        lose = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and con.TestTrackEndpointDangling(t, False)]
        if not lose:
            break
        for t in lose:
            board.Remove(t)
        weg += len(lose)
    if weg:
        print("lose Bahnstuecke entfernt:", weg)
    gnd = board.FindNet("/GND") or board.FindNet("GND")
    assert gnd is not None, "Netz GND fehlt"
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetZoneName("GND_" + board.GetLayerName(layer))
        o = z.Outline()
        o.NewOutline()
        for x, y in ((0, 0), (W, 0), (W, H), (0, H)):
            o.Append(MM(OX + x), MM(OY + y))
        z.SetLocalClearance(MM(0.25))
        z.SetMinThickness(MM(0.2))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetThermalReliefGap(MM(0.25))
        z.SetThermalReliefSpokeWidth(MM(0.3))
        board.Add(z)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(out_pcb, board)
    print("gespeichert:", out_pcb)


if __name__ == "__main__":
    {"place": place, "finish": finish}[sys.argv[1]](*sys.argv[2:])
