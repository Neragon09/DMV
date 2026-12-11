"""Per-job cooperative CPU/RAM admission. Registry mutex is held only for short transactions."""
from pathlib import Path
import argparse,datetime,hashlib,json,os,subprocess,sys,time,uuid
from dmv_process_guard import NamedMutex,KillChildrenJob,alive,process_stamp,physical_memory_gib,resident_gib
ROOT=Path(__file__).resolve().parents[4];POLICY=ROOT/'P1_DMV_Model/02_Specs_Briefs/specs/DMV_RESOURCE_POLICY.json';ROOT_KEY=hashlib.sha256(str(ROOT).lower().encode()).hexdigest()[:24];LEGACY_NAME='Local\\DMV_Blender_'+ROOT_KEY

def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def write(path,data):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_name(path.name+'.'+str(os.getpid())+'.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8');os.replace(tmp,path)
def same_process(row):return bool(alive(row['pid']) and process_stamp(row['pid'])==row.get('stamp'))
def legacy_locked():
 try:
  with NamedMutex(LEGACY_NAME,0):pass
  return False
 except TimeoutError:return True

class ResourcePool:
 def __init__(self,directory=None,policy=None,legacy_bridge=True):
  self.directory=Path(directory or ROOT/'.runtime/dmv_collaboration/resources_v2');self.directory.mkdir(parents=True,exist_ok=True);self.policy=policy or read(POLICY);self.state=self.directory/'registry.json';self.name='Local\\DMV_ResourceRegistry_'+hashlib.sha256(str(self.directory.resolve()).lower().encode()).hexdigest()[:24];self.legacy_bridge=legacy_bridge
 def _read(self):
  data=read(self.state) if self.state.exists() else dict(version=2,active=[],pending=[])
  if data.get('version')!=2:raise RuntimeError('Unsupported/corrupt resource registry')
  for key in ['active','pending']:data[key]=[q for q in data[key] if same_process(q)]
  return data
 def _reason(self,request,active,available):
  p=self.policy
  if len(active)>=p['max_active_jobs']:return 'job_slots'
  if sum(q['owner']==request['owner'] for q in active)>=p['max_active_per_owner']:return 'owner_slot'
  if sum(q['threads'] for q in active)+request['threads']>p['cpu_threads_budget']:return 'cpu_budget'
  if sum(q['ram_gib'] for q in active)+request['ram_gib']>p['ram_reservations_budget_gib']+1e-9:return 'ram_reservations'
  if active:
   unspent=sum(max(0,q['ram_gib']-q.get('rss_gib',0)) for q in active)
   if available-unspent-request['ram_gib']<p['physical_headroom_gib']:return 'physical_ram'
  elif available<request['minimum_start_gib']+p['physical_headroom_gib']:return 'minimum_start_ram'
  return None
 def wait_legacy(self,deadline):
  if not self.legacy_bridge:return
  announced=False
  while True:
   drain=self.directory/'legacy_drain.json';tracked=read(drain).get('tracked',[]) if drain.exists() else [];busy=any(same_process(q) for q in tracked) or legacy_locked()
   if not busy:return
   if not announced:print('DMV_WAIT_LEGACY_BATCH_DRAIN',flush=True);announced=True
   if time.monotonic()>=deadline:raise TimeoutError('Legacy batch still running; finish/reload old caller, do not kill another lane')
   time.sleep(.5)
 def owner_paused(self,owner,kind=None):
  if kind=='metadata':return False
  path=self.directory/'owner_control.json';return bool(read(path).get(owner,{}).get('paused')) if path.exists() else False
 def set_owner_paused(self,owner,paused,reason=''):
  path=self.directory/'owner_control.json'
  with NamedMutex(self.name):
   state=read(path) if path.exists() else {};state[owner]=dict(paused=paused,reason=reason,updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());write(path,state)
 def lease(self,owner,kind,ram_gib=None,threads=None,timeout=None,label=''):
  return ResourceLease(self,owner,kind,ram_gib,threads,timeout,label)
 def status(self):
  with NamedMutex(self.name):data=self._read();write(self.state,data)
  total,available=physical_memory_gib();return dict(version=2,policy=self.policy,ram_total_gib=round(total,2),ram_available_gib=round(available,2),active=data['active'],pending=data['pending'],legacy_mutex_held=legacy_locked() if self.legacy_bridge else False)

class ResourceLease:
 def __init__(self,pool,owner,kind,ram_gib,threads,timeout,label):
  self.pool=pool;profile=pool.policy['kinds'][kind];ram=float(profile['ram_gib'] if ram_gib is None else ram_gib);cpu=int(profile['threads'] if threads is None else threads)
  if ram<=0 or ram>pool.policy['ram_reservations_budget_gib']:raise ValueError('Invalid RAM reservation')
  if cpu<=0 or cpu>pool.policy['cpu_threads_budget']:raise ValueError('Invalid thread reservation')
  self.row=dict(token=uuid.uuid4().hex,owner=owner,kind=kind,label=label,pid=os.getpid(),stamp=process_stamp(os.getpid()),ram_gib=ram,minimum_start_gib=min(ram,float(profile['minimum_start_gib'])),threads=cpu,rss_gib=0.,peak_main_rss_gib=0.,queued_at=time.time());self.timeout=pool.policy['default_wait_seconds'] if timeout is None else float(timeout);self.started=time.monotonic();self.acquired=False
 def __enter__(self):
  deadline=time.monotonic()+self.timeout
  if self.pool.owner_paused(self.row['owner'],self.row['kind']):raise RuntimeError('Owner is paused; synchronize app goal state before model jobs')
  self.pool.wait_legacy(deadline);announced=False
  try:
   while True:
    if self.pool.owner_paused(self.row['owner'],self.row['kind']):raise RuntimeError('Owner paused while queued')
    _,available=physical_memory_gib()
    with NamedMutex(self.pool.name):
     data=self.pool._read()
     if not any(q['token']==self.row['token'] for q in data['pending']):data['pending'].append(dict(self.row))
     eligible=next((q for q in sorted(data['pending'],key=lambda x:(x['queued_at'],x['token'])) if self.pool._reason(q,data['active'],available) is None),None)
     if eligible and eligible['token']==self.row['token']:
      self.row['acquired_at']=time.time();data['pending']=[q for q in data['pending'] if q['token']!=self.row['token']];data['active'].append(dict(self.row));write(self.pool.state,data);self.acquired=True;print('DMV_JOB_ADMITTED '+json.dumps({k:self.row[k] for k in ['owner','kind','threads','ram_gib','token']}),flush=True);return self
     reason=self.pool._reason(self.row,data['active'],available) or 'older_eligible_job';write(self.pool.state,data)
    if not announced:print('DMV_JOB_WAIT '+reason,flush=True);announced=True
    if time.monotonic()>=deadline:raise TimeoutError('Resource admission timed out: '+reason)
    time.sleep(self.pool.policy['poll_seconds'])
  except BaseException:self._drop();raise
 def heartbeat(self,child_pid):
  rss=resident_gib(child_pid);self.row['child_pid']=child_pid;self.row['rss_gib']=rss;self.row['peak_main_rss_gib']=max(rss,self.row.get('peak_main_rss_gib',0))
  with NamedMutex(self.pool.name):
   data=self.pool._read();data['active']=[dict(self.row) if q['token']==self.row['token'] else q for q in data['active']];write(self.pool.state,data)
 def _drop(self):
  with NamedMutex(self.pool.name):
   data=self.pool._read()
   for key in ['active','pending']:data[key]=[q for q in data[key] if q['token']!=self.row['token']]
   write(self.pool.state,data)
 def __exit__(self,*args):
  self.row['elapsed_seconds']=round(time.monotonic()-self.started,3);self.row['finished_at']=time.time();self.row['result']='error' if args[0] else ('finished' if self.row.get('exit_code',0)==0 else 'failed');self._drop();write(self.pool.directory/'runs'/(self.row['token']+'.json'),self.row)

def _spawn(command,owner,threads,lease=None):
 guard=KillChildrenJob();child=None
 try:
  env=dict(os.environ);env.pop('DMV_SERIAL_ROOT',None)
  if threads:
   for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','BLIS_NUM_THREADS']:env[key]=str(threads)
   env['DMV_JOB_THREADS']=str(threads)
  if lease:env['DMV_JOB_RESOURCE_TOKEN']=lease.row['token'];env['DMV_JOB_OWNER']=owner
  child=subprocess.Popen(command,cwd=ROOT,env=env,stdout=sys.stdout,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));guard.attach(child)
  while True:
   if lease:
    lease.heartbeat(child.pid)
    if lease.pool.owner_paused(owner,lease.row['kind']):raise RuntimeError('Owner paused; stopping this owned job')
   try:
    code=child.wait(timeout=.5)
    if lease:lease.row['exit_code']=code
    return code
   except subprocess.TimeoutExpired:pass
 finally:
  guard.close()
  if child and child.poll() is None:child.wait()

def run(owner,command,timeout=3600,*,kind='auto',ram_gib=None,threads=None,file_lock=None,label='',pool=None):
 command=list(command);pool=pool or ResourcePool();legacy_inherited=os.environ.get('DMV_SERIAL_ROOT')==ROOT_KEY and legacy_locked()
 if legacy_inherited:
  # Finish an already-running old caller without nested-mutex deadlock. New callers wait for it to drain.
  return subprocess.call(command,cwd=ROOT)
 token=os.environ.get('DMV_JOB_RESOURCE_TOKEN')
 if token:raise RuntimeError('Nested resource job: end the current job first; invoke sequential Blender jobs from an unleased controller')
 exe=Path(command[0]).name.lower();blender=exe in ['blender','blender.exe'];known_batch=any(Path(q).name in ['run_dmv_workload.py','validate_dmv_body.ps1'] for q in command)
 if kind=='auto' and known_batch:
  print('DMV_BATCH_NO_COMPUTE_LEASE',flush=True);return _spawn(command,owner,None)
 if kind=='auto' and not blender:raise ValueError('Do not lease a whole Python/PowerShell batch. Run its controller directly; wrap each Blender child. For one CPU-only job use --kind compute.')
 if kind=='auto':kind='render'
 with pool.lease(owner,kind,ram_gib,threads,timeout,label) as lease:
  if blender:
   count=str(lease.row['threads']);indices=[i for i,q in enumerate(command) if q in ['-t','--threads']]
   if indices:command[indices[0]+1]=count
   else:
    position=next((i for i,q in enumerate(command) if q in ['--python','--python-expr']),1);command[position:position]=['-t',count]
  if file_lock:
   name='Local\\DMV_File_'+hashlib.sha256(str(file_lock).lower().encode()).hexdigest()[:24]
   with NamedMutex(name,int(timeout*1000)):return _spawn(command,owner,lease.row['threads'],lease)
  return _spawn(command,owner,lease.row['threads'],lease)
