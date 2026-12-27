"""Blender（bpy）写实渲染工具箱。安装：pip install bpy（约 430 MB，需要匹配的 Python 版本）。
场景脚本写法：from scene import *；reset() → 建模 → 打光 → cam() → render('名称')
命令行：python 场景.py              低清草稿（614×409，32 采样）
        python 场景.py --final      正式图（1536×1024，64 采样）
        python 场景.py --out 目录   输出位置，默认 ./out
注意：不要在场景脚本里把 Q、SPP 当变量名。大量细杆用 rods()，不要逐根用 rod()，后者很慢。"""
import bpy,math,random,sys,os,argparse,time,numpy as np
from mathutils import Vector
def srgb(h):
    h=h.lstrip('#');h=h if len(h)==6 else ''.join(q*2 for q in h);c=[int(h[i:i+2],16)/255 for i in(0,2,4)]
    return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)+(1,)
def reset(bg='#101216',st=.3):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True
    b=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    b.inputs[0].default_value=srgb(bg);b.inputs[1].default_value=st
    return s
def mat(name,col='#888888',**k):
    m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=srgb(col)
    M=dict(rough='Roughness',metal='Metallic',trans='Transmission Weight',ior='IOR',alpha='Alpha',coat='Coat Weight',sss='Subsurface Weight',emit='Emission Strength',film='Thin Film Thickness',filmior='Thin Film IOR',sheen='Sheen Weight')
    for a,v in k.items():
        if a=='emitcol':p.inputs['Emission Color'].default_value=srgb(v)
        elif a in M:p.inputs[M[a]].default_value=v
    return m
def noise(m,scale=5,c1='#000000',c2='#ffffff',bump=0,detail=8,coord='Object',stretch=(1,1,1),lo=.3,hi=.7,bscale=None,dist=0):
    t=m.node_tree;n=t.nodes;l=t.links;p=n['Principled BSDF']
    tc=n.new('ShaderNodeTexCoord');mp=n.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=stretch
    l.new(tc.outputs[coord],mp.inputs[0]);x=n.new('ShaderNodeTexNoise');x.inputs['Scale'].default_value=scale;x.inputs['Detail'].default_value=detail;x.inputs['Distortion'].default_value=dist
    l.new(mp.outputs[0],x.inputs['Vector']);r=n.new('ShaderNodeValToRGB');e=r.color_ramp.elements
    e[0].position=lo;e[1].position=hi;e[0].color=srgb(c1);e[1].color=srgb(c2);l.new(x.outputs[0],r.inputs[0]);l.new(r.outputs[0],p.inputs['Base Color'])
    if bump:
        y=x
        if bscale:
            y=n.new('ShaderNodeTexNoise');y.inputs['Scale'].default_value=bscale;y.inputs['Detail'].default_value=8;l.new(mp.outputs[0],y.inputs['Vector'])
        b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=bump;b.inputs['Distance'].default_value=.05;l.new(y.outputs[0],b.inputs['Height']);l.new(b.outputs[0],p.inputs['Normal'])
    return m
def smooth(o):
    for f in o.data.polygons:f.use_smooth=True
    return o
def sphere(p,r,m,seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,radius=r,location=p);o=bpy.context.object
    if m:o.data.materials.append(m)
    return smooth(o)
def inst(o,p,rot=(0,0,0),s=1):
    c=o.copy();c.location=p;c.rotation_euler=rot;c.scale=(s,s,s) if not hasattr(s,'__len__') else s;bpy.context.collection.objects.link(c);return c
def box(p,s,m,bev=0,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p,rotation=rot);o=bpy.context.object;o.scale=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
    if bev:
        b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=4
    return o
def cyl(p,r,h,m,rot=(0,0,0),v=64,r2=None):
    if r2 is None:bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=h,vertices=v,location=p,rotation=rot)
    else:bpy.ops.mesh.primitive_cone_add(radius1=r,radius2=r2,depth=h,vertices=v,location=p,rotation=rot)
    o=bpy.context.object;o.data.materials.append(m);return o
def rod(a,b,r,m,v=12):
    a,b=Vector(a),Vector(b);d=b-a;o=cyl((a+b)/2,r,d.length,m,v=v);o.rotation_mode='QUATERNION';o.rotation_quaternion=d.to_track_quat('Z','Y');return smooth(o)
def curve(pts,r,m,radii=None,cyc=False):
    c=bpy.data.curves.new('c','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=4;s=c.splines.new('POLY');s.points.add(len(pts)-1)
    for i,p in enumerate(pts):
        s.points[i].co=(*p,1)
        if radii is not None:s.points[i].radius=radii[i]
    s.use_cyclic_u=cyc;o=bpy.data.objects.new('c',c);bpy.context.collection.objects.link(o);c.materials.append(m);c.use_fill_caps=True
    for sp in c.splines:sp.use_smooth=True
    return o
def mesh(v,f,m=None,name='m'):
    d=bpy.data.meshes.new(name);d.from_pydata([tuple(map(float,x)) for x in v],[],[tuple(map(int,x)) for x in f]);d.update();o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o)
    if m:d.materials.append(m)
    return o
def rods(L,r,m,res=2):
    c=bpy.data.curves.new('r','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=res
    for a,b in L:
        q=c.splines.new('POLY');q.points.add(1);q.points[0].co=(*map(float,a),1);q.points[1].co=(*map(float,b),1)
    o=bpy.data.objects.new('r',c);bpy.context.collection.objects.link(o);c.materials.append(m);return o
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
def area(p,t,e,size=2,col='#ffffff'):
    d=bpy.data.lights.new('a','AREA');d.energy=e;d.size=size;d.color=srgb(col)[:3];o=bpy.data.objects.new('a',d);bpy.context.collection.objects.link(o);o.location=p;aim(o,t);return o
def spot(p,t,e,ang,blend=.2,col='#ffffff',size=.05):
    d=bpy.data.lights.new('s','SPOT');d.energy=e;d.spot_size=math.radians(ang);d.spot_blend=blend;d.shadow_soft_size=size;d.color=srgb(col)[:3];o=bpy.data.objects.new('s',d);bpy.context.collection.objects.link(o);o.location=p;aim(o,t);return o
def cam(p,t,lens=60,fstop=None,focus=None):
    c=bpy.data.cameras.new('c');c.lens=lens;o=bpy.data.objects.new('c',c);bpy.context.collection.objects.link(o);o.location=p;aim(o,t);bpy.context.scene.camera=o
    if fstop:c.dof.use_dof=True;c.dof.aperture_fstop=fstop;c.dof.focus_distance=(Vector(focus or t)-Vector(p)).length
    return o
def render(name,exp=0,look='AgX - Medium High Contrast',caustic=False,bounces=14):
    s=bpy.context.scene;s.render.engine='CYCLES';c=s.cycles;c.device='CPU';c.samples=SPP;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.max_bounces=bounces;c.transmission_bounces=bounces;c.transparent_max_bounces=24;c.adaptive_threshold=.02
    c.caustics_refractive=caustic;c.caustics_reflective=False;c.sample_clamp_indirect=6;c.blur_glossy=.5
    s.render.resolution_x,s.render.resolution_y=ARGS.size;s.render.resolution_percentage=int(100*Q);s.view_settings.exposure=exp;s.view_settings.look=look
    os.makedirs(ARGS.out,exist_ok=True);s.render.image_settings.file_format='PNG';s.render.filepath=os.path.join(os.path.abspath(ARGS.out),name+'.png')
    t=time.time();bpy.ops.render.render(write_still=True);print('RENDERED',s.render.filepath,round(time.time()-t),'s',flush=True)
_p=argparse.ArgumentParser();_p.add_argument('--final',action='store_true');_p.add_argument('--out',default='out');_p.add_argument('--size',type=int,nargs=2,default=(1536,1024));_p.add_argument('--samples',type=int)
ARGS=_p.parse_args();Q=1.0 if ARGS.final else .4;SPP=ARGS.samples or (64 if ARGS.final else 32)
