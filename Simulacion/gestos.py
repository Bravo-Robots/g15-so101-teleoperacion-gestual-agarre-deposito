"""Entrada de 21 landmarks de mano en coordenadas normalizadas del espacio de control."""
import numpy as np
class ControlGestual:
    def __init__(self): self.ultima=None
    def update(self,p):
        if p is None: return self.ultima
        try:
            p=np.asarray(p,dtype=float)
        except (ValueError,TypeError):
            return self.ultima
        if p.shape!=(21,3) or not np.isfinite(p).all():return self.ultima
        # Tres dedos extendidos habilitan el embrague; el par pulgar–índice gobierna la pinza.
        if not all(p[i,1]<p[i-2,1] for i in (12,16,20)):return self.ultima
        escala=np.linalg.norm(p[5]-p[17])
        if escala<1e-6:return self.ultima
        apertura=np.clip((np.linalg.norm(p[4]-p[8])/escala-.15)/.75,0,1)
        self.ultima=np.r_[[(p[0,0]-.5)*.5,(.5-p[0,1])*.4,.15*p[0,2]],-.12+.77*apertura]
        return self.ultima

def mano_de_prueba(x,y,z,angle):
    wrist=np.array([.5+x/.5,.5-y/.4,z/.15])
    p=np.tile(wrist,(21,1));p[5,0]-=.05;p[17,0]+=.05
    for i in (8,12,16,20):p[i,1]-=.1
    p[4]=p[8]+[.1*(.15+.75*(angle+.12)/.77),0,0]
    return p
