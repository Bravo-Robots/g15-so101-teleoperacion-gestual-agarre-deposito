"""Escena de inspección de la célula, en metros. Ejecutar dentro de Diseno_R02."""
from pathlib import Path
import bpy,json,math
from mathutils import Vector, Matrix
out=Path.cwd()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
def finish(name,color,metal,rough,micro=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    nodes=m.node_tree.nodes; links=m.node_tree.links
    bs=nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
    if micro:
        tex=nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=900
        bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.14;bump.inputs['Distance'].default_value=micro
        links.new(tex.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    return m
alloy=finish('Aluminio microgranallado',(.30,.34,.36),.8,.34,.00008)
black=finish('Aluminio anodizado',(.032,.039,.045),.72,.28)
rubber=finish('Elastómero',(.014,.017,.016),.02,.58)
poly=finish('Polímero técnico / ocre',(.50,.202,.036),.04,.36,.00008)
motor=finish('Carcasa servo',(.028,.031,.034),.13,.32,.00004)
steel=finish('Acero pavonado',(.10,.12,.13),.86,.24)
glass=finish('Óptica multicapa',(.014,.065,.09),.55,.085)
nest=finish('Acetal mecanizado',(.038,.073,.080),.12,.41)
part=finish('Cupón anodizado azul',(.035,.22,.33),.65,.27)
cream=finish('Tinta',(.80,.84,.80),.08,.42)
def collection(name):
    c=bpy.data.collections.new(name);sc.collection.children.link(c);return c
robot=collection('01 · SO-101 follower');fixtures=collection('02 · Bancada y visión');wiring=collection('03 · Cableado ilustrativo')
def group(ob,c):
    for old in list(ob.users_collection):old.objects.unlink(ob)
    c.objects.link(ob)
def stl(path,scale,mat,c):
    bpy.ops.wm.stl_import(filepath=str(path),global_scale=scale,forward_axis='Y',up_axis='Z')
    ob=bpy.context.object;ob.data.materials.append(mat);group(ob,c);return ob
for f in sorted((out/'utillaje').glob('*.stl')):
    mat=(part if f.stem=='Coupon' else glass if f.stem=='OpticalGlass' else steel if f.stem.startswith('Socket') else rubber if f.stem.startswith('Foot') else nest if f.stem.startswith('Nest') else black if f.stem.startswith(('Fin','Lens','Vision','Bracket','Adapter','Tilt')) else alloy)
    ob=stl(f,.001,mat,fixtures)
    mod=ob.modifiers.new('Reflejo de arista','BEVEL');mod.width=.00035;mod.segments=3
    ob.modifiers.new('Normales','WEIGHTED_NORMAL')
motors=[]
for p in json.load(open('pose.json'))['parts']:
    servo=p['mesh'].startswith('sts')
    m=stl(out/'referencia/assets'/(p['mesh']+'.stl'),1,motor if servo else poly,robot)
    m.matrix_world=Matrix(p['matrix']);m.name=p['link']+' / '+p['mesh']
    if servo:motors.append(m.matrix_world@Vector((0,.012,0)))
def cable(name,points,r,mat):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=18;cu.bevel_depth=r;cu.bevel_resolution=4
    sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(points)-1)
    for pt,xyz in zip(sp.bezier_points,points):
        pt.co=xyz;pt.handle_left_type=pt.handle_right_type='AUTO'
    ob=bpy.data.objects.new(name,cu);wiring.objects.link(ob);cu.materials.append(mat)
for i,(a,b) in enumerate(zip(motors,motors[1:])):
    mid=(a+b)*.5+Vector((-.006,.030,.003))
    cable('Mazo articulación '+str(i),[a,a+Vector((0,.018,.006)),mid,b+Vector((0,.016,.006)),b],.0018,rubber)
cable('Cámara / alimentación',[(.193,.118,.218),(.205,.143,.225),(.204,.135,.18),(.202,.129,.10),(.201,.128,.03),(.219,.145,.018),(.25,.16,-.01),(.32,.23,-.014)],.002,rubber)
def plug_part(name,along,length,width,height,material):
    # Conector en reposo sobre el banco, alineado con el último tramo de cable.
    axis=Vector((.07,.07,0)).normalized()
    center=Vector((.32,.23,-.016+height/2))+along*axis
    bpy.ops.mesh.primitive_cube_add(size=1,location=center)
    ob=bpy.context.object;ob.name=name;ob.dimensions=(length,width,height)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.rotation_euler.z=math.atan2(axis.y,axis.x)
    mod=ob.modifiers.new('Radio del conector','BEVEL');mod.width=.00065;mod.segments=3
    ob.data.materials.append(material);group(ob,wiring)
plug_part('USB / sobremolde',.009,.020,.016,.008,rubber)
plug_part('USB / blindaje',.024,.012,.012,.0045,alloy)
def text(body,x,y,z,size,mat):
    bpy.ops.object.text_add(location=(x,y,z));o=bpy.context.object;o.data.body=body;o.data.size=size;o.data.materials.append(mat)
text('G15    /    TELEOP LAB',-.216,-.14,.0121,.010,black)
text('A   /   PICK',.045,-.031,.0121,.0055,black)
text('B   /   PLACE',.093,-.106,.0121,.0055,black)
text('SO-101    /    R02',.142,-.14,.0121,.006,black)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.0161))
bpy.context.object.data.materials.append(finish('Banco laminado gris',(.085,.096,.10),.07,.54,.00005))
def aim(ob,at):ob.rotation_euler=(Vector(at)-ob.location).to_track_quat('-Z','Y').to_euler()
for pos,power,sx,sy,tint in [((-.36,-.22,.55),7,.43,.27,(1,.91,.80)),((.18,.36,.46),11,.56,.14,(.80,.90,1)),((.33,-.28,.26),3,.25,.35,(1,1,1))]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    o=bpy.context.object;o.data.energy=power;o.data.shape='RECTANGLE';o.data.size=sx;o.data.size_y=sy;o.data.color=tint;aim(o,(0,0,.07))
sc.world=bpy.data.worlds.new('Ambiente interior');sc.world.color=(.10,.10,.10)
def camera(name,pos,at,lens):
    bpy.ops.object.camera_add(location=pos);o=bpy.context.object;o.name=name;aim(o,at);o.data.lens=lens;o.data.clip_start=.001;return o
hero=camera('Conjunto / 54 mm',(.53,-.90,.47),(.008,.010,.096),54)
detail=camera('Interfaz / 72 mm',(.26,-.37,.19),(.075,-.006,.071),72)
sc.unit_settings.system='METRIC';sc.render.engine='CYCLES';sc.cycles.samples=36;sc.cycles.use_denoising=True
sc.render.resolution_x=1440;sc.render.resolution_y=960;sc.render.resolution_percentage=100;sc.camera=hero
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Escenario_R02.blend'))
for cam,name in [(hero,'Conjunto'),(detail,'Detalle')]:
    sc.camera=cam;sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
