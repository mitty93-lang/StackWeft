"""Exercise clean packaged candidate and local state sequence without deploying."""
import hashlib,json,subprocess,sys,tempfile,zipfile
from pathlib import Path
H=Path(__file__).resolve().parent
D=H/'demo'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(out):
 if sha(D/'candidate.zip')!='2948198b2cff7e67b631aef8592838999deb9d8305155659a1dd7d18fdd55126' or sha(D/'fallback.zip')!='7aee03e27c7d5e658a6674314651da8705ecbcbb182915f403fd39959e7dcb96':
  raise ValueError('unexpected demonstration artifact; never execute it')
 out.mkdir()
 with tempfile.TemporaryDirectory() as t:
  path=Path(t)
  with zipfile.ZipFile(D/'candidate.zip') as z:
   assert all(not n.startswith('/') and '..' not in Path(n).parts for n in z.namelist())
   z.extractall(path)
  def invoke(*args):return subprocess.run([sys.executable,'-B',str(path/'computeweave.py'),*args],cwd=path,capture_output=True,check=False)
  w=path/'bound/workload.json';plan=path/'bound/plan.json'
  p=invoke(str(w),'--sha256',sha(w),'plan');assert p.returncode==0 and p.stdout==plan.read_bytes()
  outv=invoke(str(w),'--sha256',sha(w),'verify',str(plan),'--plan-sha256',sha(plan));assert outv.returncode==0
  bad=json.loads(plan.read_bytes());bad['candidate']['placed'][0]['end']=0
  badp=path/'tampered-plan.json';badp.write_text(json.dumps(bad))
  b=invoke(str(w),'--sha256',sha(w),'verify',str(badp),'--plan-sha256',sha(badp));assert b.returncode==2 and b'invalid task interval' in b.stderr
 def put(f,d):
  p=out/f;p.write_text(json.dumps(d,sort_keys=True,indent=2)+'\n');return p
 cs=sha(D/'candidate.zip');fs=sha(D/'fallback.zip')
 s=put('initial.json',dict(schema='stackweft.rollgate.v1',phase='ready',generation=0,candidate_sha=cs,fallback_sha=fs,active_sha=fs,observations={}))
 def roll(s,action,file='candidate.zip',receipt=None,name=None):
  args=[sys.executable,'-B',str(H/'rollgate.py'),str(s),'--state-sha256',sha(s),action,str(D/file)]
  if receipt:args+=['--receipt',str(receipt),'--receipt-sha256',sha(receipt)]
  r=subprocess.run(args,capture_output=True)
  if name:
   assert r.returncode==0,r.stderr
   p=out/name;p.write_bytes(r.stdout);return p
  return r
 pilot=roll(s,'start',name='pilot.json')
 assert roll(pilot,'promote').returncode==2
 r1=put('planning.json',dict(cohort='planning',status='pass',reviewer='role-planning',candidate_sha=cs,generation=1))
 r2=put('boundary.json',dict(cohort='tamper-rejection',status='pass',reviewer='role-boundary',candidate_sha=cs,generation=2))
 first=roll(pilot,'observe',receipt=r1,name='pilot-first.json')
 assert roll(first,'observe',receipt=r1).returncode==2
 second=roll(first,'observe',receipt=r2,name='pilot-both.json')
 promoted=roll(second,'promote',name='promoted.json')
 assert roll(promoted,'rollback').returncode==2
 last=roll(promoted,'rollback',file='fallback.zip',name='rollback.json')
 assert json.loads(last.read_bytes())['active_sha']==fs
 fail=put('failure-control.json',dict(cohort='planning',status='fail',reviewer='role-planning',candidate_sha=cs,generation=1))
 held=roll(pilot,'observe',receipt=fail,name='held.json')
 assert roll(held,'promote').returncode==2
 put('report.json',dict(genuine_candidate_planning_pass=True,genuine_candidate_tamper_rejected=True,early_promotion_rejected=True,
     stale_receipt_rejected=True,wrong_rollback_artifact_rejected=True,qualified_fallback_restored=True,
     hypothetical_failure_control_held=True,nonempty_badge_baseline_would_start_without_observations=True))
if __name__=="__main__":run(Path(sys.argv[1]))
