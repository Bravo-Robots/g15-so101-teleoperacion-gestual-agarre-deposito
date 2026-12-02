"""Receptor UDP local para conducir el modelo MuJoCo con landmarks de mano."""
from contextlib import nullcontext
import csv
import json
import socket
import time
import numpy as np
import mujoco as mj
import mujoco.viewer


class MandoDirecto:
    """Arma con mano abierta y convierte la observación actual en una orden."""
    def __init__(self, control, initial_xyz):
        self.control = control
        self.reference = None
        self.anchor = np.asarray(initial_xyz, dtype=float)
        self.precision = False
        self.xy_locked = False
        self.last_xyz = self.anchor.copy()

    def release(self, target=None):
        self.reference = None
        if target is not None:
            self.anchor = target.copy()
            self.last_xyz = self.anchor.copy()

    def update(self, packet, current_xyz=None):
        if not isinstance(packet, dict):
            return None
        points = np.asarray(packet.get('puntos'), dtype=float)
        if points.shape != (21,3) or not np.isfinite(points).all():
            return None
        width = np.linalg.norm(points[5,:2] - points[17,:2])
        if width < .015:
            return None
        observation = np.array([points[0,0], points[0,1], width])
        if self.reference is None:
            self.control.ultima = None
            if not packet.get('extendidos') or self.control.update(points) is None:
                return None
            self.reference = observation
        precision = bool(packet.get('precision'))
        xy_locked = bool(packet.get('bloqueo_xy'))
        if (precision, xy_locked) != (self.precision, self.xy_locked):
            self.anchor = (self.last_xyz if current_xyz is None else current_xyz).copy()
            self.reference = observation
            self.precision = precision
            self.xy_locked = xy_locked
        relative = observation - self.reference
        pinch = np.linalg.norm(points[4,:2]-points[8,:2])/width
        angle = -.12 + .77*np.clip((pinch-.20)/.60, 0, 1)
        gain = .35 if self.precision else 1.
        xyz = self.anchor + gain * relative * [.34, -.34, .85]
        if self.xy_locked:
            xyz[:2] = self.anchor[:2]
        self.last_xyz = np.clip(xyz, [-.015,-.10,.035], [.15,.095,.17])
        return np.r_[self.last_xyz, angle]


def ejecutar(model, data, control, solve, xy, *, puerto, ventana, duracion, salida, evidencia=False, directo=False, vista_brazo=False):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(('127.0.0.1', puerto))
        sock.setblocking(False)
        initial_xyz = np.array([*xy, .075 if directo else .105])
        data.qpos[:5] = solve(initial_xyz, [0, -.4, .6, 1.1, 0])
        data.qpos[5] = .65
        data.ctrl[:] = data.qpos[:6]
        mj.mj_forward(model, data)

        direct = MandoDirecto(control, initial_xyz) if directo else None
        preview = None
        if vista_brazo:
            from ciclo_webcam import VistaBrazo
            preview = VistaBrazo(model, salida/'brazo.jpg', referencias=directo)
        prompt = salida/'indicacion.txt'
        if direct:
            prompt.write_text('Palma abierta en el centro para calibrar')
        piece_id = model.body('pieza').id
        if evidencia:
            cube_geom = model.geom('cubo').id
            fixed_pad = model.geom('pad_fijo').id
            moving_pad = model.geom('pad_movil').id
            support_b = {i for i in range(model.ngeom)
                         if model.geom(i).name.startswith('suelo_B_')
                         or model.geom(i).name == 'soporte_B'}


        session = mujoco.viewer.launch_passive(model, data) if ventana else nullcontext()
        trace = (salida/'estado.jsonl').open('w') if evidencia else nullcontext()
        with session as viewer, (salida/'en_vivo.csv').open('w', newline='') as file, trace as state_file:
            if viewer:
                viewer.cam.lookat[:] = [0, 0, .09]
                viewer.cam.distance = .68
            writer = csv.writer(file)
            writer.writerow(['t_s', 'estado', 'pinza_rad', 'orden_rad', 'eje_0_rad'])
            goal, state = None, 'espera'
            filtered = None
            last_prompt = None
            start = last = time.monotonic()
            deadline = start + duracion if duracion is not None else float('inf')
            first_arm = False
            while (viewer is None or viewer.is_running()) and (
                time.monotonic() < deadline
            ):
                begin = time.monotonic()
                packet = None
                while True:
                    try:
                        packet = sock.recv(8192)
                    except BlockingIOError:
                        break
                if packet is not None:
                    control.ultima = None
                    try:
                        payload = json.loads(packet)
                        cmd = direct.update(payload, current_xyz=filtered) if direct else control.update(payload)
                    except (ValueError, TypeError, IndexError):
                        cmd = None
                    goal = None
                    state = 'embrague_liberado'
                    if cmd is not None:
                        target = np.clip(cmd[:3], [-.015, -.10, .035], [.15, .095, .17])
                        if direct:
                            filtered = target if filtered is None else .25*target+.75*filtered
                            target = filtered
                        goal = np.r_[solve(target, data.ctrl[:5]), cmd[3]]
                    elif direct:
                        direct.release(filtered)
                        filtered = None
                    if cmd is not None:
                        state = 'mando'
                        if direct and not first_arm:
                            first_arm = True
                            if duracion is not None:
                                deadline = begin + duracion
                    last = begin
                if begin-last > .25:
                    goal, state = None, 'sin_datos'
                    if direct:
                        direct.release(filtered)
                        filtered = None
                for _ in range(10):
                    if goal is not None:
                        data.ctrl[:] += np.clip(goal-data.ctrl, -.003, .003)
                    mj.mj_step(model, data)
                if viewer:
                    viewer.sync()
                if preview:
                    preview.update(data, round(begin*1000))
                if direct:
                    message = ('Mando directo: mueve la mano lentamente'
                               if state == 'mando' else 'Palma abierta en el centro para calibrar')
                    if message != last_prompt:
                        prompt.write_text(message)
                        last_prompt = message
                writer.writerow([begin-start, state, data.qpos[5], data.ctrl[5], data.ctrl[0]])
                if state_file:
                    contact = {c.geom2 if c.geom1 == cube_geom else c.geom1
                               for c in data.contact if cube_geom in (c.geom1,c.geom2)}
                    state_file.write(json.dumps(dict(t_ms=round(begin*1000), estado=state,
                        qpos=data.qpos.tolist(), orden=float(data.ctrl[5]),
                        cubo_xyz=data.xpos[piece_id].tolist(),
                        contacto_fijo=fixed_pad in contact, contacto_movil=moving_pad in contact,
                        apoyo_B=bool(support_b & contact),
                        bloqueo_xy=bool(direct and direct.xy_locked)))+'\n')
                time.sleep(max(0, .02-(time.monotonic()-begin)))
        if preview:
            preview.close()
        if direct:
            prompt.write_text('Ciclo terminado')
