"""Repite las 16 poses R02 con los dos controladores, incluidos los vídeos."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from itertools import product
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / 'evidencias'
OUTPUT = EVIDENCE / 'R02_nivelado'
GESTURES = EVIDENCE / 'entrada_gestos.json'
MATRIX = EVIDENCE / 'R02_reserva' / 'resumen.csv'


def load_csv(path):
    with path.open(newline='') as file:
        return list(csv.DictReader(file))


def evaluate(samples, cube_mm):
    rest = [sample for sample in samples if sample['fase'] == 'stabilisation']
    travel = [sample for sample in samples if sample['fase'] == 'transfert']
    margin = min(float(sample['holgura_B_mm']) for sample in rest)
    rise = max(float(sample['z_m']) for sample in samples) - float(samples[0]['z_m'])
    seated = all(
        sample['soporte_B'] == 'True'
        and sample['contacto_fijo'] == sample['contacto_movil'] == 'False'
        and abs(float(sample['z_m']) * 1000 - (18 + cube_mm/2)) < .2
        for sample in rest
    )
    held = all(sample['contacto_fijo'] == sample['contacto_movil'] == 'True'
               for sample in travel)
    return rise > .05 and margin > 0 and seated and held, margin


def run_trial(job):
    row, method, render = job
    folder = OUTPUT / f"caso_{int(row['caso']):02d}" / method
    command = [
        sys.executable, str(ROOT/'prueba.py'), '--nido-mm', '32', '--adaptativo',
        '--entrada', str(GESTURES), '--salida', str(folder),
        '--ancho-real-mm', row['ancho_mm'], '--cubo-mm', row['cubo_mm'],
        '--friccion-pads', row['friccion'], '--sesgo-mm', row['sesgo_mm'],
        '--pose-a', row['dx_mm'], row['dy_mm'], row['giro_deg'],
        '--error-observacion-mm', row['ruido_mm'],
    ]
    if method == 'despues':
        command.append('--nivelar-b')
    if render:
        command.append('--video')
    subprocess.run(command, check=True)
    if (folder/'entrada_gestos.json').read_bytes() != GESTURES.read_bytes():
        raise ValueError(f'La entrada gestual cambió en {folder}')
    passed, margin = evaluate(load_csv(folder/'telemetria.csv'), float(row['cubo_mm']))
    print(row['caso'], method, passed, round(margin, 3), flush=True)
    return dict(caso=row['caso'], metodo=method, dx_mm=row['dx_mm'], dy_mm=row['dy_mm'],
                giro_deg=row['giro_deg'], acierto=passed, holgura_mm=margin,
                carpeta=str(folder.relative_to(OUTPUT)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('modo', choices=('prueba', 'video'))
    args = parser.parse_args()
    render = args.modo == 'video'
    matrix = [row for row in load_csv(MATRIX) if row['metodo'] == 'adaptativo']
    if len(matrix) != 16:
        raise ValueError('La matriz R02 debe incluir las 16 poses reservadas')
    jobs = product(matrix, ('antes', 'despues'), (render,))
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(run_trial, jobs))
    with (OUTPUT/'resumen.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, results[0].keys())
        writer.writeheader()
        writer.writerows(results)


if __name__ == '__main__':
    main()
