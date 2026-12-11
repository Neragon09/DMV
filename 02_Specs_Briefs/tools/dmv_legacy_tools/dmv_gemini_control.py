"""Oci-authored Gemini dispatch with durable identity, interruption recovery and review gate."""
from pathlib import Path
import argparse,datetime,hashlib,json,subprocess,sys,time,uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dmv_continuity import Journal,atomic,read,sha,classify
ROOT=Path(__file__).resolve().parents[4]
CONFIG=ROOT/'P1_DMV_Model/02_Specs_Briefs/specs/DMV_GEMINI_CONTROL.json'
def inside(value,root=ROOT):
 p=Path(value);p=(p if p.is_absolute() else Path(root)/p).resolve()
 if not p.is_relative_to(Path(root).resolve()):raise ValueError('Task path outside workspace')
 return p
def transport_issues(result,code,expected_conversation=None):
 if not isinstance(result,dict):return ['invalid_cli_result']
 issues=[]
 if code!=0:issues.append('cli_exit_'+str(code))
 if result.get('status')!='SUCCESS':issues.append('cli_status_not_success')
 if not isinstance(result.get('response'),str) or not result['response'].strip():issues.append('empty_agent_response')
 if result.get('denied_actions'):issues.append('tool_permission_denied')
 if not result.get('conversation_id'):issues.append('missing_conversation_id')
 if expected_conversation and result.get('conversation_id')!=expected_conversation:issues.append('conversation_mismatch')
 return issues

PROMPT_MANIFEST_SEPARATOR = "\n\n--- Oci task paths (authoritative) ---\n"
def task_prompt(brief,packet,folder,read_paths,write_paths):
 manifest=dict(task_id=packet['task_id'],workdir=str(folder),read_existing_files=[str(p) for p in sorted(read_paths-write_paths)],write_new_files=[str(p) for p in sorted(write_paths)],output_note='Planned outputs may not exist yet. Create them; do not read them before writing. Grants are capabilities, not a read-all checklist.',allowed_commands=packet.get('allowed_commands',[]))
 return brief+PROMPT_MANIFEST_SEPARATOR+json.dumps(manifest,ensure_ascii=False,separators=(',',':'))

def execute(packet_path,*,root=ROOT,config_path=None,cli_prefix=None,observe=True):
 root=Path(root).resolve();journal=Journal(root);packet=read(inside(packet_path,root));config=read(config_path or root/'P1_DMV_Model/02_Specs_Briefs/specs/DMV_GEMINI_CONTROL.json');folder=inside(packet['workdir'],root)
 if not folder.is_dir():raise ValueError('Missing workdir')
 prompt_file=inside(packet['prompt_file'],root);prompt=prompt_file.read_text(encoding='utf8');model=packet.get('model')
 if not model:raise ValueError('Select model explicitly per task')
 task_id=packet['task_id']
 if not isinstance(task_id,str) or not task_id or len(task_id)>160:raise ValueError('Invalid task ID')
 allowed=packet.get('allowed_commands',[])
 if not isinstance(allowed,list) or any(not isinstance(c,str) or not c.strip() or any(x in c for x in ['*','?','\n','\r']) for c in allowed):raise ValueError('Explicit single-line command grants only; no wildcard')
 outputs=[inside(x,root) for x in packet.get('expected_artifacts',[])]
 if any(not p.is_relative_to(folder) for p in outputs):raise ValueError('Expected output outside task workdir')
 input_paths=sorted(set([prompt_file]+[inside(x,root) for x in packet.get('inputs',[])]))
 inputs=[dict(path=str(p.relative_to(root)),sha256=sha(p)) for p in input_paths]
 digest=hashlib.sha256(json.dumps(dict(packet=packet,inputs=inputs),sort_keys=True).encode()).hexdigest();saved=journal.cached(task_id,digest)
 if saved:return saved
 timeout=float(packet.get('timeout_seconds',600))
 if not (0.05 if cli_prefix else 5)<=timeout<=3600:raise ValueError('Invalid timeout')
 effort=packet.get('effort','low')
 if effort not in {'low','medium','high','xhigh','max'}:raise ValueError('Invalid effort')
 for profile in config.get('model_profiles',{}).values():
  if profile.get('model')==model and profile.get('effort')!=effort:raise ValueError('Model alias and effort must match configured profile')
 run=inside(config['runtime'],root)/(datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);run.mkdir(parents=True)
 plan=dict(run_directory=str(run.relative_to(root)),inputs=inputs,expected_artifacts=[str(p.relative_to(root)) for p in outputs],model_requested=model,component=packet.get('component','unspecified'),expected_conversation_id=packet.get('conversation_id'),resume_hint=packet.get('resume_hint','Inspect logs and files before a new revision'))
 read_paths=set(input_paths+[inside(x,root) for x in packet.get('read_files',[])]+outputs)
 write_paths=set(outputs+[inside(x,root) for x in packet.get('write_files',[])])
 if any(not p.is_relative_to(folder) for p in write_paths):raise ValueError('Write grant outside task directory')
 rules=['command('+c+')' for c in allowed]+['read_file('+p.as_posix()+')' for p in sorted(read_paths)]+['write_file('+p.as_posix()+')' for p in sorted(write_paths)]
 prompt=task_prompt(prompt,packet,folder,read_paths,write_paths)
 journal.register(task_id,digest,plan);atomic(run/'task.json',packet);(run/'sent_prompt.txt').write_text(prompt,encoding='utf8');settings=run/'session_settings.json';atomic(settings,dict(permissions=dict(allow=rules)))
 command=list(cli_prefix or [config['cli']])+['--model',model,'--effort',effort,'--mode','accept-edits','--settings',str(settings),'--print-timeout',str(timeout)+'s','--disable-slash-commands','--output-format','json']
 cid=packet.get('conversation_id');command+=['--conversation',cid] if cid else ['--new-project'];command+=['--print',prompt]
 if observe:journal.ensure_observer()
 timed_out=paused=False;code=1;child=None;error=None;start=time.monotonic();last_progress=start
 try:
  with (run/'stdout.json').open('w',encoding='utf8') as out,(run/'stderr.log').open('w',encoding='utf8') as err:
   child=subprocess.Popen(command,cwd=folder,stdout=out,stderr=err,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));journal.running(task_id,child.pid)
   while child.poll() is None:
    now=time.monotonic()
    if journal.snapshot()['control']['gon_paused']:paused=True;child.terminate();break
    if now-start>timeout+(0.2 if cli_prefix else 15):timed_out=True;child.terminate();break
    if now-last_progress>=5:journal.progress(task_id);last_progress=now
    time.sleep(.05 if cli_prefix else .5)
   code=child.wait(timeout=10)
 except BaseException as exc:
  error=str(exc)
  if child and child.poll() is None:child.terminate();child.wait(timeout=10)
 atomic(run/'exit.json',dict(exit_code=code,timed_out=timed_out,paused=paused,exception=error,elapsed_seconds=round(time.monotonic()-start,3)))
 try:result=read(run/'stdout.json')
 except (ValueError,OSError):result={}
 issues=transport_issues(result,code,cid);state=classify(result,code)
 if timed_out:issues.append('timeout_remote_activity_needs_check');state='WAIT_RECONCILE'
 if paused:issues.append('Gon_paused_remote_activity_needs_check');state='WAIT_RECONCILE'
 if error:issues.append('launch_or_monitor_error:'+error);state='WAIT_RECONCILE'
 changed=journal.changed(inputs)
 if changed:issues.append('input_changed:'+','.join(changed));state='WAIT_INPUT_CHANGED'
 artifacts=[]
 for p in outputs:
  if not p.is_file() or p.stat().st_size==0:issues.append('missing_or_empty_artifact:'+str(p.relative_to(root)))
  else:artifacts.append(dict(path=str(p.relative_to(root)),sha256=sha(p)))
 if issues and state=='READY_FOR_OCI_REVIEW':state='WAIT_RECONCILE'
 receipt=dict(task_id=task_id,state=state,conversation_id=result.get('conversation_id') if isinstance(result,dict) else None,model_requested=model,effort_requested=effort,issues=issues,artifacts=artifacts,report=str((run/'receipt.json').relative_to(root)),quality_accepted=False,master_approved=False,scope='Transport and saved-file receipt only. Independent Oci visual/geometry review is required.')
 atomic(run/'receipt.json',receipt);journal.finish(task_id,receipt);return receipt
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--task',required=True);a=p.parse_args();receipt=execute(a.task);print(json.dumps(receipt,ensure_ascii=False));raise SystemExit(0 if receipt['state']=='READY_FOR_OCI_REVIEW' else 1)
