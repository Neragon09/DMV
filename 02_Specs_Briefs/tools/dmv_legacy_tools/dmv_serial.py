"""Compatibility CLI: now resource admission per job, never a whole-batch compute mutex."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dmv_resources import ResourcePool,ResourceLease,run
from dmv_process_guard import KillChildrenJob,NamedMutex,alive
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--owner',choices=['oci_head','gemini_body','gemini_worker','oci_review','integration','test'],default='oci_head');p.add_argument('--kind',choices=['auto','metadata','probe','build','validate','preview','render','compute','integration'],default='auto');p.add_argument('--ram-gib',type=float);p.add_argument('--threads',type=int);p.add_argument('--file-lock');p.add_argument('--label',default='');p.add_argument('--wait-seconds',type=float,default=3600);p.add_argument('--status',action='store_true');p.add_argument('--pause-owner',action='store_true');p.add_argument('--resume-owner',action='store_true');p.add_argument('--reason',default='');p.add_argument('command',nargs=argparse.REMAINDER);a=p.parse_args()
 if a.status:print(json.dumps(ResourcePool().status(),ensure_ascii=False));sys.exit(0)
 if a.pause_owner or a.resume_owner:
  if a.pause_owner and a.resume_owner:p.error('Choose one owner control action')
  ResourcePool().set_owner_paused(a.owner,a.pause_owner,a.reason);print('OWNER_PAUSED' if a.pause_owner else 'OWNER_RESUME_ENABLED');sys.exit(0)
 command=a.command[1:] if a.command[:1]==['--'] else a.command
 if not command:p.error('Supply one job command after --')
 if a.file_lock and a.kind!='integration':p.error('--file-lock belongs to an explicit integration/write job')
 sys.exit(run(a.owner,command,a.wait_seconds,kind=a.kind,ram_gib=a.ram_gib,threads=a.threads,file_lock=a.file_lock,label=a.label))
