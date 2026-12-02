"""Dispara etapas de la trayectoria validada con gestos recibidos por UDP."""
import json
import socket
import time

import numpy as np


class VistaBrazo:
    def __init__(self, model, destination, referencias=False):
        import mujoco as mj
        from PIL import Image, ImageDraw
        self.image = Image
        self.draw = ImageDraw
        self.referencias = referencias
        self.grip = model.body('gripper').id
        self.cube = model.body('pieza').id
        self.renderer = mj.Renderer(model, height=270, width=420)
        self.camera = mj.MjvCamera()
        self.camera.lookat[:] = [0, 0, .085]
        self.camera.distance, self.camera.azimuth, self.camera.elevation = .68, -67, -24
        self.destination = destination
        self.next_frame = 0
        self.views = (self.camera, 'camara_pinza', 'webcam_bancada')

    def update(self, data, now):
        if now < self.next_frame:
            return
        tiles = []
        cameras = self.views if self.referencias else self.views[:1]
        for camera in cameras:
            self.renderer.update_scene(data, camera=camera)
            tiles.append(self.image.fromarray(self.renderer.render()))
        frame = tiles[0]
        if self.referencias:
            rotation = data.xmat[self.grip].reshape(3,3)
            tcp = 1000*(data.xpos[self.grip] + rotation @ [-.0005,0,-.091])
            cube = 1000*data.xpos[self.cube]
            overview, wrist, fixed = tiles
            for tile, title in zip(tiles, ('GENERAL', 'PINZA', 'WEBCAM DE BANCADA')):
                draw = self.draw.Draw(tile)
                draw.rectangle((0,0,419,25),fill='#101923')
                draw.text((10,7), title, fill='white')
            draw = self.draw.Draw(wrist)
            draw.line((200,135,220,135), fill='#81dfcf', width=2)
            draw.line((210,125,210,145), fill='#81dfcf', width=2)
            draw = self.draw.Draw(overview)
            draw.rectangle((0,224,419,269),fill='#101923')
            draw.text((8,229), f'Pinza X {tcp[0]:.0f}   Y {tcp[1]:.0f}   Z {tcp[2]:.0f} mm',fill='white')
            draw.text((8,245), f'Cubo Z {cube[2]:.0f} mm   |   A (71,10)   B (122,-65)',fill='#81dfcf')
            frame = self.image.new('RGB',(840,540),'#101923')
            frame.paste(wrist,(420,0))
            frame.paste(fixed,(0,270))
            frame.paste(overview,(420,270))
        temporary = self.destination.with_suffix('.tmp')
        frame.save(temporary, format='JPEG', quality=82)
        temporary.replace(self.destination)
        self.next_frame = now + 90

    def close(self):
        self.renderer.close()


class CicloWebcam:
    TEXT = {
        'approche': '1/4  Abre la mano en el centro',
        'prise': '2/4  Junta pulgar e indice y manten el contacto',
        'transfert': '3/4  Desplaza la mano lateralmente manteniendo la pinza',
        'ouverture': '4/4  Separa pulgar e indice para soltar el cubo',
    }

    def __init__(self, port, out, controller, seconds, model=None):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.bind(('127.0.0.1', port))
        self.socket.setblocking(False)
        self.controller = controller
        self.trace = (out/'estado.jsonl').open('w', buffering=1)
        self.events = (out/'disparos.jsonl').open('w', buffering=1)
        self.prompt = out/'indicacion.txt'
        self.reference_x = None
        self.end = time.monotonic() + seconds
        self.preview = VistaBrazo(model, out/'brazo.jpg') if model is not None else None

    def snapshot(self, data, message, waiting):
        now = time.monotonic_ns()//1000000
        if self.preview:
            self.preview.update(data, now)
        self.trace.write(json.dumps(dict(t_ms=now,
            estado='embrague_liberado' if waiting else 'mando', mensaje=message,
            qpos=data.qpos.tolist(), orden=float(data.ctrl[5])))+'\n')

    def wait(self, phase, data):
        if phase not in self.TEXT:
            return
        message = self.TEXT[phase]
        self.prompt.write_text(message)
        print(message, flush=True)
        consecutive = 0
        while time.monotonic() < self.end:
            self.snapshot(data, message, waiting=True)
            packets = []
            while True:
                try:
                    packets.append(self.socket.recv(8192))
                except BlockingIOError:
                    break
            if packets:
                try:
                    packet = json.loads(packets[-1])
                    extended = packet.get('extendidos') if isinstance(packet, dict) else True
                    points = np.asarray(packet.get('puntos') if isinstance(packet, dict) else packet,
                                        dtype=float)
                except (ValueError, TypeError):
                    points = np.empty(0)
                valid = points.shape == (21,3) and np.isfinite(points).all()
                if phase == 'approche' and valid:
                    self.controller.ultima = None
                    valid = extended and self.controller.update(points) is not None
                if not valid:
                    consecutive = 0
                else:
                    width = np.linalg.norm(points[5,:2]-points[17,:2])
                    ratio = np.linalg.norm(points[4,:2]-points[8,:2])/max(width,1e-6)
                    x = float(points[0,0])
                    checks = {
                        'approche': ratio >= .72, 'prise': ratio <= .58,
                        'transfert': ratio <= .65 and self.reference_x is not None and abs(x-self.reference_x) >= .055,
                        'ouverture': ratio >= .72,
                    }
                    consecutive = consecutive + 1 if checks[phase] else 0
                    if consecutive >= 3:
                        if phase == 'prise':
                            self.reference_x = x
                        self.events.write(json.dumps(dict(fase=phase,
                            t_ms=time.monotonic_ns()//1000000, x=x, pinza_normalizada=ratio))+'\n')
                        return
            time.sleep(.025)
        raise TimeoutError(f'Ciclo incompleto, esperando el gesto de {phase}')

    def close(self):
        if self.preview:
            self.preview.close()
        self.trace.close()
        self.events.close()
        self.socket.close()
