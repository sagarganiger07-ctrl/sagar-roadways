"""Raised white tyre lettering, an air valve and one yellow nut pointer: they make a turning wheel easy to see."""
import bpy, math, os
from mathutils import Matrix, Vector
FONT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','site','fonts','SagarBlock.ttf')
def mark(wheel):
    font=bpy.data.fonts.load(FONT); made=[]
    def mt(n,c,r,m=0):
        a=bpy.data.materials.get(n) or bpy.data.materials.new(n); a.use_nodes=True; p=next(q for q in a.node_tree.nodes if q.type=='BSDF_PRINCIPLED'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Roughness'].default_value=r; p.inputs['Metallic'].default_value=m; return a
    white,yellow,steel=mt('tyre_letter',(.72,.71,.67),.75),mt('nut_pointer',(.85,.55,.03),.5),mt('valve',(.7,.7,.72),.3,1)
    def place(o,r,a,y,mat_):
        # seen from outside: right is -x, up is z; a is counted clockwise from the top
        up=Vector((-math.sin(a),0,math.cos(a))); right=Vector((-math.cos(a),0,-math.sin(a))); out=Vector((0,1,0)); tilt=Matrix.Rotation(-.21,3,right)
        up=tilt@up; out=right.cross(up); m=Matrix((right,up,out)).transposed().to_4x4(); m.translation=Vector((-math.sin(a)*r,y,math.cos(a)*r)); o.data.transform(m); o.data.materials.clear(); o.data.materials.append(mat_); made.append(o)
    for word,mid in(('SAGAR',0),('ROADWAYS',math.pi)):
        step=.215
        for i,ch in enumerate(word):
            cu=bpy.data.curves.new('t','FONT'); cu.body=ch; cu.font=font; cu.size=.088; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.resolution_u=2; t=bpy.data.objects.new('t',cu); bpy.context.scene.collection.objects.link(t); bpy.context.view_layer.update()
            me=bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); o=bpy.data.objects.new('l',me); bpy.context.scene.collection.objects.link(o); place(o,.455,mid+(i-(len(word)-1)/2)*step,.1475,white)
    def box(sx,sy,sz,r,a,y,m_):
        v=[(x*sx/2,q*sy/2,z*sz/2) for x in(-1,1) for q in(-1,1) for z in(-1,1)]; me=bpy.data.meshes.new('b'); me.from_pydata(v,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); o=bpy.data.objects.new('b',me); bpy.context.scene.collection.objects.link(o); place(o,r,a,y,m_)
    box(.018,.075,.018,.272,1.2,.125,steel); box(.05,.075,.012,.19,-.7,.112,yellow)
    bpy.ops.object.select_all(action='DESELECT')
    for o in made: o.select_set(True)
    wheel.hide_set(False); wheel.select_set(True); bpy.context.view_layer.objects.active=wheel; bpy.ops.object.join()
