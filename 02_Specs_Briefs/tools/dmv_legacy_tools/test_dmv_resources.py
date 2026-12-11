"""Real lightweight child-process tests; never load Blender or mutate model artifacts."""
from pathlib import Path
import copy,json,os,subprocess,sys,time,unittest,uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dmv_resources import ResourcePool,run,read,write
from dmv_process_guard import alive
ROOT=Path(__file__).resolve().parents[4];BASE=ROOT/'.runtime/dmv_collaboration'/('resource_tests_'+uuid.uuid4().hex[:8]);BASE.mkdir(parents=True);PY=str(ROOT/'.runtime/python_psf_31210/bin/python.exe');TOOLS=Path(__file__).resolve().parent;worker=BASE/'worker.py';driver=BASE/'driver.py'
worker.write_text("import pathlib,sys,time,json,os\np=pathlib.Path(sys.argv[1]);p.write_text(json.dumps({'pid':os.getpid(),'start':time.time()}));time.sleep(float(sys.argv[2]));q=json.loads(p.read_text());q['end']=time.time();p.write_text(json.dumps(q))\n",encoding='utf8')
driver.write_text("import pathlib,sys,json\nsys.path.insert(0,sys.argv[1]);from dmv_resources import ResourcePool,run\npool=ResourcePool(sys.argv[2],json.loads(pathlib.Path(sys.argv[3]).read_text()),legacy_bridge=False)\nraise SystemExit(run(sys.argv[4],[sys.executable,sys.argv[5],sys.argv[6],sys.argv[7]],kind=sys.argv[8],ram_gib=float(sys.argv[9]),threads=int(sys.argv[10]),file_lock=(sys.argv[11] or None),pool=pool,timeout=8))\n",encoding='utf8')
class SchedulerTests(unittest.TestCase):
 def policy(self,folder,**overrides):
  p=copy.deepcopy(read(ROOT/'P1_DMV_Model/02_Specs_Briefs/specs/DMV_RESOURCE_POLICY.json'));p.update(max_active_jobs=2,cpu_threads_budget=4,ram_reservations_budget_gib=8,physical_headroom_gib=.1,poll_seconds=.03);p.update(overrides);write(folder/'policy.json',p);return p
 def launch(self,folder,owner,duration=.7,ram=.1,threads=1,kind='compute',lock=''):
  output=folder/(owner+'.json');log=(folder/(owner+'.log')).open('w');args=[PY,str(driver),str(TOOLS),str(folder/'registry'),str(folder/'policy.json'),owner,str(worker),str(output),str(duration),kind,str(ram),str(threads),lock];proc=subprocess.Popen(args,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT);return proc,log,output
 def finish(self,item,expected=0):
  proc,log,path=item
  try:self.assertEqual(proc.wait(timeout=12),expected,(path.with_suffix('.log')).read_text(errors='replace'))
  finally:log.close()
  return read(path)
 def paired(self,name,policy,**options):
  folder=BASE/name;folder.mkdir();self.policy(folder,**policy);a=self.launch(folder,'oci_head',**options);b=self.launch(folder,'gemini_body',**options);x,y=self.finish(a),self.finish(b);return folder,x,y
 def test_two_jobs_overlap(self):
  _,a,b=self.paired('parallel',{});self.assertGreater(min(a['end'],b['end'])-max(a['start'],b['start']),.2)
 def test_single_job_policy_serializes_heavy_jobs(self):
  _,a,b=self.paired('one_job',dict(max_active_jobs=1));self.assertTrue(a['end']<=b['start'] or b['end']<=a['start'])
 def test_ram_reservation_queues_only_conflict(self):
  _,a,b=self.paired('ram',dict(ram_reservations_budget_gib=.15));self.assertTrue(a['end']<=b['start'] or b['end']<=a['start'])
 def test_cpu_reservation_queues_only_conflict(self):
  _,a,b=self.paired('cpu',dict(cpu_threads_budget=2),threads=2);self.assertTrue(a['end']<=b['start'] or b['end']<=a['start'])
 def test_shared_file_write_lock(self):
  _,a,b=self.paired('file',{},kind='integration',lock='test_shared_model');self.assertTrue(a['end']<=b['start'] or b['end']<=a['start'])
 def test_owner_pause_kills_owned_child_but_not_other_owner(self):
  folder=BASE/'pause';folder.mkdir();policy=self.policy(folder);pool=ResourcePool(folder/'registry',policy,legacy_bridge=False);item=self.launch(folder,'oci_head',duration=30);deadline=time.time()+8
  while not item[2].exists() and time.time()<deadline:time.sleep(.02)
  self.assertTrue(item[2].exists());child=read(item[2])['pid'];pool.set_owner_paused('oci_head',True,'test pause');proc,log,_=item
  try:self.assertNotEqual(proc.wait(timeout=5),0)
  finally:log.close()
  self.assertFalse(alive(child));other=self.launch(folder,'gemini_body',duration=.05);self.finish(other)
 def test_wrapper_crash_drops_stale_reservation_and_child(self):
  folder=BASE/'crash';folder.mkdir();policy=self.policy(folder);item=self.launch(folder,'oci_head',duration=30);deadline=time.time()+8
  while not item[2].exists() and time.time()<deadline:time.sleep(.02)
  self.assertTrue(item[2].exists());child=read(item[2])['pid'];item[0].terminate();item[0].wait(timeout=5);item[1].close();deadline=time.time()+3
  while alive(child) and time.time()<deadline:time.sleep(.02)
  self.assertFalse(alive(child));self.finish(self.launch(folder,'gemini_body',duration=.05));pool=ResourcePool(folder/'registry',policy,legacy_bridge=False);self.assertEqual(pool.status()['active'],[])
 def test_child_exit_code_is_preserved(self):
  folder=BASE/'exit';folder.mkdir();policy=self.policy(folder);pool=ResourcePool(folder/'registry',policy,legacy_bridge=False);code=run('test',[PY,'-c','raise SystemExit(7)'],kind='compute',ram_gib=.05,threads=1,pool=pool);self.assertEqual(code,7);records=list((folder/'registry/runs').glob('*.json'));self.assertEqual(read(records[0])['result'],'failed')
if __name__=='__main__':
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(SchedulerTests);result=unittest.TextTestRunner(verbosity=2).run(suite);report=dict(success=result.wasSuccessful(),tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),artifact_directory=str(BASE.relative_to(ROOT)),scope='Actual lightweight child-process overlap, resource-budget queuing, file-lock serialization, per-owner stop, crash cleanup and exit-code forwarding; not a two-Blender performance benchmark');write(BASE/'report.json',report);write(ROOT/'.runtime/dmv_collaboration/resource_scheduler_test_report.json',report);raise SystemExit(0 if result.wasSuccessful() else 1)
