"""Sunset sky panorama + one 96 m repeatable stretch of coast road + 3D name lettering."""
import bpy, math, os, sys, random, json
import numpy as np
from mathutils import Vector, Matrix, noise
HERE=os.path.dirname(os.path.abspath(__file__)); G=os.path.join(HERE,'..','godot'); FLEET=json.load(open(os.path.join(HERE,'fleet.json'),encoding='utf8'))
sys.argv+=['']; what=sys.argv[1]; random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True); SC=bpy.context.scene
def newmat(n,c,r=.8):
    m=bpy.data.materials.get(n)
    if not m:
        m=bpy.data.materials.new(n); m.use_nodes=True; p=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Roughness'].default_value=r
    return m
def mesh(name,v,f,mats,mi=None,uv=None,smooth=False):
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f)
    for m in mats: me.materials.append(m)
    if mi: me.polygons.foreach_set('material_index',mi)
    me.polygons.foreach_set('use_smooth',[smooth]*len(f))
    if uv:
        l=me.uv_layers.new(name='UVMap')
        for i,lp in enumerate(me.loops): l.data[i].uv=uv[lp.vertex_index]
    o=bpy.data.objects.new(name,me); SC.collection.objects.link(o); return o
SKY_GAIN=float(os.environ.get('SKY_GAIN','.27'))
if what=='sky':
    SC.render.engine='CYCLES'; pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='OPTIX'; pr.get_devices()
    for d in pr.devices: d.use=d.type=='OPTIX'
    SC.cycles.device='GPU'; SC.cycles.samples=48; SC.cycles.use_denoising=True
    w=bpy.data.worlds.new('w'); SC.world=w; w.use_nodes=True; nt=w.node_tree; N=nt.nodes; K=nt.links; N.clear()
    def nd(t,**k):
        n=N.new(t)
        for a,b in k.items(): setattr(n,a,b)
        return n
    def math_(op,a,b=None,clamp=False):
        n=nd('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,x in enumerate((a,b)):
            if x is None: continue
            if isinstance(x,(int,float)): n.inputs[i].default_value=x
            else: K.new(x,n.inputs[i])
        return n.outputs[0]
    out=nd('ShaderNodeOutputWorld'); bg=nd('ShaderNodeBackground'); K.new(bg.outputs[0],out.inputs[0]); tc=nd('ShaderNodeTexCoord'); sx=nd('ShaderNodeSeparateXYZ'); K.new(tc.outputs['Generated'],sx.inputs[0])
    z=math_('MAXIMUM',sx.outputs[2],0.0)
    sund=Vector((-.38,.92,.115)).normalized(); dt=nd('ShaderNodeVectorMath',operation='DOT_PRODUCT'); K.new(tc.outputs['Generated'],dt.inputs[0]); dt.inputs[1].default_value=sund; d=dt.outputs['Value']
    def ramp(fac,st):
        r=nd('ShaderNodeValToRGB'); K.new(fac,r.inputs[0]); e=r.color_ramp.elements
        while len(e)>1: e.remove(e[-1])
        e[0].position=st[0][0]; e[0].color=(*st[0][1],1)
        for p,c in st[1:]: q=e.new(p); q.color=(*c,1)
        return r.outputs[0]
    def mix(f,a,b,mode='MIX'):
        n=nd('ShaderNodeMix',data_type='RGBA',blend_type=mode); 
        for i,x in((0,f),(6,a),(7,b)):
            if isinstance(x,(int,float)): n.inputs[i].default_value=x
            elif isinstance(x,tuple): n.inputs[i].default_value=(*x,1)
            else: K.new(x,n.inputs[i])
        return n.outputs[2]
    # physically based sunset (Blender's multiple-scattering sky) with sun-lit clouds on a virtual ceiling
    side=math_('MULTIPLY_ADD',d,.5); side.node.inputs[2].default_value=.5
    cz=nd('ShaderNodeCombineXYZ'); K.new(sx.outputs[0],cz.inputs[0]); K.new(sx.outputs[1],cz.inputs[1]); K.new(math_('MAXIMUM',sx.outputs[2],.004),cz.inputs[2])
    sk=nd('ShaderNodeTexSky',sky_type='MULTIPLE_SCATTERING',sun_disc=False,sun_elevation=math.radians(3.2),sun_rotation=math.atan2(sund.x,sund.y),altitude=10,air_density=1.0,aerosol_density=2.2,ozone_density=2.0); K.new(cz.outputs[0],sk.inputs[0])
    sc=nd('ShaderNodeVectorMath',operation='SCALE'); K.new(sk.outputs[0],sc.inputs[0]); sc.inputs[3].default_value=SKY_GAIN; base=sc.outputs[0]
    glow2=math_('POWER',math_('MAXIMUM',d,0.0),420.0); base=mix(math_('MULTIPLY',glow2,.75),base,(2.4,1.5,.75))
    disc=math_('GREATER_THAN',d,.99988); base=mix(disc,base,(9,7,4.6))
    dv=math_('ADD',z,.075)
    def cloud(off,scale,lo,hi,detail=11):
        cx=nd('ShaderNodeCombineXYZ'); K.new(math_('ADD',math_('DIVIDE',sx.outputs[0],dv),off[0]),cx.inputs[0]); K.new(math_('ADD',math_('DIVIDE',math_('MULTIPLY',sx.outputs[1],1.7),dv),off[1]),cx.inputs[1])
        ns=nd('ShaderNodeTexNoise'); K.new(cx.outputs[0],ns.inputs['Vector']); ns.inputs['Scale'].default_value=scale; ns.inputs['Detail'].default_value=detail; ns.inputs['Roughness'].default_value=.60; ns.inputs['Distortion'].default_value=.25
        return ramp(ns.outputs[0],[(lo,(0,0,0)),(hi,(1,1,1))])
    c0=cloud((3.1,7.7),.55,.50,.72); c1=cloud((3.1-.38*.22,7.7+.92*.22*1.7),.55,.50,.72)     # c1 = density a step towards the sun
    lit=math_('SUBTRACT',c0,c1); lit=math_('MULTIPLY_ADD',lit,1.5); lit.node.inputs[2].default_value=.45; lit=math_('MINIMUM',math_('MAXIMUM',lit,0.0),1.0)
    near=math_('POWER',side,2.2,True)
    shade=mix(near,(.20,.21,.30),(.52,.30,.28)); bright=mix(near,(.62,.47,.50),(1.7,.92,.50)); ccol=mix(lit,shade,bright)
    fade=ramp(z,[(0,(0,0,0)),(.035,(.35,.35,.35)),(.13,(.95,.95,.95)),(1,(.6,.6,.6))]); base=mix(math_('MULTIPLY',c0,fade),base,ccol)
    K.new(base,bg.inputs[0])
    # hazy headlands
    hz_=newmat('h',(.3,.3,.3)); 
    HAZE=.55
    def hills(r,a0,a1,h,col,seed,base_=0):
        n=240; v=[];f=[]
        for i in range(n+1):
            a=math.radians(a0+(a1-a0)*i/n); e=math.sin(math.pi*i/n)**.6; hh=h*e*(.55+.55*noise.fractal(Vector((i*.035,seed,0)),1,2,6))+.0
            v+=[(r*math.cos(a),r*math.sin(a),-60),(r*math.cos(a),r*math.sin(a),max(1,hh))]
        f=[[2*i,2*i+2,2*i+3,2*i+1] for i in range(n)]; m=bpy.data.materials.new('hh'); m.use_nodes=True; q=m.node_tree; q.nodes.clear(); o=q.nodes.new('ShaderNodeOutputMaterial'); e=q.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(*[c*HAZE for c in col],1); q.links.new(e.outputs[0],o.inputs[0]); mesh('h',v,f,[m])
    # degrees: 0 = +x (ahead), 90 = +y (sea), -90 = land
    hills(3000,-178,-2,430,(.46,.33,.36),1); hills(2600,-170,-10,300,(.33,.25,.28),7); hills(2200,-165,-15,170,(.21,.17,.18),12)
    hills(3000,-8,34,240,(.70,.42,.32),3); hills(3200,142,186,260,(.66,.40,.32),5)
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); SC.collection.objects.link(cam); SC.camera=cam; cam.data.type='PANO'; cam.data.panorama_type='EQUIRECTANGULAR'; cam.data.clip_end=1e5
    cam.location=(0,0,2); cam.rotation_euler=(math.pi/2,0,0)      # centre of image = +y
    FAST=os.environ.get('FAST'); RX=1024 if FAST else 4096; RY=RX//2; SC.render.resolution_x=RX; SC.render.resolution_y=RY
    SC.render.image_settings.file_format='OPEN_EXR'; SC.render.image_settings.color_depth='32'; exr=os.path.join(HERE,'sky.exr'); SC.render.filepath=exr; bpy.ops.render.render(write_still=True)
    # "develop" the picture: roll the highlights off softly so the sky near the sun keeps its gold
    i=bpy.data.images.load(exr); a=np.zeros(RX*RY*4,'f'); i.pixels.foreach_get(a); a=a.reshape(RY,RX,4)[:,:,:3]   # row 0 = bottom
    a=np.maximum(a,0)*np.array([1.10,.98,.88]); L=a@np.array([.3,.55,.15])+1e-6; T=L*(1+L/36)/(1+L*.95); sat=(a*(T/L)[...,None]); per=a*(1+a/36)/(1+a*.95); a=.45*sat+.55*per
    half=RY//2; t=np.clip((np.arange(half)-(half-half*.09))/(half*.09),0,1)[:,None,None]**2; edge=a[half+2:half+3]; g=np.array([.040,.036,.036]); a[:half]=g*(1-t)+edge*.55*t
    a=np.clip(a,0,1); a=np.where(a<.0031308,a*12.92,1.055*a**(1/2.4)-.055); a=a+(np.random.default_rng(1).random(a.shape)-.5)/255   # dither, so the gradient never bands
    from PIL import Image; Image.fromarray((np.clip(a,0,1)[::-1]*255+.5).astype('uint8')).save(FAST or os.path.join(G,'tex','sky.jpg'),quality=95,subsampling=0); os.remove(exr)
if what=='road':
    LEN=96
    M={n:newmat(n,c) for n,c in dict(w_trunk=(.20,.14,.10),w_leaf=(.045,.085,.022),w_dead=(.20,.12,.055),w_white=(.8,.78,.72),w_yellow=(.85,.55,.06),w_black=(.03,.03,.03),w_steel=(.45,.45,.47),w_rock=(.22,.17,.14),w_bush=(.045,.085,.025),w_lamp=(1,.8,.5),w_wood=(.32,.18,.10),w_blue=(.05,.2,.45),w_red=(.6,.07,.05)).items()}
    V=[];F=[];MI=[];UV=[];ML=list(M.values()); IDX={n:i for i,n in enumerate(M)}
    def add(v,f,m,uv=None):
        o=len(V); V.extend([tuple(a) for a in v]); F.extend([[i+o for i in q] for q in f]); MI.extend([IDX[m]]*len(f)); UV.extend(uv or [(a[0],a[1]) for a in v])
    def box(c,s,m,R=None):
        v=[Vector((x*s[0]/2,y*s[1]/2,z*s[2]/2)) for x in(-1,1) for y in(-1,1) for z in(-1,1)]; v=[(R@a if R else a)+Vector(c) for a in v]; add(v,[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]],m)
    def tube(p,r,m,n=8):
        v=[]
        for i,a in enumerate(p):
            d=(Vector(p[min(i+1,len(p)-1)])-Vector(p[max(0,i-1)])).normalized(); u=d.cross(Vector((0,1,0)) if abs(d.y)<.9 else Vector((1,0,0))).normalized(); w=d.cross(u); rr=r[i] if isinstance(r,list) else r
            v+=[Vector(a)+(u*math.cos(t)+w*math.sin(t))*rr for t in np.linspace(0,2*math.pi,n,endpoint=False)]
        add(v,[[i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j] for i in range(len(p)-1) for j in range(n)],m)
    def palm(x,y,z,h,seed):
        r=random.Random(seed); lx,ly=r.uniform(-1.4,1.4),r.uniform(-.6,1.6); pts=[(x+lx*(t**2),y+ly*(t**2),z+h*t) for t in np.linspace(0,1,9)]; tube(pts,[.24-.10*t+(.10 if t==0 else 0) for t in np.linspace(0,1,9)],'w_trunk',7); top=Vector(pts[-1])
        for i in range(24):
            a=i*2.4+r.uniform(-.2,.2); el=r.uniform(.1,.95) if i>4 else r.uniform(.9,1.3); ln=r.uniform(2.7,3.7); d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0)); n=9; pp=[]
            for k in range(n+1):
                t=k/n; pp.append(top+d*ln*t*math.cos(el*.5)*(1-.12*t)+Vector((0,0,ln*(math.sin(el)*t*.75-1.05*t*t))))
            dead=i>=21
            if dead: pp=[top+d*(.25+.5*math.sin(k/n*2.2))+Vector((0,0,-.1-ln*.62*(k/n))) for k in range(n+1)]
            for k in range(n):       # leaflets
                a0,b0=pp[k],pp[k+1]
                for q in range(3):
                    c0=a0.lerp(b0,q/3); c1=a0.lerp(b0,q/3+.20); t=(k+q/3)/n; wl=(.45 if dead else .82)*r.uniform(.8,1.1)*math.sin(math.pi*min(1,t*.86+.12))**.7+.05
                    for sg in(-1,1): tip=c1+s*sg*wl+Vector((0,0,-wl*.55))+(b0-a0)*.7; add([c0,c1,tip],[[0,1,2]],'w_dead' if dead else 'w_leaf',[(0,t),(0,t),(1,t)])
        for i in range(5): c=top+Vector((.2*math.cos(i*1.26),.2*math.sin(i*1.26),-.22)); box(c,(.2,.2,.24),'w_bush')
    def blob(x,y,z,r,m,seed,sq=.7):
        v=[];f=[];a=14;b=8
        for j in range(b+1):
            for i in range(a):
                th=math.pi*j/b/1.7; ph=2*math.pi*i/a; d=Vector((math.sin(th)*math.cos(ph),math.sin(th)*math.sin(ph),math.cos(th)*sq)); k=r*(1+.35*noise.noise(d*2+Vector((seed,0,0)))); v.append(Vector((x,y,z))+d*k)
        f=[[j*a+i,(j+1)*a+i,(j+1)*a+(i+1)%a,j*a+(i+1)%a] for j in range(b) for i in range(a)]; add(v,f,m)
    for i,x in enumerate(np.arange(4,LEN,12)):
        if i%4!=3: palm(x+random.uniform(-2,2),10.5+random.uniform(0,3),-.25,random.uniform(7,10),i)
    for i,x in enumerate(np.arange(9,LEN,16)): palm(x+random.uniform(-3,3),-21-random.uniform(0,9),0,random.uniform(7,11),50+i)
    for i in range(34): blob(random.uniform(0,LEN),-random.uniform(19,42),-.1,random.uniform(.5,1.7),'w_bush',i)
    for i in range(16): blob(random.uniform(0,LEN),random.uniform(14,20),-1.4,random.uniform(.4,1.5),'w_rock',i+80,.5)
    # sea-side parapet, painted black/yellow, like Indian ghat roads
    for i,x in enumerate(np.arange(.75,LEN,1.5)): box((x,7.15,.22),(1.5,.34,.50),'w_yellow' if i%2 else 'w_black')
    for x in(24,72):                       # lamps
        tube([(x,-19,0),(x,-19,7.6),(x,-18.6,8.2),(x,-16.8,8.4)],.07,'w_steel',8); box((x,-16.5,8.38),(.35,.8,.09),'w_steel'); box((x,-16.5,8.32),(.25,.6,.03),'w_lamp')
    # milestone
    v=[]; pr=[(-.28,0),(.28,0),(.28,.62)]+[(.28*math.cos(a),.62+.28*math.sin(a)) for a in np.linspace(.2,math.pi-.2,9)]+[(-.28,.62)]; n=len(pr)
    for y in(-.11,.11): v+=[(50+a,8.05+y,b) for a,b in pr]
    add(v,[list(range(n)),list(range(n,2*n))[::-1]]+[[i,n+i,n+(i+1)%n,(i+1)%n] for i in range(n)],'w_white')
    # beach shack + two fishing boats
    for sx_ in(-1.6,1.6):
        for sy in(-1.2,1.2): tube([(84+sx_,16.4+sy,-1.3),(84+sx_,16.4+sy,1.5)],.07,'w_wood',6)
    for sg in(-1,1): add([(81.7,16.4,2.7),(86.3,16.4,2.7),(86.3,16.4+sg*2,1.35),(81.7,16.4+sg*2,1.35)],[[0,1,2,3] if sg<0 else [3,2,1,0]],'w_wood')
    for bx,by,m,rz in((34,21,'w_blue',.5),(39.5,22.5,'w_red',.3)):
        v=[];R=Matrix.Rotation(rz,3,'Z')
        for i in range(11):
            t=i/10*2-1; w=.75*(1-abs(t)**2.4); z=.35*abs(t)**2.5
            v+=[R@Vector((t*2.8,y*w,zz+z))+Vector((bx,by,-1.5)) for y,zz in((-1,.75),(-.6,.1),(0,0),(.6,.1),(1,.75))]
        add(v,[[i*5+j,i*5+j+1,i*5+j+6,i*5+j+5] for i in range(10) for j in range(4)],m)
    o=mesh('chunk',V,F,ML,MI,UV); o.data.polygons.foreach_set('use_smooth',[ML[i].name in('w_bush','w_rock','w_trunk') for i in MI]); print('chunk verts',len(V),'faces',len(F))
    # lettering
    bf=bpy.data.fonts.load(os.path.join(HERE,'..','site','fonts','SagarBlock.ttf')); sys.path.insert(0,HERE); import make_font as mf
    objs=[o]
    for b in FLEET['buses']:
        v=[];f=[];x=0
        for ch in b['name'].upper():
            w,cs=mf.contours(ch)
            for c in cs:
                n=len(c); o0=len(v); pts=[((x+p[0])/1000,p[1]/1000) for p in c]; c2=.018
                v+=[(a,-.16,z) for a,z in pts]+[(a,.16,z) for a,z in pts]
                f.append([o0+i for i in range(n)][::-1]); f+= [[o0+i,o0+n+i,o0+n+(i+1)%n,o0+(i+1)%n][::-1] for i in range(n)]
            x+=w+75
        t=mesh('word_'+b['id'],v,f,[newmat('word',(1,1,1),.4)])
        import bmesh; bm=bmesh.new(); bm.from_mesh(t.data); bmesh.ops.triangulate(bm,faces=[q for q in bm.faces if len(q.verts)>4]); bm.normal_update(); bm.to_mesh(t.data); bm.free()
        ww=(x-75)/1000; t.data.transform(Matrix.Translation((-ww/2,0,0))); objs.append(t)
    for q in bpy.data.objects: q.select_set(True)
    os.makedirs(os.path.join(G,'models'),exist_ok=True); bpy.ops.export_scene.gltf(filepath=os.path.join(G,'models','world.glb'),export_format='GLB',use_selection=True,export_yup=True,export_animations=False)
