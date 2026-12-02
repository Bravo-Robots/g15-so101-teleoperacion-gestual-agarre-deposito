"""Campaña pareada de sensibilidad en simulación G15 R02."""
import csv
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import math
import os
from pathlib import Path
import subprocess
import sys
import numpy as np

ROOT = Path(__file__).resolve().parent
import argparse
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--cierre', action='store_true')
parser.add_argument('--reserva', action='store_true', help='Evalúa poses reservadas con otra semilla')
variants = parser.add_mutually_exclusive_group()
variants.add_argument('--liberacion-baja', action='store_true')
variants.add_argument('--apertura-primero', action='store_true')
args = parser.parse_args()
OUT = ROOT / 'evidencias' / ('R02_reserva' if args.reserva else 'R02_cierre' if args.cierre else 'R02_campana')
if args.liberacion_baja:
    OUT = ROOT / 'evidencias' / 'R02_liberacion_baja'
if args.apertura_primero:
    OUT = ROOT / 'evidencias' / 'R02_apertura_primero'
GESTURES = ROOT / 'evidencias' / 'entrada_gestos.json'
rng = np.random.default_rng(20261202 if args.reserva else 20261201)
methods = {'original': ['--agarre-original'], 'fijo': [], 'adaptativo': ['--adaptativo']}
if args.cierre or args.reserva:
    methods = {'adaptativo': ['--adaptativo'],
               'centrado_B': ['--adaptativo', '--centrar-deposito']}
if args.liberacion_baja:
    methods = {'liberacion_baja': ['--adaptativo','--liberacion-baja']}
if args.apertura_primero:
    methods = {'apertura_primero': ['--adaptativo','--apertura-primero']}
cases = []
for width, cube, friction, bias in product((31.8, 32.2), (29.9, 30.1),
                                           (.45, 1.3), (-.6, .6)):
    dx, dy, yaw = rng.choice((-.45, .45)), rng.choice((-.35, .35)), rng.choice((-1.5, 1.5))
    if args.reserva:
        dx, dy, yaw = rng.uniform([-.45, -.35, -1.5], [.45, .35, 1.5])
    noise = rng.uniform(-.15, .15)
    cases.append((width, cube, friction, bias, dx, dy, yaw, noise))


def trial(job):
    (index, case), method = job
    width, cube, friction, bias, dx, dy, yaw, noise = case
    out = OUT / f'caso_{index:02d}' / method
    options = ['--ancho-real-mm', width, '--cubo-mm', cube, '--friccion-pads', friction,
               '--sesgo-mm', bias, '--pose-a', dx, dy, yaw, '--error-observacion-mm', noise]
    subprocess.run([sys.executable, str(ROOT/'prueba.py'), '--nido-mm', '32',
                    '--entrada', str(GESTURES), '--salida', str(out),
                    *map(str, options), *methods[method]], check=True)
    assert (out/'entrada_gestos.json').read_bytes() == GESTURES.read_bytes()
    with (out/'telemetria.csv').open() as file:
        rows = list(csv.DictReader(file))
    rest = [r for r in rows if r['fase'] == 'stabilisation']
    travel = [r for r in rows if r['fase'] == 'transfert']
    margin = min(float(r['holgura_B_mm']) for r in rest)
    center = math.hypot(float(rows[-1]['x_m'])*1000-122, float(rows[-1]['y_m'])*1000+65)
    rise = 1000*(max(float(r['z_m']) for r in rows)-float(rows[0]['z_m']))
    def held(r):
        return r['contacto_fijo'] == r['contacto_movil'] == 'True'
    lift_ok = rise > 50
    travel_ok = all(map(held, travel))
    seat_ok = margin > 0 and all(
        r['soporte_B'] == 'True' and r['contacto_fijo'] == r['contacto_movil'] == 'False'
        and abs(float(r['z_m'])*1000-(18+cube/2)) < .2 for r in rest
    )
    status = ('recogida' if not lift_ok else 'traslado' if not travel_ok
              else 'deposito' if not seat_ok else 'exito')
    print(index, method, status, flush=True)
    return dict(caso=index, metodo=method, ancho_mm=width, cubo_mm=cube,
                friccion=friction, sesgo_mm=bias, dx_mm=dx, dy_mm=dy, giro_deg=yaw,
                ruido_mm=noise, resultado=status, error_B_mm=center,
                holgura_B_mm=margin, elevacion_mm=rise, datos=str(out.relative_to(OUT)))


with ThreadPoolExecutor(max_workers=4) as pool:
    results = list(pool.map(trial, product(enumerate(cases, 1), methods)))
with (OUT/'resumen.csv').open('w', newline='') as file:
    writer = csv.DictWriter(file, results[0].keys())
    writer.writeheader()
    writer.writerows(results)
if not (args.cierre or args.reserva or args.liberacion_baja or args.apertura_primero):
    subprocess.run(['/usr/bin/python3', str(ROOT/'analizar_campana.py')], check=True)
