"""Verifica los emparejamientos y publica la evaluación de cierre G15."""
import csv
from collections import Counter
import hashlib
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

root = Path(__file__).resolve().parent
evidence = root/'evidencias'
original = (evidence/'entrada_gestos.json').read_bytes()
methods = ('adaptativo', 'centrado_B')
states = ('recogida', 'traslado', 'deposito', 'exito')
sets = {}
fig, axes = plt.subplots(2, 1, figsize=(10, 4.8), layout='constrained')
fig.suptitle('G15 R02 · Corrección de depósito en B')
for ax, name, title in zip(axes, ('R02_cierre', 'R02_reserva'),
                           ('Escenarios de diagnóstico', 'Poses reservadas')):
    directory = evidence/name
    with (directory/'resumen.csv').open() as file:
        rows = list(csv.DictReader(file))
    groups = {method: [r for r in rows if r['metodo'] == method] for method in methods}
    assert len(rows) == 32 and all(len(group) == 16 for group in groups.values())
    for a,b in zip(*groups.values()):
        assert all(a[k] == b[k] for k in ('caso','ancho_mm','cubo_mm','friccion','sesgo_mm',
                                          'dx_mm','dy_mm','giro_deg','ruido_mm'))
    for row in rows:
        assert (directory/row['datos']/'entrada_gestos.json').read_bytes() == original
    sets[title] = groups
    ax.imshow([[states.index(r['resultado']) for r in groups[m]] for m in methods],
              cmap=ListedColormap(['#aa4437','#d48746','#795ea1','#197c6e']),
              vmin=0,vmax=3,aspect='auto')
    ax.set(title=title, yticks=[0,1], yticklabels=['Adaptativo en A','Adaptativo en A y B'],
           xticks=range(16), xticklabels=range(1,17))
fig.supxlabel('Caso · Rojo recogida · Naranja traslado · Violeta depósito · Verde éxito')
destination = evidence/'R02_cierre'
fig.savefig(destination/'comparativa.png',dpi=180)

lines = ['# Evaluación de cierre G15 R02', '',
         '| Serie | Método | Aciertos | Recogida | Traslado | Depósito |',
         '|---|---|---:|---:|---:|---:|']
for title, groups in sets.items():
    for method, group in groups.items():
        counts = Counter(row['resultado'] for row in group)
        lines.append(f"| {title} | {method} | {counts['exito']}/16 | "
                     f"{counts['recogida']} | {counts['traslado']} | {counts['deposito']} |")
lines += ['', 'La serie reservada usa semilla 20261202 y una pose continua por celda factorial. '
          'El controlador usa posición sintética con ruido en X. La serie de diagnóstico se empleó para desarrollar el ajuste.',
          '', 'SHA-256 de los gestos reproducidos', '', f'`{hashlib.sha256(original).hexdigest()}`', '',
          '[Gráfica](comparativa.png) · [Diagnóstico](resumen.csv) · [Poses reservadas](../R02_reserva/resumen.csv)']
(destination/'Resultados.md').write_text('\n'.join(lines)+'\n')
