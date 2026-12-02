#!/usr/bin/env bash
# Construye la entrada óptica con las imágenes de prueba de MediaPipe.
set -euo pipefail
cd "$(dirname "$0")"
output=evidencias/R02_webcam
mkdir -p "$output"
fixtures="$(mktemp -d)"
trap 'rm -rf -- "$fixtures"' EXIT
base=https://storage.googleapis.com/mediapipe-assets
curl -fsSL "$base/thumb_up.jpg" -o "$fixtures/closed.jpg"
curl -fsSL "$base/left_hands.jpg" -o "$fixtures/open.jpg"
resize='scale=640:480:force_original_aspect_ratio=decrease,pad=640:480:(ow-iw)/2:(oh-ih)/2,setsar=1,trim=duration=1,setpts=PTS-STARTPTS'
ffmpeg -v error -y -f lavfi -i color=black:s=640x480:r=12:d=0.75 \
  -loop 1 -framerate 12 -i "$fixtures/closed.jpg" \
  -loop 1 -framerate 12 -i "$fixtures/open.jpg" \
  -filter_complex "[1:v]${resize}[closed];[2:v]${resize}[open];[0:v][closed][0:v][open][0:v]concat=n=5:v=1:a=0[v]" \
  -map '[v]' -c:v libx264 -pix_fmt yuv420p "$output/entrada.mp4"
