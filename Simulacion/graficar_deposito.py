"""Representa el giro, la inclinación y el movimiento de la pieza durante el depósito."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('ensayo', type=Path)
args = parser.parse_args()
with (args.ensayo/'telemetria.csv').open() as file:
    rows = [r for r in csv.DictReader(file)
            if r['fase'] in ('depot', 'ouverture', 'retrait', 'stabilisation')]

def values(key):
    return np.array([float(r[key]) for r in rows])

t = values('t_s')
fig, axes = plt.subplots(3, 1, figsize=(9, 7), sharex=True, layout='constrained')
fig.suptitle('G15 · Descenso y apertura en B')
axes[0].plot(t, values('giro_cubo_deg'), label='Giro')
axes[0].plot(t, values('inclinacion_cubo_deg'), label='Inclinación')
axes[0].set_ylabel('Orientación (°)')
axes[0].legend()
axes[1].plot(t, 1000*values('x_m')-122, label='X respecto a B')
axes[1].plot(t, 1000*values('y_m')+65, label='Y respecto a B')
axes[1].set_ylabel('Posición (mm)')
axes[1].legend()
axes[2].plot(t, values('holgura_B_mm'), label='Holgura firmada')
axes[2].axhline(0, color='#666666', linestyle=':')
axes[2].set(xlabel='Tiempo simulado (s)', ylabel='Holgura (mm)')
for ax in axes:
    opening = [float(r['t_s']) for r in rows if r['fase'] == 'ouverture']
    ax.axvspan(min(opening), max(opening), color='#da962a', alpha=.18)
fig.savefig(args.ensayo/'deposito.png', dpi=180)
