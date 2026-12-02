"""Compara los ensayos R02 por pose inicial y genera un índice de evidencias."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

root = Path(__file__).resolve().parent/'evidencias'
before, after = [root/name for name in ('R02_robustez', 'R02_robustez_ajustado')]

def load(folder):
    with (folder/'resumen.csv').open() as file:
        return list(csv.DictReader(file))

old, new = load(before), load(after)
keys = ('ensayo', 'dx_mm', 'dy_mm', 'giro_deg')
assert len(old) == len(new) == 15
assert all(all(a[key] == b[key] for key in keys) for a, b in zip(old, new))
x = np.arange(len(old))
fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True, layout='constrained')
fig.suptitle('G15 R02 · Comparación del agarre en las mismas 15 poses')
for rows, offset, title, color in [(old, -.18, 'Antes', '#637086'),
                                   (new, .18, 'Después', '#0a7f74')]:
    hits = [row['acierto'] == 'True' for row in rows]
    axes[0].scatter(x+offset, hits, s=40,
                label=f'{title} · {sum(hits)}/{len(hits)}', color=color)
    for ax, key in zip(axes[1:], ('error_B_mm', 'holgura_B_mm')):
        values = [float(row[key]) if hit else np.nan for row, hit in zip(rows, hits)]
        ax.scatter(x+offset, values, color=color)
axes[0].set_ylim(-.2, 1.2)
axes[0].set_yticks([0, 1], ['Fallo', 'Acierto'])
axes[0].legend()
axes[1].set_ylabel('Error de centrado (mm)\nen depósitos válidos')
axes[2].set_ylabel('Holgura mínima (mm)\nen depósitos válidos')
axes[2].set_xticks(x, [row['ensayo'][-2:] for row in old])
axes[2].set_xlabel('Número de ensayo')
for ax in axes:
    ax.grid(axis='y', alpha=.2)
fig.savefig(after/'antes_despues.png', dpi=160)

with (after/'Antes_y_despues.md').open('w') as file:
    file.write('# G15 R02 · Antes y después del ajuste\n\n')
    file.write('[Gráfica comparativa](antes_despues.png) · [Gráficas de la serie ajustada](Indice.md)\n\n')
    file.write('| Ensayo | ΔX mm | ΔY mm | Giro ° | Antes | Después |\n')
    file.write('|---|---:|---:|---:|---|---|\n')
    for a, b in zip(old, new):
        trial = a['ensayo']
        previous = 'Acierto' if a['acierto'] == 'True' else 'Fallo'
        current = 'Acierto' if b['acierto'] == 'True' else 'Fallo'
        file.write(f"| {trial} | {a['dx_mm']} | {a['dy_mm']} | {a['giro_deg']} | "
                   f"[{previous} · vídeo](../{before.name}/{trial}/ciclo.mp4) | "
                   f"[{current} · vídeo]({trial}/ciclo.mp4) |\n")
