"""Ejecutar con blender -b -P escena.py desde la carpeta de diseño."""
import bpy
from mathutils import Vector
from pathlib import Path
out=Path.cwd()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
def material(name,color,metal=0,rough=.38):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    for key,value in [('Base Color',(*color,1)),('Metallic',metal),('Roughness',rough)]:
        shader.inputs[key].default_value=value
    return m
alloy=material('Aluminio satinado',(.25,.33,.41),.8)
dark=material('Anodizado grafito',(.043,.062,.074),.64)
orange=material('Identificación ámbar',(.75,.16,.018),.36)
teal=material('Referencia de destino',(.035,.36,.33),.45)
ink=material('Serigrafía marfil',(.87,.91,.9))
for mesh in sorted((out/'mallas').glob('*.stl')):
    bpy.ops.wm.stl_import(filepath=str(mesh),global_scale=.001,forward_axis='Y',up_axis='Z')
    obj=bpy.context.object
    name=mesh.stem
    obj.name=name
    mat=orange if name.startswith(('Biela','Pieza')) else teal if name=='Estacion_1' else alloy if name.startswith(('Placa','Eje','Poste','Mordaza')) else dark
    obj.data.materials.append(mat)
    bevel=obj.modifiers.new('Aristas mecanizadas','BEVEL')
    bevel.width=.0007
    bevel.segments=3
    obj.modifiers.new('Normales de superficie','WEIGHTED_NORMAL')
def label(body,x,y,size,mat=dark):
    bpy.ops.object.text_add(location=(x,y,.01215))
    ob=bpy.context.object
    ob.data.body=body
    ob.data.size=size
    ob.data.materials.append(mat)
label('G15   /   TELEOPERACION',-.212,-.158,.013)
label('CELULA DE ENSAYO     /     R01',.055,-.155,.0075)
label('A   /   TOMA',.012,-.048,.007)
label('B   /   DEPOSITO',.06,-.115,.007)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.0181))
bpy.context.object.data.materials.append(material('Fondo de estudio',(.047,.063,.078),0,.68))
def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
for pos,power,size in [((-.3,-.48,.65),18,.55),((.4,.32,.5),25,.4),((.4,-.18,.28),7,.35)]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    lamp=bpy.context.object
    lamp.data.energy=power
    lamp.data.shape='DISK'
    lamp.data.size=size
    aim(lamp,(0,0,.06))
sc.world=bpy.data.worlds.new('Ambiente')
sc.world.color=(.28,.28,.28)
def camera(name,pos,target,scale):
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object
    cam.name=name
    aim(cam,target)
    cam.data.type='ORTHO'
    cam.data.ortho_scale=scale
    cam.data.clip_start=.001
    return cam
hero=camera('01 Conjunto',(.31,-.82,.48),(0,0,.075),.66)
detail=camera('02 Pinza y pieza',(.27,-.42,.23),(.054,0,.082),.23)
sc.unit_settings.system='METRIC'
sc.render.engine='CYCLES'
sc.cycles.samples=32
sc.cycles.use_denoising=True
sc.render.resolution_x=1200
sc.render.resolution_y=820
sc.render.resolution_percentage=100
sc.camera=hero
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D': area.spaces.active.region_3d.view_perspective='CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Escenario_G15.blend'))
for cam,name in [(hero,'Conjunto'),(detail,'Detalle')]:
    sc.camera=cam
    sc.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
