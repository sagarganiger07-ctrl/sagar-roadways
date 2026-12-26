"""Stitches the six pictures from the stage into the 360 reflection map."""
import numpy as np, sys, os
from PIL import Image
D=sys.argv[1]; W,H=2048,1024
F={k:np.asarray(Image.open(f'{D}/{k}.png').convert('RGB'),'f') for k in('px','nx','pz','nz','py','ny')}; n=F['px'].shape[0]
u,v=np.meshgrid((np.arange(W)+.5)/W,(np.arange(H)+.5)/H); th=(u-.5)*2*np.pi; ph=v*np.pi; d=np.stack([np.sin(ph)*np.cos(th),np.cos(ph),np.sin(ph)*np.sin(th)],-1)
out=np.zeros((H,W,3),'f')
X=dict(px=((1,0,0),(0,1,0)),nx=((-1,0,0),(0,1,0)),pz=((0,0,1),(0,1,0)),nz=((0,0,-1),(0,1,0)),py=((0,1,0),(0,0,-1)),ny=((0,-1,0),(0,0,-1)))
for k,(f,up) in X.items():
    f=np.array(f,float); up=np.array(up,float); r=np.cross(f,up); z=d@f; m=z>=np.abs(d).max(-1)-1e-9; a=(d@r)/np.maximum(z,1e-6); b=(d@up)/np.maximum(z,1e-6)
    x=np.clip((a*.5+.5)*n,0,n-1).astype(int); y=np.clip((.5-b*.5)*n,0,n-1).astype(int); out[m]=F[k][y[m],x[m]]
Image.fromarray(out.astype('uint8')).save(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','godot','tex','around.jpg'),quality=90)
