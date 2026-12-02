#!/usr/bin/env bash
# Regenera las evidencias en una carpeta nueva. Las ediciones manuales del CAD y de la escena se conservan.
set -euo pipefail
fuentes="$(cd "$(dirname "$0")" && pwd -P)"
destino="$(mktemp -d "$fuentes/reproduccion-XXXXXX")"
blender_bin="${BLENDER_BIN:-/home/robot/Proyectos de David/01_En_marcha_o_en_pausa/OpenArm_v2/Proyecto/tools/blender-4.5.9-linux-x64/blender}"
cd "$destino"
printf 'Salida: %s\n' "$destino"
(
    freecad_lib=/snap/freecad/current/usr/lib
    qt_lib="$(find -L /snap/kf6-core24/current -name libQt6Core.so.6 -print -quit 2>/dev/null)"
    export PYTHONPATH="$freecad_lib"
    export LD_LIBRARY_PATH="$freecad_lib:$freecad_lib/x86_64-linux-gnu:$(dirname "$qt_lib")"
    G15_OUT="$destino" /usr/bin/python3 "$fuentes/generar.FCMacro"
    /usr/bin/python3 "$fuentes/plano.py"
)
"$blender_bin" -b --python-exit-code 1 -P "$fuentes/escena.py"
"$blender_bin" -b Escenario_G15.blend --python-exit-code 1 -P "$fuentes/inspeccion.py"
