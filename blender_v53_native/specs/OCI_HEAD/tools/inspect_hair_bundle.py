from pathlib import Path
import sys,runpy,bpy,numpy as np,json
root=Path.cwd();boundary=root/'03_Briefs/EXP-001/tools/dmv_module_boundary.py';sys.argv=[str(boundary),'--','--mode','verify','--lane','oci_head','--scene','.runtime/dmv_oci_head/hair_front_drape/candidate.blend','--output','.runtime/dmv_collaboration/oci_head_boundary.json'];runpy.run_path(str(boundary),run_name='__main__');rows=[]
for name in ['long hair main','DMV_Fitted_Editable_long_hair_main']:
 ob=bpy.data.objects[name];ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());d=ev.data;lengths=np.array([len(q.points) for q in d.curves]);start=np.r_[0,np.cumsum(lengths[:-1])];end=np.cumsum(lengths)-1;a=np.empty(len(d.points)*3,np.float32);d.attributes['position'].data.foreach_get('vector',a);m=np.array(ev.matrix_world);v=a.reshape(-1,3)@m[:3,:3].T+m[:3,3];radii=np.empty(len(d.points),np.float32);d.attributes['radius'].data.foreach_get('value',radii);types=np.zeros(len(d.curves),np.int32)
 if d.attributes.get('curve_type'):d.attributes['curve_type'].data.foreach_get('value',types)
 roots=v[start];tips=v[end];families=[]
 for y in [-.10,-.08,-.065,-.05,-.03,.025]:
  mask=(roots[:,0]<-.012)&(roots[:,1]<y)&(tips[:,0]<-.045)&(tips[:,2]<1.48);families.append(dict(root_y_max=y,curves=int(mask.sum()),tip_xyz_percentiles=np.percentile(tips[mask],[10,50,90],axis=0).tolist() if mask.any() else []))
 rows.append(dict(object=name,curves=len(lengths),points=len(d.points),points_per_curve=np.percentile(lengths,[0,10,50,90,100]).tolist(),world_radius_mm=np.percentile(radii,[0,10,50,90,100]).tolist(),object_scale=np.linalg.norm(m[:3,:3],axis=0).tolist(),curve_type_counts={str(k):int((types==k).sum()) for k in np.unique(types)},families=families))
(root/'.runtime/dmv_oci_head/hair_front_drape/bundle_diagnosis.json').write_text(json.dumps(rows,indent=2));print('BUNDLE_DIAGNOSIS_READY')
