#!/bin/sh
# Erzeugt Fertigungsdaten und Doku-Bilder aus RetroWelle.kicad_pcb / .kicad_sch
set -e
cd "$(dirname "$0")/.."
KC="${KICAD:-$HOME/Applications/KiCad/KiCad.app/Contents}/MacOS/kicad-cli"
rm -rf fertigung/gerber && mkdir -p fertigung/gerber doku
"$KC" pcb export gerbers -o fertigung/gerber/ --layers F.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts RetroWelle.kicad_pcb
"$KC" pcb export drill -o fertigung/gerber/ --format excellon --excellon-separate-th RetroWelle.kicad_pcb
(cd fertigung && rm -f RetroWelle_gerber.zip && zip -q -r RetroWelle_gerber.zip gerber)
"$KC" pcb export pos --format csv --units mm --side front -o fertigung/positionen.csv RetroWelle.kicad_pcb
"$KC" sch export bom --fields 'Reference,Value,Footprint,${QUANTITY}' --labels 'Bauteil,Wert,Footprint,Anzahl' --group-by 'Value,Footprint' -o fertigung/stueckliste.csv RetroWelle.kicad_sch
"$KC" sch export pdf -o doku/schaltplan.pdf RetroWelle.kicad_sch
"$KC" pcb render --side top --width 1800 --height 1200 -o doku/platine_oben.png RetroWelle.kicad_pcb
"$KC" pcb render --side bottom --width 1800 --height 1200 -o doku/platine_unten.png RetroWelle.kicad_pcb
"$KC" pcb render --perspective --rotate '-55,0,-25' --zoom 0.9 --width 1800 --height 1200 -o doku/platine_3d.png RetroWelle.kicad_pcb
"$KC" pcb export glb --subst-models --include-tracks --include-pads --include-zones --include-silkscreen --include-soldermask --force -o docs/platine.glb RetroWelle.kicad_pcb
cp doku/schaltplan.pdf docs/schaltplan.pdf
command -v pdftoppm >/dev/null && pdftoppm -r 110 -png -singlefile doku/schaltplan.pdf docs/schaltplan
echo "Fertigungsdaten in fertigung/, Bilder in doku/"
