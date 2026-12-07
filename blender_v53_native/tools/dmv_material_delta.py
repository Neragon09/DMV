"""Read-only material delta and native Curves preservation. Reuses tested serializer."""
from pathlib import Path
import ast,argparse,bpy,hashlib,json,numpy as np,sys
ROOT=Path(__file__).resolve().parents[4]
p=argparse.ArgumentParser();p.add_argument('--before',required=True);p.add_argument('--after',required=True);p.add_argument('--expected',required=True);p.add_argument('--out',required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
resolve=lambda x:(ROOT/x).resolve()
old,new,out,expected=map(resolve,[a.before,a.after,a.out,a.expected]);assert out.is_relative_to(ROOT/'.runtime/dmv_oci_review') and not out.exists();spec=json.loads(expected.read_text());target=spec['material']
serializer=ROOT/'.runtime/dmv_oci_review/HEAD002_MATERIAL_002/inspect_material_diff.py'
namespace=dict(bpy=bpy,Path=Path,json=json,hashlib=hashlib)
module=ast.parse(serializer.read_text());exec(compile(ast.Module(body=[n for n in module.body if isinstance(n,ast.FunctionDef) and n.name in {'value','tree','snapshot'}],type_ignores=[]),str(serializer),'exec'),namespace)
value,tree=namespace['value'],namespace['tree']
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1<<20),b''):h.update(block)
 return h.hexdigest()
def array_hash(data,field,size,dtype):
 v=np.empty(len(data)*size,dtype=dtype);data.foreach_get(field,v);return hashlib.sha256(v.tobytes()).hexdigest()

def group_delta_errors(before,after,spec):
 errors=[];a,b=before['node_groups'],after['node_groups'];rule=spec.get('node_group_delta')
 if rule is None:
  return [] if a==b and before.get('node_group_interfaces')==after.get('node_group_interfaces') else ['unchanged_groups_differ']
 added=sorted(set(b)-set(a));removed=sorted(set(a)-set(b))
 if added!=sorted(rule['added']):errors.append('unexpected_added_groups')
 if removed!=sorted(rule['removed']):errors.append('unexpected_removed_groups')
 for name in set(a)&set(b):
  if a[name]!=b[name] or before['node_group_interfaces'][name]!=after['node_group_interfaces'][name]:errors.append('existing_group_changed:'+name)
 for name,wanted in rule['added'].items():
  actual=b.get(name,{})
  if set(actual.get('nodes',{}))!=set(wanted['nodes']):errors.append('new_group_nodes:'+name)
  for node_name,node_rule in wanted['nodes'].items():
   node=actual.get('nodes',{}).get(node_name,{})
   if node.get('type')!=node_rule['type']:errors.append('new_group_node_type:'+node_name)
   for key,value in node_rule.get('props',{}).items():
    if node.get('props',{}).get(key)!=value:errors.append('new_group_node_prop:'+node_name+':'+key)
   for key,value in node_rule.get('defaults',{}).items():
    found=[q['default'] for q in node.get('inputs',[]) if q['identifier']==key]
    if found!=[value]:errors.append('new_group_node_default:'+node_name+':'+key)
  if sorted(map(tuple,after['node_group_named_links'].get(name,[])))!=sorted(map(tuple,wanted['named_links'])):errors.append('new_group_links:'+name)
  if sorted(map(tuple,after['node_group_interfaces'].get(name,[])))!=sorted(map(tuple,wanted['interface'])):errors.append('new_group_interface:'+name)
 return errors

def snapshot(path):
 result=namespace['snapshot'](path);curves={};unsupported=[]
 fields={'FLOAT':('value',1,np.float32),'INT':('value',1,np.int32),'BOOLEAN':('value',1,np.bool_),'FLOAT_VECTOR':('vector',3,np.float32),'FLOAT2':('vector',2,np.float32),'FLOAT_COLOR':('color',4,np.float32),'BYTE_COLOR':('color',4,np.float32),'QUATERNION':('value',4,np.float32)}
 for ob in bpy.data.objects:
  if ob.type!='CURVES':continue
  attrs={}
  for att in ob.data.attributes:
   if att.data_type not in fields:unsupported.append(ob.name+':'+att.name+':'+att.data_type);continue
   field,size,dtype=fields[att.data_type];attrs[att.name]=dict(domain=att.domain,type=att.data_type,length=len(att.data),sha256=array_hash(att.data,field,size,dtype))
  mods=[]
  for mod in ob.modifiers:
   props={}
   for prop in mod.bl_rna.properties:
    if prop.identifier=='rna_type' or prop.type=='COLLECTION':continue
    props[prop.identifier]=value(getattr(mod,prop.identifier))
   mods.append(props)
  curves[ob.name]=dict(matrix_world=value(ob.matrix_world),hide_render=ob.hide_render,attributes=attrs,curve_first=array_hash(ob.data.curves,'first_point_index',1,np.int32),curve_lengths=array_hash(ob.data.curves,'points_length',1,np.int32),materials=[m.name if m else None for m in ob.data.materials],modifiers=mods)
 result.update(curves=curves,unsupported_curve_attributes=unsupported,node_groups={g.name:tree(g) for g in bpy.data.node_groups},node_group_interfaces={g.name:[[i.name,i.in_out,i.socket_type] for i in g.interface.items_tree if i.item_type=='SOCKET'] for g in bpy.data.node_groups},node_group_named_links={g.name:sorted((l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in g.links) for g in bpy.data.node_groups});return result
pins={str(p.relative_to(ROOT)):sha(p) for p in [old,new]};b,c=snapshot(old),snapshot(new);tb,tc=b['materials'][target]['tree'],c['materials'][target]['tree'];lb,lc=set(map(tuple,tb['links'])),set(map(tuple,tc['links']));added=sorted(set(tc['nodes'])-set(tb['nodes']));removed=sorted(set(tb['nodes'])-set(tc['nodes']));changed=[n for n in tb['nodes'] if n in tc['nodes'] and tb['nodes'][n]!=tc['nodes'][n]]
checks=dict(images_equal=b['images']==c['images'],other_materials_equal={k:v for k,v in b['materials'].items() if k!=target}=={k:v for k,v in c['materials'].items() if k!=target},worlds_equal=b['worlds']==c['worlds'],node_groups_equal_or_exact_allowed_delta=not group_delta_errors(b,c,spec),curves_equal=b['curves']==c['curves'],curve_attributes_supported=not b['unsupported_curve_attributes'] and not c['unsupported_curve_attributes'],target_properties_equal=b['materials'][target]['properties']==c['materials'][target]['properties'],existing_target_nodes_equal=not changed,no_removed_nodes=not removed,added_nodes_exact=added==sorted(spec['added_nodes']),removed_links_exact=lb-lc==set(map(tuple,spec['removed_links'])),added_links_exact=lc-lb==set(map(tuple,spec['added_links'])))
param_errors=[]
for name,definition in spec['new_node_checks'].items():
 node=tc['nodes'].get(name,{})
 if node.get('type')!=definition['type']:param_errors.append(name+':type')
 for key,wanted in definition.get('props',{}).items():
  if node.get('props',{}).get(key)!=wanted:param_errors.append(name+':'+key)
 for index,wanted in definition.get('inputs',{}).items():
  actual=next((q['default'] for q in node.get('inputs',[]) if q['index']==int(index)),None)
  if not isinstance(actual,(int,float)) or abs(actual-wanted)>1e-6:param_errors.append(name+':input'+index)
checks['new_node_parameters_exact']=not param_errors;checks['files_unchanged']=all(sha(ROOT/k)==v for k,v in pins.items());result=dict(status='PASS' if all(checks.values()) else 'FAIL',checks=checks,source_hashes=pins,serializer_sha256=sha(serializer),tool_sha256=sha(Path(__file__)),expected_sha256=sha(expected),added_nodes=added,removed_nodes=removed,changed_existing_nodes=changed,added_links=sorted(lc-lb),removed_links=sorted(lb-lc),parameter_errors=param_errors,unsupported_curve_attributes=b['unsupported_curve_attributes']+c['unsupported_curve_attributes'],node_group_errors=group_delta_errors(b,c,spec),scope='Saved/reopened material socket defaults/key properties, exact delta, all packed image bytes/colorspaces, world/group graphs and raw native Curves/attributes/transforms/modifier properties. Not every RNA field, evaluated groom/contact, rig or artistic acceptance.',goal_achieved=False);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2),encoding='utf-8');print('MATERIAL_DELTA',result['status'],flush=True);assert all(checks.values()),'Material/asset delta outside expected scope'
