"""Ray-traces the real bus side-on for the loading screen, with 24 wheel positions. usage: loading.py <id>
Writes loading/bus.png (body) and loading/w0..23.png (same frame, wheels turned 15 degrees each)."""
import bpy, os, sys, math, json
from mathutils import Vector
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,'..'); TEX=os.path.join(ROOT,'godot','tex'); bid=sys.argv[1]; OUT=os.path.join(HERE,'loading'); os.makedirs(OUT,exist_ok=True)
FAST='--fast' in sys.argv
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE,bid+'.blend')); SC=bpy.context.scene; I=json.load(open(os.path.join(ROOT,'godot','models',bid+'.json')))
keep={n:bpy.data.objects[n] for n in('shell','details','wheel','cabin')}
for o in list(bpy.data.objects):
    if o not in keep.values(): bpy.data.objects.remove(o)
from wheelmarks import mark; mark(keep['wheel'])
def nodes(m): m.use_nodes=True; return m.node_tree,next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
glow=dict(headlight=14,drl=16,tail=5,amber=6,led=5)
for m in bpy.data.materials:
    if not any(m.name in {s.material.name for s in o.material_slots if s.material} for o in keep.values()): continue
    nt,p=nodes(m)
    if m.name=='livery':
        i=nt.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(os.path.join(TEX,f'livery_{bid}.png')); nt.links.new(i.outputs[0],p.inputs['Base Color']); p.inputs['Metallic'].default_value=0; p.inputs['Roughness'].default_value=.35; p.inputs['Coat Weight'].default_value=1; p.inputs['Coat Roughness'].default_value=.03
    elif m.name in('glass','windshield'):
        g=nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.01; t=nt.nodes.new('ShaderNodeBsdfTransparent'); k=.30 if m.name=='glass' else .6; t.inputs[0].default_value=(k,k*1.02,k*1.02,1); f=nt.nodes.new('ShaderNodeFresnel'); f.inputs[0].default_value=1.9; x=nt.nodes.new('ShaderNodeMixShader'); o=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
        nt.links.new(f.outputs[0],x.inputs[0]); nt.links.new(t.outputs[0],x.inputs[1]); nt.links.new(g.outputs[0],x.inputs[2]); nt.links.new(x.outputs[0],o.inputs[0])
    if m.name in glow: p.inputs['Emission Color'].default_value=p.inputs['Base Color'].default_value; p.inputs['Emission Strength'].default_value=glow[m.name]
wh=[]
for x in [I['front_axle']]+I['rear_axles']:
    for s in(-1,1):
        o=bpy.data.objects.new('w',keep['wheel'].data); o.location=(x,s*I['wheel_y'],I['wheel_r']); o.rotation_euler=(0,0,0 if s>0 else math.pi); SC.collection.objects.link(o); wh.append((o,s))
keep['wheel'].hide_render=True
bpy.ops.mesh.primitive_plane_add(size=400); g=bpy.context.object; g.is_shadow_catcher=True
w=bpy.data.worlds.new('sky'); SC.world=w; w.use_nodes=True; n=w.node_tree; e=n.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(os.path.join(TEX,'sky.jpg')); b=next(q for q in n.nodes if q.type=='BACKGROUND'); n.links.new(e.outputs[0],b.inputs[0]); b.inputs[1].default_value=1.25
sd=Vector((-.38,.92,.30)); sun=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); sun.data.energy=5; sun.data.color=(1,.70,.44); sun.data.angle=.03; sun.data.use_shadow=False; sun.rotation_euler=(-sd).to_track_quat('-Z','Y').to_euler(); SC.collection.objects.link(sun)
fl=bpy.data.objects.new('f',bpy.data.lights.new('f','AREA')); fl.data.energy=900; fl.data.size=16; fl.data.color=(.85,.9,1); fl.location=(4,-17,8); fl.rotation_euler=(Vector((0,0,1.5))-fl.location).to_track_quat('-Z','Y').to_euler(); SC.collection.objects.link(fl)
RX,RY=1920,1344; cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); SC.collection.objects.link(cam); SC.camera=cam; cam.location=(0,-15,1.6); cam.rotation_euler=(math.pi/2,0,0); cam.data.sensor_fit='VERTICAL'; cam.data.angle=2*math.atan(9.1/15); cam.data.clip_start=.05
R=SC.render; R.resolution_x=RX; R.resolution_y=RY; R.film_transparent=True; R.image_settings.file_format='PNG'; R.image_settings.color_mode='RGBA'; SC.view_settings.view_transform='Standard'; SC.view_settings.look='None'
R.engine='CYCLES'; pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='OPTIX'; pr.get_devices()
for d in pr.devices: d.use=d.type=='OPTIX'
C=SC.cycles; C.device='GPU'; C.samples=32 if FAST else 200; C.use_denoising=True
R.filepath=os.path.join(OUT,'bus.png'); bpy.ops.render.render(write_still=True)
# only the strip that holds the wheels
R.use_border=True; R.use_crop_to_border=False; px=lambda z:.5+(z-1.6)/13.7/ (9.1/15*2)
R.border_min_x=.2; R.border_max_x=.8; R.border_min_y=px(-.1); R.border_max_y=px(1.25); C.samples=16 if FAST else 96
from bpy_extras.object_utils import world_to_camera_view as wc
V=lambda v:tuple(wc(SC,cam,Vector(v)))[:2]
bpy.context.view_layer.update(); json.dump(dict(size=[RX,RY],wheels=[V((x,-I['wheel_y']-.12,I['wheel_r'])) for x in [I['front_axle']]+I['rear_axles']],r=.62/(15-1.2)/(9.1/15*2),nose=V((I['length']/2,-1.2,.4)),tail=V((-I['length']/2,-1.2,.4))),open(os.path.join(OUT,'info.json'),'w'))
for k in range(24):
    for o,s in wh: o.rotation_euler=(0,math.radians(15*k*s),0 if s>0 else math.pi)
    R.filepath=os.path.join(OUT,f'w{k}.png'); bpy.ops.render.render(write_still=True)
