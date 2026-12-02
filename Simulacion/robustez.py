"""Reproduce la matriz de poses R02 y resume la aceptación de cada vídeo."""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
import math
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--python-graficas', default='/usr/bin/python3')
mode = parser.add_mutually_exclusive_group()
mode.add_argument('--limites', action='store_true')
mode.add_argument('--borde', action='store_true')
args = parser.parse_args()
extended = args.limites or args.borde
folder = 'R02_borde' if args.borde else 'R02_limites' if args.limites else 'R02_robustez_ajustado'
out = ROOT / 'evidencias' / folder
original = ROOT / 'evidencias' / 'entrada_gestos.json'
poses = [(0., 0.), *product((-.45, .45), repeat=2)]
def cabe_en_A(dx, dy, yaw):
    # The 30 mm square must clear the nominal pocket and its R1 corners.
    # This conservative check does not use the reliefs as positioning space.
    angle = math.radians(yaw)
    c, s = math.cos(angle), math.sin(angle)
    for x, y in product((-15, 15), repeat=2):
        u = abs(dx + c*x - s*y) - 15
        v = abs(dy + s*x + c*y) - 15
        if math.hypot(max(u, 0), max(v, 0)) + min(max(u, v), 0) >= 1:
            return False
    return True


matrix = [(dx, dy, yaw) for (dx, dy), yaw in product(poses, (-1.5, 0., 1.5))]
if args.limites:
    matrix = list(product((-.8, -.45, 0., .45, .8), (0., .45),
                          (-3., -2., -1., 0., 1., 2., 3.)))
if args.borde:
    matrix = list(product((-.95, -.65, 0., .65, .95), (-.65, 0., .65),
                          (-3.5, -.5, 0., .5, 3.5)))


def run_case(item):
    number, (dx, dy, yaw) = item
    if extended and not cabe_en_A(dx, dy, yaw):
        return dict(ensayo='', dx_mm=dx, dy_mm=dy, giro_deg=yaw, acierto='',
                    error_B_mm='', holgura_B_mm='', criterios_incumplidos='Fuera del contorno')
    trial = out / f'ensayo_{number:02d}'
    subprocess.run(
        [sys.executable, str(ROOT/'prueba.py'), '--nido-mm', '32', '--video',
         '--entrada', str(original), '--salida', str(trial), '--pose-a',
         str(dx), str(dy), str(yaw)],
        env={**os.environ, 'MUJOCO_GL': 'egl'}, check=True,
    )
    if (trial/'entrada_gestos.json').read_bytes() != original.read_bytes():
        raise ValueError(f'La entrada gestual cambió en {trial.name}')
    assessment = subprocess.run(
        [args.python_graficas, str(ROOT/'evaluar.py'), '--salida', str(trial)],
        capture_output=True, text=True,
    )
    if assessment.returncode and not assessment.stderr.strip().endswith('Ensayo fuera de criterio'):
        assessment.check_returncode()
    metrics = json.loads((trial/'resultado.json').read_text())
    misses = [key for key, passed in metrics['criterios'].items() if not passed]
    result = dict(ensayo=trial.name, dx_mm=dx, dy_mm=dy, giro_deg=yaw,
                        acierto=not misses, error_B_mm=metrics['error_centro_B_mm'],
                        holgura_B_mm=metrics['holgura_minima_final_mm'],
                        criterios_incumplidos=', '.join(misses))
    print(trial.name, 'OK' if not misses else ', '.join(misses), flush=True)
    return result

with ThreadPoolExecutor(max_workers=2 if extended else 1) as pool:
    results = list(pool.map(run_case, enumerate(matrix, 1)))

with (out/'resumen.csv').open('w', newline='') as file:
    writer = csv.DictWriter(file, results[0].keys())
    writer.writeheader()
    writer.writerows(results)

if extended:
    subprocess.run([args.python_graficas, str(ROOT/'graficar_limites.py'), str(out)], check=True)
else:
    subprocess.run([args.python_graficas, str(ROOT/'graficar_robustez.py'), str(out)], check=True)
    subprocess.run([args.python_graficas, str(ROOT/'comparar_robustez.py')], check=True)
