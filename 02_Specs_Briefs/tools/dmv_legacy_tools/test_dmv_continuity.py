"""Continuity integration tests with real lightweight processes; no Gemini/Blender calls."""
from pathlib import Path
import json,os,subprocess,sys,threading,time,unittest,uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dmv_continuity import Journal,atomic,read,sha,process_stamp
from dmv_gemini_control import execute,transport_issues
ROOT=Path(__file__).resolve().parents[4]
BASE=ROOT/'.runtime'/('dmv_continuity_tests_'+uuid.uuid4().hex[:8]);BASE.mkdir(parents=True)
FAKE=BASE/'fake_cli.py'
FAKE.write_text("""from pathlib import Path
import sys,json,time
args=sys.argv[1:];q=json.loads(args[args.index('--print')+1].split('\\n\\n--- Oci task paths (authoritative) ---\\n')[0]);mode=q['mode'];log=Path('invocations.log')
with log.open('a') as f:f.write('called\\n')
cid=args[args.index('--conversation')+1] if '--conversation' in args else 'fake-session'
if mode in ['quota','rate','auth']:
 code={'quota':'RESOURCE_EXHAUSTED','rate':'429','auth':'UNAUTHENTICATED'}[mode];print(json.dumps(dict(status='ERROR',conversation_id=cid,error=dict(code=code),response='')));raise SystemExit(0)
if mode=='denied':print(json.dumps(dict(status='SUCCESS',conversation_id=cid,response='',denied_actions=[{'action':'command'}])));raise SystemExit(0)
if mode=='empty':print(json.dumps(dict(status='SUCCESS',conversation_id=cid,response='')));raise SystemExit(0)
if mode=='wait':time.sleep(q.get('seconds',1))
values=json.loads(Path('input.json').read_text())['values'];Path('result.json').write_text(json.dumps(dict(sum=sum(values),count=len(values))))
if mode=='partial':raise SystemExit(1)
if mode=='mutate':Path('input.json').write_text('{}')
if mode=='wrong':cid='wrong-session'
print(json.dumps(dict(status='SUCCESS',conversation_id=cid,response='READY_FOR_REVIEW')))
""",encoding='utf8')
class ContinuityTests(unittest.TestCase):
 def setUp(self):
  self.root=BASE/self._testMethodName;self.root.mkdir();self.work=self.root/'.runtime/work';self.work.mkdir(parents=True);atomic(self.work/'input.json',dict(values=[1,2,3]));self.j=Journal(self.root);self.j.resume('Isolated test only');self.config=self.root/'control.json';atomic(self.config,dict(cli='unused',runtime='.runtime/runs'))
 def packet(self,mode='success',task_id='T1',**overrides):
  prompt=self.work/(task_id+'_prompt.txt');prompt.write_text(json.dumps(dict(mode=mode)),encoding='utf8');p=dict(task_id=task_id,workdir='.runtime/work',prompt_file=str(prompt),model='fake-model',component='synthetic',inputs=['.runtime/work/input.json'],expected_artifacts=['.runtime/work/result.json'],allowed_commands=[],timeout_seconds=4,conversation_id='test-session');p.update(overrides);path=self.root/(task_id+'.json');atomic(path,p);return path
 def run_task(self,p):return execute(p,root=self.root,config_path=self.config,cli_prefix=[sys.executable,str(FAKE)],observe=False)
 def plan(self):
  run=self.root/'.runtime/crash';run.mkdir(exist_ok=True);return dict(run_directory='.runtime/crash',inputs=[dict(path='.runtime/work/input.json',sha256=sha(self.work/'input.json'))],expected_artifacts=['.runtime/work/result.json'])
 def dead_controller(self):
  def op(d):d['tasks']['T1'].update(controller_pid=999999,controller_stamp=1)
  self.j._edit(op)
 def test_success_is_review_only_and_replay_does_not_call_again(self):
  p=self.packet();r=self.run_task(p);self.assertEqual(r['state'],'READY_FOR_OCI_REVIEW');self.assertFalse(r['quality_accepted']);self.assertEqual(read(self.work/'result.json')['sum'],6);again=self.run_task(p);self.assertTrue(again['replayed']);self.assertEqual(len((self.work/'invocations.log').read_text().splitlines()),1)
 def test_file_grants_are_explicit_and_task_scoped(self):
  r=self.run_task(self.packet());settings=read(self.root/Path(r['report']).parent/'session_settings.json');rules=settings['permissions']['allow'];self.assertIn('read_file('+(self.work/'input.json').as_posix()+')',rules);self.assertIn('write_file('+(self.work/'result.json').as_posix()+')',rules);self.assertFalse(any('*' in x for x in rules))
 def test_sent_prompt_contains_absolute_granted_paths(self):
  r=self.run_task(self.packet());run=self.root/Path(r['report']).parent;sent=(run/'sent_prompt.txt').read_text();manifest=json.loads(sent.split('\n\n--- Oci task paths (authoritative) ---\n')[1]);self.assertEqual(manifest['workdir'],str(self.work));self.assertIn(str(self.work/'input.json'),manifest['read_existing_files']);self.assertIn(str(self.work/'result.json'),manifest['write_new_files']);self.assertEqual(manifest['allowed_commands'],[]);self.assertNotIn(str(self.work/'result.json'),manifest['read_existing_files'])
 def test_write_grant_outside_task_directory_is_rejected(self):
  p=self.packet(write_files=['control.json'])
  with self.assertRaises(ValueError):self.run_task(p)
 def test_model_alias_effort_conflict_rejected_before_dispatch(self):
  atomic(self.config,dict(cli='unused',runtime='.runtime/runs',model_profiles={'difficult':{'model':'fake-model','effort':'high'}}))
  with self.assertRaises(ValueError):self.run_task(self.packet(effort='medium'))
  self.assertFalse((self.work/'invocations.log').exists());self.assertIsNone(self.j.lookup('T1'))
 def test_empty_success_is_not_completion(self):self.assertEqual(self.run_task(self.packet('empty'))['state'],'WAIT_RECONCILE')
 def test_quota_wait_persists_across_coordinator_resume(self):
  self.assertEqual(self.run_task(self.packet('quota'))['state'],'WAIT_GEMINI_QUOTA');self.j.resume('Coordinator is back');self.assertEqual(self.j.snapshot()['control']['worker_wait'],'WAIT_GEMINI_QUOTA')
  with self.assertRaises(RuntimeError):self.run_task(self.packet('success','T2'))
 def test_rate_limit_is_not_assumed_quota(self):self.assertEqual(self.run_task(self.packet('rate'))['state'],'WAIT_RATE_LIMIT')
 def test_auth_is_not_assumed_quota(self):self.assertEqual(self.run_task(self.packet('auth'))['state'],'WAIT_AUTH')
 def test_denied_tool_is_not_success(self):self.assertEqual(self.run_task(self.packet('denied'))['state'],'WAIT_PERMISSION')
 def test_wrong_conversation_rejected(self):self.assertEqual(self.run_task(self.packet('wrong'))['state'],'WAIT_RECONCILE')
 def test_changed_input_after_worker_is_rejected(self):self.assertEqual(self.run_task(self.packet('mutate'))['state'],'WAIT_INPUT_CHANGED')
 def test_user_pause_never_cleared_by_heartbeat(self):
  self.j.pause('Gon stopped');p=self.packet()
  with self.assertRaises(RuntimeError):self.j.touch()
  with self.assertRaises(RuntimeError):self.run_task(p)
  self.assertFalse((self.work/'invocations.log').exists())
 def test_expired_lease_is_unknown_coordinator_interruption(self):
  j=Journal(self.root,clock=lambda:10**12);self.assertEqual(j.snapshot()['coordinator_state'],'WAIT_COORDINATOR')
  with self.assertRaises(RuntimeError):j.register('T1','digest',self.plan())
  self.assertIsNone(j.snapshot()['control']['worker_wait'])
 def test_stale_output_is_never_overwritten(self):
  (self.work/'result.json').write_text('previous');p=self.packet()
  with self.assertRaises(ValueError):self.run_task(p)
  self.assertEqual((self.work/'result.json').read_text(),'previous')
 def test_pending_review_blocks_next_task(self):
  self.run_task(self.packet());p=self.packet(task_id='T2',expected_artifacts=[])
  with self.assertRaises(RuntimeError):self.run_task(p)
 def test_changed_artifact_blocks_independent_acceptance(self):
  self.run_task(self.packet());(self.work/'result.json').write_text('changed');e=self.work/'review.json';atomic(e,dict(visual='synthetic'))
  with self.assertRaises(RuntimeError):self.j.review('T1','ACCEPTED_FOR_NEXT_STAGE',e)
 def test_independent_review_required_and_recorded(self):
  self.run_task(self.packet());e=self.work/'review.json';atomic(e,dict(scope='Synthetic reviewer test only'));self.j.review('T1','CHANGES_REQUIRED',e);row=self.j.lookup('T1');self.assertEqual(row['state'],'CHANGES_REQUIRED');self.assertFalse(row['master_approved'])
 def test_existing_child_is_not_relaunched(self):
  self.j.register('T1','digest',self.plan());child=subprocess.Popen([sys.executable,'-c','import time;time.sleep(.8)']);self.j.running('T1',child.pid);self.dead_controller()
  try:self.assertEqual(self.j.reconcile()['T1'],'WAIT_EXISTING_PROCESS')
  finally:child.wait(timeout=5)
  self.assertEqual(self.j.reconcile()['T1'],'WAIT_RECONCILE')
 def test_completed_orphan_output_recovers_without_rerun(self):
  plan=self.plan();self.j.register('T1','digest',plan);self.dead_controller();atomic(self.work/'result.json',dict(sum=6));atomic(self.root/'.runtime/crash/stdout.json',dict(status='SUCCESS',response='done',conversation_id='existing-session'));self.assertEqual(self.j.reconcile()['T1'],'RECOVERY_REVIEW_REQUIRED');self.assertFalse((self.work/'invocations.log').exists())
 def test_observer_survives_controller_absence_and_makes_no_ai_calls(self):
  self.j.register('T1','digest',self.plan());self.dead_controller();p=subprocess.Popen([sys.executable,str(ROOT/'P1_DMV_Model/02_Specs_Briefs/tools/dmv_legacy_tools/dmv_continuity.py'),'watch','--root',str(self.root),'--seconds','.4','--poll','.04'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
  _,err=p.communicate(timeout=5);self.assertEqual(p.returncode,0,err.decode());self.assertEqual(self.j.lookup('T1')['state'],'WAIT_RECONCILE');self.assertFalse((self.work/'invocations.log').exists())
 def test_timeout_is_not_auto_retried(self):
  p=self.packet('wait',timeout_seconds=.1);r=self.run_task(p);self.assertEqual(r['state'],'WAIT_RECONCILE')
  with self.assertRaises(RuntimeError):self.run_task(p)
 def test_path_escape_is_rejected(self):
  p=self.packet(expected_artifacts=['../outside.json'])
  with self.assertRaises(ValueError):self.run_task(p)
 def test_recovery_needs_evidence(self):
  with self.assertRaises(ValueError):self.j.clear_worker_wait('missing.json')
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ContinuityTests));report=dict(success=result.wasSuccessful(),tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),artifacts=str(BASE.relative_to(ROOT)),scope='Synthetic real subprocess and durable state tests; no Gemini tokens, no Blender, no DMV visual acceptance.');atomic(BASE/'report.json',report);atomic(ROOT/'.runtime/dmv_collaboration/continuity_test_report.json',report);raise SystemExit(0 if result.wasSuccessful() else 1)
