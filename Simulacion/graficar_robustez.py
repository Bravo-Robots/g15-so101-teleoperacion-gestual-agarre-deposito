"""Gráfica comparativa de la matriz de poses R02."""
import csv
import sys
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent/'evidencias'/'R02_robustez'
with (out/'resumen.csv').open() as file:
    rows = list(csv.DictReader(file))

names = [row['ensayo'].split('_')[1] for row in rows]
passed = [row['acierto'] == 'True' for row in rows]
colors = ['#19786d' if success else '#b54737' for success in passed]
fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True, layout='constrained')
fig.suptitle(f'G15 · Robustez R02 · {sum(passed)}/{len(rows)} aciertos')
for ax, key, label in zip(axes, ('error_B_mm', 'holgura_B_mm'),
                          ('Error de centrado en B (mm)', 'Holgura mínima en B (mm)')):
    ax.bar(names, [float(row[key]) for row in rows], color=colors)
    ax.axhline(0, color='#333333', linewidth=.8)
    ax.set_ylabel(label)
    ax.grid(axis='y', alpha=.2)
bilateral = [
    100 * json.loads((out/row['ensayo']/'resultado.json').read_text())
    ['fraccion_contacto_bilateral_traslado']
    for row in rows
]
axes[2].bar(names, bilateral, color=colors)
axes[2].set_ylabel('Agarre bilateral durante el traslado (%)')
axes[2].set_ylim(0, 105)
axes[-1].set_xlabel('Número de ensayo (poses iniciales en resumen.csv)')
fig.savefig(out/'comparativa.png', dpi=160)

with (out/'Indice.md').open('w') as file:
    file.write('# Ensayos de robustez G15 R02\n\n')
    hits = sum(passed)
    file.write(f'**{hits}/{len(rows)} aciertos ({hits/len(rows):.1%})**\n\n')
    file.write('| Ensayo | ΔX (mm) | ΔY (mm) | Giro (°) | Resultado | Evidencias |\n')
    file.write('|---|---:|---:|---:|---|---|\n')
    for row in rows:
        trial = row['ensayo']
        status = 'Acierto' if row['acierto'] == 'True' else 'Fallo'
        file.write(f"| {trial} | {float(row['dx_mm']):+.2f} | {float(row['dy_mm']):+.2f} | "
                   f"{float(row['giro_deg']):+.1f} | {status} | [Vídeo]({trial}/ciclo.mp4) · "
                   f"[Contactos]({trial}/altura_pinza_contactos.png) · "
                   f"[Trayectoria]({trial}/trayectoria.png) |\n")
