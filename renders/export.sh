#!/bin/sh
set -eu
root=/Applications/KiCad/KiCad.app/Contents
models=${MODELS:-$root/SharedSupport/3dmodels}
mkdir -p .cache
sed -e 's/\.wrl"/.step"/g' -e "s|\${KICAD[67]_3DMODEL_DIR}|$models|g" \
    -e "s|\${KIPRJMOD}|$PWD/../CANchovy_PCB|g" \
    ../CANchovy_PCB/CANchovy_PCB.kicad_pcb > .cache/CANchovy_PCB.kicad_pcb
"${KICAD:-$root/MacOS/kicad-cli}" pcb export glb -f --subst-models \
    -D KICAD6_3DMODEL_DIR="$models" -D KICAD7_3DMODEL_DIR="$models" \
    --include-pads --include-tracks --include-zones --include-silkscreen --include-soldermask \
    -o .cache/board.glb .cache/CANchovy_PCB.kicad_pcb
