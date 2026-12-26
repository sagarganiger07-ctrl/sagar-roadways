"""Builds one bus (shell, details, wheels, cabin), bakes cabin light into vertex colours, exports GLB.
usage: python bus.py <id> [--preview out_dir]"""
import bpy, bmesh, math, json, os, sys, random
import numpy as np
from mathutils import Vector, Matrix
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,'..'); TEX=os.path.join(ROOT,'godot','tex')
FLEET=json.load(open(os.path.join(HERE,'fleet.json'),encoding='utf8'))
bid=sys.argv[1]; B=next(b for b in FLEET['buses'] if b['id']==bid); PREV=sys.argv[3] if len(sys.argv)>3 else None
random.seed(bid)
L=B['length']; W=2.56; H=3.78; ZB=.36; BELT=1.96; GTOP=3.36
FAX=L/2-2.75; RAX=[-L/2+3.15] if B['axles']==2 else [-L/2+2.75,-L/2+4.10]
XA=-L/2+.45; XB=L/2-1.95
WR=.52; ARCH=.60
def lin(h): 
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)]; return tuple(x/12.92 if x<.04045 else((x+.055)/1.055)**2.4 for x in c)+(1,)
bpy.ops.wm.read_factory_settings(use_empty=True); SC=bpy.context.scene
# ------------------------------------------------------------------ materials
MATS={}; PAL={}
def mat(name,col=(.5,.5,.5,1),rough=.5,metal=0,emit=0,tex=None,alpha=1):
    if name in MATS:return MATS[name]
    m=bpy.data.materials.new(name); m.use_nodes=True; p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value=col; p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metal
    if emit: p.inputs['Emission Color'].default_value=col; p.inputs['Emission Strength'].default_value=emit
    if alpha<1: p.inputs['Alpha'].default_value=alpha
    m['tex']=tex or ''; PAL[name]=(col,rough,metal); MATS[name]=m; return m
P=B['paint']; C=B['cabin']
mat('livery',(1,1,1,1),.18,.1,tex=f'livery_{bid}.png'); mat('glass',(.01,.012,.015,1),.03,0,alpha=.55); mat('windshield',(.02,.025,.03,1),.03,0,alpha=.35)
mat('gloss',(.006,.006,.007,1),.08); mat('matte',(.02,.02,.022,1),.7); mat('chrome',(.8,.8,.82,1),.12,1); mat('rim',(.62,.63,.65,1),.28,1); mat('tyre',(.012,.012,.013,1),.85)
mat('headlight',(1,.97,.9,1),.1,0,6); mat('drl',(1,1,1,1),.1,0,14); mat('tail',(1,.02,.01,1),.2,0,4); mat('amber',(1,.35,.02,1),.2,0,5); mat('plate',(.85,.62,.05,1),.5)
mat('ledboard',(1,.6,.1,1),.4,0,2,tex='led_front.png'); mat('ledrear',(1,.6,.1,1),.4,0,2,tex='led_rear.png'); mat('trim',lin(P['trim']),.25,.6); mat('accent',lin(P['accent']),.2,.1)
# cabin (names start with c_ = baked)
mat('c_wall',lin(C['wall']),.8); mat('c_seat',lin(C['seat']),.7); mat('c_seat2',lin(C['seat2']),.7); mat('c_curtain',lin(C['curtain']),.9); mat('c_bed',lin(C['bed']),.9); mat('c_blanket',lin('#cfc4b4'),.95)
mat('c_floor',(.35,.18,.07,1),.6); mat('c_dark',(.03,.03,.034,1),.6); mat('c_metal',(.45,.45,.47,1),.4); mat('c_wood',lin('#8a5a34'),.5); mat('c_pillow',lin('#f7f3ea'),.9)
mat('led',lin(C['led']),.5,0,7); mat('screen',(1,1,1,1),.4,0,.9,tex=f'screen_{bid}.png')
SLOT=list(MATS)
# ------------------------------------------------------------------ body surface
def hw(z):
    t=max(0,(z-1.5)/(H-1.5)); s=max(0,(.8-z)/.5); return W/2*(1-.052*t**1.5-.030*s*s)
def xf(z):
    if z<.8: return L/2-.10*((.8-z)/.45)**2
    if z<1.25: return L/2-.03*((z-.8)/.45)**2
    t=(z-1.25)/2.5; return L/2-.03-.82*t**1.55-.06*t
def xr(z): return -L/2+.16*max(0,(z-1.0)/2.8)**2+.05*max(0,(.7-z)/.4)**2
def cap(x0,x1,h,n,N,ex):
    """quarter-superellipse nose from +y side over the centre to -y side, equal arc length"""
    a=np.linspace(0,np.pi/2,400); y=h*np.cos(a)**(2/ex); x=x0+(x1-x0)*np.sin(a)**(2/ex)
    X=np.r_[x,x[::-1][1:]]; Y=np.r_[y,-y[::-1][1:]]; s=np.r_[0,np.cumsum(np.hypot(np.diff(X),np.diff(Y)))]; s/=s[-1]; t=np.linspace(0,1,N); return np.interp(t,s,X),np.interp(t,s,Y)
NF,NR=61,37
xs_all=sorted(set(np.round(np.r_[np.arange(XA,XB,.22),XB],4)))
def outline(z,inset=0):
    h=hw(min(z,H))-inset; f=xf(min(z,H))-inset; rr=xr(min(z,H))+inset
    fx,fy=cap(XB-inset*.3,f,h,0,NF,4.6); bx,by=cap(-(XA+inset*.3),-rr,h,0,NR,5.5)
    right=[(x,-h) for x in xs_all]; left=[(x,h) for x in xs_all[::-1]]
    front=list(zip(fx[::-1],fy[::-1]))[1:-1]          # right -> left
    rear=list(zip(-bx,by))[1:-1]                      # left -> right
    return right+front+left+rear
n_s=len(xs_all); I_F=(n_s,n_s+NF-2); I_L=(I_F[1],I_F[1]+n_s); I_R=(I_L[1],I_L[1]+NR-2); NP=I_R[1]
def capF(t,z,off=0):
    """point on the nose: t=-1 right edge .. 0 centre .. 1 left edge, pushed out by off"""
    def p(t,z):
        fx,fy=cap(XB,xf(z),hw(z),0,241,4.6); u=(1-t)/2*240; return Vector((np.interp(u,range(241),fx),np.interp(u,range(241),fy),z))
    q=p(t,z)
    if off:
        a=p(min(1,t+.01),z)-p(max(-1,t-.01),z); b=p(t,z+.02)-p(t,z-.02); n=a.cross(b); n=n if n.x>0 or (abs(n.x)<1e-3 and n.y*q.y>0) else -n; n.normalize(); 
        if n.y*q.y<-1e-3 and abs(q.y)>.9: n=-n
        q=q+n*off
    return q
def capB(t,z,off=0):
    bx,by=cap(-XA,-xr(z),hw(z),0,241,5.5); u=(1-t)/2*240; x=-np.interp(u,range(241),bx); y=np.interp(u,range(241),by); q=Vector((x,y,z))
    if off:
        n=Vector((-1,0,0)) if abs(t)<.72 else Vector((-.7,.7*np.sign(t),0)) if abs(t)<.86 else Vector((0,np.sign(t),0)); q=q+n*off
    return q
def side(x,z,s,off=0): return Vector((x,s*(hw(z)+off),z))
# ------------------------------------------------------------------ mesh helpers
CAB=False
class M:
    def __init__(s): s.v=[];s.f=[];s.m=[];s.uv=[];s.sm=[]
    def add(s,vs,fs,m,uvs=None,smooth=True):
        o=len(s.v); s.v+= [tuple(v) for v in vs]; mi=SLOT.index(m)
        for k,f in enumerate(fs): s.f.append([i+o for i in f]); s.m.append(mi); s.uv.append([uvs[i] for i in f] if uvs else None); s.sm.append(smooth)
    def obj(s,name):
        me=bpy.data.meshes.new(name); me.from_pydata(s.v,[],s.f)
        for n in SLOT: me.materials.append(MATS[n])
        me.polygons.foreach_set('material_index',s.m); me.polygons.foreach_set('use_smooth',s.sm); ul=me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            u=s.uv[p.index]
            if u is None:                     # box projection in metres
                n=p.normal; a=max(range(3),key=lambda i:abs(n[i]))
                for li in p.loop_indices:
                    c=me.vertices[me.loops[li].vertex_index].co; ul.data[li].uv=(c.y,c.z) if a==0 else (c.x,c.z) if a==1 else (c.x,c.y)
            else:
                for k,li in enumerate(p.loop_indices): ul.data[li].uv=u[k]
        me.validate(); ob=bpy.data.objects.new(name,me); SC.collection.objects.link(ob); return ob
def grid(nu,nv,fn,flip=False):
    vs=[fn(i/nu,j/nv) for j in range(nv+1) for i in range(nu+1)]; uv=[(i/nu,1-j/nv) for j in range(nv+1) for i in range(nu+1)]
    q=lambda i,j:j*(nu+1)+i
    fs=[[q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)] for j in range(nv) for i in range(nu)]
    return vs,[f[::-1] for f in fs] if flip else fs,uv
def rbox(m,c,s,mt,r=.03,seg=2,div=None,rot=None,uvw=False):
    """rounded box; div = max facet length so baked light has vertices to live on"""
    if CAB: seg=max(1,seg-1); div=div*1.35 if div else None
    hs=[max(a/2,.001) for a in s]; r=min(r,*[h*.999 for h in hs])
    axes=[]
    for h in hs:
        inner=h-r; k=max(1,math.ceil(2*inner/div)) if div else 1
        arc=[h-r+r*math.sin(a) for a in np.linspace(0,math.pi/2,seg+1)[1:]] if r>.002 else []
        pos=list(np.linspace(-inner,inner,k+1)); axes.append([-a for a in arc[::-1]]+pos+arc)
    vs={};out=[];fs=[]
    def V(p):
        key=tuple(round(a,5) for a in p)
        if key not in vs:
            q=[max(-hs[i]+r,min(hs[i]-r,p[i])) for i in range(3)]; d=Vector([p[i]-q[i] for i in range(3)])
            if d.length>1e-9 and r>.002:
                n=Vector([math.tan(math.asin(max(-1,min(1,t/r)))/2) for t in d]).normalized()
                w=Vector(q)+n*r
            else: w=Vector(p)
            if rot: w=rot@w
            vs[key]=len(out); out.append(tuple(w+Vector(c)))
        return vs[key]
    for a in range(3):
        b,d=[(1,2),(2,0),(0,1)][a]
        for sg in(-1,1):
            for i in range(len(axes[b])-1):
                for j in range(len(axes[d])-1):
                    q=[]
                    for (u,v) in((i,j),(i+1,j),(i+1,j+1),(i,j+1)):
                        p=[0,0,0]; p[a]=sg*hs[a]; p[b]=axes[b][u]; p[d]=axes[d][v]; q.append(V(p))
                    if len(set(q))==4: fs.append(q if sg>0 else q[::-1])
    m.add(out,fs,mt)
def tube(m,pts,r,mt,n=8):
    pts=[Vector(p) for p in pts]; vs=[]
    for i,p in enumerate(pts):
        d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized(); u=d.cross(Vector((0,0,1)) if abs(d.z)<.9 else Vector((1,0,0))).normalized(); w=d.cross(u)
        vs+=[p+(u*math.cos(a)+w*math.sin(a))*r for a in np.linspace(0,2*math.pi,n,endpoint=False)]
    fs=[[i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j] for i in range(len(pts)-1) for j in range(n)]
    e=(len(pts)-1)*n; fs+=[list(range(n))[::-1],[e+j for j in range(n)]]; m.add(vs,fs,mt)
def lathe(m,prof,mts,c,sgn=1,n=48,axis='y'):
    """prof: list of (offset along axis, radius)"""
    for k in range(len(prof)-1):
        vs=[];
        for (o,r) in prof[k:k+2]: vs+=[(c[0]+r*math.cos(a),c[1]+sgn*o,c[2]+r*math.sin(a)) for a in np.linspace(0,2*math.pi,n,endpoint=False)]
        fs=[[j,(j+1)%n,n+(j+1)%n,n+j] for j in range(n)]; m.add(vs,fs if sgn>0 else [f[::-1] for f in fs],mts[k])
def patch(m,fn,lo,hi,u0,u1,mt,off=.012,nu=16,nv=3,uv=None):
    """conformal panel: fn(u,z,off); lo/hi give z along u (0..1)"""
    g=lambda a,b:fn(u0+(u1-u0)*a,lo(a)+(hi(a)-lo(a))*b,off)
    vs,fs,uvs=grid(nu,nv,g); nrm=(Vector(vs[1])-Vector(vs[0])).cross(Vector(vs[nu+1])-Vector(vs[0])); c=Vector(vs[len(vs)//2]); out=Vector((c.x if abs(c.x)>L/2-1.6 else 0,c.y*.4,0))
    if nrm.dot(out)<0: fs=[f[::-1] for f in fs]
    m.add(vs,fs,mt,[(a,1-b) for a,b in uvs])
    # rim down to the surface
    edge=[(i/nu,0) for i in range(nu+1)]+[(1,j/nv) for j in range(1,nv+1)]+[(1-i/nu,1) for i in range(1,nu+1)]+[(0,1-j/nv) for j in range(1,nv)]
    A=[g(a,b) for a,b in edge]; D=[fn(u0+(u1-u0)*a,lo(a)+(hi(a)-lo(a))*b,-.004) for a,b in edge]; n=len(edge)
    m.add(A+D,[[i,(i+1)%n,n+(i+1)%n,n+i] for i in range(n)]+[[n+i,n+(i+1)%n,(i+1)%n,i] for i in range(n)][:0],mt)
k=lambda v:(lambda a:v)
# ------------------------------------------------------------------ shell
def shell():
    m=M(); zs=sorted(set([ZB,.42,.52,.66,.8,.95,1.1,1.25,1.33,1.45,1.6,1.78,BELT]+list(np.linspace(BELT,GTOP,8))+[3.44]))
    R=.30; rows=[(z,outline(z)) for z in zs]
    for a in np.linspace(0,math.pi/2,9)[0:]:
        z=H-R+R*math.sin(a); rows.append((z,[(x,y) for x,y in outline(z,R*(1-math.cos(a)))]))
    for ins,dz in((.55,.012),(.85,.022),(1.1,.028)): rows.append((H+dz,outline(H,ins)))
    vs=[(x,y,z) for z,o in rows for x,y in o]; fs=[];ms=[]; NZ=len(rows)
    uv=lambda v:((v[0]/L+.5),max(0,min(1,(v[2]-.30)/3.7)))
    xg0,xg1=-L/2+.75,XB
    for j in range(NZ-1):
        zm=(rows[j][0]+rows[j+1][0])/2
        for i in range(NP):
            q=[j*NP+i,j*NP+(i+1)%NP,(j+1)*NP+(i+1)%NP,(j+1)*NP+i]; xm=sum(vs[a][0] for a in q)/4; ym=sum(vs[a][1] for a in q)/4
            mt='livery'
            sidey=i<n_s-1 or I_L[0]<=i<I_L[1]-1
            nose=I_F[0]-1<=i<I_L[0]
            tail=i>=I_L[1]-1
            if BELT<zm<GTOP and sidey: mt='glass' if xm>xg0 else 'gloss'
            if nose and 1.33<zm<3.44:
                t=abs((i+.5-(I_F[0]-1))/(NF-1)*2-1)
                if t<.56: mt='windshield'
                elif t<.64: mt='gloss'
                elif 1.6<zm<3.2 and t<.93: mt='windshield'
                else: mt='gloss' if zm>1.6 or t<.64 else 'livery'
            if tail:
                t=abs((i+.5-(I_L[1]-1))/(NR-1)*2-1)
                if BELT<zm<GTOP-.1: mt='gloss' 
            f=q; fs.append(f); ms.append((mt,ym>0))
    fs.append(list(range(NP))[::-1]); ms.append(('matte',False)); fs.append([(NZ-1)*NP+i for i in range(NP)]); ms.append(('livery',False))
    for f,(mt,left) in zip(fs,ms):
        us=[]
        for a in f:
            u,v=uv(vs[a]); us.append((1-u,v*.5) if left else (u,.5+v*.5))
        o=len(m.v); m.f.append(f); m.m.append(SLOT.index(mt)); m.uv.append(us); m.sm.append(True)
    m.v=vs; ob=m.obj('shell')
    # wheel wells
    for s in(-1,1):
        for x in [FAX]+RAX:
            bpy.ops.mesh.primitive_cylinder_add(vertices=56,radius=ARCH,depth=1.0,location=(x,s*(W/2-.08),WR+.02),rotation=(math.pi/2,0,0)); c=bpy.context.object
            for n in SLOT: c.data.materials.append(MATS[n])
            c.data.polygons.foreach_set('material_index',[SLOT.index('matte')]*len(c.data.polygons))
            md=ob.modifiers.new('b','BOOLEAN'); md.object=c; md.operation='DIFFERENCE'; md.solver='EXACT'
            bpy.context.view_layer.objects.active=ob; bpy.ops.object.modifier_apply(modifier=md.name); bpy.data.objects.remove(c)
    me=ob.data; me.set_sharp_from_angle(angle=math.radians(38)); return ob
# ------------------------------------------------------------------ exterior details
def details():
    m=M()
    for s in(-1,1):
        # window pillars (thin rubber lines) and belt trims
        n=round((XB-(-L/2+.75))/1.55)
        for i in range(1,n):
            x=-L/2+.75+(XB+L/2-.75)*i/n; patch(m,lambda u,z,o,s=s:side(u,z,s,o),k(BELT),k(GTOP),x-.022,x+.022,'gloss',.006,1,6)
        patch(m,lambda u,z,o,s=s:side(u,z,s,o),k(BELT-.035),k(BELT+.01),-L/2+.5,XB,'chrome' if bid!='bijli' else 'accent',.012,40,1)
        patch(m,lambda u,z,o,s=s:side(u,z,s,o),k(GTOP-.01),k(GTOP+.03),-L/2+.5,XB,'trim',.010,40,1)
        # wheel arch lips
        for x in [FAX]+RAX:
            z0=WR+.02; a0=math.asin((ZB-z0)/ARCH); tube(m,[(x+ARCH*math.cos(a),s*(hw(max(.36,z0+ARCH*math.sin(a)))+.004),z0+ARCH*math.sin(a)) for a in np.linspace(a0,math.pi-a0,30)],.022,'matte',6)
        # marker lamps
        xs=[x for x in np.linspace(-L/2+.7,XB-.2,8) if all(abs(x-a)>ARCH+.12 for a in [FAX]+RAX)]
        for x in xs: patch(m,lambda u,z,o,s=s:side(u,z,s,o),k(.86),k(.90),x-.05,x+.05,'amber',.012,2,1)
        # skirt
        # headlamp cluster
        t0,t1=.30*s,.66*s
        patch(m,capF,lambda a:.70+.10*a,lambda a:1.03+.22*a**1.4,t0*.92,t1*1.06,'gloss',.012,24,6)
        for tc,zc in((.38,.90),(.47,.945)):
            c=capF(tc*s,zc,.012); n_=(capF(tc*s,zc,.06)-c).normalized(); q=n_.to_track_quat('Z','Y').to_matrix()
            for r0,mt,d in((.092,'chrome',.004),(.074,'headlight',.012)):
                vs=[c+q@Vector((r0*math.cos(a),r0*math.sin(a),d)) for a in np.linspace(0,2*math.pi,28,endpoint=False)]+[c+q@Vector((0,0,d+.012))]
                m.add(vs,[[i,(i+1)%28,28] for i in range(28)],mt)
        patch(m,capF,lambda a:1.005+.20*a**1.4,lambda a:1.03+.215*a**1.4,t0,t1,'drl',.022,24,1)
        patch(m,capF,lambda a:.735+.08*a,lambda a:.752+.08*a,t0,t1*.9,'drl',.022,24,1)
        patch(m,capF,lambda a:.87+.10*a,lambda a:.90+.10*a,.60*s,.66*s,'amber',.024,6,1)
        patch(m,capF,lambda a:.47+.03*a,lambda a:.60+.05*a,.36*s,.60*s,'gloss',.010,14,2)
        c=capF(.46*s,.54,.02); rbox(m,c,(.03,.16,.045),'headlight',.012)
        # drooping mirrors
        a=capF(.60*s,3.28,.0); pts=[a,a+Vector((.18,.10*s,.05)),a+Vector((.40,.17*s,-.02)),a+Vector((.52,.20*s,-.18)),a+Vector((.55,.20*s,-.34))]
        tube(m,pts,.024,'gloss',10); rbox(m,a+Vector((.55,.20*s,-.62)),(.13,.21,.56),'gloss',.055,4); rbox(m,a+Vector((.485,.20*s,-.60)),(.012,.17,.48),'chrome',.004)
        rbox(m,a+Vector((.60,.20*s,-.62)),(.06,.15,.40),'accent',.028,3)
        # tail lamps
        for z0_,z1_,mt in((1.18,1.60,'tail'),(1.05,1.15,'amber'),(.90,1.02,'tail')): patch(m,capB,k(z0_),k(z1_),.70*s,.84*s,mt,.016,8,2)
        patch(m,capB,k(.86),k(1.66),.66*s,.88*s,'gloss',.009,10,4)
        patch(m,capB,k(3.40),k(3.44),.35*s,.55*s,'tail',.012,6,1)
        # wipers
        b=capF(.10*s+.02,1.40,.03); e=capF(.42*s,1.52,.03); tube(m,[capF(.05*s,1.36,.03),b,e],.010,'matte',6); tube(m,[capF(.17*s,1.44,.035),capF(.50*s,1.50,.03)],.012,'matte',6)
        rbox(m,(-L/2+3.0 if B['axles']==2 else -L/2+3.4,s*.9,.33),(1.6,.12,.16),'matte',.02)
    # nose: grille, emblem, bumper, board, plate
    patch(m,capF,k(1.06),k(1.33),-.56,.56,'gloss',.007,40,3)
    patch(m,capF,k(.44),k(.64),-.30,.30,'matte',.010,24,3)
    for z in(.49,.54,.59): patch(m,capF,k(z-.006),k(z+.006),-.29,.29,'chrome',.018,24,1)
    patch(m,capF,k(1.045),k(1.062),-.30,.30,'chrome' if bid!='bijli' else 'drl',.018,30,1)
    c=capF(0,1.19,.02); rbox(m,c,(.02,.42,.11),'chrome',.008); 
    for i in range(3): rbox(m,c+Vector((.012,(i-1)*.12,0)),(.012,.07,.07),'trim',.005)
    rbox(m,capF(0,.72,.012),(.02,.52,.12),'plate',.006)
    patch(m,capF,k(3.13),k(3.40),-.42,.42,'gloss',-.05,30,2)
    x=xf(3.26)-.07; vs=[(x-.0,-.86,3.17),(x,.86,3.17),(x-.05,.86,3.36),(x-.05,-.86,3.36)]; m.add(vs,[[0,1,2,3]],'ledboard',[(0,0),(1,0),(1,1),(0,1)],False)
    # tail
    patch(m,capB,k(1.02),k(1.62),-.42,.42,'matte',.010,14,4)
    for i in range(8): patch(m,capB,k(1.06+i*.068),k(1.085+i*.068),-.40,.40,'gloss',.022,10,1)
    rbox(m,capB(0,.80,.01),(.02,.52,.12),'plate',.006); patch(m,capB,k(.42),k(.70),-.80,.80,'gloss',.012,30,2)
    x=xr(2.9)-.012; m.add([(x,.55,2.84),(x,-.55,2.84),(x,-.55,3.12),(x,.55,3.12)],[[0,1,2,3]],'ledrear',[(0,0),(1,0),(1,1),(0,1)],False)
    # passenger door on the left, ahead of the front axle
    dx0,dx1=FAX+.72,FAX+1.52
    def door(u,z,o):
        # follow the shell round the corner
        lo,hi=0.5,1.0
        for _ in range(18):
            md=(lo+hi)/2
            if capF(md,z).x>u: lo=md
            else: hi=md
        return capF(hi,z,o) if u>XB else side(u,z,1,o)
    patch(m,door,k(.50),k(3.16),dx0,dx1,'gloss',.010,8,12); 
    for x in(dx0,(dx0+dx1)/2,dx1): patch(m,door,k(.50),k(3.16),x-.008,x+.008,'chrome',.016,1,12)
    # roof pod
    n=bid; x0,x1=(-L*.30,L*.16) if B['axles']==3 else (-L*.33,L*.10)
    for (a,b_,mt) in ([(x0,x1,'livery')] if bid!='bijli' else [(-L*.36,-L*.12,'gloss'),(-L*.10,L*.14,'gloss'),(L*.18,L*.30,'accent')]):
        pod=[(0,0),(.03,.55),(.12,.86),(.3,1),(.7,1),(.88,.86),(.97,.55),(1,0)]
        def f(u,v,a=a,b_=b_):
            uu=u; hgt=np.interp(uu,[p[0] for p in pod],[p[1] for p in pod])*.20; yy=(v*2-1); ww=.86; ed=(1-abs(yy)**5)**(1/3.) if abs(yy)<1 else 0
            return (a+(b_-a)*uu,-yy*ww,H-.005+hgt*ed+.02)
        vs,fs,uv=grid(36,20,f)
        us=[((v[0]/L+.5),.5+.5*.97) for v in vs]; fs=[g[::-1] for g in fs]; m.add(vs,fs,mt,us)
        for i in range(5): xx=a+(b_-a)*(.36+.07*i); rbox(m,(xx,0,H+.217),(.10,1.0,.012),'matte',.004)
    rbox(m,(0,0,.62),(L-1.4,1.3,.5),'matte',.05)
    return m.obj('details')
def wheel():
    m=M(); c=(0,0,0)
    t=[(-.14,.29),(-.15,.42),(-.135,.49),(-.09,WR),(.09,WR),(.135,.49),(.15,.42),(.14,.29)]; lathe(m,t,['tyre']*7,c,1,56)
    for o in(-.05,.0,.05): lathe(m,[(o-.006,WR+.002),(o+.006,WR+.002)],['matte'],c,1,56)
    lathe(m,[(.14,.29),(.125,.282),(.06,.262),(.045,.20),(.07,.15),(.10,.13),(.13,.115),(.145,.08),(.15,0.001)],['rim','chrome','rim','rim','rim','rim','chrome','chrome'],c,1,56)
    lathe(m,[(-.14,.29),(-.02,.27),(-.02,.001)],['matte','matte'],c,1,40)
    for i in range(10):
        a=i/10*2*math.pi; tube(m,[(.165*math.cos(a),.06,.165*math.sin(a)),(.165*math.cos(a),.105,.165*math.sin(a))],.014,'chrome',8)
        a+=math.pi/10; p=(.228*math.cos(a),.056,.228*math.sin(a)); vs=[(p[0]+.024*math.cos(b),p[1],p[2]+.024*math.sin(b)) for b in np.linspace(0,2*math.pi,14,endpoint=False)]; m.add(vs,[list(range(14))[::-1]],'matte')
    o=m.obj('wheel'); bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT'); o.select_set(False)
    o.data.set_sharp_from_angle(angle=math.radians(32)); return o
# ------------------------------------------------------------------ cabin
FL,CE=1.22,3.52; IW=1.17; XR=-L/2+.42; XD=L/2-2.35      # cabin rear, driver bulkhead
SEATS=[]
def seat(m,x,y,w,recl,mt,mt2,plush,low=False):
    """faces +x; x = hip point"""
    z=FL+(.38 if low else .44); q_=.84 if low else 1; R=Matrix.Rotation(-recl,3,'Y')
    rbox(m,(x+.20,y,z),(.50,w,.15 if not plush else .18),mt,.055,3,.16)
    rbox(m,(x+.20,y,z+.085),(.40,w-.14,.05),mt2 if plush else mt,.024,2,.16)
    b=Vector((x-.06,y,z+.06))
    def part(o,s,mm,r,sg=3): rbox(m,b+R@Vector((o[0],o[1],o[2]*q_)),(s[0],s[1],s[2]*q_),mm,r,sg,.17,R)
    part((-.02,0,.32),(.13,w,.68),mt,.05); part((.045,0,.30),(.05,w-.15,.52),mt2 if plush else mt,.024)
    for s in(-1,1): part((.03,s*(w/2-.045),.32),(.12,.075,.60),mt,.032)
    part((.03,0,.70),(.11,w*.62,.22),mt,.05); part((.078,0,.70),(.03,w*.42,.13),'c_pillow',.013,2)
    for s in(-1,1): rbox(m,(x+.16,y+s*(w/2+.012),z+.20),(.40,.055,.045),'c_dark',.02,2,.2); rbox(m,(x+.04,y+s*(w/2+.012),z+.09),(.05,.04,.20),'c_dark',.01,1)
    rbox(m,(x+.16,y,FL+.18),(.30,w*.7,.36),'c_dark',.02,1,.3)
    if plush: rbox(m,(x+.52,y,FL+.30),(.09,w*.86,.34),mt,.035,2,.18,Matrix.Rotation(.5,3,'Y'))
    p=b+R@Vector((-.092,0,.42*q_)); q=R; rbox(m,p,(.012,w*.62,.19),'c_dark',.004,1,None,R)
    vs=[p+R@Vector((-.008,yy,zz)) for yy,zz in((w*.27,-.075),(-w*.27,-.075),(-w*.27,.075),(w*.27,.075))]; m.add(vs,[[0,1,2,3]],'screen',[(0,0),(1,0),(1,1),(0,1)],False)
def curtain(m,x0,x1,y,z0,z1,open_=.42):
    """bunched at the rear end of the bay"""
    w=(x1-x0)*open_; n=int(w/.024); f=[]
    def g(u,v): 
        a=u*w/.105*2*math.pi; amp=.032*(.75+.25*math.sin(u*9)); return (x0+u*w,y+amp*math.sin(a)*(1+.25*v),z1+(z0-z1)*v)
    vs,fs,uv=grid(n,6,g); m.add(vs,fs,'c_curtain',[(a*w*2,b*1.2) for a,b in uv])
    tube(m,[(x0,y,z1+.015),(x1,y,z1+.015)],.012,'c_metal',6)
def blanket(m,x,y,z,w):
    for i in range(4):
        rbox(m,(x+.008*(i%2),y,z+.024+i*.040),(.34-.012*i,w*.72-.012*i,.042),'c_blanket' if i%2==0 else 'c_seat',.019,3,.10)
def berth(m,x0,x1,yw,ya,z,sg,wide):
    """bed between window side yw and aisle side ya, head at the rear"""
    yc=(yw+ya)/2; w=abs(yw-ya)-.03; l=x1-x0
    rbox(m,((x0+x1)/2,yc,z-.055),(l,w+.03,.07),'c_wall',.012,1,.2)
    rbox(m,((x0+x1)/2,yc,z+.045),(l-.08,w-.03,.13),'c_bed',.05,3,.10)
    ns=2 if wide else 1
    for i in range(ns): 
        yy=yc+(i-.5*(ns-1))*w*.46; rbox(m,(x0+.24,yy,z+.155),(.30,min(.50,w/ns-.12),.11),'c_pillow',.05,4,.09)
    blanket(m,x1-.36,yc,z+.11,min(w,.75))
    rbox(m,((x0+x1)/2+.25,ya-sg*.012,z+.10),(l*.55,.022,.05),'c_metal',.01,1,.3)
def cabin():
    m=M(); lay=B['layout']; x0,x1=XR,XD+.1
    def slab(c,s,mt,r=.004,d=.16): rbox(m,c,s,mt,r,1,d)
    ln=x1-x0; xc=(x0+x1)/2
    slab((xc,0,FL-.03),(ln,2*IW,.06),'c_floor',.004,.18); slab((xc,0,CE+.03),(ln,2*IW+.02,.05),'c_wall',.004,.18)
    slab((x0-.02,0,(FL+CE)/2),(.05,2*IW,CE-FL),'c_wall',.004,.18)
    for s in(-1,1):
        slab((xc,s*(IW+.02),(FL+BELT)/2-.0),(ln,.05,BELT-FL),'c_wall'); slab((xc,s*(IW-.005),(GTOP+CE)/2+.02),(ln,.07,CE-GTOP+.04),'c_wall',.01)
        slab((xc,s*(IW+.005),BELT+.01),(ln,.09,.04),'c_dark',.012)
        n=round((XB-(-L/2+.75))/1.55)
        for i in range(0,n+1):
            x=-L/2+.75+(XB+L/2-.75)*i/n
            if x<x1: rbox(m,(x,s*(IW+.01),(BELT+GTOP)/2),(.07,.05,GTOP-BELT),'c_dark',.015,1,.25)
        # cove + led
        rbox(m,(xc,s*.33,CE-.03),(ln,.05,.07),'c_dark',.012,1,.3); rbox(m,(xc,s*.295,CE-.025),(ln-.2,.014,.02),'led',.004,1,1.0)
    # driver bulkhead, seat, dash
    for s in(-1,1): slab((x1,s*(IW/2+.20),FL+.45),(.05,IW-.40,.90),'c_wall',.012)
    sy=-.62; seat(m,L/2-1.95,sy,.52,.15,'c_dark','c_dark',False)
    z=FL; dx=L/2-.86
    rbox(m,(dx+.12,0,z+.02),(.55,2.05,.50),'c_dark',.10,3,.25); rbox(m,(dx-.10,sy,z+.33),(.34,.72,.16),'c_dark',.06,3,.2)
    cx=Vector((dx-.40,sy,z+.52)); R=Matrix.Rotation(-.95,3,'Y'); tube(m,[cx+R@Vector((.215*math.cos(a),.215*math.sin(a),0)) for a in np.linspace(0,2*math.pi,29)],.017,'c_dark',8)
    for a in(0,2.3,4): tube(m,[cx,cx+R@Vector((.2*math.cos(a),.2*math.sin(a),0))],.014,'c_metal',6)
    tube(m,[cx,cx+R@Vector((0,0,-.3))],.03,'c_dark',8); vs=[(dx-.275,sy-.22,z+.42),(dx-.275,sy+.22,z+.42),(dx-.19,sy+.22,z+.56),(dx-.19,sy-.22,z+.56)]; m.add(vs,[[0,1,2,3][::-1]],'screen',[(1,0),(0,0),(0,1),(1,1)],False)
    slab((L/2-1.6,0,FL-.03),(1.5,2.2,.06),'c_floor',.004,.25)
    def S(i,kind,x,y,z,deck,win,price,w,l,look=0): SEATS.append(dict(id=i,kind=kind,x=round(x,3),y=round(y,3),z=round(z,3),deck=deck,window=win,price=price,w=round(w,3),l=round(l,3)))
    cols='ABCD'
    def seats(rows,ys,w,price,plush,recl):
        pit=(XD-.55-(XR+.55))/(rows-1)
        for r in range(rows):
            x=XR+.50+pit*(rows-1-r)
            for j,y in enumerate(ys):
                seat(m,x,y,w,recl,'c_seat','c_seat2' if plush else 'c_seat',plush,lay=='mixed'); S(f'{r+1}{cols[j]}','seat',x+.12,y,FL+(.49 if lay=='mixed' else .55),'lower',abs(y)>.6,price,w,.5)
        return pit
    def racks():
        for s in(-1,1):
            rbox(m,(xc,s*.88,3.17),(ln-.3,.56,.045),'c_wall',.02,2,.18); rbox(m,(xc,s*.60,3.20),(ln-.3,.035,.09),'c_dark',.015,2,.3); rbox(m,(xc,s*.70,3.142),(ln-.5,.02,.012),'led',.003,1,1.0)
    def berths(bays,wideL,wideR,deck,pd,ps,pre,n0=1,suite=False):
        """left (+y) single, right (-y) wide"""
        bl=(XD-.12-XR-.05)/bays; zz=FL+.42 if deck=='lower' else (2.62 if lay=='mixed' else 2.50); top=2.41 if deck=='lower' else CE-.02; num=n0
        for b in range(bays):
            a=XD-.12-(b+1)*bl; e=a+bl
            for s,wd in((1,wideL),(-1,wideR)):
                yw=s*(IW-.02); ya=s*(IW-.02-wd); wide=wd>.95 and not suite
                berth(m,a+.05,e-.03,yw,ya,zz,s,wide)
                yc=(yw+ya)/2
                slab((e-.012,yc,(zz+top)/2-.02),(.03,wd,top-zz+.05),'c_wall',.008,.15)
                # screen on the partition at the feet, facing the sleeper
                w2=.23 if deck=='lower' else .25; h2=w2*.5625; zc=zz+.58; xx=e-.034; rbox(m,(xx,yc,zc),(.02,w2*2+.05,h2*2+.05),'c_dark',.008,1)
                m.add([(xx-.012,yc-w2,zc-h2),(xx-.012,yc+w2,zc-h2),(xx-.012,yc+w2,zc+h2),(xx-.012,yc-w2,zc+h2)],[[0,1,2,3][::-1]],'screen',[(1,0),(0,0),(0,1),(1,1)],False)
                curtain(m,a+.04,e-.05,ya-s*.03,zz-.02,top-.05,.36); rbox(m,(a+.10,yw-s*.05,zz+.55),(.10,.05,.05),'led',.015,2)
                if suite: rbox(m,(e-.20,ya+s*.12,zz+.30),(.26,.20,.03),'c_wood',.01,2,.1); rbox(m,(a+bl/2,ya-s*.0,zz+.02),(bl-.08,.03,.16),'c_wood',.01,1,.2)
                if deck=='upper':
                    slab((( a+e)/2,ya,zz-.05),(bl,.05,.14),'c_wall',.012,.2); rbox(m,((a+e)/2,ya-s*.03,zz-.115),(bl-.02,.014,.014),'led',.004,1,1.0)
                    if b%2==0 or lay=='suite11': 
                        for o in(0,.24): tube(m,[(e-.36+o,ya-s*.05,FL+.02),(e-.36+o,ya-s*.05,zz+.10)],.013,'c_metal',6)
                        for i in range(4): tube(m,[(e-.36,ya-s*.05,FL+.30+i*.29),(e-.12,ya-s*.05,FL+.30+i*.29)],.011,'c_metal',6)
                for i in range(2 if wide else 1):
                    yy=yc if not wide else yc+s*(.5-i)*wd*.48; S(f'{pre}{num}','berth',a+.42,yy,zz+.10,deck,not wide or i==0,(pd if wide else ps),wd/(2 if wide else 1)-.04,bl-.12); num+=1
    if lay=='seat22': seats(11,(.93,.47,-.47,-.93),.43,849,False,.26); racks()
    elif lay=='seat21': seats(9,(.82,-.38,-.90),.50,1149,True,.42); racks()
    elif lay=='mixed': seats(11,(.82,-.40,-.90),.47,1099,False,.30); berths(6,.66,1.10,'upper',1499,1699,'U')
    elif lay=='sleeper21': berths(6,.66,1.10,'lower',1599,1799,'L'); berths(6,.66,1.10,'upper',1499,1699,'U')
    elif lay=='suite11': berths(5,.86,.86,'lower',2499,2499,'L',suite=True); berths(5,.86,.86,'upper',2299,2299,'U',suite=True)
    ob=m.obj('cabin'); ob.data.set_sharp_from_angle(angle=math.radians(40)); return ob
sh=shell(); de=details(); wh=wheel(); CAB=True; ca=cabin()
print('verts',{o.name:len(o.data.vertices) for o in(sh,de,wh,ca)},'seats',len(SEATS))
# ------------------------------------------------------------------ textures for preview / bake
for n,mm in MATS.items():
    t=mm['tex']
    if t:
        nt=mm.node_tree; i=nt.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(os.path.join(TEX,t)); p=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED'); nt.links.new(i.outputs[0],p.inputs['Base Color'])
        if mm.name!='livery': nt.links.new(i.outputs[0],p.inputs['Emission Color'])
SC.render.engine='CYCLES'; pr=bpy.context.preferences.addons['cycles'].preferences
for t in('OPTIX','CUDA'):
    try:
        pr.compute_device_type=t; pr.get_devices()
        if any(d.type==t for d in pr.devices):
            for d in pr.devices: d.use=d.type==t
            SC.cycles.device='GPU'; break
    except Exception as e: print(e)
w=bpy.data.worlds.new('w'); SC.world=w; w.use_nodes=True; bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs[0].default_value=(1,.72,.50,1); bg.inputs[1].default_value=1.1
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sun.data.energy=4.5; sun.data.color=(1,.62,.32); sun.data.angle=.03; SC.collection.objects.link(sun); sun.rotation_euler=Vector((.35,-1,-.32)).to_track_quat('-Z','Y').to_euler()
if PREV:
    os.makedirs(PREV,exist_ok=True); wl=[]
    for x in [FAX]+RAX:
        for s in(-1,1):
            o=bpy.data.objects.new('w',wh.data); o.location=(x,s*(hw(.5)-.16),WR); o.rotation_euler=(0,0,0 if s>0 else math.pi); SC.collection.objects.link(o); wl.append(o)
    wh.hide_render=True; bpy.ops.mesh.primitive_plane_add(size=200); g=bpy.context.object; gm=mat('gnd',(.10,.10,.11,1),.6); g.data.materials.append(gm)
    fl=bpy.data.objects.new('f',bpy.data.lights.new('f','AREA')); fl.data.energy=1800; fl.data.size=14; fl.location=(6,-16,9); fl.rotation_euler=(Vector((0,0,1.5))-fl.location).to_track_quat('-Z','Y').to_euler(); SC.collection.objects.link(fl)
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); SC.collection.objects.link(cam); SC.camera=cam; SC.cycles.samples=40; SC.cycles.use_denoising=True; SC.render.resolution_x=1280; SC.render.resolution_y=640; SC.view_settings.view_transform='AgX'
    def shot(n,p,t,lens): cam.location=p; cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens; cam.data.clip_start=.02; SC.render.filepath=os.path.join(PREV,f'{bid}_{n}.png'); bpy.ops.render.render(write_still=True)
    shot('ext',(12,-15,2.2),(.3,0,1.7),42); shot('nose',(L/2+5,-3.2,1.9),(L/2-1,0,1.7),45); shot('aisle',(XD-.2,0,2.75),(XR,0,2.2),18)
    sys.exit()
# ------------------------------------------------------------------ bake cabin light into vertex colours
me=ca.data; ca_attr=me.color_attributes.new('light','FLOAT_COLOR','POINT'); me.color_attributes.active_color=ca_attr
for o in bpy.data.objects: o.select_set(False)
ca.select_set(True); bpy.context.view_layer.objects.active=ca; wh.hide_render=True
# keep glass from blocking light during the bake
for n in('glass','windshield'):
    nt=MATS[n].node_tree; nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputMaterial'); t=nt.nodes.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(.8,.8,.8,1); nt.links.new(t.outputs[0],o.inputs[0])
SC.cycles.samples=384; SC.cycles.max_bounces=6; b=SC.render.bake; b.target='VERTEX_COLORS'; b.use_pass_direct=True; b.use_pass_indirect=True; b.use_pass_color=False
bpy.ops.object.bake(type='DIFFUSE'); a=np.zeros(len(me.vertices)*4,'f'); ca_attr.data.foreach_get('color',a); a=a.reshape(-1,4)
# soften per-vertex grain, then normalise exposure and store sqrt(light/2)
e=np.zeros(len(me.edges)*2,'i'); me.edges.foreach_get('vertices',e); e=e.reshape(-1,2); c=a[:,:3].copy()
for _ in range(2):
    s=c.copy(); n=np.ones(len(c)); np.add.at(s,e[:,0],c[e[:,1]]); np.add.at(s,e[:,1],c[e[:,0]]); np.add.at(n,e[:,0],1); np.add.at(n,e[:,1],1); c=.4*c+.6*s/n[:,None]
lum=c.mean(1); print('light pct',np.percentile(lum,[5,25,50,75,95])); c=.5*c+.5*lum[:,None]; c*=.40/np.percentile(lum,60); c=c/(1+np.maximum(c-.6,0)*1.1)
a[:,:3]=np.sqrt(np.clip(c/2,0,1)); a[:,3]=1; ca_attr.data.foreach_set('color',a.ravel()); me.update()
for n,mm in MATS.items():
    nt=mm.node_tree; nt.nodes.clear(); p=nt.nodes.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value=PAL[n][0]; p.inputs['Roughness'].default_value=PAL[n][1]; p.inputs['Metallic'].default_value=PAL[n][2]; o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(p.outputs[0],o.inputs[0])
wh.hide_render=False
for o in bpy.data.objects: o.select_set(o in(sh,de,wh,ca))
out=os.path.join(ROOT,'godot','models'); os.makedirs(out,exist_ok=True)
bpy.ops.export_scene.gltf(filepath=os.path.join(out,f'{bid}.glb'),export_format='GLB',use_selection=True,export_yup=True,export_apply=True,export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_animations=False)
info=dict(id=bid,length=L,front_axle=FAX,rear_axles=RAX,wheel_r=WR,wheel_y=hw(.5)-.16,cabin=[XR,XD],floor=FL,ceil=CE,seats=SEATS); json.dump(info,open(os.path.join(out,f'{bid}.json'),'w'))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE,f'{bid}.blend'),compress=True)
