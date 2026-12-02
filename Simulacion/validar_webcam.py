"""Prueba de integración con un vídeo de mano y casos UDP controlados."""
import argparse
import csv
import json
from pathlib import Path
import socket
import statistics
import subprocess
import sys
import time

from gestos import mano_de_prueba

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('video', type=Path)
parser.add_argument('--python-camara', default=str(Path.home()/'Yanshee/venv/bin/python'))
parser.add_argument('--puerto', type=int, default=15816)
args = parser.parse_args()
root = Path(__file__).resolve().parent
out = root/'evidencias'/'R02_webcam'
out.mkdir(parents=True, exist_ok=True)
receiver_csv = out/'en_vivo.csv'
receiver_csv.unlink(missing_ok=True)
receiver = subprocess.Popen([sys.executable, str(root/'prueba.py'), '--nido-mm', '32',
                             '--en-vivo', '--sin-ventana', '--duracion-vivo', '8',
                             '--puerto', str(args.puerto), '--salida', str(out)])
try:
    deadline = time.monotonic()+10
    while not receiver_csv.exists():
        if receiver.poll() is not None or time.monotonic() > deadline:
            raise RuntimeError('El receptor no abrió su registro')
        time.sleep(.025)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
        target = ('127.0.0.1', args.puerto)

        def send(value):
            sender.sendto(json.dumps(value).encode(), target)

        # Control positivo, retirada por silencio, caso malformado y rearme explícito.
        for _ in range(12):
            send(mano_de_prueba(.075, .01, .10, -.12).tolist())
            time.sleep(.035)
        time.sleep(.40)
        sender.sendto(b'no-json', target)
        time.sleep(.08)
        for _ in range(10):
            send(mano_de_prueba(.07, .01, .10, .65).tolist())
            time.sleep(.035)
        send(None)
        time.sleep(.08)
    subprocess.run([args.python_camara, str(root/'camara.py'), '--video', str(args.video),
                    '--sin-ventana', '--puerto', str(args.puerto),
                    '--registro', str(out/'vision.csv')], check=True)
    assert receiver.wait(timeout=12) == 0
finally:
    if receiver.poll() is None:
        receiver.terminate()
        receiver.wait()

with receiver_csv.open() as file:
    rows = list(csv.DictReader(file))
with (out/'vision.csv').open() as file:
    vision = list(csv.DictReader(file))
states = [row['estado'] for row in rows]
active = [i for i, state in enumerate(states) if state == 'mando']
assert active and min(float(rows[i]['orden_rad']) for i in active) < .35
first_timeout = states.index('sin_datos', active[0])
assert any(i > first_timeout for i in active)
for preceding, current in zip(rows, rows[1:]):
    if current['estado'] in ('sin_datos', 'embrague_liberado'):
        assert current['orden_rad'] == preceding['orden_rad']
detected = sum(row['mano_detectada'] == 'True' for row in vision)
assert 0 < detected < len(vision), 'El vídeo de prueba debe contener mano y fotogramas vacíos'
extended = sum(row['dedos_extendidos'] == 'True' for row in vision)
assert 0 < extended < detected, 'El vídeo debe verificar tanto el gesto válido como los dedos doblados'
# The optical fixture follows an explicit null packet. A later mando therefore
# has to come from the MediaPipe process and not the synthetic sender.
last_synthetic_release = states.index('embrague_liberado', max(i for i in active
                                   if i < first_timeout) + 1)
runs = sum(state == 'mando' and (i == 0 or states[i-1] != 'mando')
           for i, state in enumerate(states))
assert runs >= 3 and last_synthetic_release < active[-1]
report = dict(activaciones=runs, fotogramas=len(vision), detecciones=detected,
              fotogramas_dedos_extendidos=extended, inferencia_p50_ms=statistics.median(float(row['inferencia_ms']) for row in vision),
              mando=True, retirada_por_silencio=True, rearme=True,
              consigna_congelada_sin_entrada_valida=True)
(out/'prueba.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
