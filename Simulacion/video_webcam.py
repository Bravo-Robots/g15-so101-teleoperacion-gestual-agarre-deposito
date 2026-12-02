"""Compone evidencia sincronizada a partir de coordenadas, sin fotogramas de cámara."""
from bisect import bisect_right
import json
import math
from pathlib import Path
import subprocess

import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.spatial import ConvexHull, QhullError

FINGERS = ((0, 1, 2, 3, 4), (0, 5, 6, 7, 8), (0, 9, 10, 11, 12),
           (0, 13, 14, 15, 16), (0, 17, 18, 19, 20))
FONT = Path('/usr/share/fonts/truetype/dejavu')


def load(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def pinch(points):
    palm = np.linalg.norm(points[5] - points[17])
    return np.linalg.norm(points[4] - points[8]) / palm if palm > 1e-6 else None


class CroppedVideo:
    """Decode camera frames by index. The landmark clock drives playback."""
    size = (360, 270)

    def __init__(self, path):
        self.process = subprocess.Popen(
            ['ffmpeg', '-loglevel', 'quiet', '-i', str(path), '-f', 'rawvideo',
             '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        self.index = -1
        self.frame = None

    def get(self, index):
        while self.index < index:
            raw = self.process.stdout.read(self.size[0]*self.size[1]*3)
            if len(raw) != self.size[0]*self.size[1]*3:
                raise RuntimeError('El recorte tiene menos fotogramas que la traza')
            self.frame = Image.frombytes('RGB', self.size, raw)
            self.index += 1
        return self.frame

    def close(self):
        self.process.stdout.close()
        if self.process.poll() is None:
            self.process.terminate()
        self.process.wait()


def renderizar(model, data, out):
    assisted = (out/'disparos.jsonl').exists()
    multi = out.name.startswith(('directo-', 'ciclo-asistido-multicamara'))
    hands, states = (load(out/name) for name in ('mano.jsonl', 'estado.jsonl'))
    htime, stime = ([row['t_ms'] for row in trace] for trace in (hands, states))
    start, stop = max(htime[0], stime[0]), min(htime[-1]+1500, stime[-1])
    excerpt = False
    if assisted:
        triggers = load(out/'disparos.jsonl')
        if triggers:
            start = max(start, triggers[0]['t_ms']-1800)
    elif out.name.startswith('directo-'):
        active = [row['t_ms'] for row in states if row['estado'] == 'mando']
        if active:
            start = max(start, active[0]-1800)
            stop = min(stop, active[-1]+2200)
            if stop-start > 45000 and 'cubo_xyz' in states[-1]:
                final_xy = np.asarray(states[-1]['cubo_xyz'][:2])
                if np.linalg.norm(final_xy-[.122,-.065]) > .005:
                    grasps = [row for row in states
                              if row.get('contacto_fijo') and row.get('contacto_movil')]
                    peak = max(grasps or states, key=lambda row: row['cubo_xyz'][2])
                    start = max(start, peak['t_ms']-8500)
                    stop = min(stop, start+22000)
                    excerpt = True

    regular = ImageFont.truetype(str(FONT/'DejaVuSans.ttf'), 15)
    small = ImageFont.truetype(str(FONT/'DejaVuSans.ttf'), 13)
    bold = ImageFont.truetype(str(FONT/'DejaVuSans-Bold.ttf'), 21)
    camera = mj.MjvCamera()
    camera.lookat[:] = [0, 0, .085]
    camera.distance, camera.azimuth, camera.elevation = .68, -67, -24
    crop_path = out/'recorte.avi'
    crop = CroppedVideo(crop_path) if crop_path.exists() else None
    renderer = mj.Renderer(model, height=270 if multi else 426, width=420 if multi else 600)
    proc = subprocess.Popen(
        ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
         '-s', '980x540', '-r', '20', '-i', '-', '-c:v', 'libx264', '-pix_fmt',
         'yuv420p', str(out/'webcam_g15.mp4')], stdin=subprocess.PIPE)
    try:
        for tick in range(start, stop, 50):
            hand_index = bisect_right(htime, tick)-1
            hand = hands[hand_index]
            state = states[bisect_right(stime, tick)-1]
            data.qpos[:] = state['qpos']
            mj.mj_forward(model, data)
            canvas = Image.new('RGB', (980, 540), '#101923')
            if multi:
                for view, caption, position, size in (
                    ('camara_pinza','PINZA',(380,59),(294,189)),
                    ('webcam_bancada','WEBCAM DE BANCADA',(681,59),(294,189)),
                    (camera,'VISTA GENERAL',(515,257),(330,212)),
                ):
                    renderer.update_scene(data, camera=view)
                    tile = Image.fromarray(renderer.render()).resize(size)
                    canvas.paste(tile,position)
                    tile_draw = ImageDraw.Draw(canvas)
                    x,y = position
                    tile_draw.rectangle((x,y,x+size[0]-1,y+20),fill='#101923')
                    tile_draw.text((x+7,y+3),caption,fill='white',font=small)
            else:
                renderer.update_scene(data, camera=camera)
                canvas.paste(Image.fromarray(renderer.render()), (380, 53))
            d = ImageDraw.Draw(canvas)
            label = {'mando': 'MANDO ACTIVO', 'embrague_liberado': 'MANDO LIBERADO',
                     'sin_datos': 'SIN DATOS', 'espera': 'EN ESPERA'}[state['estado']]
            if assisted:
                label = 'ETAPA ASISTIDA' if state['estado'] == 'mando' else 'ESPERANDO GESTO'
            highlight = '#66debd' if state['estado'] == 'mando' else '#ffc174'
            title = 'G15 R02 · Ciclo asistido por gestos' if assisted else 'G15 R02 · Teleoperación con webcam'
            if excerpt:
                title = 'G15 R02 · Mando directo · Extracto'
            d.text((20, 14), title, fill='white', font=bold)
            d.text((775, 17), f'{(tick-start)/1000:05.1f} s  ·  MuJoCo', fill='#b9ccdb', font=regular)
            d.text((20, 57), label, fill=highlight, font=bold)
            d.rectangle((20, 93, 379 if crop else 355, 366), outline='#415468')
            points = hand['puntos'] if tick-hand['t_ms'] < 220 else None
            if points is None:
                d.text((36, 216), 'Sin mano detectada', fill='#b9ccdb', font=regular)
                d.text((20, 380), 'Retirada: la consigna se conserva', fill='#b9ccdb', font=regular)
            else:
                points = np.asarray(points)
                normalized = points[:, :2]
                if crop:
                    normalized = (normalized-[.2,.125])/[.6,.75]
                width, height = crop.size if crop else (335,273)
                xy = [(20+width*x, 93+height*y) for x,y in np.clip(normalized, 0, 1)]
                if crop:
                    frame = crop.get(hand_index)
                    pixel_points = normalized * crop.size
                    mask = Image.new('L', crop.size)
                    try:
                        hull = ConvexHull(pixel_points)
                        outline = [tuple(pixel_points[i]) for i in hull.vertices]
                        mask_draw = ImageDraw.Draw(mask)
                        mask_draw.polygon(outline, fill=255)
                        mask_draw.line([*outline,outline[0]], fill=255, width=19, joint='curve')
                        for x,y in outline:
                            mask_draw.ellipse((x-9,y-9,x+9,y+9),fill=255)
                        mask = mask.filter(ImageFilter.GaussianBlur(2))
                        canvas.paste(frame, (20, 93), mask)
                    except QhullError:
                        pass
                for index, finger in enumerate(FINGERS):
                    color = '#ffcb79' if index < 2 else '#70d7cf'
                    d.line([xy[i] for i in finger], fill=color, width=3)
                for i,(x,y) in enumerate(xy):
                    d.ellipse((x-3,y-3,x+3,y+3), fill='white')
                    if i in (0,4,8,12,16,20):
                        d.text((x+5,y-8), str(i), fill='white', font=small)
                ratio = pinch(points[:, :2] if assisted else points)
                if ratio is not None:
                    d.text((20, 380), f'Distancia pulgar–índice / palma: {ratio:.2f}',
                           fill='#ffcb79', font=regular)
                d.text((20, 407), f'Inferencia óptica: {hand["inferencia_ms"]:.1f} ms',
                       fill='#b9ccdb', font=regular)
            if state.get('bloqueo_xy'):
                d.text((20, 430), 'X/Y BLOQUEADAS · altura y pinza activas',
                       fill='#81dfcf', font=small)
            if 'apoyo_B' in state:
                contact = ('Apoyado en B' if state['apoyo_B'] else
                           'Contacto bilateral' if state['contacto_fijo'] and state['contacto_movil']
                           else 'Sin apoyo en B')
                d.text((400,470),contact,fill='#81dfcf',font=small)
            if 'mensaje' in state:
                d.text((400, 460), state['mensaje'], fill='#ffdf99', font=regular,
                       stroke_width=2, stroke_fill='#101923')
            d.text((20, 457), '0 muñeca  ·  4 y 8 pinza  ·  12, 16 y 20 embrague',
                   fill='#b9ccdb', font=small)
            control_note = ('Abrir → acercar/soltar · Pinza → agarrar · Mover → trasladar'
                            if assisted else 'Muñeca → X/Y/Z · Pulgar e índice → pinza')
            d.text((20, 487), control_note, fill='white', font=small if assisted else regular)
            d.text((400, 490), f'Pinza medida {math.degrees(state["qpos"][5]):.1f}°'
                   f'  ·  Consigna {math.degrees(state["orden"]):.1f}°'
                   f'  ·  Giro base {math.degrees(state["qpos"][0]):.1f}°',
                   fill='white', font=regular)
            d.line((20, 523, 960, 523), fill='#415468', width=3)
            d.line((20, 523, 20+940*(tick-start)/(stop-start), 523), fill=highlight, width=3)
            proc.stdin.write(canvas.tobytes())
    finally:
        proc.stdin.close()
        renderer.close()
        if crop:
            crop.close()
    if proc.wait():
        raise RuntimeError('FFmpeg no pudo cerrar la evidencia de webcam')
