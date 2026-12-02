#!/usr/bin/env bash
# Graba un ensayo operado a mano y genera la composición sin audio.
set -euo pipefail
cd "$(dirname "$0")"
sim="${G15_PY:-/home/robot/Documentos/ChatGPT/xlerobot/sim_xlerobot/.venv/bin/python}"
camera="${G15_CAMERA_PY:-/home/robot/Yanshee/venv/bin/python}"
port="${G15_PORT:-15823}"
mkdir -p evidencias/webcam_en_vivo
out="$(mktemp -d "$PWD/evidencias/webcam_en_vivo/directo-XXXXXX")"
printf 'Evidencias: %s\n' "$out"
MUJOCO_GL=egl LP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 "$sim" prueba.py \
    --nido-mm 32 --en-vivo --mando-directo --vista-brazo --sin-ventana \
    --traza-evidencia --duracion-vivo "${G15_DURATION:-105}" --puerto "$port" --salida "$out" &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for n in {1..100}; do
    if [[ -f "$out/brazo.jpg" ]]; then break; fi
    kill -0 "$pid"
    sleep 0.1
done
"$camera" camara.py --camara "${G15_CAMERA_INDEX:-0}" --puerto "$port" \
    --landmarks "$out/mano.jsonl" --grabar-recorte "$out/recorte.avi" \
    --registro "$out/vision.csv" --indicacion "$out/indicacion.txt" --vista-brazo "$out/brazo.jpg"
wait "$pid"
MUJOCO_GL=egl LP_NUM_THREADS=2 "$sim" prueba.py --nido-mm 32 --render-evidencia --salida "$out"
printf 'Vídeo: %s/webcam_g15.mp4\n' "$out"
