"""Añade la cámara al centro de la lente de la bancada y guarda su vista nominal."""
from pathlib import Path
import bpy
from mathutils import Vector
sc=bpy.context.scene
hero=sc.camera
pivot=Vector((.185,.101,.207))
axis=(Vector((.082,0,.031))-pivot).normalized()
# Frente del vidrio a 36,2 mm del pivote; el plano cercano queda delante del vidrio.
bpy.ops.object.camera_add(location=pivot+axis*.0365)
cam=bpy.context.object;cam.name='Cámara de proceso / nominal'
cam.rotation_euler=axis.to_track_quat('-Z','Y').to_euler()
cam.data.lens=5.0;cam.data.sensor_width=6.4;cam.data.clip_start=.0008
sc.camera=hero
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'Escenario_R02.blend'))
sc.camera=cam;sc.render.filepath=str(Path.cwd()/'Vista_sensor.png')
bpy.ops.render.render(write_still=True)
