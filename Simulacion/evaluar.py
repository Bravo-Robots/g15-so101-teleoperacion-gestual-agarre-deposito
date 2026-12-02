"""Evalúa las medidas de MuJoCo y representa el ensayo sin alterar los datos."""
import csv,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--salida',type=Path,default=Path(__file__).parent/'evidencias')
out=parser.parse_args().salida
with (out/'telemetria.csv').open() as f: rows=list(csv.DictReader(f))
def series(key):return np.array([float(r[key]) for r in rows])
def contacto(key):return np.array([r[key]=='True' for r in rows])
t=series('t_s'); xyz=np.array([series(k)*1000 for k in ('x_m','y_m','z_m')]).T
phase=np.array([r['fase'] for r in rows]); transfer=phase=='transfert'; rest=phase=='stabilisation'
fijo=contacto('contacto_fijo');movil=contacto('contacto_movil');base=contacto('soporte_B')
a=np.array([71,10]);b=np.array([122,-65])
distance=float(np.linalg.norm(xyz[-1,:2]-b))
rise=float(np.max(xyz[:,2])-xyz[0,2])
drift=float(np.max(np.linalg.norm(xyz[rest]-xyz[rest][0],axis=1)))
metrics={'duracion_s':round(len(t)*.02,2),'altura_ganada_mm':rise,'error_centro_B_mm':distance,'deriva_final_mm':drift,'fraccion_contacto_bilateral_traslado':float((fijo&movil)[transfer].mean()),'centro_final_mm':xyz[-1].tolist()}
criteria={'inicio_en_A':np.linalg.norm(xyz[0,:2]-a)<1,'elevacion_50_mm':rise>50,'contacto_bilateral_durante_traslado':np.all((fijo&movil)[transfer]),'error_centro_menor_5_mm':distance<5,'apoyo_B_ultimo_segundo':np.all(base[rest]),'pinza_libre_ultimo_segundo':not np.any((fijo|movil)[rest]),'deriva_menor_1_mm':drift<1}
r02='holgura_B_mm' in rows[0]
if r02:
    margin=series('holgura_B_mm')[rest].min()
    metrics['holgura_minima_final_mm']=float(margin)
    criteria['cubo_dentro_del_alojamiento_R02']=margin>0
    criteria['altura_de_asiento']=np.all(np.abs(xyz[rest,2]-33)<.2)
metrics['criterios']={k:bool(v) for k,v in criteria.items()}
(out/'resultado.json').write_text(json.dumps(metrics,indent=2)+'\n')
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.18,'savefig.dpi':160})
fig,axs=plt.subplots(3,1,figsize=(10,7),sharex=True,layout='constrained')
fig.suptitle('G15  |  Ensayo de recogida y depósito',fontweight='bold')
axs[0].plot(t,xyz[:,2],color='#147d75');axs[0].set_ylabel('Centro del cubo (mm)')
axs[1].plot(t,np.degrees(series('orden_rad')),label='Consigna',ls='--');axs[1].plot(t,np.degrees(series('pinza_rad')),label='Medida',color='#d16a2a');axs[1].legend();axs[1].set_ylabel('Pinza (°)')
for i,(c,label) in enumerate([(fijo,'Dedo fijo'),(movil,'Dedo móvil'),(base,'Apoyo B')]):
    axs[2].fill_between(t,i,i+.72,where=c,step='post',color=['#46748c','#176c65','#e99238'][i])
axs[2].set_yticks([.36,1.36,2.36],['Dedo fijo','Dedo móvil','Apoyo B']);axs[2].set_xlabel('Tiempo simulado (s)')
for ax in axs:
    for label in ('prise','transfert','ouverture'):
        tt=t[phase==label];ax.axvspan(tt[0],tt[-1],color='#547180',alpha=.07)
fig.savefig(out/'altura_pinza_contactos.png');plt.close(fig)
fig,ax=plt.subplots(figsize=(7,5),layout='constrained');ax.plot(xyz[:,0],xyz[:,1],color='#147d75',label='Centro del cubo');ax.scatter(*a,label='Centro A',marker='o');ax.scatter(*b,label='Centro B',marker='+',s=110)
from matplotlib.patches import Rectangle
half=16 if r02 else 20
for pos in (a,b):ax.add_patch(Rectangle(pos-half,2*half,2*half,fill=False,edgecolor='#899ba0',linestyle='--'))
ax.set(xlabel='X (mm)',ylabel='Y (mm)',title='Trayectoria del cubo sobre la bancada',aspect='equal');ax.legend();fig.savefig(out/'trayectoria.png')
print(json.dumps(metrics,indent=2))
if not all(criteria.values()):raise SystemExit('Ensayo fuera de criterio')
