"""Run inside Blender 4.x/5.x; saves a NEW reference scene, not a finished character.
WARNING: clears current scene. Use a new Blender file or --factory-startup.
"""
import bpy, json, math, os
from pathlib import Path
from mathutils import Vector, Quaternion
# Text Editor Run Script or command-line --python; script must be on disk.
script = globals().get('__file__')
if not script or not Path(script).is_file():
    t = getattr(getattr(bpy.context,'space_data',None),'text',None)
    script = bpy.path.abspath(t.filepath) if t and t.filepath else ''
if not script or not Path(script).is_file():
    raise RuntimeError('Open the external script file from 04_blender; do not paste into an unsaved text block.')
ROOT = Path(script).resolve().parent.parent
G=ROOT/'03_geometry'; V=ROOT/'02_reference_views'
manifest=json.loads((G/'00_manifest.json').read_text(encoding='utf-8'))
rings=json.loads((G/'01_cross_sections.json').read_text(encoding='utf-8'))['rings']
rig=json.loads((G/'04_joint_coordinates.json').read_text(encoding='utf-8'))
# Dataset X is subject-right; reflect X for Blender right-handed coordinates (+X subject-left).
def xyz(p): return (-p[0]/100,p[1]/100,p[2]/100)
if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene; scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=1; scene.unit_settings.length_unit='CENTIMETERS'
for k,v in manifest['locked'].items(): scene['DMV_'+k]=v
scene['DMV_status']='Reference scaffold only. No final character mesh, binding, UV or textures.'
def collection(name):
    c=bpy.data.collections.new(name);scene.collection.children.link(c);return c
refs=collection('01 Source image planes'); guides=collection('02 Cross section guides H'); skeleton=collection('03 Draft skeleton H'); measures=collection('04 Height guide'); proxies=collection('05 Optional open loft proxies H')
def mat(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);return m
orange=mat('Locked target circumference',(1,.32,.07)); blue=mat('Hypothesis guide',(.05,.55,.8)); grey=mat('Open surface proxy',(.38,.43,.49))
scale=manifest['calibration']['cm_per_pixel']/100
# Image planes are calibrated to approximate crop crown/ground only, not true camera calibration.
for name,angle,local_origin,base in [('front',0,140,(0,.33)),('right',-90,100,(.33,0)),('back',180,135,(0,-.33))]:
    image=bpy.data.images.load(str(V/(name+'.png')),check_existing=True); image.pack()
    o=bpy.data.objects.new('REF_'+name,None); refs.objects.link(o);o.empty_display_type='IMAGE';o.data=image
    w,h=image.size; o.empty_display_size=max(w,h)*scale
    o.empty_image_offset=(-.5,-.5);o.rotation_euler=(math.pi/2,0,math.radians(angle)); dx=(w/2-local_origin)*scale
    o.location=(base[0]+dx*math.cos(math.radians(angle)),base[1]+dx*math.sin(math.radians(angle)),(790-h/2)*scale)
    o.color=(1,1,1,.55);o.use_empty_image_alpha=True;o.empty_image_depth='BACK';o.show_empty_image_perspective=False;o.show_empty_image_orthographic=True
    if hasattr(o,'show_empty_image_only_axis_aligned'):o.show_empty_image_only_axis_aligned=True
    o['status']='E: approximate scaled reference, not orthographic verified'
# Closed polyline mesh guides. Exact same vertices as validated data.
for r in rings:
    p=[xyz(x) for x in r['points_xyz_cm']]; n=len(p);me=bpy.data.meshes.new(r['id']+'_ring');me.from_pydata(p,[(i,(i+1)%n) for i in range(n)],[]);me.update()
    o=bpy.data.objects.new(r['id'],me);guides.objects.link(o);o.show_in_front=True;o.color=(1,.32,.07,1) if r['target_status']=='L' else (.05,.55,.8,1);me.materials.append(orange if r['target_status']=='L' else blue);o['status']='H';o['circumference_cm']=r['circumference_cm']
    if r['target_circumference_cm'] is not None:o['target_circumference_cm']=r['target_circumference_cm']
# Optional ring lofts: separate, OPEN, disconnected approximations. Hidden initially.
for name,group in [('torso',[r for r in rings if '.' not in r['id']]),('leg_R',[r for r in rings if r['id'].endswith('.R')]),('leg_L',[r for r in rings if r['id'].endswith('.L')])]:
    group=sorted(group,key=lambda r:r['z_cm']);n=len(group[0]['points_xyz_cm']); verts=[xyz(p) for r in group for p in r['points_xyz_cm']]; faces=[]
    for k in range(len(group)-1):
        for i in range(n):
            j=(i+1)%n;faces.append((k*n+i,(k+1)*n+i,(k+1)*n+j,k*n+j))
    me=bpy.data.meshes.new(name+'_open_loft');me.from_pydata(verts,[],faces);me.update();me.materials.append(grey);o=bpy.data.objects.new('PROXY_'+name,me);proxies.objects.link(o);o['status']='H: open disconnected loft, not production mesh';o.hide_set(True);o.hide_render=True
# Draft armature, no skin binding and no animation controls.
a=bpy.data.armatures.new('DMV_draft_armature');ob=bpy.data.objects.new('DMV_draft_armature',a);skeleton.objects.link(ob);ob.show_in_front=True;a.display_type='OCTAHEDRAL';bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for b in rig['bones']:
    eb=a.edit_bones.new(b['id']);eb.head=xyz(rig['joints_xyz_cm'][b['head_joint']]);eb.tail=xyz(rig['joints_xyz_cm'][b['tail_joint']]);
    if b['parent']:eb.parent=a.edit_bones[b['parent']]
bpy.ops.object.mode_set(mode='OBJECT');ob.select_set(False)
# Height guide only, 0 to 1.65m.
me=bpy.data.meshes.new('height_165cm');me.from_pydata([(-.36,0,0),(-.36,0,1.65),(-.39,0,0),(-.33,0,0),(-.39,0,1.65),(-.33,0,1.65)],[(0,1),(2,3),(4,5)],[]);me.update();o=bpy.data.objects.new('LOCKED_HEIGHT_165cm',me);measures.objects.link(o);o.show_in_front=True
# Open in front orthographic view if an interactive viewport is present.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.region_3d.view_rotation=Quaternion((1,0,0),math.pi/2);sp.region_3d.view_perspective='ORTHO';sp.region_3d.view_location=Vector((0,0,.825));sp.region_3d.view_distance=2.4;sp.shading.color_type='OBJECT'
output=ROOT/'04_blender'/'DMV_REFERENCE_SCAFFOLD.blend';bpy.ops.wm.save_as_mainfile(filepath=str(output));print('Saved',output)
