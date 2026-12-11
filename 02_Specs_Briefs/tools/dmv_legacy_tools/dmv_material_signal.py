"""Read-only material socket visualization for independent QA. Never saves a blend."""
from pathlib import Path
import bpy,sys,argparse,json,hashlib,os
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'.runtime/facefit'))
from subset_studio import configure
p=argparse.ArgumentParser();p.add_argument('--scene',required=True);p.add_argument('--out',required=True);p.add_argument('--node',required=True);p.add_argument('--socket',required=True);p.add_argument('--material',default='DMV_Source1_Face_With_UV_Neck_Bridge_v705');a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(a.scene).resolve();out=Path(a.out).resolve();assert out.is_relative_to(ROOT/'.runtime/dmv_oci_review');assert not out.exists();before=hashlib.sha256(source.read_bytes()).hexdigest();bpy.ops.wm.open_mainfile(filepath=str(source));target=bpy.data.materials[a.material];field=target.node_tree.nodes[a.node].outputs[a.socket];image_info={}
for name in ['origin_1_normalized.png.001','origin_1_features.png.001']:
 im=bpy.data.images.get(name)
 if im:image_info[name]=dict(colorspace=im.colorspace_settings.name,packed_sha256=hashlib.sha256(bytes(im.packed_file.data)).hexdigest() if im.packed_file else None)
for mat in list(bpy.data.materials):
 mat.use_nodes=True;nt=mat.node_tree
 for output in [n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output]:
  for link in list(output.inputs['Surface'].links):nt.links.remove(link)
  em=nt.nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=(0,0,0,1)
  if mat==target:nt.links.new(field,em.inputs['Color'])
  nt.links.new(em.outputs['Emission'],output.inputs['Surface'])
for ob in list(bpy.context.scene.objects):
 if ob.type in ['CAMERA','LIGHT']:bpy.data.objects.remove(ob,do_unlink=True)
 elif ob.type in ['CURVES','CURVE'] or (ob.type=='MESH' and ob.name!='Body'):ob.hide_render=True
s=configure(target_z=1.51,scale=.34,width=320,height=426,samples=1);s.render.film_transparent=False;s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1;s.cycles.use_denoising=False;s.cycles.samples=1;s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=int(os.environ.get('DMV_JOB_THREADS','4'));s.render.use_persistent_data=False;s.render.image_settings.file_format='PNG';s.render.filepath=str(out);bpy.context.view_layer.material_override=None;bpy.ops.render.render(write_still=True);assert hashlib.sha256(source.read_bytes()).hexdigest()==before;out.with_suffix('.json').write_text(json.dumps(dict(source_sha256=before,source_unchanged=True,field=dict(material=a.material,node=a.node,socket=a.socket),packed_images=image_info,image_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),scope='Actual socket as emission only, no lighting/BSDF or visible hair. Qualitative shader diagnosis, not final model appearance.'),indent=2),encoding='utf8');print('MATERIAL_SIGNAL_OK',flush=True)
