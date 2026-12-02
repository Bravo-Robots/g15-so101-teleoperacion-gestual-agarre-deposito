"""Publica el mapa de poses R02 y el índice de los vídeos."""
import csv
import sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent/'evidencias'/'R02_limites'
with (out/'resumen.csv').open() as file:
    rows = list(csv.DictReader(file))
xs, ys, angles = (sorted({float(row[key]) for row in rows})
                  for key in ('dx_mm', 'dy_mm', 'giro_deg'))
lookup = {(float(r['dx_mm']), float(r['dy_mm']), float(r['giro_deg'])): r
          for r in rows}
status = {'': (0, '—'), 'False': (1, 'F'), 'True': (2, '✓')}
valid = [row for row in rows if row['ensayo']]
hits = sum(row['acierto'] == 'True' for row in valid)
total = len(valid)
fig, axes = plt.subplots(1, len(ys), figsize=(11, 5), sharey=True, layout='constrained')
fig.suptitle(f'G15 R02 · {hits}/{total} depósitos válidos ({100*hits/total:.1f} %)')
for ax, dy in zip(axes, ys):
    grid = [[status[lookup[dx, dy, yaw]['acierto']] for yaw in angles] for dx in xs]
    ax.imshow([[cell[0] for cell in line] for line in grid], vmin=0, vmax=2,
              cmap=ListedColormap(['#dce0e7', '#ae4536', '#19796e']), aspect='auto')
    for j, line in enumerate(grid):
        for i, (state, label) in enumerate(line):
            ax.text(i, j, label, ha='center', va='center',
                    color='white' if state else '#505969', fontsize=13)
    ax.set(title=f'Y inicial = {dy:+g} mm', xlabel='Giro inicial (°)')
    ax.set_xticks(range(len(angles)), [f'{a:g}' for a in angles])
    ax.set_yticks(range(len(xs)), [f'{dx:g}' for dx in xs])
axes[0].set_ylabel('X inicial (mm)')
fig.supxlabel('✓ Depósito válido     F Fallo     — Fuera del contorno del alojamiento')
fig.savefig(out/'mapa_poses.png', dpi=180)

with (out/'Indice.md').open('w') as file:
    file.write(f'# G15 R02 · {hits}/{total} aciertos ({100*hits/total:.1f} %)\n\n')
    file.write(f'El filtro geométrico excluyó {len(rows)-total} poses.\n\n')
    file.write('| X mm | Y mm | Giro ° | Resultado | Vídeo y gráficas |\n')
    file.write('|---:|---:|---:|---|---|\n')
    for row in valid:
        trial = row['ensayo']
        result = 'Acierto' if row['acierto'] == 'True' else row['criterios_incumplidos']
        file.write(f"| {row['dx_mm']} | {row['dy_mm']} | {row['giro_deg']} | {result} | "
                   f"[Vídeo]({trial}/ciclo.mp4) · [Contactos]({trial}/altura_pinza_contactos.png) · "
                   f"[Trayectoria]({trial}/trayectoria.png) |\n")
