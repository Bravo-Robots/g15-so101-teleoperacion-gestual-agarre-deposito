"""Publica la comparación por pose y el índice de los vídeos de nivelación."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

out = Path(__file__).resolve().parent/'evidencias'/'R02_nivelado'
with (out/'resumen.csv').open() as file:
    rows = list(csv.DictReader(file))
methods = ('antes', 'despues')
groups = {method: [r for r in rows if r['metodo'] == method] for method in methods}
assert all(len(group) == 16 for group in groups.values())
assert all(a['caso'] == b['caso'] for a,b in zip(*groups.values()))

def samples(row):
    with (out/row['carpeta']/'telemetria.csv').open() as file:
        return list(csv.DictReader(file))

fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True, layout='constrained')
fig.suptitle('G15 R02 · Nivelación y liberación en las 16 poses')
for method, offset, color in zip(methods, (-.14, .14), ('#65748a', '#027c70')):
    group = groups[method]
    x = np.arange(1,17)+offset
    hits = [r['acierto'] == 'True' for r in group]
    axes[0].scatter(x, hits, color=color, label=f'{method.capitalize()} · {sum(hits)}/16')
    axes[1].scatter(x, [float([s for s in samples(r) if s['fase']=='depot'][-1]
                              ['inclinacion_cubo_deg']) for r in group], color=color)
    axes[2].scatter(x, [float(r['holgura_mm']) for r in group], color=color)
axes[0].set(yticks=[0,1], yticklabels=['Fallo','Acierto'], ylim=(-.2,1.2))
axes[0].legend()
axes[1].set_ylabel('Inclinación al final\ndel descenso (°)')
axes[2].set(ylabel='Holgura mínima final (mm)', xlabel='Pose de la serie reservada', xticks=range(1,17))
axes[2].axhline(0, color='#333333', linewidth=.8)
for ax in axes:
    ax.grid(axis='y', alpha=.2)
fig.savefig(out/'comparativa.png',dpi=180)

with (out/'Indice.md').open('w') as file:
    file.write('# G15 · Comparación del depósito en B\n\n')
    file.write('[Gráfica general](comparativa.png) · [Datos](resumen.csv)\n\n')
    file.write('| Pose | Antes | Después |\n|---:|---|---|\n')
    for a,b in zip(*groups.values()):
        cells = []
        for row in (a,b):
            folder = row['carpeta']
            status = 'Acierto' if row['acierto']=='True' else 'Fallo'
            cells.append(f'{status} · [Vídeo]({folder}/ciclo.mp4) · [Gráfica]({folder}/deposito.png)')
        file.write(f"| {a['caso']} | {' | '.join(cells)} |\n")
