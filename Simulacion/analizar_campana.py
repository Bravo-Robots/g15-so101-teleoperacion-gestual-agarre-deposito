"""Publica los resultados de la campaña, con el escenario como unidad pareada."""
import csv
from collections import Counter
import math
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

out = Path(__file__).resolve().parent/'evidencias'/'R02_campana'
with (out/'resumen.csv').open() as file:
    rows = list(csv.DictReader(file))
methods = ('original', 'fijo', 'adaptativo')
phases = ('recogida', 'traslado', 'deposito', 'exito')
groups = {method: [r for r in rows if r['metodo'] == method] for method in methods}
assert all(len(group) == 16 for group in groups.values())
fig, axes = plt.subplots(2, 1, figsize=(10, 6), layout='constrained')
fig.suptitle('G15 R02 · Sensibilidad a tolerancia, fricción y calibración')
colors = ['#ad463c', '#d08039', '#7b64a2', '#19776b']
axes[0].imshow([[phases.index(r['resultado']) for r in groups[m]] for m in methods],
               aspect='auto', cmap=ListedColormap(colors), vmin=0, vmax=3)
axes[0].set(yticks=range(3), yticklabels=methods, xticks=range(16),
            xticklabels=range(1,17), xlabel='Escenario pareado')
for method, group in groups.items():
    successes = [r for r in group if r['resultado'] == 'exito']
    axes[1].scatter([int(r['caso']) for r in successes],
                    [float(r['holgura_B_mm']) for r in successes], label=method)
axes[1].set(xlabel='Escenario', ylabel='Holgura mínima en B (mm)\nDepósitos válidos',
            xticks=range(1,17))
axes[1].legend()
fig.supxlabel('Rojo · recogida   Naranja · traslado   Violeta · depósito   Verde · éxito')
fig.savefig(out/'comparativa.png', dpi=180)

def wilson(hits, n):
    z = 1.96
    p = hits/n
    midpoint = (p+z*z/(2*n))/(1+z*z/n)
    half = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return 100*(midpoint-half), 100*(midpoint+half)

lines = ['# Resultados de la campaña G15 R02', '',
         '| Método | Aciertos | IC Wilson 95 % descriptivo | Recogida | Traslado | Depósito |',
         '|---|---:|---:|---:|---:|---:|']
for method, group in groups.items():
    counts = Counter(r['resultado'] for r in group)
    hits = counts['exito']
    lo, hi = wilson(hits, len(group))
    lines.append(f"| {method} | {hits}/{len(group)} ({hits/len(group):.1%}) | {lo:.1f}–{hi:.1f} % | "
                 f"{counts['recogida']} | {counts['traslado']} | {counts['deposito']} |")
for reference in ('original', 'fijo'):
    pairs = list(zip(groups[reference], groups['adaptativo']))
    assert all(a['caso'] == b['caso'] for a,b in pairs)
    gains = sum(a['resultado'] != 'exito' and b['resultado'] == 'exito' for a,b in pairs)
    losses = sum(a['resultado'] == 'exito' and b['resultado'] != 'exito' for a,b in pairs)
    lines += ['', f'Adaptativo frente a {reference}. {gains} recuperaciones y {losses} regresiones.']
lines += ['', 'Los intervalos resumen esta muestra de simulación. La matriz factorial tiene una pose por celda y carece de réplicas independientes por condición.',
          '', '[Mapa de fallos y holgura](comparativa.png) · [Datos por escenario y método](resumen.csv)']
(out/'Resultados.md').write_text('\n'.join(lines)+'\n')
