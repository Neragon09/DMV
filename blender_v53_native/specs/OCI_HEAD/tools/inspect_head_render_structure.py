from pathlib import Path
import bpy,json,hashlib
ROOT=Path(__file__).resolve().parents[4];source=ROOT/'.runtime/dmv_oci_head/head_origin1_projection_1/candidate.blend';bpy.ops.wm.open_mainfile(filepath=str(source));eligible={}
def layer(lc,parent=True):
 active=parent and not lc.exclude and not lc.collection.hide_render
 for ob in lc.collection.objects:eligible[ob.name]=eligible.get(ob.name,False) or active
 for child in lc.children:layer(child,active)
layer(bpy.context.view_layer.layer_collection);rows=[]
for name in ['Body','DMV_CSG_Head_v289','Eyes_v288','DMV_Origin_Aligned_Lashes_v658']:
 ob=bpy.data.objects[name];materials=[]
 for slot in ob.material_slots:
  mat=slot.material
  if not mat:continue
  output=next((q for q in mat.node_tree.nodes if q.type=='OUTPUT_MATERIAL' and q.is_active_output),None) if mat.node_tree else None
  materials.append(dict(name=mat.name,surface_from=output.inputs['Surface'].links[0].from_node.name if output and output.inputs['Surface'].links else None,transparency_nodes=[q.name for q in mat.node_tree.nodes if q.bl_idname in ['ShaderNodeBsdfTransparent','ShaderNodeHoldout','ShaderNodeMixShader']] if mat.node_tree else []))
 rows.append(dict(name=name,hide_render=ob.hide_render,visible_camera=getattr(ob,'visible_camera',None),visible_shadow=getattr(ob,'visible_shadow',None),render_collection_eligible=eligible.get(name,False),raw_vertices=len(ob.data.vertices),raw_polygons=len(ob.data.polygons),modifiers=[dict(name=m.name,type=m.type,show_render=m.show_render,object=getattr(getattr(m,'object',None),'name',None),node_group=m.node_group.name if m.type=='NODES' and m.node_group else None) for m in ob.modifiers],materials=materials))
out=ROOT/'.runtime/dmv_oci_head/jaw_curvature_fair_1/render_structure.json';out.write_text(json.dumps(dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest().upper(),objects=rows),indent=2));print('RENDER_STRUCTURE_READY',flush=True)
