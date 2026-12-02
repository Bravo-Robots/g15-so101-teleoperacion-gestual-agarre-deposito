"""Envía landmarks por loopback. Ejecutar por separado cuando se quiera usar la cámara."""
import argparse,csv,json,socket,time
from contextlib import nullcontext
from pathlib import Path
import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.core.base_options import BaseOptions

def calibrar(mano):
    puntos=np.array([[p.x,p.y,p.z] for p in mano])
    # La z de muñeca de MediaPipe es relativa. El ancho aparente de palma gobierna la altura.
    ancho=np.linalg.norm(puntos[5,:2]-puntos[17,:2])
    puntos[:,2]+=np.clip((ancho-.065)/.15,.22,1.)
    return puntos.tolist()

def dedos_extendidos(puntos):
    """Descarta dedos doblados aunque la punta quede por encima del nudillo."""
    points = np.asarray(puntos)
    for tip in (12, 16, 20):
        finger = points[tip-3:tip+1]
        path = np.linalg.norm(np.diff(finger, axis=0), axis=1).sum()
        if path <= 0 or np.linalg.norm(finger[-1]-finger[0]) < .88*path:
            return False
    return True


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--modelo',type=Path,default=Path.home()/'Yanshee/config/gesture_recognizer.task')
    parser.add_argument('--camara',type=int,default=0)
    parser.add_argument('--video', type=Path, help='Reproduce un vídeo de mano en lugar de la webcam')
    parser.add_argument('--sin-ventana', action='store_true')
    parser.add_argument('--puerto', type=int, default=15815)
    parser.add_argument('--registro', type=Path)
    parser.add_argument('--landmarks', type=Path, help='Guarda puntos de mano, sin imágenes')
    parser.add_argument('--indicacion', type=Path)
    parser.add_argument('--vista-brazo', type=Path)
    parser.add_argument('--grabar-recorte', type=Path)
    args=parser.parse_args()
    if args.grabar_recorte and not args.landmarks:
        parser.error('--grabar-recorte requiere --landmarks para sincronizar los fotogramas')
    opts=vision.GestureRecognizerOptions(base_options=BaseOptions(model_asset_path=str(args.modelo)),running_mode=vision.RunningMode.VIDEO)
    log = args.registro.open('w', newline='') if args.registro else nullcontext()
    trace = args.landmarks.open('w') if args.landmarks else nullcontext()
    with vision.GestureRecognizer.create_from_options(opts) as recognizer, socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock, log as file, trace as hand_file:
        writer = csv.writer(file) if file else None
        if writer:
            writer.writerow(['t_ms', 'mano_detectada', 'dedos_extendidos', 'inferencia_ms'])
        timestamp = 0
        completed_at = None
        precision = False
        bloqueo_xy = False
        cap=cv2.VideoCapture(str(args.video) if args.video else args.camara)
        clip = None
        try:
            if not cap.isOpened():raise RuntimeError('No se pudo abrir la fuente de vídeo seleccionada')
            while True:
                ok,frame=cap.read()
                if not ok:break
                frame=cv2.flip(frame,1)
                if args.grabar_recorte:
                    height, width = frame.shape[:2]
                    crop = frame[height//8:7*height//8, width//5:4*width//5]
                    crop = cv2.resize(crop, (360, 270), interpolation=cv2.INTER_AREA)
                    if clip is None:
                        clip = cv2.VideoWriter(str(args.grabar_recorte),
                                               cv2.VideoWriter_fourcc(*'MJPG'), 30, (360, 270))
                        if not clip.isOpened():
                            raise RuntimeError('No se pudo guardar el recorte')
                    clip.write(crop)
                image=mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
                timestamp = max(timestamp+1, time.monotonic_ns()//1000000)
                begin = time.monotonic_ns()
                obs=recognizer.recognize_for_video(image,timestamp)
                inference_ms = (time.monotonic_ns()-begin)/1e6
                points = calibrar(obs.hand_landmarks[0]) if obs.hand_landmarks else None
                extended = points is not None and dedos_extendidos(points)
                if writer:
                    writer.writerow([timestamp, bool(obs.hand_landmarks), extended, inference_ms])
                if hand_file:
                    hand_file.write(json.dumps(dict(t_ms=timestamp, puntos=points,
                                                    extendidos=extended, inferencia_ms=inference_ms))+'\n')
                if args.indicacion:
                    payload = dict(puntos=points, extendidos=extended, precision=precision,
                                   bloqueo_xy=bloqueo_xy)
                else:
                    payload = points if extended else None
                sock.sendto(json.dumps(payload).encode(), ('127.0.0.1', args.puerto))
                if args.sin_ventana:
                    continue
                preview = crop.copy() if args.grabar_recorte else frame
                if args.indicacion and args.indicacion.exists():
                    message = args.indicacion.read_text()
                    if message == 'Ciclo terminado':
                        if completed_at is None:
                            completed_at = time.monotonic()
                        elif time.monotonic() - completed_at >= 1:
                            break
                    words = message.split()
                    line, y = '', 19
                    for word in words:
                        if len(line)+len(word) > 40:
                            cv2.putText(preview,line,(7,y),cv2.FONT_HERSHEY_SIMPLEX,.46,(255,255,255),1)
                            line, y = '', y+18
                        line += ' '+word
                    cv2.putText(preview,line,(7,y),cv2.FONT_HERSHEY_SIMPLEX,.46,(255,255,255),1)
                if args.vista_brazo:
                    arm_frame = cv2.imread(str(args.vista_brazo)) if args.vista_brazo.exists() else None
                    if arm_frame is not None and arm_frame.shape[:2] == (540,840):
                        panel = np.full((270,420,3),(35,25,16),dtype=np.uint8)
                        hand = cv2.resize(preview, (360,270))
                        panel[:,30:390] = hand
                        mode = 'PRECISION' if precision else 'NORMAL'
                        xy_mode = 'XY FIJO' if bloqueo_xy else 'XY LIBRE'
                        cv2.rectangle(panel,(30,240),(389,269),(35,25,16),-1)
                        cv2.putText(panel,f'P: {mode}   |   L: {xy_mode}',(42,259),
                                    cv2.FONT_HERSHEY_SIMPLEX,.53,(240,240,240),1)
                        arm_frame[:270,:420] = panel
                        preview = arm_frame
                    else:
                        if arm_frame is None:
                            arm_frame = np.zeros((preview.shape[0], 420, 3), dtype=np.uint8)
                        elif arm_frame.shape[0] != preview.shape[0]:
                            arm_frame = cv2.resize(arm_frame, (420, preview.shape[0]))
                        preview = np.hstack((preview, arm_frame))
                cv2.imshow('G15 | Mano y simulador', preview)
                key = cv2.waitKey(1) & 255
                if key == 27:
                    break
                if key in (ord('p'), ord('P')):
                    precision = not precision
                if key in (ord('l'), ord('L')):
                    bloqueo_xy = not bloqueo_xy
        finally:
            sock.sendto(b'null',('127.0.0.1',args.puerto))
            cap.release()
            if clip is not None:
                clip.release()
            if not args.sin_ventana:
                cv2.destroyAllWindows()
