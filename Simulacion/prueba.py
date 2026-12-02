"""Ciclo de aceptación G15. Todas las longitudes del modelo están en metros."""
import csv, json, os, sys, subprocess
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import mujoco as mj
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from gestos import ControlGestual, mano_de_prueba

ROOT=Path(__file__).resolve().parent
import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--nido-mm',type=float,choices=(32.,40.),default=40.)
parser.add_argument('--video',action='store_true')
parser.add_argument('--en-vivo',action='store_true')
parser.add_argument('--ciclo-webcam', action='store_true')
parser.add_argument('--vista-brazo', action='store_true')
parser.add_argument('--mando-directo', action='store_true')
parser.add_argument('--traza-evidencia', action='store_true')
parser.add_argument('--render-evidencia', action='store_true')
parser.add_argument('--sin-ventana', action='store_true')
parser.add_argument('--duracion-vivo', type=float)
parser.add_argument('--puerto', type=int, default=15815)
parser.add_argument('--nivelar-b', action='store_true')
parser.add_argument('--margen-liberacion-mm', type=float, default=.35)
parser.add_argument('--apertura-primero', action='store_true')
parser.add_argument('--liberacion-baja', action='store_true',
                    help='Variante experimental de descenso adicional antes de liberar')
parser.add_argument('--entrada',type=Path,help='Secuencia JSON de órdenes mediante 21 landmarks calibrados')
parser.add_argument('--salida',type=Path,default=ROOT/'evidencias')
parser.add_argument('--pinza-abierta',action='store_true',help='Control negativo sin cierre')
parser.add_argument('--pose-a', nargs=3, type=float, default=(0., 0., 0.),
                    metavar=('DX_MM', 'DY_MM', 'GIRO_DEG'),
                    help='Desplazamiento respecto a A y giro inicial alrededor de Z')
parser.add_argument('--agarre-original', action='store_true',
                    help='Reproduce la calibración R02 inicial')
parser.add_argument('--adaptativo', action='store_true')
parser.add_argument('--centrar-deposito', action='store_true',
                    help='Centra el cubo suspendido en B antes del descenso R02')
parser.add_argument('--error-observacion-mm', type=float, default=0.)
parser.add_argument('--ancho-real-mm', type=float, default=32.)
parser.add_argument('--cubo-mm', type=float, default=30.)
parser.add_argument('--friccion-pads', type=float, default=1.3)
parser.add_argument('--sesgo-mm', type=float, default=0.)
args=parser.parse_args()
OUT=args.salida
OUT.mkdir(exist_ok=True,parents=True)
ref=ROOT.parent/'Diseno_R02/referencia'
E=ET.SubElement
def vec(x): return ' '.join(map(str,x))
tree=ET.parse(ref/'so101_new_calib.xml')
xml=tree.getroot();xml.find('compiler').set('meshdir',str(ref/'assets'))
E(xml,'option',timestep='.002',integrator='implicitfast',cone='elliptic',iterations='80')
E(E(xml,'visual'),'global',offwidth='720',offheight='480')
world=xml.find('worldbody');world.find('body').set('pos','-.145 .01 .018')
# Robot/entorno usan máscaras distintas para evitar pares entre envolventes del mismo brazo.
for body in world.iter('body'):
    for g in list(body.findall('geom')):
        if g.get('class')=='collision':
            if body.get('name') in ('gripper','moving_jaw_so101_v1'): body.remove(g)
            else: g.set('contype','2');g.set('conaffinity','1')
def box(parent,name,pos,size,color,**kw):
    return E(parent,'geom',name=name,type='box',pos=vec(pos),size=vec(size),rgba=color,**kw)
fixed=world.find(".//body[@name='gripper']")
jaw=world.find(".//body[@name='moving_jaw_so101_v1']")

def optical_camera(parent, name, position, target, up, fovy):
    forward = np.asarray(target) - position
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, up)
    right /= np.linalg.norm(right)
    vertical = np.cross(right, forward)
    E(parent, 'camera', name=name, pos=vec(position),
      xyaxes=vec(np.r_[right, vertical]), fovy=str(fovy))


# Monocular process camera from Diseno_R02/vista_sensor.py.
pivot = np.array([.185, .101, .207])
focus = np.array([.082, 0., .031])
axis = focus - pivot
lens = pivot + .0365 * axis / np.linalg.norm(axis)
vertical_fov = np.degrees(2*np.arctan((6.4*270/420)/(2*5.0)))
optical_camera(world, 'webcam_bancada', lens, focus, [0,0,1], vertical_fov)
# A virtual wrist camera sits behind the fingers and looks at their midpoint.
optical_camera(fixed, 'camara_pinza', np.array([0., -.036, -.038]),
               np.array([-.0005, 0., -.097]), [0,1,0], 73.)

# Pads aligned in the closed pose. Transform the moving pad into its jaw frame.
jc=np.fromstring(jaw.get('pos'),sep=' ')
q=np.fromstring(jaw.get('quat'),sep=' '); jr=Rotation.from_quat(q[[1,2,3,0]])
for name,body,point in [('pad_fijo',fixed,[-.018,0,-.091]),('pad_movil',jaw,[.001,0,-.091])]:
    pad=box(body,name,point if body is fixed else jr.inv().apply(point-jc),[.0025,.010,.009],'0.09 0.1 0.1 1',friction='1.3 .01 .001',condim='4',contype='2',conaffinity='1',mass='.002')
    if args.friccion_pads != 1.3:
        pad.set('friction', f'{args.friccion_pads} .01 .001')
        pad.set('priority', '1')
    if body is jaw: pad.set('quat',vec(jr.inv().as_quat()[[3,0,1,2]]))
A=np.array([.071,.010]); B=np.array([.122,-.065])
box(world,'bancada',[0,0,.006],[.244,.15,.006],'.26 .29 .31 1')
for key,xy in [('A',A),('B',B)]:
    if args.nido_mm == 32: continue
    box(world,'soporte_'+key,[*xy,.015],[.032,.029,.003],'.08 .29 .30 1')
    for axis in (0,1):
        for sign in (-1,1):
            p=xy.copy();p[axis]+=sign*(args.nido_mm/2000+.002)
            sz=[.027,.027,.002];sz[axis]=.002
            box(world,f'borde_{key}_{axis}_{sign}',[*p,.020],sz,'.09 .32 .32 1')
cube=E(world,'body',name='pieza',pos=vec([*A,.033]));E(cube,'freejoint')
dx_mm, dy_mm, yaw_deg = args.pose_a
half_cube = args.cubo_mm / 2000
cube.set('pos',vec([A[0]+dx_mm/1000,A[1]+dy_mm/1000,.018+half_cube]))
cube.set('quat',vec(Rotation.from_euler('z',yaw_deg,degrees=True).as_quat()[[3,0,1,2]]))

box(cube,'cubo',[0,0,0],[half_cube]*3,'.15 .46 .85 1',mass='.035',friction='1 .01 .001')
E(world,'light',pos='0 -.3 .7',dir='0 .3 -1',directional='true',diffuse='.85 .84 .80',ambient='.35 .35 .35',castshadow='false')
E(world,'light',pos='.2 .3 .6',dir='-.2 -.3 -.6',directional='true',diffuse='.55 .58 .64',castshadow='false')
# El CAD R02 aporta las superficies de presentación. Las colisiones siguen siendo primitivas.
assets=xml.find('asset')
for path in sorted((ROOT.parent/'Diseno_R02/utillaje').glob('*.stl')):
    name=path.stem
    if args.nido_mm != 32 and name.startswith(('Nest','Socket_Nest')): continue
    # FreeCAD exporta STL ASCII. Indexar sus vértices evita depender de un conversor.
    vertices=np.array([line.split()[1:] for line in path.read_text().splitlines() if line.lstrip().startswith('vertex ')],dtype=float)
    if name.startswith('Nest_') and args.ancho_real_mm != 32.:
        station_center = (A if name == 'Nest_0' else B) * 1000
        vertices[:, :2] = station_center + (vertices[:, :2]-station_center) * args.ancho_real_mm/32
    points,indices=np.unique(vertices,axis=0,return_inverse=True)
    E(assets,'mesh',name='cad_'+name,vertex=vec(points.flatten()),face=vec(indices.flatten()),scale='.001 .001 .001')
    if name.startswith('Nest_'):
        # The R02 nest is a height field. Extrude each upward STL facet to
        # the underside so MuJoCo retains the pocket, reliefs and screw holes.
        station = 'A' if name == 'Nest_0' else 'B'
        for index, tri in enumerate(vertices.reshape(-1,3,3)):
            normal = np.cross(tri[1]-tri[0], tri[2]-tri[0])
            if normal[2] <= 0 or np.min(tri[:,2]) <= 12: continue
            bottom = tri.copy()
            bottom[:,2] = 12
            prism = np.vstack((tri,bottom)) * .001
            origin = prism.mean(axis=0)
            part = f'r02_{station}_{index}'
            E(assets,'mesh',name=part,vertex=vec((prism-origin).flatten()))
            prefix = 'suelo' if np.allclose(tri[:,2],18) else 'pared'
            E(world,'geom',name=f'{prefix}_{station}_{index}',type='mesh',mesh=part,
              pos=vec(origin),rgba='0 0 0 0',group='3')
    color=('.22 .26 .28 1' if name in ('Deck','Extrusion') else '.12 .48 .83 1' if name=='Coupon' else '.10 .12 .13 1')
    geom=E(cube if name=='Coupon' else world,'geom',type='mesh',mesh='cad_'+name,rgba=color,contype='0',conaffinity='0',mass='0',group='2')
    if name=='Coupon':geom.set('pos',vec([-A[0],-A[1],-.033]))
world.find("geom[@name='bancada']").set('rgba','0 0 0 0')
cube.find("geom[@name='cubo']").set('rgba','0 0 0 0')
E(world,'geom',type='plane',size='2 2 .01',pos='0 0 -.0161',rgba='.14 .16 .17 1',contype='0',conaffinity='0')
if args.nido_mm == 32:
    xml.find("actuator/position[@name='gripper']").set('forcerange','-.16 .16')
    xml.find(".//body/joint[@name='gripper']").set('damping','.015')
model=mj.MjModel.from_xml_string(ET.tostring(xml,encoding='unicode')); data=mj.MjData(model); ik=mj.MjData(model)
site=model.site('gripperframe').id; grip=model.body('gripper').id
# Midpoint of pads near contact, along the fingers.
center=np.array([-.0005 if args.nido_mm == 32 else .002,0,-.091])
def solve(target,start,tilt=(0.,0.)):
    def residual(q):
        ik.qpos[:5]=q;mj.mj_forward(model,ik)
        rot=ik.xmat[grip].reshape(3,3)
        return np.r_[100*(ik.xpos[grip]+rot@center-target),(rot[0,2]-tilt[0])*3,(rot[1,2]-tilt[1])*3,rot[1,0]*2]
    return least_squares(residual,start,bounds=(model.jnt_range[:5,0]+.001,model.jnt_range[:5,1]-.001),max_nfev=65).x
phases=[('approche',A,.105,.65,1),('descente',A,.038,.65,1.3),('prise',A,.038,-.12,.8),('levage',A,.113,-.12,1),('transfert',B,.113,-.12,1.6),('depot',B,.037,-.12,1.1),('ouverture',B,.037,.65,.7),('retrait',B,.115,.65,1.1),('stabilisation',B,.115,.65,1)]
ctl=ControlGestual()
if args.render_evidencia:
    from video_webcam import renderizar
    renderizar(model, data, OUT)
    sys.exit(0)
if args.en_vivo:
    from en_vivo import ejecutar
    ejecutar(model,data,ctl,solve,A, puerto=args.puerto, ventana=not args.sin_ventana,
             duracion=args.duracion_vivo, salida=OUT, evidencia=args.traza_evidencia,
             directo=args.mando_directo, vista_brazo=args.vista_brazo)
    sys.exit(0)
sequence=json.loads(args.entrada.read_text()) if args.entrada else [
    dict(fase=ph,duracion=sec,mano=mano_de_prueba(*xy,z,g).tolist()) for ph,xy,z,g,sec in phases]
(OUT/'entrada_gestos.json').write_text(json.dumps(sequence,indent=2))
start=solve(ctl.update(sequence[0]['mano'])[:3],[0,-.4,.6,1.1,0])
data.qpos[:6]=[*start,.65];data.ctrl[:]=data.qpos[:6];mj.mj_forward(model,data)
rows=[];render=args.video
if render:
    renderer=mj.Renderer(model,height=480,width=720);cam=mj.MjvCamera();cam.lookat[:]=[0,0,.086];cam.distance=.68;cam.azimuth= -67;cam.elevation=-24
    labels=['Aproximación a A','Descenso','Cierre de la pinza','Elevación','Traslado a B','Descenso en B','Apertura','Retirada','Comprobación de apoyo']
    overlays=[]; tick=0
    for sample,label in zip(sequence,labels):
        end=tick+sample['duracion']
        overlays.append(f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='G15  |  {label}':x=16:y=h-38:fontsize=19:fontcolor=white:box=1:boxcolor=black@0.68:boxborderw=6:enable='gte(t,{tick})*lt(t,{end})'")
        tick=end
    proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','720x480','-r','25','-i','-','-vf',','.join(overlays),'-c:v','libx264','-pix_fmt','yuv420p',str(OUT/'ciclo.mp4')],stdin=subprocess.PIPE)
prev=data.ctrl.copy()
# Synthetic position sensor. The controller receives a noisy measurement once in A.
measured_x = data.xpos[model.body('pieza').id, 0] + args.error_observacion_mm/1000
deposit_correction = np.zeros(2)
deposit_tilt = np.zeros(2)
live = None
if args.ciclo_webcam:
    import time
    from ciclo_webcam import CicloWebcam
    live = CicloWebcam(args.puerto, OUT, ControlGestual(), args.duracion_vivo or 65,
                      model=model if args.vista_brazo else None)
phase_names = dict(approche='Aproximacion a A', descente='Descenso en A', prise='Agarre en A',
                   levage='Elevacion', transfert='Traslado hacia B', depot='Descenso en B',
                   ouverture='Suelta en B', retrait='Retirada', stabilisation='Cubo apoyado en B')
for sample in sequence:
    phase,seconds=sample['fase'],sample['duracion']
    if live:
        live.wait(phase, data)
        action = phase_names[phase]
        live.prompt.write_text(action)
        phase_start = time.monotonic()
    x,y,z,angle=ctl.update(sample['mano'])
    # Leave clearance for the fixed finger on the left of the cube in A.
    if args.nido_mm == 32 and not args.agarre_original and phase in (
        'approche', 'descente', 'prise', 'levage',
    ):
        x += measured_x - A[0] - .001 if args.adaptativo else -.001
    x += args.sesgo_mm/1000
    if args.nido_mm == 32 and args.centrar_deposito:
        if phase == 'depot':
            # Estimate the accumulated arm and grip offset while the cube is airborne.
            observed_xy = data.xpos[model.body('pieza').id, :2].copy()
            observed_xy[0] += args.error_observacion_mm/1000
            deposit_correction = np.clip(B - observed_xy + [.0006, 0.], -.003, .003)
        x += deposit_correction[0]
        y += deposit_correction[1]
    if args.nivelar_b:
        if phase == 'depot':
            cube_id = model.body('pieza').id
            cube_vertical = data.xmat[cube_id].reshape(3,3)[:,2]
            gripper_vertical = data.xmat[grip].reshape(3,3)[:,2]
            deposit_tilt = np.clip(gripper_vertical[:2] - cube_vertical[:2], -.22, .22)
            observed_xy = data.xpos[cube_id,:2].copy()
            observed_xy[0] += args.error_observacion_mm/1000
            offset = args.margen_liberacion_mm/1000
            deposit_correction = np.clip(B - observed_xy + [offset, 0.], -.003, .003)
        x += deposit_correction[0]
        y += deposit_correction[1]
    # Back the stationary finger away as the moving finger releases the part.
    if args.nido_mm == 32 and phase in ("ouverture","retrait","stabilisation"):
        x -= .003
    if args.liberacion_baja and phase in ('depot', 'ouverture'):
        z -= .002
    if args.pinza_abierta:angle=.65
    goal=np.r_[solve([x,y,z],prev[:5],deposit_tilt),angle]
    steps=round(seconds/.002)
    for k in range(steps):
        u=(k+1)/steps;u=u*u*(3-2*u)
        data.ctrl[:]=prev+(goal-prev)*u
        if args.apertura_primero and phase == 'ouverture':
            arm_fraction = np.clip(((k+1)/steps-.30)/.70,0,1)
            arm_fraction = arm_fraction**2 * (3-2*arm_fraction)
            data.ctrl[:5] = prev[:5] + (goal[:5]-prev[:5])*arm_fraction
        mj.mj_step(model,data)
        if k%10==0:
            if live:
                live.snapshot(data, action, waiting=False)
                time.sleep(max(0, phase_start + (k+10)*.002 - time.monotonic()))
            pairs=[{model.geom(c.geom1).name,model.geom(c.geom2).name} for c in data.contact]
            pos=data.xpos[model.body('pieza').id]
            rows.append([data.time,phase,*pos,data.qpos[5],data.ctrl[5],*[(any('cubo' in pair and any(g.startswith('suelo_B_') for g in pair) for pair in pairs) if n=='soporte_B' and args.nido_mm==32 else {'cubo',n} in pairs) for n in ('pad_fijo','pad_movil','soporte_B')]])
            if args.nido_mm == 32:
                # Signed distance to the 32 mm rounded square (1 mm corner radius).
                # Checking all eight projected corners conservatively ignores the reliefs.
                from itertools import product
                rotation=data.xmat[model.body('pieza').id].reshape(3,3)
                corners=pos+np.asarray(list(product((-half_cube,half_cube),repeat=3)))@rotation.T
                radius=.001*args.ancho_real_mm/32
                delta=np.abs(corners[:,:2]-B)-(args.ancho_real_mm/2000-radius)
                sdf=np.linalg.norm(np.maximum(delta,0),axis=1)+np.minimum(delta.max(axis=1),0)-radius
                yaw = np.degrees(np.arctan2(rotation[1,0], rotation[0,0]))
                tilt = np.degrees(np.arccos(np.clip(rotation[2,2],-1,1)))
                rows[-1].extend((-1000*sdf.max(), yaw, tilt))
        if render and round(data.time/.002)%20==0:
            renderer.update_scene(data,camera=cam);proc.stdin.write(renderer.render().tobytes())
    prev=goal
if live:
    live.prompt.write_text('Ciclo terminado')
    live.close()
if render:proc.stdin.close();assert proc.wait()==0;renderer.close()
with (OUT/'telemetria.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['t_s','fase','x_m','y_m','z_m','pinza_rad','orden_rad','contacto_fijo','contacto_movil','soporte_B']+(['holgura_B_mm','giro_cubo_deg','inclinacion_cubo_deg'] if args.nido_mm==32 else []));w.writerows(rows)
if args.pinza_abierta:
    lift=max(row[4] for row in rows)-rows[0][4]
    print('Control con pinza abierta: elevación máxima (m)',lift)
    assert lift<.01 and not any(row[9] for row in rows)
