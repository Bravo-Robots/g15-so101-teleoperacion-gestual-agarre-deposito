"""Bancada y utillajes en mm. La referencia del robot se inserta en cuerpos de malla."""
import FreeCAD as A, Part, Mesh, json, math
from FreeCAD import Vector as V
from pathlib import Path
out=Path.cwd()
(out/'utillaje').mkdir(exist_ok=True)
doc=A.newDocument('G15_R02')
def add(name,shape):
    assert shape.isValid() and shape.Volume>0,name
    ob=doc.addObject('Part::Feature',name)
    ob.Shape=shape
    shape.exportStl(str(out/'utillaje'/(name+'.stl')))
    return ob
def block(x,y,z,l,w,h,r=0):
    s=Part.makeBox(l,w,h,V(x,y,z))
    return s.makeFillet(r,[e for e in s.Edges if e.BoundBox.ZLength>h-.01]) if r else s
def cyl(x,y,z,r,h): return Part.makeCylinder(r,h,V(x,y,z))
def screw(x,y,z,i):
    pts=[V(x+2*math.cos(k*math.pi/3),y+2*math.sin(k*math.pi/3),z+1) for k in range(6)]
    socket=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(0,0,3))
    add('Socket_'+str(i),cyl(x,y,z,4.2,3).cut(socket))
plate=block(-244,-150,0,488,300,12,8)
for x in range(-200,201,40):
    for y in range(-120,121,40):
        plate=plate.cut(cyl(x,y,-1,2.6,14))
# Taladros piloto para fijaciones M5 de los dos soportes y los dos nidos.
holes=[(x+dx,y+dy) for x,y,l,w in [(-190,-58,125,137),(155,79,59,57)]
       for dx,dy in [(7,7),(l-7,7),(7,w-7),(l-7,w-7)]]
holes += [(x+sign*24,y+sign*17) for x,y in [(71,10),(122,-65)] for sign in (-1,1)]
for x,y in holes: plate=plate.cut(cyl(x,y,1,2.1,12))
add('Deck',plate)
for i,(x,y) in enumerate([(-215,-125),(-215,125),(215,-125),(215,125)]):
    add('Foot_'+str(i),cyl(x,y,-16,13,16))
def mount(name,x,y,l,w,h):
    s=block(x,y,12,l,w,h,4)
    for i,(dx,dy) in enumerate([(7,7),(l-7,7),(7,w-7),(l-7,w-7)]):
        a,b=x+dx,y+dy
        s=s.cut(cyl(a,b,11,2.6,h+2)).cut(cyl(a,b,12+h-3,4.5,4))
        screw(a,b,12+h-3,name+str(i))
    add(name,s)
mount('Adapter',-190,-58,125,137,3.6)
# Acetal nests have recessed pockets and finger-clearance reliefs on both sides.
for i,(x,y) in enumerate([(71,10),(122,-65)]):
    s=block(x-31,y-27,12,62,54,10,5)
    s=s.cut(block(x-16,y-16,18,32,32,8,1))
    for sign in (-1,1):
        s=s.cut(cyl(x+sign*16,y,17,7,8))
        a,b=x+sign*24,y+sign*17
        s=s.cut(cyl(a,b,11,2.6,12)).cut(cyl(a,b,18.8,4.5,4))
        screw(a,b,18.8,'Nest'+str(i)+str(sign+1))
    add('Nest_'+str(i),s)
piece=block(56,-5,18,30,30,30)
piece=piece.makeChamfer(1,piece.Edges)
add('Coupon',piece.cut(cyl(71,10,39,4,10)))
mount('MastFoot',155,79,59,57,9)
rail=block(170,93,21,30,30,172,1)
for x in [169,196]:rail=rail.cut(block(x,105,20,5,6,174))
for y in [92,119]:rail=rail.cut(block(182,y,20,6,5,174))
add('Extrusion',rail)
add('Bracket',block(165,86,181,40,40,13,3))
pivot=V(185,101,207); rot=A.Rotation(V(0,-1,0),V(82,0,31)-pivot)
def camera(name,s):
    s.rotate(pivot,rot.Axis,math.degrees(rot.Angle));add(name,s)
def barrel(y,r,h):return Part.makeCylinder(r,h,V(185,y,207),V(0,1,0))
camera('VisionBody',block(163,86,191,44,37,32,2))
for k in range(5):camera('Fin_'+str(k),block(162,94+k*5,190,46,2,34,.6))
camera('LensMount',barrel(80,13,7))
camera('Lens',barrel(65,11,16))
for k in range(6):camera('LensRing_'+str(k),barrel(66+k*2,11.8,.85))
camera('OpticalGlass',barrel(64.8,8.5,.4))
add('TiltJoint',Part.makeCylinder(9,24,V(174,100,193),V(1,0,0)))
Part.export(doc.Objects,str(out/'Bancada_R02.step'))
for i,p in enumerate(json.load(open('pose.json'))['parts']):
    mesh=Mesh.Mesh(str(out/'referencia/assets'/(p['mesh']+'.stl')))
    matrix=A.Matrix()
    # Source meshes are in metres. Convert vertices and translations together.
    rows=p['matrix']
    matrix.A=[v*(1000 if r<3 else 1) for r,row in enumerate(rows) for v in row]
    mesh.transform(matrix)
    obj=doc.addObject('Mesh::Feature','SO101_'+str(i));obj.Label=p['link']+' / '+p['mesh'];obj.Mesh=mesh
doc.recompute();doc.saveAs(str(out/'Celula_R02.FCStd'))
