"""Durable journal and process observer. No AI polling, auto-retry or self-acceptance."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys,time,uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dmv_process_guard import NamedMutex,alive,process_stamp
ROOT=Path(__file__).resolve().parents[4]
ACTIVE={'DISPATCHING','RUNNING','WAIT_EXISTING_PROCESS'}
REVIEW={'READY_FOR_OCI_REVIEW','RECOVERY_REVIEW_REQUIRED'}
WORKER_WAITS={'WAIT_GEMINI_QUOTA','WAIT_RATE_LIMIT','WAIT_AUTH','WAIT_PERMISSION','WAIT_RECONCILE','WAIT_INPUT_CHANGED'}
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def atomic(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name('.tmp-'+uuid.uuid4().hex[:16]);tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8');os.replace(tmp,p)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for block in iter(lambda:f.read(1<<20),b''):h.update(block)
 return h.hexdigest()
def live(pid,stamp):return bool(pid and stamp and alive(pid) and process_stamp(pid)==stamp)
def classify(result,code):
 # Generated prose is never authoritative quota evidence.
 if not isinstance(result,dict):return 'WAIT_RECONCILE'
 err=result.get('error');err=err if isinstance(err,dict) else {};kind=str(err.get('code',result.get('error_code',''))).upper()
 if kind in {'QUOTA_EXCEEDED','RESOURCE_EXHAUSTED','USAGE_LIMIT_EXCEEDED'}:return 'WAIT_GEMINI_QUOTA'
 if kind in {'429','RATE_LIMITED','RATE_LIMIT_EXCEEDED'}:return 'WAIT_RATE_LIMIT'
 if kind in {'401','UNAUTHENTICATED','AUTH_REQUIRED'}:return 'WAIT_AUTH'
 if result.get('denied_actions'):return 'WAIT_PERMISSION'
 if code!=0 or result.get('status')!='SUCCESS' or not isinstance(result.get('response'),str) or not result['response'].strip():return 'WAIT_RECONCILE'
 return 'READY_FOR_OCI_REVIEW'
class Journal:
 def __init__(self,root=ROOT,clock=None):
  self.root=Path(root).resolve();self.directory=self.root/'.runtime/dmv_collaboration/continuity';self.directory.mkdir(parents=True,exist_ok=True);self.file=self.directory/'state.json';self.clock=clock or time.time;config=self.root/'P1_DMV_Model/02_Specs_Briefs/specs/DMV_GEMINI_CONTROL.json';self.policy=read(config).get('continuity_policy',{}) if config.exists() else {};self.mutex='Local\\DMV_Continuity_'+hashlib.sha256(str(self.directory).lower().encode()).hexdigest()[:24]
 def path(self,value):
  p=Path(value);p=(p if p.is_absolute() else self.root/p).resolve()
  if not p.is_relative_to(self.root):raise ValueError('Outside workspace')
  return p
 def _load(self):
  d=read(self.file) if self.file.exists() else dict(version=1,control=dict(gon_paused=True,pause_reason='Waiting for Gon resume',coordinator_until=0,worker_wait=None),tasks={},events=[])
  if d.get('version')!=1:raise ValueError('Unsupported journal; never reset automatically')
  return d
 def _edit(self,fn):
  with NamedMutex(self.mutex):
   d=self._load();result=fn(d);atomic(self.file,d);return result
 def _event(self,d,event,task=None):d['events']=(d['events']+[dict(at=self.clock(),event=event,task_id=task)])[-300:]
 def snapshot(self):
  with NamedMutex(self.mutex):
   d=self._load();x=json.loads(json.dumps(d));c=d['control'];x['coordinator_state']='PAUSED_BY_GON' if c['gon_paused'] else ('ACTIVE' if self.clock()<c['coordinator_until'] else 'WAIT_COORDINATOR');return x
 def resume(self,reason,ttl=None):
  ttl=ttl if ttl is not None else self.policy.get('coordinator_lease_seconds',900)
  if not reason:raise ValueError('Explicit resume reason required')
  def op(d):d['control'].update(gon_paused=False,pause_reason='',coordinator_until=self.clock()+ttl);self._event(d,'EXPLICIT_RESUME:'+reason)
  self._edit(op)
 def touch(self,ttl=None):
  ttl=ttl if ttl is not None else self.policy.get('coordinator_lease_seconds',900)
  def op(d):
   if d['control']['gon_paused']:raise RuntimeError('Gon pause takes precedence')
   d['control']['coordinator_until']=self.clock()+ttl
  self._edit(op)
 def pause(self,reason):
  def op(d):d['control'].update(gon_paused=True,pause_reason=reason,coordinator_until=0);self._event(d,'PAUSED_BY_GON:'+reason)
  self._edit(op)
 def clear_worker_wait(self,evidence):
  p=self.path(evidence)
  if not p.is_file():raise ValueError('Recovery evidence required')
  def op(d):d['control'].update(worker_wait=None,recovery_evidence=dict(path=str(p),sha256=sha(p)));self._event(d,'WORKER_WAIT_CLEARED')
  self._edit(op)
 def lookup(self,task_id):return self.snapshot()['tasks'].get(task_id)
 def changed(self,records):return [r['path'] for r in records if not self.path(r['path']).is_file() or sha(self.path(r['path']))!=r['sha256']]
 def cached(self,task_id,digest):
  row=self.lookup(task_id)
  if row is None:return None
  if row['digest']!=digest:raise ValueError('Task ID reused with changed recipe; use a new revision')
  if row['state'] not in REVIEW|{'ACCEPTED_FOR_NEXT_STAGE','CHANGES_REQUIRED'}:raise RuntimeError(row['state']+'; reconcile existing task, never auto-retry')
  if self.changed(row['inputs']) or self.changed(row.get('receipt',{}).get('artifacts',[])):raise RuntimeError('Saved input/output evidence changed; reconcile first')
  return dict(row['receipt'],journal_state=row['state'],replayed=True)
 def register(self,task_id,digest,plan,*,model_call=True):
  def op(d):
   if task_id in d['tasks']:raise RuntimeError('Concurrent duplicate task ID')
   c=d['control']
   if c['gon_paused']:raise RuntimeError('PAUSED_BY_GON')
   if self.clock()>=c['coordinator_until']:raise RuntimeError('WAIT_COORDINATOR')
   if c['worker_wait'] and model_call:raise RuntimeError(c['worker_wait']+'; inspect evidence before clearing wait')
   if any(t['state'] in ACTIVE for t in d['tasks'].values()):raise RuntimeError('One Gemini executor; existing dispatch must be reconciled')
   if any(t['state'] in REVIEW for t in d['tasks'].values()):raise RuntimeError('WAIT_OCI_REVIEW; review previous result before another assignment')
   if any(self.path(p).exists() for p in plan['expected_artifacts']):raise ValueError('Stale/partial output exists; choose a new revision')
   row=dict(task_id=task_id,digest=digest,state='DISPATCHING',created_at=self.clock(),controller_pid=os.getpid(),controller_stamp=process_stamp(os.getpid()),**plan);d['tasks'][task_id]=row;self._event(d,'REGISTERED_BEFORE_LAUNCH',task_id);return dict(row)
  return self._edit(op)
 def running(self,task_id,pid):
  def op(d):d['tasks'][task_id].update(state='RUNNING',child_pid=pid,child_stamp=process_stamp(pid),last_progress_at=self.clock());self._event(d,'RUNNING',task_id)
  self._edit(op)
 def progress(self,task_id):
  def op(d):d['tasks'][task_id]['last_progress_at']=self.clock()
  self._edit(op)
 def finish(self,task_id,receipt):
  def op(d):
   d['tasks'][task_id].update(state=receipt['state'],receipt=receipt,finished_at=self.clock(),conversation_id=receipt.get('conversation_id'));self._event(d,receipt['state'],task_id)
   if receipt['state'] in WORKER_WAITS:d['control']['worker_wait']=receipt['state']
  self._edit(op)
 def review(self,task_id,verdict,evidence):
  if verdict not in {'ACCEPTED_FOR_NEXT_STAGE','CHANGES_REQUIRED'}:raise ValueError('Invalid independent review verdict')
  p=self.path(evidence)
  if not p.is_file():raise ValueError('Review evidence missing')
  def op(d):
   row=d['tasks'][task_id]
   if row['state'] not in REVIEW:raise RuntimeError('No reviewable result')
   if self.changed(row['inputs']) or self.changed(row.get('receipt',{}).get('artifacts',[])):raise RuntimeError('Evidence changed after receipt')
   row.update(state=verdict,review=dict(reviewer='Oci',evidence=str(p),sha256=sha(p),at=self.clock()),master_approved=False);self._event(d,verdict,task_id)
  self._edit(op)
 def reconcile(self):
  def op(d):
   for task_id,row in d['tasks'].items():
    if row['state'] not in ACTIVE:continue
    if live(row.get('controller_pid'),row.get('controller_stamp')):continue
    if live(row.get('child_pid'),row.get('child_stamp')):row['state']='WAIT_EXISTING_PROCESS';continue
    receipt_file=self.path(row['run_directory'])/'receipt.json'
    try:receipt=read(receipt_file) if receipt_file.exists() else {}
    except (ValueError,OSError):receipt={}
    if not isinstance(receipt,dict):receipt={}
    if receipt.get('task_id')==task_id and receipt.get('state')=='READY_FOR_OCI_REVIEW' and not self.changed(row['inputs']) and not self.changed(receipt.get('artifacts',[])):
     row.update(state='RECOVERY_REVIEW_REQUIRED',receipt=receipt,conversation_id=receipt.get('conversation_id'));self._event(d,'RECOVERED_RESULT_REQUIRES_REVIEW',task_id);continue
    # Wrapper can disappear while Gemini finishes its already-authorized turn.
    # Recover its saved result for independent review; unknown exit is never called a QA pass.
    run=self.path(row['run_directory']);result={}
    try:result=read(run/'stdout.json')
    except (ValueError,OSError):pass
    outputs=[self.path(p) for p in row['expected_artifacts']];cid=result.get('conversation_id') if isinstance(result,dict) else None
    if classify(result,0)=='READY_FOR_OCI_REVIEW' and cid and (not row.get('expected_conversation_id') or cid==row['expected_conversation_id']) and not self.changed(row['inputs']) and all(p.is_file() and p.stat().st_size>0 for p in outputs):
     receipt=dict(task_id=task_id,state='RECOVERY_REVIEW_REQUIRED',conversation_id=cid,issues=['wrapper_exit_unknown_inspect_logs_and_remote_activity'],artifacts=[dict(path=str(p.relative_to(self.root)),sha256=sha(p)) for p in outputs],quality_accepted=False,master_approved=False)
     atomic(receipt_file,receipt);row.update(state='RECOVERY_REVIEW_REQUIRED',receipt=receipt,conversation_id=cid);self._event(d,'RECOVERED_OUTPUT_WITHOUT_RERUN',task_id);continue
    row['state']='WAIT_INPUT_CHANGED' if self.changed(row['inputs']) else 'WAIT_RECONCILE';row['recovery_note']='Inspect saved files/logs and possible remote agent activity. Never auto-retry.';d['control']['worker_wait']=row['state'];self._event(d,row['state'],task_id)
   return {k:v['state'] for k,v in d['tasks'].items()}
  return self._edit(op)
 def watch(self,poll=None,seconds=None):
  poll=poll if poll is not None else self.policy.get('observer_poll_seconds',10);seconds=seconds if seconds is not None else self.policy.get('observer_lifetime_seconds',3600)
  with NamedMutex(self.mutex+'_observer',0):
   marker=self.directory/'observer.json';atomic(marker,dict(pid=os.getpid(),stamp=process_stamp(os.getpid()),expires_at=self.clock()+seconds));end=self.clock()+seconds
   try:
    while self.clock()<end:self.reconcile();time.sleep(poll)
   finally:atomic(marker,dict(pid=None,stamp=None,state='STOPPED'))
 def ensure_observer(self):
  marker=self.directory/'observer.json'
  if marker.exists():
   row=read(marker)
   if live(row.get('pid'),row.get('stamp')):return
  args=[sys.executable,str(Path(__file__).resolve()),'watch','--root',str(self.root)]
  with (self.directory/'observer.log').open('a',encoding='utf8') as out:subprocess.Popen(args,cwd=self.root,stdout=out,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'CREATE_NEW_PROCESS_GROUP',0))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['status','resume','pause','touch','reconcile','clear-worker-wait','review','watch']);p.add_argument('--root',default=str(ROOT));p.add_argument('--reason',default='');p.add_argument('--task-id');p.add_argument('--evidence');p.add_argument('--verdict');p.add_argument('--seconds',type=float);p.add_argument('--poll',type=float);a=p.parse_args();j=Journal(a.root)
 if a.action=='resume':j.resume(a.reason)
 elif a.action=='pause':j.pause(a.reason)
 elif a.action=='touch':j.touch()
 elif a.action=='reconcile':j.reconcile()
 elif a.action=='clear-worker-wait':j.clear_worker_wait(a.evidence)
 elif a.action=='review':j.review(a.task_id,a.verdict,a.evidence)
 elif a.action=='watch':j.watch(a.poll,a.seconds)
 print(json.dumps(j.snapshot(),ensure_ascii=False))
