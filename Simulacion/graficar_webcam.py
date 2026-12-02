"""Publica la telemetría y la guía de lectura de la evidencia de webcam."""
import argparse
import json
from pathlib import Path
import math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('sesion', type=Path)
out = parser.parse_args().sesion
def load(name):
    return [json.loads(line) for line in (out/name).read_text().splitlines()]

hand, sim = load('mano.jsonl'), load('estado.jsonl')
start = max(hand[0]['t_ms'], sim[0]['t_ms'])
stop = min(hand[-1]['t_ms']+1500, sim[-1]['t_ms'])
sim = [r for r in sim if start <= r['t_ms'] <= stop]
hand = [r for r in hand if start <= r['t_ms'] <= stop]
t = [(r['t_ms']-start)/1000 for r in sim]
h = [(r['t_ms']-start)/1000 for r in hand]
active = [r['estado']=='mando' for r in sim]
pinza = [math.degrees(r['qpos'][5]) for r in sim]
orden = [math.degrees(r['orden']) for r in sim]
base = [math.degrees(r['qpos'][0]) for r in sim]
fig, ax = plt.subplots(4, 1, figsize=(10,8), sharex=True, layout='constrained')
fig.suptitle('G15 R02 · Logitech C920 → MediaPipe → MuJoCo')
ax[0].step(h, [r['puntos'] is not None for r in hand], where='post', label='Mano detectada')
ax[0].step(t, active, where='post', label='Mando activo', color='#087c69')
ax[0].set(yticks=[0,1], yticklabels=['No','Sí'])
ax[0].legend(loc='upper right')
ax[1].plot(t, orden, '--', label='Consigna')
ax[1].plot(t, pinza, label='Medida', color='#a6531c')
ax[1].set_ylabel('Pinza (°)')
ax[1].legend()
ax[2].plot(t, base, color='#087c69')
ax[2].set_ylabel('Giro base (°)')
ax[3].plot(h, [r['inferencia_ms'] for r in hand], color='#465d9b')
ax[3].set(ylabel='Inferencia (ms)', xlabel='Tiempo desde el inicio del vídeo (s)')
for a in ax:
    a.grid(alpha=.22)
fig.savefig(out/'telemetria_webcam.png',dpi=180)

entries = sum(value and (i == 0 or not active[i-1]) for i,value in enumerate(active))
releases = sum(was and not now for was,now in zip(active,active[1:]))
median = np.median([r['inferencia_ms'] for r in hand])
report = f"""# G15 R02 · Prueba de webcam sin imagen personal

[Vídeo sincronizado](webcam_g15.mp4) · [Gráfica](telemetria_webcam.png)

Prueba en directo con Logitech C920, MediaPipe y SO-101 simulado en MuJoCo. La imagen del brazo se generó después a partir del estado registrado. La vista de la mano se dibujó a partir de sus 21 puntos. La captura conservó coordenadas y telemetría.

| Referencia | Qué demuestra |
|---|---|
| 0 · muñeca | Posición de la mano en el encuadre. Su posición y el tamaño aparente de la palma gobiernan XYZ. |
| 4 y 8 · pulgar e índice | Separación normalizada por el ancho de palma entre los puntos 5 y 17. Gobierna la orden de apertura. |
| 12, 16 y 20 · puntas de los otros tres dedos | Dedos que habilitan el embrague cuando están extendidos y orientados hacia arriba. |
| Mando liberado o sin datos | La consigna se conserva hasta que llega otro gesto válido. |
| Pinza medida y consigna | Posición angular del actuador simulado y objetivo enviado. |
| Giro base | Respuesta del eje de giro del brazo al desplazamiento de la mano. |
| Inferencia óptica | Tiempo local de MediaPipe por fotograma. |

Se registraron {len(hand)} fotogramas de entrada, {entries} activaciones y {releases} retiradas del mando. La mediana de inferencia fue {median:.1f} ms. La pinza medida varió de {min(pinza):.1f}° a {max(pinza):.1f}°. El eje de base varió de {min(base):.1f}° a {max(base):.1f}°.

[Registro de visión](vision.csv) · [Registro del simulador](en_vivo.csv)
"""
(out/'Evidencia.md').write_text(report)
print(report)
