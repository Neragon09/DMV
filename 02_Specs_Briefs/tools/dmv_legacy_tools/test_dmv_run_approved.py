"""Reviewed-code worker regression tests, synthetic only; no Gemini/Blender calls."""
from pathlib import Path
import importlib.util,json,sys,unittest,uuid
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import dmv_run_approved as worker
from dmv_continuity import Journal,atomic,sha
ROOT=Path(__file__).resolve().parents[4];BASE=ROOT/'.runtime'/('approved_worker_tests_'+uuid.uuid4().hex[:8]);BASE.mkdir()
class WorkerTests(unittest.TestCase):
 def setUp(self):
  self.root=BASE/self._testMethodName;self.root.mkdir();self.original=worker.ROOT;worker.ROOT=self.root;self.j=Journal(self.root);self.j.resume('Isolated worker test');self.script=self.root/'synthetic.py';self.script.write_text("from pathlib import Path\nPath('out.json').write_text('complete')\n",encoding='utf8');self.review=self.root/'P1_DMV_Model/06_Archive/DMV_Reviews_And_Archive/briefs_and_tools_legacy/OCI_REVIEW/review.json';cmd=[sys.executable,str(self.script)];atomic(self.review,dict(reviewer='Oci',producer='Gemini',decision='ALLOW_ONE_TRIAL_BUILD',script='synthetic.py',script_sha256=sha(self.script),command=cmd));self.task=self.root/'task.json';atomic(self.task,dict(task_id='trial',component='test',review=str(self.review),command=cmd,inputs=['synthetic.py'],expected_artifacts=['out.json'],timeout_seconds=5))
 def tearDown(self):worker.ROOT=self.original
 def run_job(self):
  with patch.object(Journal,'ensure_observer',return_value=None):return worker.execute(self.task)
 def test_approved_job_executes_with_no_model_call(self):
  r=self.run_job();self.assertEqual(r['state'],'READY_FOR_OCI_REVIEW');self.assertEqual(r['model_calls'],0);self.assertFalse(r['quality_accepted']);self.assertEqual((self.root/'out.json').read_text(),'complete')
 def test_hash_changed_script_is_rejected(self):
  self.script.write_text('raise RuntimeError()')
  with self.assertRaises(ValueError):self.run_job()
 def test_missing_oci_authorization_is_rejected(self):
  d=json.loads(self.review.read_text());d['reviewer']='Gemini';atomic(self.review,d)
  with self.assertRaises(ValueError):self.run_job()
 def test_pause_still_blocks_local_job(self):
  self.j.pause('Gon stopped')
  with self.assertRaises(RuntimeError):self.run_job()
 def test_native_model_wait_preserved_while_approved_local_job_finishes(self):
  self.j._edit(lambda d:d['control'].update(worker_wait='WAIT_GEMINI_QUOTA'));r=self.run_job();self.assertEqual(r['state'],'READY_FOR_OCI_REVIEW');self.assertEqual(self.j.snapshot()['control']['worker_wait'],'WAIT_GEMINI_QUOTA')
 def test_duplicate_job_reuses_result_without_running_again(self):
  self.run_job();r=self.run_job();self.assertTrue(r['replayed'])
if __name__=='__main__':
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(WorkerTests));atomic(BASE/'report.json',dict(success=r.wasSuccessful(),tests=r.testsRun,scope='Synthetic subprocess worker checks only'));raise SystemExit(0 if r.wasSuccessful() else 1)
