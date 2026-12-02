"""Resuelve la aproximación a A respetando los límites del MJCF."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares
root=ET.parse('referencia/so101_new_calib.xml').find('worldbody/body')
def transform(node):
    m=np.eye(4)
    q=np.fromstring(node.get('quat','1 0 0 0'),sep=' ')
    m[:3,:3]=Rotation.from_quat(q[[1,2,3,0]]).as_matrix()
    m[:3,3]=np.fromstring(node.get('pos','0 0 0'),sep=' ')
    return m
def assembly(q):
    parts=[]; sites={}
    def walk(body,parent,depth):
        m=parent@transform(body)
        if body.find('joint') is not None:
            r=np.eye(4); r[:3,:3]=Rotation.from_rotvec([0,0,q[depth-1]]).as_matrix(); m=m@r
        for g in body.findall("geom[@class='visual']"):
            parts.append(dict(mesh=g.get('mesh'),link=body.get('name'),matrix=(m@transform(g)).tolist()))
        for s in body.findall('site'): sites[s.get('name')]=(m@transform(s))[:3,3]
        for child in body.findall('body'): walk(child,m,depth+1)
    placement=np.eye(4); placement[:3,3]=[-.145,.01,.018]
    walk(root,placement,0)
    return parts,sites['gripperframe']
def residual(angles):
    q=[0,*angles,0,.4]
    return np.r_[100*(assembly(q)[1]-[.071,.01,.071]),.02*(angles[0]+.4)]
bounds=np.array([np.fromstring(j.get('range'),sep=' ') for j in root.iter('joint')])
fit=least_squares(residual,[-.3,.7,.5],bounds=(bounds[1:4,0],bounds[1:4,1]))
q=[0,*fit.x,0,.4]; parts,tcp=assembly(q)
print(q,tcp)
Path('pose.json').write_text(json.dumps(dict(angles=q,tcp=tcp.tolist(),parts=parts),indent=2))
