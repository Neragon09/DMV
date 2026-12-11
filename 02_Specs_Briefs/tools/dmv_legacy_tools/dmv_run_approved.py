"""Execute an independently reviewed, hash-pinned Gemini-produced job. No AI call."""
from pathlib import Path
import argparse,json,subprocess,sys,time,uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dmv_continuity import Journal,atomic,read,sha
ROOT=Path(__file__).resolve().parents[4]
def execute(task_path):
 j=Journal(ROOT);task=read(j.path(task_path));review_path=j.path(task['review']);
 if not review_path.is_relative_to(ROOT/'P1_DMV_Model/06_Archive/DMV_Reviews_And_Archive/briefs_and_tools_legacy/OCI_REVIEW'):raise ValueError('Authorization must be in Oci review directory')
 review=read(review_path);command=task['command']
 if review.get('reviewer')!='Oci' or review.get('producer')!='Gemini' or review.get('decision')!='ALLOW_ONE_TRIAL_BUILD' or review.get('command')!=command:raise ValueError('Missing explicit independent code authorization')
 script=j.path(review['script'])
 if sha(script)!=review['script_sha256']:raise ValueError('Approved script changed')
 inputs=[dict(path=str(j.path(p).relative_to(ROOT)),sha256=sha(j.path(p))) for p in task['inputs']]
 inputs.append(dict(path=str(j.path(task['review']).relative_to(ROOT)),sha256=sha(j.path(task['review']))))
 import hashlib
 digest=hashlib.sha256(json.dumps(dict(task=task,inputs=inputs),sort_keys=True).encode()).hexdigest();cached=j.cached(task['task_id'],digest)
 if cached:return cached
 run=j.directory/'approved_jobs'/uuid.uuid4().hex;run.mkdir(parents=True);outputs=[j.path(p) for p in task['expected_artifacts']]
 j.register(task['task_id'],digest,dict(run_directory=str(run.relative_to(ROOT)),inputs=inputs,expected_artifacts=task['expected_artifacts'],component=task['component'],executor_type='reviewed_Gemini_code_no_model_call'),model_call=False);atomic(run/'task.json',task);j.ensure_observer();code=1;child=None;why=None;start=time.monotonic();last=start
 try:
  with (run/'job.log').open('w',encoding='utf8') as log:
   child=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));j.running(task['task_id'],child.pid)
   while child.poll() is None:
    now=time.monotonic()
    if j.snapshot()['control']['gon_paused'] or now-start>task.get('timeout_seconds',900):why='paused_or_timed_out';child.terminate();break
    if now-last>5:j.progress(task['task_id']);last=now
    time.sleep(.5)
   code=child.wait(timeout=10)
 except BaseException as exc:
  why=str(exc)
  if child and child.poll() is None:child.terminate();child.wait(timeout=10)
 issues=([why] if why else [])+(['nonzero_exit:'+str(code)] if code else [])+(['input_changed'] if j.changed(inputs) else [])
 artifacts=[]
 for p in outputs:
  if not p.is_file() or p.stat().st_size==0:issues.append('missing_artifact:'+str(p))
  else:artifacts.append(dict(path=str(p.relative_to(ROOT)),sha256=sha(p)))
 atomic(run/'exit.json',dict(exit_code=code,issues=issues));receipt=dict(task_id=task['task_id'],state='WAIT_RECONCILE' if issues else 'READY_FOR_OCI_REVIEW',artifacts=artifacts,issues=issues,quality_accepted=False,master_approved=False,model_calls=0,producer='Gemini',script_sha256=sha(script),report=str((run/'receipt.json').relative_to(ROOT)));atomic(run/'receipt.json',receipt);j.finish(task['task_id'],receipt);return receipt
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--task',required=True);a=p.parse_args();r=execute(a.task);print(json.dumps(r,ensure_ascii=False));raise SystemExit(0 if r['state']=='READY_FOR_OCI_REVIEW' else 1)
