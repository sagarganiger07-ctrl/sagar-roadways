"""Asphalt with real stone chips (3 m tile) and a 24 m wear map: R stains, G cracks and tar seams, B dust."""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFilter
T=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','godot','tex'); R=np.random.default_rng(5)
def fbm(n,beta,seed):
    r=np.random.default_rng(seed); f=np.hypot(*np.meshgrid(np.fft.fftfreq(n)*n,np.fft.fftfreq(n)*n)); f[0,0]=1
    a=np.real(np.fft.ifft2(np.fft.fft2(r.normal(size=(n,n)))*f**(-beta/2))); a-=a.min(); return a/a.max()
N=2048
h=Image.new('L',(N,N),40); c=Image.new('RGB',(N,N),(34,34,36)); dh=ImageDraw.Draw(h); dc=ImageDraw.Draw(c)
for k,(cnt,r0,r1) in enumerate([(26000,3,7),(60000,1.5,4)]):
    for x,y,r,e,t,g in zip(R.uniform(0,N,cnt),R.uniform(0,N,cnt),R.uniform(r0,r1,cnt),R.uniform(.6,1,cnt),R.uniform(0,3.14,cnt),R.normal(0,1,cnt)):
        n=6; p=[(r*np.cos(a+t),r*e*np.sin(a+t)) for a in np.linspace(0,6.283,n,endpoint=False)+R.uniform(-.3,.3,n)]
        v=int(np.clip(62+g*17,28,130)); w=int(np.clip(g*3+2,-6,10)); q=int(np.clip(120+g*35,60,235))
        for ox in((0,N) if x<9 else (0,-N) if x>N-9 else (0,)):
            for oy in((0,N) if y<9 else (0,-N) if y>N-9 else (0,)):
                pp=[(x+a+ox,y+b+oy) for a,b in p]; dh.polygon(pp,fill=q); dc.polygon(pp,fill=(v+w,v,v-w))
ha=np.asarray(h.filter(ImageFilter.GaussianBlur(1.0)),'f')/255; ca=np.asarray(c,'f')*(.62+.62*fbm(N,1.6,2))[...,None]*(.75+.55*ha)[...,None]
Image.fromarray(np.clip(ca,0,255).astype('uint8')).resize((1024,1024),Image.LANCZOS).save(T+'/asphalt.png')
gx=(np.roll(ha,-1,1)-np.roll(ha,1,1))*2.6; gy=(np.roll(ha,-1,0)-np.roll(ha,1,0))*2.6; l=np.sqrt(gx*gx+gy*gy+1)
Image.fromarray((np.dstack([-gx/l*.5+.5,gy/l*.5+.5,1/l*.5+.5])*255).astype('uint8')).resize((1024,1024),Image.LANCZOS).save(T+'/asphalt_n.png')
W=1024; m=W/24; cr=Image.new('L',(W*2,W*2),0); d=ImageDraw.Draw(cr)
def crack(x,y,a,n,w,wob=.35):
    for i in range(n):
        a+=R.normal(0,wob); x2,y2=x+9*np.cos(a),y+9*np.sin(a)
        for ox in(-2*W,0,2*W):
            for oy in(-2*W,0,2*W): d.line([(x+ox,y+oy),(x2+ox,y2+oy)],fill=int(R.uniform(140,255)),width=w)
        if R.random()<.05 and n>12: crack(x2,y2,a+R.choice([-1,1])*R.uniform(.6,1.3),n//3,max(1,w-1))
        x,y=x2,y2; 
for i in range(9): crack(R.uniform(0,2*W),R.uniform(0,2*W),R.uniform(0,6.28),int(R.uniform(25,70)),2)
for i in range(3): crack(R.uniform(0,2*W),R.uniform(0,2*W),R.choice([0,1.57]),60,7,.05)     # poured tar over old joints
g=np.asarray(cr.filter(ImageFilter.GaussianBlur(.8)).resize((W,W),Image.LANCZOS),'f')/255
st=fbm(W,2.4,8)*.7+fbm(W,1.2,9)*.3; du=fbm(W,2.0,12)
Image.fromarray((np.dstack([st,g,du])*255).clip(0,255).astype('uint8')).save(T+'/road_wear.png')
