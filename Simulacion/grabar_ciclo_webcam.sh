#!/usr/bin/env bash
# Graba los gestos reales y MuJoCo con un encuadre fijo y sin audio.
set -euo pipefail
cd "$(dirname "$0")"
sim="${G15_PY:-/home/robot/Documentos/ChatGPT/xlerobot/sim_xlerobot/.venv/bin/python}"
camera="${G15_CAMERA_PY:-/home/robot/Yanshee/venv/bin/python}"
camera_index="${G15_CAMERA_INDEX:-0}"
port="${G15_PORT:-15821}"
mkdir -p evidencias/webcam_en_vivo
out="$(mktemp -d "$PWD/evidencias/webcam_en_vivo/ciclo-real-XXXXXX")"
printf 'Evidencias: %s\n' "$out"
MUJOCO_GL=egl LP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 "$sim" prueba.py --nido-mm 32 --adaptativo --nivelar-b \
    --entrada evidencias/entrada_gestos.json --ciclo-webcam --vista-brazo --duracion-vivo 100 \
    --puerto "$port" --salida "$out" &
sim_pid=$!
camera_pid=''
cleanup() {
    if [[ -n "$camera_pid" ]]; then kill -INT "$camera_pid" 2>/dev/null || true; fi
    kill "$sim_pid" 2>/dev/null || true
}
trap cleanup EXIT
for n in {1..100}; do
    if [[ -f "$out/indicacion.txt" ]]; then break; fi
    kill -0 "$sim_pid"
    sleep 0.1
done
timeout --signal=INT 108s "$camera" camara.py --camara "$camera_index" --puerto "$port" \
    --landmarks "$out/mano.jsonl" --grabar-recorte "$out/recorte.avi" \
    --registro "$out/vision.csv" --indicacion "$out/indicacion.txt" --vista-brazo "$out/brazo.jpg" &
camera_pid=$!
wait "$sim_pid"
wait "$camera_pid" || true
camera_pid=''
/usr/bin/python3 evaluar.py --salida "$out"
MUJOCO_GL=egl LP_NUM_THREADS=2 "$sim" prueba.py --nido-mm 32 \
    --render-evidencia --salida "$out"
printf 'Vídeo: %s/webcam_g15.mp4\n' "$out"
