"""Publica la trayectoria medida de la pieza durante una toma de mando directo."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('sesion', type=Path)
out = parser.parse_args().sesion
rows = [json.loads(line) for line in (out/'estado.jsonl').read_text().splitlines()]
active = [row['t_ms'] for row in rows if row['estado']=='mando']
start = max(rows[0]['t_ms'], active[0]-1800) if active else rows[0]['t_ms']
stop = min(rows[-1]['t_ms'], active[-1]+2200) if active else rows[-1]['t_ms']
rows = [row for row in rows if start <= row['t_ms'] <= stop]
t = np.array([row['t_ms']-start for row in rows])/1000
cube = 1000*np.array([row['cubo_xyz'] for row in rows])
angles = np.degrees([row['qpos'][5] for row in rows])
orders = np.degrees([row['orden'] for row in rows])
fig, axes = plt.subplots(3, 1, figsize=(10, 7), layout='constrained')
fig.suptitle('G15 R02 · Mando directo en simulación')
axes[0].plot(t,cube[:,2],color='#147d75')
axes[0].axhline(33,linestyle=':',color='#737373')
axes[0].set(xlabel='Tiempo (s)',ylabel='Altura del cubo (mm)')
if 'apoyo_B' in rows[0]:
    bilateral = [r['contacto_fijo'] and r['contacto_movil'] for r in rows]
    support = [r['apoyo_B'] for r in rows]
    for mask, label, color in [(bilateral,'Contacto bilateral','#e7a24f'),
                               (support,'Apoyo en B','#46ac9a')]:
        axes[0].fill_between(t,0,1,where=mask,step='post',alpha=.25,
                             transform=axes[0].get_xaxis_transform(),label=label,color=color)
    axes[0].legend()

axes[1].plot(t, angles,label='Pinza medida')
axes[1].plot(t, orders,linestyle='--',label='Consigna')
axes[1].legend()
axes[1].set(xlabel='Tiempo (s)',ylabel='Pinza (°)')
axes[2].plot(cube[:,0],cube[:,1],color='#147d75',label='Centro del cubo')
axes[2].scatter([71,122],[10,-65],marker='+',color='#b35820',label='Centros A y B')
axes[2].set(xlabel='X (mm)',ylabel='Y (mm)')
axes[2].legend()
for ax in axes:
    ax.grid(alpha=.22)
fig.savefig(out/'mando_directo.png',dpi=180)
peak = float(cube[:,2].max())
final = cube[-1]
error = float(np.linalg.norm(final[:2]-[122,-65]))
print(f'Altura ganada {peak-cube[0,2]:.2f} mm, final {final.round(2)}, distancia a B {error:.2f} mm')

if 'apoyo_B' in rows[0]:
    stable = [r for r in rows if r['t_ms'] >= rows[-1]['t_ms']-1000]
    seated = all(r['apoyo_B'] and not (r['contacto_fijo'] or r['contacto_movil'])
                 for r in stable)
    print(f'Depósito estable en B durante el último segundo: {seated}')
