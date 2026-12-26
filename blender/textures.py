"""Liveries, tiling materials, LED boards and cabin screens. All drawn from code."""
import os, math, json, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(HERE,'..','godot','tex'); os.makedirs(OUT,exist_ok=True)
FONT=os.path.join(HERE,'..','site','fonts','SagarBlock.ttf')
FLEET=json.load(open(os.path.join(HERE,'fleet.json'),encoding='utf8'))
def F(s): return ImageFont.truetype(FONT,s)
def rgb(h): return tuple(int(h[i:i+2],16) for i in(1,3,5))
def mix(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
Z0,Z1=0.30,4.00           # metres covered by one livery row
RW,RH=4096,1024
def livery(b):
    L=b['length']; c={k:rgb(v) for k,v in b['paint'].items()}
    SS=2; w,h=RW*SS,RH*SS
    X=lambda x:(x+L/2)/L*w
    Y=lambda z:(1-(z-Z0)/(Z1-Z0))*h
    xs=np.linspace(-L/2,L/2,500)
    im=Image.new('RGB',(w,h)); d=ImageDraw.Draw(im)
    for y in range(h):
        z=Z1-(Z1-Z0)*y/h; d.line([(0,y),(w,y)],fill=mix(c['base'],c['base2'],min(1,max(0,(z-.4)/3.2))))
    def under(f,col): d.polygon([(X(x),Y(f(x))) for x in xs]+[(w,h),(0,h)],fill=col)
    def over(f,col): d.polygon([(X(x),Y(f(x))) for x in xs]+[(w,0),(0,0)],fill=col)
    def line(f,col,m): d.polygon([(X(x),Y(f(x)+m/2)) for x in xs]+[(X(x),Y(f(x)-m/2)) for x in xs[::-1]],fill=col)
    n=lambda x:(x+L/2)/L     # 0 rear .. 1 front
    k=b['pattern']
    if k=='wave':
        for i,(a,col) in enumerate([(0,'accent'),(1,'mid'),(2,'dark')]):
            under(lambda x:2.35-.42*a-1.75*n(x)**(.40+.10*a)+.16*math.sin(n(x)*7+a*.8),c[col])
        line(lambda x:2.47-1.75*n(x)**.40+.16*math.sin(n(x)*7),c['trim'],.022)
    elif k=='bolt':
        def zig(o):
            pts=[(-L/2-.1,2.0),(-L*.20,1.42),(-L*.235,1.18),(L*.10,.92),(L*.075,.74),(L/2+.1,.62)]
            return lambda x:np.interp(x,[p[0] for p in sorted(pts)],[p[1] for p in sorted(pts)])+o
        pts=[(-L/2,2.25),(-L*.22,1.62),(-L*.27,1.30),(L*.09,1.02),(L*.045,.78),(L/2,.60)]
        poly=lambda o,t:[(X(x),Y(z+o)) for x,z in pts]+[(X(x),Y(z+o-t)) for x,z in pts[::-1]]
        d.polygon([(X(x),Y(z)) for x,z in pts]+[(w,h),(0,h)],fill=c['dark'])
        d.polygon(poly(.0,.17),fill=c['accent']); d.polygon(poly(-.23,.035),fill=c['accent']); d.polygon(poly(.07,.02),fill=c['trim'])
        for i in range(16):
            x=-L/2+.2+i*.17; d.polygon([(X(x),Y(.95)),(X(x+.08),Y(.95)),(X(x-.12),Y(.5)),(X(x-.2),Y(.5))],fill=mix(c['dark'],c['accent'],.85-.05*i))
    elif k=='swoop':
        f=lambda x:.80+1.15*(1-n(x))**2.1
        under(f,c['accent']); under(lambda x:f(x)-.20-.3*(1-n(x)),c['mid'])
        line(lambda x:f(x)+.045,c['trim'],.024); line(lambda x:f(x)+.10,c['trim'],.009)
    elif k=='flame':
        cols=['accent','mid','trim']
        for i,cn in enumerate(cols):
            def f(x,i=i):
                t=n(x); return .62+(1.75-.42*i)*(1-t)**(2.6+.6*i)+.26*(1-t)**1.5*abs(math.sin(t*9.5+i*.9))**.7*(1-.2*i)
            if cn!='trim': under(f,c[cn])
        under(lambda x:.52+.9*(1-n(x))**4.2+.12*(1-n(x))*abs(math.sin(n(x)*9+2)),c['trim'])
        line(lambda x:.52,c['trim'],.02)
    elif k=='jali':
        f=lambda x:1.02+.75*(1-n(x))**2.6
        under(f,c['dark'])
        lay=Image.new('L',(w,h),0); q=ImageDraw.Draw(lay)
        step=.30; m=max(4,int(w/L*.013))
        for i in range(int(L/step)+2):
            for j in range(12):
                cx=-L/2+i*step+(j%2)*step/2; cz=.35+j*step/2
                pts=[]
                for a in range(0,361,10):
                    t=math.radians(a); rr=step*.5*(.72+.28*math.cos(4*t)); pts.append((X(cx+rr*math.cos(t)),Y(cz+rr*math.sin(t))))
                q.line(pts,fill=255,width=m)
                q.ellipse([X(cx-.025),Y(cz+.025),X(cx+.025),Y(cz-.025)],fill=255)
        mk=np.array(lay).astype(float); g=np.clip(1.15-np.linspace(0,1,w)*1.9,0,1)[None,:]
        m2=Image.new('L',(w,h),0); ImageDraw.Draw(m2).polygon([(X(x),Y(f(x)-.06)) for x in xs]+[(w,h),(0,h)],fill=255)
        mk=(mk*g*np.array(m2)/255*.9).astype('uint8'); im.paste(c['trim'],(0,0),Image.fromarray(mk)); d=ImageDraw.Draw(im)
        line(f,c['trim'],.045); line(lambda x:f(x)+.06,c['trim'],.012)
    atlas=Image.new('RGB',(RW,RH*2))
    for row in(0,1):         # 0 = right side (front of bus to the right), 1 = left side (mirrored)
        a=im.copy(); 
        if row: a=a.transpose(Image.FLIP_LEFT_RIGHT)
        q=ImageDraw.Draw(a); XX=(lambda x:X(-x)) if row else X
        m=w/L; seam=mix(c['base'],(0,0,0),.55)
        # luggage bay seams and handles
        for x in b['bays']:
            q.line([(XX(x),Y(1.22)),(XX(x),Y(.48))],fill=seam,width=5)
        lo,hi=sorted((XX(b['bays'][0]),XX(b['bays'][-1]))); q.line([(lo,Y(1.22)),(hi,Y(1.22))],fill=seam,width=5); q.line([(lo,Y(.48)),(hi,Y(.48))],fill=seam,width=5)
        for x in b['bays'][:-1]:
            q.rounded_rectangle([XX(x)+m*.55,Y(.62),XX(x)+m*.72,Y(.57)],8,fill=(18,18,20))
        # brand lettering, stretched back to true proportions (texture px are not square)
        ax=m; ay=h/(Z1-Z0)
        def text(s,x_left,z_base,cap,col,track=.0):
            sz=600; f=F(sz); bb=f.getbbox(s); tw=bb[2]-bb[0]; capx=f.getbbox('H'); ch=capx[3]-capx[1]
            t=Image.new('L',(tw+40,ch+200),0); ImageDraw.Draw(t).text((20-bb[0],100-capx[1]),s,255,f)
            sc=cap/ch; t=t.resize((int(t.width*sc*ax),int(t.height*sc*ay)),Image.LANCZOS)
            a.paste(col,(int(x_left-20*sc*ax),int(Y(z_base+cap)-100*sc*ay)),t); return tw*sc*ax
        cap=b['letter_h']; f=F(600); wid=lambda s,cp:(f.getbbox(s)[2]-f.getbbox(s)[0])*cp/(f.getbbox('H')[3]-f.getbbox('H')[1])*ax
        gap=.16*ax; tot=wid('SAGAR ROADWAYS',cap)+gap+wid(b['name'].upper(),cap)
        start=XX(b['letter_x'])-tot/2
        q.rectangle([start,Y(b['letter_z']-.07),start+wid('SAGAR ROADWAYS',cap),Y(b['letter_z']-.095)],fill=c['trim'])
        dx=text('SAGAR ROADWAYS',start,b['letter_z'],cap,c['letter'])
        text(b['name'].upper(),start+dx+gap,b['letter_z'],cap,c['name'])
        atlas.paste(a.resize((RW,RH),Image.LANCZOS),(0,row*RH))
    atlas.save(f"{OUT}/livery_{b['id']}.png")
def noise(n,octs,seed,ani=(1,1)):
    r=np.random.default_rng(seed); o=np.zeros((n,n)); 
    fy=np.fft.fftfreq(n)[:,None]*n*ani[0]; fx=np.fft.fftfreq(n)[None]*n*ani[1]; k=np.sqrt(fx*fx+fy*fy)
    for lo,hi,a in octs:
        s=np.fft.fft2(r.standard_normal((n,n))); s=s*((k>=lo)&(k<hi)); q=np.real(np.fft.ifft2(s)); o+=a*q/(q.std()+1e-9)
    return o
def normal(h,s,name):
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))*s; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*s
    v=np.dstack([-gx,gy,np.ones_like(h)]); v/=np.linalg.norm(v,axis=2,keepdims=True); Image.fromarray(((v*.5+.5)*255).astype('uint8')).save(f'{OUT}/{name}.png')
def tiles():
    n=512; y,x=np.mgrid[0:n,0:n]/n
    # diamond quilt
    a=np.abs(np.sin(np.pi*(x*2+y*2)))*np.abs(np.sin(np.pi*(x*2-y*2))); q=np.sqrt(a)*26+noise(n,[(4,14,.5),(60,140,.25)],1); normal(q,.30,'quilt_n')
    normal(noise(n,[(3,12,.7),(80,180,.5)],2),.22,'leather_n')
    wv=np.sin(2*np.pi*x*64)*np.sin(2*np.pi*y*64); normal(wv*1.3+noise(n,[(100,220,.6)],3),.35,'fabric_n')
    planks=np.zeros((n,n,3)); g=noise(n,[(2,8,.5),(8,60,.4)],4,(1,.08)); base=np.array([168,112,66])
    pl=(y*4).astype(int); tone=np.array([.92,1.04,.86,1.0])[pl]; ed=np.minimum((y*4)%1,1-(y*4)%1)<.02
    planks[:]=base; planks*= (tone*(1+.09*g)*np.where(ed,.55,1))[...,None]; Image.fromarray(np.clip(planks,0,255).astype('uint8')).save(f'{OUT}/wood.png')
    n=1024; asp=noise(n,[(150,400,1),(40,120,.5),(2,7,.55)],5); sp=noise(n,[(120,360,1)],6)
    v=74+asp*8+np.where(sp>2.1,38,0); Image.fromarray(np.clip(np.dstack([v*1.02,v,v*.98]),0,255).astype('uint8')).save(f'{OUT}/asphalt.png'); normal(asp,.35,'asphalt_n')
    gr=noise(n,[(3,12,.7),(20,80,.6),(120,300,.9)],8); t=np.clip(gr*.18+.5,0,1)[...,None]
    Image.fromarray((np.array([84,84,40])*(1-t)+np.array([168,150,82])*t).astype('uint8')).save(f'{OUT}/grass.png')
    s=np.clip(gr*.10+.5,0,1)[...,None]; Image.fromarray((np.array([176,142,100])*(1-s)+np.array([226,196,150])*s).astype('uint8')).save(f'{OUT}/sand.png')
    normal(noise(512,[(3,10,1),(10,30,.5),(30,80,.2)],9),.6,'water_n')
def led(s,name,col=(255,170,40),cells=(128,16)):
    f=F(17); t=Image.new('L',cells,0); d=ImageDraw.Draw(t); bb=d.textbbox((0,0),s,font=f); d.text(((cells[0]-bb[2]+bb[0])/2-bb[0],(cells[1]-bb[3]+bb[1])/2-bb[1]),s,255,f)
    k=8; im=Image.new('RGB',(cells[0]*k,cells[1]*k),(8,7,6)); q=ImageDraw.Draw(im); a=np.array(t)
    for y in range(cells[1]):
        for x in range(cells[0]):
            q.ellipse([x*k+1,y*k+1,x*k+k-2,y*k+k-2],fill=mix((26,20,12),col,a[y,x]/255))
    im.save(f'{OUT}/{name}.png')
def screen(b):
    w,h=768,432; c={k:rgb(v) for k,v in b['paint'].items()}; ui=rgb(b['ui']); im=Image.new('RGB',(w,h)); d=ImageDraw.Draw(im)
    for y in range(h): d.line([(0,y),(w,y)],fill=mix(mix(ui,(255,255,255),.06),(16,16,30),y/h))
    for i in range(5):
        yy=250+i*32; pts=[(x,yy+24*math.sin(x/90+i*1.7)+14*math.sin(x/37+i)) for x in range(0,w+8,8)]; d.polygon(pts+[(w,h),(0,h)],fill=mix(ui,(12,12,24),.35+.15*i))
    d.ellipse([560,70,660,170],fill=(255,206,130))
    d.text((44,40),'BENGALURU',(255,255,255),F(58)); d.text((44,112),'TO GOA',(255,255,255),F(58))
    pts=[(60+i*6.5,325-60*math.sin(i/100*math.pi)-18*math.sin(i/9)) for i in range(100)]
    d.line(pts,fill=(255,255,255),width=7,joint='curve'); d.line(pts[:38],fill=(255,206,130),width=7,joint='curve')
    for p,r in((pts[0],10),(pts[-1],10),(pts[38],15)): d.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],fill=(255,206,130) if r>10 else (255,255,255))
    d.text((44,372),b['name'].upper()+'  '+b['depart'],(255,255,255),F(30)); im.save(f"{OUT}/screen_{b['id']}.png")
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor as P
    with P(4) as p:
        js=[p.submit(livery,b) for b in FLEET['buses']]+[p.submit(screen,b) for b in FLEET['buses']]+[p.submit(tiles)]+[p.submit(led,'BENGALURU-GOA','led_front'),p.submit(led,'GOA','led_rear')]
        for j in js:j.result()
