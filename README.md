<p align="center"><img src="logo/retrowelle_logo.svg" width="620" alt="RetroWelle by kranzlab"></p>

# RetroWelle by kranzlab

Musik vom Handy streamen – und das alte Röhren- oder Kofferradio spielt sie über seinen eigenen UKW-Empfang.
RetroWelle ist ein flacher Sockel, auf den das Radio gestellt wird. Innen sitzt eine Platine, die Musik über
WLAN, AirPlay oder Bluetooth empfängt und als kleinen UKW-Stereosender wieder abstrahlt. Am Radio wird nichts umgebaut.

**Projektseite mit 3D-Ansicht von Sockel und Platine:** https://the-kra.github.io/RetroWelle/
**Lernpfad** (vier Videos mit Ton, Sendefrequenz, Animation, Modulation, Endstufe, Pi-Dämpfungsglied, Antenne bauen, Empfang, Fragen): https://the-kra.github.io/RetroWelle/antenne.html
**Messlabor** (Rechner, Spektrum, Oszilloskop, Messliste): https://the-kra.github.io/RetroWelle/messlabor.html

```
Handy ──WLAN / AirPlay / Bluetooth──> ESP32 ──I2S──> PCM5102A ──Audio──> QN8027 ──UKW 87,5–108 MHz──> altes Radio
```

![Sockel](gehaeuse/output/vorschau.png)
![Platine](doku/platine_3d.png)

## Stand

Das ist ein **Entwurf, der noch nicht gebaut wurde**. Die Prüfungen von KiCad 10 laufen durch: DRC ohne offene
Verbindungen und ohne Abweichung zum Schaltplan, ERC mit einem begründeten Hinweis (siehe unten). Elektrisch erprobt
ist noch nichts. Vor der ersten Bestellung lohnt ein Blick auf die Liste
„Vor dem Bestellen prüfen“.

## Schaltung

| Block | Bauteil | Aufgabe |
|---|---|---|
| Funkmodul | ESP32-WROOM-32E (Variante N8R2 mit 2 MB PSRAM) | WLAN, Bluetooth, gibt die Musik digital per I2S aus |
| Wandler | PCM5102A | Stereo-DAC, 2,1 V eff. am Ausgang, danach RC-Filter und Abschwächer auf ca. 1 V ss |
| Sender | QN8027 (MSOP-10), Quarz 24 MHz | UKW-Stereosender 76–108 MHz in 50-kHz-Schritten, I2C-Adresse 0x2C, kann auch RDS |
| HF-Ausgang | 150 nH, 1 nF, zwei Pi-Dämpfungsglieder: 62 / 240 / 62 Ω (20 dB, `SW3`) und 100 / 75 / 100 Ω (10 dB, `SW4`) | Dämpfung in Stufen 0 / 10 / 20 / 30 dB; jeder Schalter trennt sein Glied beidseitig ab; Lötpunkt `J5` für den Antennendraht, U.FL-Buchse `J6` zum Messen |
| Versorgung | USB-C, Sicherung 500 mA, AMS1117-3.3 | 3,3 V digital, über Ferritperle getrennt 3,3 V für Audio und HF |
| Programmierung | CH340C mit Auto-Reset | Flashen über dieselbe USB-C-Buchse, Taster RESET und BOOT |

Belegung am ESP32:

| Signal | Pin | | Signal | Pin |
|---|---|---|---|---|
| I2S BCK | IO26 | | I2C SDA | IO21 |
| I2S WS (LRCK) | IO25 | | I2C SCL | IO22 |
| I2S DATA | IO27 | | ON-AIR-LED | IO4 |
| DAC-Mute (XSMT) | IO13 | | Taster A / B | IO32 / IO33 |

Stiftleisten: `J2` OLED (GND, 3V3, SCL, SDA), `J3` Taster oder Drehgeber (GND, 3V3, A, B), `J4` Line-Out (L, GND, GND, R).

Schaltplan als PDF: [doku/schaltplan.pdf](doku/schaltplan.pdf)

## Sendeleistung und Recht

UKW-Kleinstsender dürfen in der EU im Band 87,5–108 MHz mit höchstens **50 nW ERP** betrieben werden. Der QN8027
liefert am Pin 83 bis 120 dBµV, also deutlich mehr. Deshalb:

- im Betrieb mit Antenne mit 20 dB Dämpfung beginnen (`SW3` auf „20dB“); weniger erst, wenn eine Messung die 50 nW ERP bestätigt,
- im Programm die kleinste Leistungsstufe verwenden (`PA_TRGT = 20`),
- als Antenne nur den kurzen Draht im Sockel (10–20 cm), keine Außenantenne.

Das Radio steht direkt auf dem Sockel, also im Nahfeld des Drahts. Ob das mit 20 dB Dämpfung für sauberen Empfang
reicht, ist nicht erprobt: die Abschätzung im [Messlabor](https://the-kra.github.io/RetroWelle/messlabor.html) ergibt
mit 15 cm Draht nur wenige Pikowatt abgestrahlte Leistung, rechnet aber mit 50 Ω, was am Ausgang des QN8027 nicht
sicher stimmt. Gemessen ist die abgestrahlte Leistung noch nicht. Das Gerät ist ein Eigenbau ohne CE-Prüfung.

**Dämpfung einstellen:** `SW3` schaltet 20 dB, `SW4` 10 dB; zusammen 0, 10, 20 oder 30 dB. Ganz ohne Dämpfung
(beide auf „0dB“) ist nur für Messungen an der U.FL-Buchse `J6` gedacht (Spektrumanalysator, SDR mit Vordämpfung
oder 50-Ω-Abschluss), ohne Antennendraht an `J5`. Welche Schieberseite welche Stellung ist, an der fertigen Platine
mit dem Durchgangsprüfer über R17 bzw. R20 nachmessen; die Beschriftung folgt dem Datenblatt des Schalters
(C&K JS202011) und ist nicht erprobt.

**Sendefrequenz:** Das Testprogramm startet auf 87,9 MHz; Taster A/B an `J3` verstellen in 0,1-MHz-Schritten von
87,5 bis 108,0 MHz, der Wert wird gespeichert.

## Firmware

**Testprogramm (Bluetooth → UKW):** [firmware/retrowelle_test](firmware/retrowelle_test/retrowelle_test.ino) für die
Arduino-IDE. Das Handy verbindet sich mit „RetroWelle“, die Taster A/B stellen die Sendefrequenz, die LED zeigt die
Verbindung. Das Programm ist nach Datenblatt geschrieben und noch nicht auf der Platine gelaufen.

**AirPlay, Spotify Connect, WLAN:** Dafür gibt es die freie Firmware
[squeezelite-esp32](https://github.com/sle118/squeezelite-esp32), die AirPlay, Bluetooth und Spotify Connect auf dem
ESP32 anbietet und einen I2S-DAC wie den PCM5102A direkt ansteuert. Zwei Punkte sind dabei offen und müssen am
Aufbau ausprobiert werden:

1. squeezelite-esp32 ist für Module mit 4 MB PSRAM (ESP32-WROVER) gebaut. Ob die 2 MB des WROOM-32E-N8R2 reichen, ist nicht geprüft.
2. Der QN8027 braucht beim Start einige I2C-Befehle (Frequenz, Leistung, Senden ein). Die stehen im Testprogramm in `senderStart()`.

## Platine

- 86 × 54 mm, zwei Lagen, 1,6 mm; Bauteile nur oben, kleinste Bauform 0603
- hinten USB-C, vorne die ON-AIR-LED, links der ESP32 mit freier Antennenzone, rechts Sender, Schalter `SW3`/`SW4` und Antennenanschluss
- Versorgung nur über USB-C (Netzteil oder Powerbank); ein Akku ist nicht vorgesehen
- Lötstellen für Handlötung größer als in der Bibliothek: Stiftleisten und LED 1,1 mm Bohrung / 1,9 mm Lötauge, Antennenlötpunkt `J5` 1,3 / 2,8 mm
- Leiterbahnen 0,25 mm, Abstand 0,15 mm, Durchkontaktierungen 0,6/0,3 mm; die Wärmevias unter dem ESP32 haben 0,2 mm Bohrung
- Fertigungsdaten: [fertigung/](fertigung) (Gerber als ZIP, Bohrdaten, Bestückungspositionen, Stückliste)

![Platine oben](doku/platine_oben.png)

## Sockel

260 × 110 × 26 mm (für ein Radio mit 24 cm Breite, 8 cm Tiefe, 18 cm Höhe), in den Farben der 50er-Jahre-Kofferradios: Salbeigrün, cremefarbenes Ziergitter, goldener Schriftzug, schlichtes Wellenzeichen.

![Sockel mit Radio](gehaeuse/output/mit_radio.png)

- `gehaeuse/output/oberteil_3farbig.3mf` – ein Objekt mit drei Teilen (Grün, Creme, Gold) für Bambu Studio; liegt schon mit der Deckfläche auf dem Bett, keine Stützen
- `gehaeuse/output/boden.stl` – Bodenplatte mit vier Säulen für die Platine
- Einfarbig drucken geht auch: nur `oberteil.stl` nehmen, die Einlagen bleiben dann als 0,8 mm tiefe Vertiefungen und können ausgemalt werden
- Schrauben: 4 × M3×6 (Platine auf die Säulen), 4 × M3×10 Senkkopf (Boden ins Oberteil), 4 Gummifüße 12 mm
- ON-AIR-LED: 3-mm-LED an zwei Litzen von `D1` in den Halter hinter der Lampe stecken; die cremefarbene Einlage davor leuchtet dann rot
- Antenne: 10–20 cm Litze von `J5` in die Rinne unter der Deckfläche legen

Andere Radiogröße: `python gehaeuse/sockel.py --breite 300 --tiefe 130`

![Sockel offen](gehaeuse/output/vorschau_offen.png)

## Alles neu erzeugen

Schaltplan, Platine, Logo und Gehäuse entstehen aus Skripten; die KiCad-Dateien nicht von Hand ändern.

| Befehl | macht |
|---|---|
| `make schaltbild` | `tools/gen_sch.py` → `RetroWelle.kicad_sch`, Netzliste, ERC |
| `make platine` | platzieren (`tools/gen_pcb.py`), Autorouter freerouting, Masseflächen, DRC |
| `make fertigung` | Gerber, Bohrdaten, Positionen, Stückliste, PDF und Bilder |
| `make gehaeuse PY3D=…/python` | `gehaeuse/sockel.py` (braucht trimesh, manifold3d, shapely, matplotlib) |
| `make logo PY3D=…/python` | `logo/logo.py` → SVG-Logos, Schrift in Pfade gewandelt |
| `…/python gehaeuse/szene.py` | 3D-Szenen für die Projektseite: Sockel mit Radio, Explosionsansicht, Antenne |
| `…/python tools/reel.py` | vier Erklärvideos `docs/reel_1.mp4` bis `reel_4.mp4` (Trägerwelle, Modulation, durch die Luft, im Radio; hochkant, mit Sprecherstimme von ElevenLabs; Schlüssel in `~/.elevenlabs_key`, Sprachdateien liegen in `tools/stimme/`; braucht Pillow und ffmpeg) |

Voraussetzungen: KiCad 10 (Pfad im Makefile), Java und freerouting 2.1 für den Autorouter.

## Vor dem Bestellen prüfen

- Nichts davon ist aufgebaut oder gemessen: zuerst **eine** Platine bestücken und in Betrieb nehmen.
- Die Leiterbahnen stammen vom Autorouter. Die HF-Strecke vom QN8027 zur Antenne ist kurz gehalten, aber nicht impedanzkontrolliert; bei 100 MHz und wenigen Millimetern Länge unkritisch, trotzdem im Layout ansehen.
- Versorgungsleitungen sind wie alle anderen 0,25 mm breit. Für die Stromspitzen des ESP32 (bis etwa 0,5 A) reicht das knapp; wer nacharbeitet, verbreitert +3V3 und VBUS.
- ERC meldet einen Hinweis: Pin V3 des CH340C hängt zusammen mit dem Reglerausgang an +3V3. Das ist laut CH340-Datenblatt bei 3,3-V-Betrieb so vorgesehen.
- Der QN8027 ist nicht in der KiCad-Bibliothek; das Symbol steckt im Schaltplan, als Footprint dient MSOP-10 3×3 mm, 0,5 mm Raster. Pinbelegung nach Datenblatt Rev. 1.3: 1 XTAL2, 2 XTAL1, 3 VCC, 4 GND, 5 RFO, 6 SCL, 7 SDA, 8 VIO, 9 ARI, 10 ALI.
- Der Autorouter (freerouting 2.1) arbeitet nicht bei jedem Lauf gleich, bricht manchmal mit einem internen Fehler ab oder lässt lose Bahnstücke stehen; nach `make platine` immer `kicad-cli pcb drc --severity-all` laufen lassen und bei offenen Verbindungen oder `track_dangling` neu routen.
- Eine Lizenz ist noch nicht festgelegt.
