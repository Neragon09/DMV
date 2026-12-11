"""One executor per lane; per-job CPU/RAM admission, frozen config, hash cache and visual gate."""
from pathlib import Path
import argparse,sys,json,hashlib,subprocess,time,os,ctypes,datetime
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'02_Masters').is_dir() and (p/'AGENTS.md').is_file());CONFIG=ROOT/'P1_DMV_Model/02_Specs_Briefs/specs/head/WORKLOAD.json';WORKER=Path(__file__).with_name('dmv_blender_worker.py')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(p,d):
 p=Path(p);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(d,indent=2,ensure_ascii=False),encoding='utf8');os.replace(tmp,p)
def alive(pid):
 if os.name=='nt':
  k=ctypes.windll.kernel32;k.OpenProcess.restype=ctypes.c_void_p;h=k.OpenProcess(0x1000,False,pid)
  if not h:return False
  status=ctypes.c_ulong();ok=k.GetExitCodeProcess(ctypes.c_void_p(h),ctypes.byref(status));k.CloseHandle(ctypes.c_void_p(h));return bool(ok and status.value==259)
 try:os.kill(pid,0);return True
 except OSError:return False
p=argparse.ArgumentParser();p.add_argument('--config',default=str(CONFIG));p.add_argument('--views',nargs='+');p.add_argument('--status',action='store_true');p.add_argument('--accept-preview',action='store_true');a=p.parse_args();CONFIG=Path(a.config);CONFIG=CONFIG if CONFIG.is_absolute() else ROOT/CONFIG;c=read(CONFIG);task=c['current_task'];primary=task.get('primary_view','front');a.views=a.views or [primary];work=ROOT/c['scratch'];work.mkdir(parents=True,exist_ok=True);lock=work/'active.json';statefile=work/'state.json'
if a.status:
 s=read(statefile) if statefile.exists() else {'stage':'not_started'};s['controller_live']=alive(read(lock)['pid']) if lock.exists() else False;print(json.dumps(s,ensure_ascii=False));sys.exit(0)
if c.get('dispatch_enabled') is False:raise RuntimeError('Reference-only config: use Oci-managed Gemini tasks; do not restart legacy producer')
if task.get('status')=='waiting_for_shared_compute':
 print(json.dumps(dict(task=task['id'],stage='existing_offline_batch_queued',log=task['log'],instruction='Poll existing batch; do not duplicate',goal_achieved=False)));sys.exit(0)
if a.accept_preview:
 s=read(statefile);assert s['stage']=='needs_visual_review';s['front_visual_gate']='accepted_by_Oci_after_direct_view_not_final_QA';write(statefile,s);print('FRONT_VISUAL_GATE_ACCEPTED_NOT_FINAL');sys.exit(0)
if a.views!=[primary]:
 s=read(statefile);assert s.get('front_visual_gate')=='accepted_by_Oci_after_direct_view_not_final_QA','Review front first'
assert all(v in c['policy']['final_views'] for v in a.views)
assert sha(ROOT/c['profile'])==c['profile_sha256'];assert sha(ROOT/c['origin'])==c['origin_sha256'];assert sha(ROOT/c['canonical_scene'])==c['canonical_sha256']
if lock.exists():
 old=read(lock)
 if alive(old['pid']):raise RuntimeError('Existing live workload controller; poll it, do not restart')
 lock.unlink()
fd=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL);os.write(fd,json.dumps({'pid':os.getpid()}).encode());os.close(fd)
started=time.time();jobs=cache_hits=validation_jobs=0;jobcache=work/'cache';jobcache.mkdir(exist_ok=True);out=work/task['id'];out.mkdir(exist_ok=True)
state={'task':task['id'],'stage':'starting','pid':os.getpid(),'goal_achieved':False}
# Workers consume an immutable per-batch snapshot; live lane status/config may change while queued.
config_digest=hashlib.sha256(json.dumps(c,sort_keys=True,ensure_ascii=False).encode()).hexdigest();frozen_config=out/('config_'+config_digest+'.json')
if not frozen_config.exists():write(frozen_config,c)
CONFIG=frozen_config
try:
 def job(action,scene,target,view='front'):
  global jobs,cache_hits
  recipe=task.get('screen_parameters') if action=='screen' else task.get('build_op') if action=='build' else {k:task.get(k) for k in ['orbit_object','resolution','samples','scale','side_scale','studio','target_z','seed','opaque_world','clay_geometry_diagnostic']} if action=='render' else None;deps=sha(WORKER.with_name('dmv_operations.py')) if action in ['build','screen'] else None;key=hashlib.sha256(json.dumps(dict(action=action,scene=sha(scene),worker=sha(WORKER),engine=sha(c['blender']),components=c['component_names'],recipe=recipe,operation_code=deps,view=view if action=='render' else None),sort_keys=True).encode()).hexdigest();checkpoint=jobcache/(key+'.json')
  if checkpoint.exists():
   saved=read(checkpoint)
   if Path(saved['output']).is_file() and sha(saved['output'])==saved['output_sha256']:
    record=read(saved['output']) if action in ['probe','screen'] else read(Path(saved['output']).with_suffix('.build.json' if action=='build' else '.render.json'))
    if all(Path(q['path']).is_file() and sha(q['path'])==q['sha256'] for q in record.get('external',[])):
     cache_hits+=1;return record,Path(saved['output'])
  state.update(stage=action,scene=str(scene.relative_to(ROOT)),view=view);write(statefile,state)
  command=[c['blender'],'--factory-startup','--disable-autoexec','--python-exit-code','1','-b','-t','4','--python',str(WORKER),'--','--action',action,'--scene',str(scene),'--out',str(target),'--config',str(CONFIG),'--view',view]
  kind={'probe':'probe','build':'build','screen':'preview','render':'render'}[action]
  command=[sys.executable,str(WORKER.with_name('dmv_serial.py')),'--owner',c.get('owner','oci_head'),'--kind',kind,'--label',task['id']+':'+action,'--',*command]
  with (out/(key+'.log')).open('w',encoding='utf8') as log:
   child=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));state['worker_pid']=child.pid;write(statefile,state);code=child.wait()
  jobs+=1;state.pop('worker_pid',None)
  if code:raise RuntimeError(f'{action} failed exit{code}; inspect '+str(out/(key+'.log')))
  assert target.is_file(),'Worker produced no output: '+str(target);write(checkpoint,dict(output=str(target),output_sha256=sha(target)));record=read(target) if action in ['probe','screen'] else read(target.with_suffix('.build.json' if action=='build' else '.render.json'));return record,target
 if task.get('kind')=='asset_screen':
  result,_=job('screen',ROOT/task['screen_parameters']['asset'],out/'asset_report.json');state.update(stage='needs_asset_review',preview=str(Path(result['image']).relative_to(ROOT)),report=str((out/'asset_report.json').relative_to(ROOT)),blender_jobs_launched=jobs,cache_hits=cache_hits,elapsed_seconds=round(time.time()-started,1),scope=result['scope'],goal_achieved=False);write(statefile,state);print(json.dumps(state,ensure_ascii=False));sys.exit(0)
 base,_=job('probe',ROOT/c['canonical_scene'],jobcache/('canonical_'+c['canonical_sha256']+'.json'));assert not base['missing']
 proofs={};images={};canonical=ROOT/c['canonical_scene'];gates=read(canonical.parent/'checks_summary.json');assert gates['all_geometry_gates_pass'] and gates['source_sha256']==c['canonical_sha256']
 if task.get('build_op'):
  job('build',ROOT/task['before'],ROOT/task['after'])
 for case in ['before','after']:
  scene=ROOT/task[case];probe,_=job('probe',scene,out/(case+'_geometry.json'));assert not probe['missing'];changes=[n for n in base['components'] if probe['components'][n]!=base['components'][n]]
  if changes:
   assert changes==['Body'] and task.get('build_op'),'Unexpected geometry change requires another validation recipe'
   folder=out/(case+'_validation');folder.mkdir(exist_ok=True);state.update(stage='validate_changed_body',scene=str(scene.relative_to(ROOT)));write(statefile,state)
   command=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'P1_DMV_Model/02_Specs_Briefs/tools/dmv_legacy_tools/validate_dmv_body.ps1'),'-ScenePath',str(scene),'-OutDirectory',str(folder),'-ConfigPath',str(CONFIG)]
   dependencies=[ROOT/'P1_DMV_Model/02_Specs_Briefs/tools/dmv_legacy_tools'/n for n in ['validate_dmv_body.ps1','dmv_blender_worker.py','verify_obj_dimensions.mjs','verify_human_regions.mjs','audit_human_surface.py','export_human_v006_check.py']]+[ROOT/'.runtime/facefit/measurement_gate.ps1']
   signature=hashlib.sha256((''.join(sha(q) for q in dependencies)+c['profile_sha256']).encode()).hexdigest();stamp=folder/'validated_cache.json';reuse=False
   if stamp.exists():
    old=read(stamp);reuse=old['source_sha256']==sha(scene) and old['validator_signature']==signature and all(Path(q['path']).is_file() and sha(q['path'])==q['sha256'] for q in old['artifacts'])
   if not reuse:
    with (folder/'controller.log').open('w',encoding='utf8') as log:code=subprocess.call(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    assert code==0,'Changed Body validation failed; inspect '+str(folder/'controller.log')
    validation=read(folder/'validation_report.json');assert validation['body_geometry_gates_pass'] and validation['source_sha256']==sha(scene);validation_jobs+=validation['blender_jobs_launched']
    artifacts=[folder/n for n in ['validation_report.json','export.json','body_check.obj','measurement_protocol.json','independent_dimensions.json','region_scan.json','body_surface.json','contact_audit.json']];write(stamp,dict(source_sha256=sha(scene),validator_signature=signature,artifacts=[dict(path=str(q),sha256=sha(q)) for q in artifacts]))
   else:cache_hits+=1
  proofs[case]={'kind':'FRESH_BODY_VALIDATION' if changes else 'UNCHANGED_COMPONENT_GEOMETRY_PROVEN','canonical_scene_sha256':c['canonical_sha256'],'candidate_scene_sha256':sha(scene),'components':list(base['components']),'reused_evidence':[] if changes else ['independent_dimensions','region_scan','body_surface','lash_contact'],'changed_component_validation':str(folder/'validation_report.json') if changes else None,'garment_and_hair_clearance':'NOT_ESTABLISHED_BY_CURRENT_COMPONENT_CHECK','final_full_QA_required':True}
  for view in a.views:
   _,path=job('render',scene,out/(view+'_'+case+'.png'),view);images[view+'_'+case]=str(path)
 from PIL import Image,ImageDraw
 views=a.views;w,h=task['resolution'];sheet=Image.new('RGB',(w*2,(h+34)*len(views)),(245,245,245));draw=ImageDraw.Draw(sheet)
 for row,view in enumerate(views):
  for col,case in enumerate(['before','after']):
   im=Image.open(images[view+'_'+case]).convert('RGB');assert im.size==(w,h);sheet.paste(im,(col*w,row*(h+34)+34));draw.text((col*w+12,row*(h+34)+8),view+' | '+case,fill=(20,20,20))
 sheet.save(out/'comparison.png');write(out/'reuse_proof.json',proofs)
 state.update(stage='needs_visual_review',views=views,comparison=str((out/'comparison.png').relative_to(ROOT)),report=str((out/'reuse_proof.json').relative_to(ROOT)),blender_jobs_launched=jobs+validation_jobs,worker_jobs_launched=jobs,validation_blender_jobs_launched=validation_jobs,cache_hits=cache_hits,elapsed_seconds=round(time.time()-started,1),scope='Component experiment only; no broad likeness, full actor or final QA PASS',quota_percent='UNKNOWN_ACCOUNT_USAGE_NOT_AVAILABLE',goal_achieved=False)
 write(statefile,state);print(json.dumps(state,ensure_ascii=False))
except Exception as e:
 state.update(stage='failed',error=str(e),blender_jobs_launched=jobs+validation_jobs,worker_jobs_launched=jobs,validation_blender_jobs_launched=validation_jobs,cache_hits=cache_hits,elapsed_seconds=round(time.time()-started,1));write(statefile,state);print(json.dumps(state,ensure_ascii=False));raise
finally:
 if lock.exists() and read(lock)['pid']==os.getpid():lock.unlink()
