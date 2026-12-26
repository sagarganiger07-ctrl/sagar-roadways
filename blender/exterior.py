"""Adds baked contact shading to the outside of a finished bus: opens <id>.blend, bakes ambient occlusion
into vertex colours on body, details and wheel, then writes the .glb again.  usage: exterior.py <id>"""
import bpy, os, sys, math
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); bid=sys.argv[1]
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE,bid+'.blend')); SC=bpy.context.scene; O={n:bpy.data.objects[n] for n in('shell','details','wheel','cabin')}
from wheelmarks import mark; mark(O['wheel'])
SC.render.engine='CYCLES'; pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='OPTIX'; pr.get_devices()
for d in pr.devices: d.use=d.type=='OPTIX'
SC.cycles.device='GPU'; SC.cycles.samples=160
SC.world.light_settings.distance=2.2
O['cabin'].hide_render=True
bpy.ops.mesh.primitive_plane_add(size=60); g=bpy.context.object
b=SC.render.bake; b.target='VERTEX_COLORS'
for n in('shell','details','wheel'):
    for q,o in O.items():
        if q!='cabin': o.hide_render=(q=='wheel')!=(n=='wheel')
    g.hide_render=n=='wheel'; o=O[n]; o.hide_render=False; me=o.data
    for a in list(me.color_attributes): me.color_attributes.remove(a)
    at=me.color_attributes.new('ao','FLOAT_COLOR','POINT'); me.color_attributes.active_color=at
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
    bpy.ops.object.bake(type='AO'); a=np.zeros(len(me.vertices)*4,'f'); at.data.foreach_get('color',a); a=a.reshape(-1,4); print(n,'ao pct',np.percentile(a[:,0],[5,25,50,75,95]).round(2))
    a[:,3]=1; at.data.foreach_set('color',a.ravel()); me.update()
bpy.data.objects.remove(g)
for o in bpy.data.objects: o.hide_render=False; o.select_set(o in O.values())
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE,'..','godot','models',bid+'.glb'),export_format='GLB',use_selection=True,export_yup=True,export_apply=True,export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_animations=False)
