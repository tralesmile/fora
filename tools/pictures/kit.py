import bpy, math, sys, time
from mathutils import Vector
R=math.radians
def srgb(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in(0,2,4)]
    return [x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
def reset(w=1000,h=1000,samples=110):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
    s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=samples; s.cycles.use_denoising=True; s.cycles.denoiser='OPENIMAGEDENOISE'
    s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=.03; s.cycles.max_bounces=10; s.cycles.transmission_bounces=10; s.cycles.caustics_refractive=False; s.cycles.caustics_reflective=False
    s.render.resolution_x=w; s.render.resolution_y=h; s.render.image_settings.file_format='PNG'
    s.view_settings.view_transform='AgX'; 
    try: s.view_settings.look='AgX - Medium High Contrast'
    except Exception: pass
    wd=bpy.data.worlds.new('w'); s.world=wd; wd.use_nodes=True; n=wd.node_tree.nodes.get('Background') or wd.node_tree.nodes.new('ShaderNodeBackground'); n.inputs[0].default_value=(.86,.92,1,1); n.inputs[1].default_value=.55
    return s
def mat(c,rough=.45,metal=0,trans=0,coat=0,emit=0,ior=1.46,bump=0,scale=200,alpha=1):
    m=bpy.data.materials.new('m'); m.use_nodes=True; nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); i=b.inputs
    i['Base Color'].default_value=srgb(c); i['Roughness'].default_value=rough; i['Metallic'].default_value=metal; i['Transmission Weight'].default_value=trans; i['Coat Weight'].default_value=coat; i['IOR'].default_value=ior
    if emit: i['Emission Color'].default_value=srgb(c); i['Emission Strength'].default_value=emit
    if bump:
        t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=6; bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.01
        nt.links.new(t.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],i['Normal'])
    return m
def wood(a='#b88a58',b='#8f6236',sc=(1.2,14,14)):
    m=mat(a,.42); nt=m.node_tree; bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=sc
    t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=2.2; t.inputs['Detail'].default_value=8; t.inputs['Distortion'].default_value=.6; r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.35; r.color_ramp.elements[1].position=.68
    r.color_ramp.elements[0].color=srgb(b); r.color_ramp.elements[1].color=srgb(a); L=nt.links.new; L(tc.outputs['Object'],mp.inputs[0]); L(mp.outputs[0],t.inputs['Vector']); L(t.outputs[0],r.inputs[0]); L(r.outputs[0],bs.inputs['Base Color']); return m
def fin(o,m,smooth=True):
    if m: o.data.materials.clear(); o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons: p.use_smooth=True
        md=o.modifiers.new('wn','WEIGHTED_NORMAL'); md.keep_sharp=True
    return o
def box(x,y,z,sx,sy,sz,m,bev=.02,rot=(0,0,0),seg=5):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z),rotation=[R(a) for a in rot]); o=bpy.context.object; o.scale=(sx,sy,sz); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=seg; b.limit_method='NONE'
    return fin(o,m)
def cyl(x,y,z,r,h,m,bev=.01,rot=(0,0,0),r2=None,v=96):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=h,location=(x,y,z),rotation=[R(a) for a in rot])
    else: bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r2,depth=h,location=(x,y,z),rotation=[R(a) for a in rot])
    o=bpy.context.object
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=4; b.limit_method='ANGLE'; b.angle_limit=R(40)
    return fin(o,m)
def ball(x,y,z,r,m,sc=(1,1,1),rot=(0,0,0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=r,location=(x,y,z),rotation=[R(a) for a in rot]); o=bpy.context.object; o.scale=sc; return fin(o,m)
def lathe(pts,m,loc=(0,0,0),rot=(0,0,0),n=128,solid=0,flute=None):
    vs=[];fs=[]; k=len(pts)
    for j in range(n):
        a=2*math.pi*j/n
        for (r,z) in pts:
            rr=r*(1+(flute[0]*math.cos(flute[1]*a) if flute and r>.05 else 0)); vs.append((rr*math.cos(a),rr*math.sin(a),z))
    for j in range(n):
        for i in range(k-1): fs.append((j*k+i,((j+1)%n)*k+i,((j+1)%n)*k+i+1,j*k+i+1))
    me=bpy.data.meshes.new('l'); me.from_pydata(vs,[],fs); me.validate(); o=bpy.data.objects.new('l',me); bpy.context.collection.objects.link(o); o.location=loc; o.rotation_euler=[R(a) for a in rot]
    bpy.context.view_layer.objects.active=o
    import bmesh; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    if solid: s=o.modifiers.new('s','SOLIDIFY'); s.thickness=solid; s.offset=0
    for p in me.polygons: p.use_smooth=True
    e=o.modifiers.new('e','EDGE_SPLIT'); e.split_angle=R(42)
    if m: me.materials.append(m)
    return o
def tube(pts,r,m,cyc=False):
    c=bpy.data.curves.new('c','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=8; c.resolution_u=24; s=c.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1)
    for b,p in zip(s.bezier_points,pts): b.co=p; b.handle_left_type=b.handle_right_type='AUTO'
    s.use_cyclic_u=cyc; c.use_fill_caps=True; o=bpy.data.objects.new('c',c); bpy.context.collection.objects.link(o); c.materials.append(m); return o
def group(objs,loc=(0,0,0),rot=(0,0,0),pivot=(0,0,0)):
    e=bpy.data.objects.new('g',None); bpy.context.collection.objects.link(e); e.location=pivot; bpy.context.view_layer.update()
    for o in objs:
        if o.parent is None: o.parent=e; o.matrix_parent_inverse=e.matrix_world.inverted()
    e.location=Vector(pivot)+Vector(loc); e.rotation_euler=[R(a) for a in rot]; return e
def text(t,x,y,z,size,m,rot=(0,0,0)):
    c=bpy.data.curves.new('t','FONT'); c.body=t; c.size=size; c.align_x='CENTER'; c.align_y='CENTER'; o=bpy.data.objects.new('t',c); bpy.context.collection.objects.link(o); o.location=(x,y,z); o.rotation_euler=[R(a) for a in rot]; c.materials.append(m); return o
def area(loc,target,size,power,col=(1,1,1),sy=None):
    l=bpy.data.lights.new('a','AREA'); l.size=size; l.energy=power; l.color=col
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=bpy.data.objects.new('a',l); bpy.context.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def cam(loc,target,lens=70,f=0):
    c=bpy.data.cameras.new('c'); c.lens=lens; o=bpy.data.objects.new('c',c); bpy.context.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); bpy.context.scene.camera=o
    if f: c.dof.use_dof=True; c.dof.focus_distance=(Vector(target)-Vector(loc)).length; c.dof.aperture_fstop=f
    return o
def sweep(col,back=4.5):
    m=mat(col,.85); pts=[]; r=1.6
    ys=[(-9,0),(back-r,0)]+[(back-r+r*math.sin(R(a)),r-r*math.cos(R(a))) for a in range(6,90,6)]+[(back,r),(back,12)]
    vs=[(x,y,z) for y,z in ys for x in(-14,14)]; fs=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(ys)-1)]
    me=bpy.data.meshes.new('s'); me.from_pydata(vs,[],fs); o=bpy.data.objects.new('s',me); bpy.context.collection.objects.link(o); me.materials.append(m)
    for p in me.polygons: p.use_smooth=True
def studio(col,target=(0,0,.7),dist=8.2,az=-28,el=22,lens=78):
    sweep(col); area((-5,-3.2,6.2),(0,0,.6),3.2,620,(1,.965,.91)); area((5.5,-3,3.6),(0,0,.8),4,130,(.88,.94,1)); area((1.5,3.4,5.5),(0,0,.8),2,150)
    a,e=R(az),R(el); t=Vector(target); cam(t+Vector((dist*math.sin(a)*math.cos(e),-dist*math.cos(a)*math.cos(e),dist*math.sin(e))),target,lens)
def shoot(name):
    s=bpy.context.scene; s.render.filepath=f'/home/claude/render/{name}.png'; t=time.time(); sys.stdout.flush(); bpy.ops.render.render(write_still=True); print(name,round(time.time()-t),'s',flush=True)
