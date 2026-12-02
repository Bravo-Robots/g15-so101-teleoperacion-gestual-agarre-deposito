"""Renderiza una órbita de inspección en el archivo Blender abierto."""
import bpy, math
from mathutils import Vector
from pathlib import Path
sc=bpy.context.scene
cam=sc.camera
sc.render.resolution_percentage=60
sc.cycles.samples=4
sc.render.fps=12
sc.render.image_settings.file_format='FFMPEG'
sc.render.ffmpeg.format='MPEG4'
sc.render.ffmpeg.codec='H264'
sc.render.filepath=str(Path.cwd()/'Inspeccion_R02.mp4')
sc.frame_end=48
for frame in range(1,49):
    angle=math.radians(-88+70*(frame-1)/47)
    cam.location=(1.04*math.cos(angle),1.04*math.sin(angle),.47)
    cam.rotation_euler=(Vector((.008,.010,.096))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert(data_path='location',frame=frame)
    cam.keyframe_insert(data_path='rotation_euler',frame=frame)
bpy.ops.render.render(animation=True)
