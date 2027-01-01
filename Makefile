# RetroWelle: alles wird aus den Skripten erzeugt
KICAD ?= $(HOME)/Applications/KiCad/KiCad.app/Contents
KC    := $(KICAD)/MacOS/kicad-cli
KPY   := $(KICAD)/Frameworks/Python.framework/Versions/Current/bin/python3
FREEROUTING ?= $(HOME)/Applications/freerouting/freerouting-2.1.0.jar
PY3D  ?= python3          # braucht trimesh, manifold3d, shapely, matplotlib (siehe gehaeuse/requirements.txt)

all: platine gehaeuse logo

schaltbild:
	python3 tools/gen_sch.py
	mkdir -p build
	$(KC) sch export netlist --format kicadsexpr -o build/RetroWelle.net RetroWelle.kicad_sch
	-$(KC) sch erc --severity-error -o build/erc.rpt RetroWelle.kicad_sch

platine: schaltbild
	$(KPY) tools/gen_pcb.py place build/RetroWelle.net build/placed.kicad_pcb build/RetroWelle.dsn
	cd build && java -jar $(FREEROUTING) -de RetroWelle.dsn -do RetroWelle.ses --gui.enabled=false > freerouting.log 2>&1
	$(KPY) tools/gen_pcb.py finish build/placed.kicad_pcb build/RetroWelle.ses RetroWelle.kicad_pcb
	python3 tools/gen_sch.py
	-$(KC) pcb drc --schematic-parity --severity-error -o build/drc.rpt RetroWelle.kicad_pcb

fertigung:
	sh tools/fertigung.sh

gehaeuse:
	$(PY3D) gehaeuse/sockel.py

logo:
	$(PY3D) logo/logo.py

.PHONY: all schaltbild platine fertigung gehaeuse logo
