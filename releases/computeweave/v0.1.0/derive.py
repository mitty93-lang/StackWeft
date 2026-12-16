"""Read saved public jobs responses and derive authored stress-scenario input."""
import hashlib,json,sys
from datetime import datetime
from pathlib import Path
D=Path(sys.argv[1])
ids=json.loads((D/'runlist.json').read_bytes())
actual=[]
for r in sorted(ids,key=lambda x:x['id']):
 p=D/f'activ-{r["id"]}.json';raw=p.read_bytes()
 jj=json.loads(raw)['jobs'];assert len(jj)==1
 j=jj[0];assert j['run_id']==r['id'] and j['head_sha']==r['head_sha'] and j['name']=='verify' and j['conclusion']=='success'
 span=int((datetime.fromisoformat(j['completed_at'])-datetime.fromisoformat(j['started_at'])).total_seconds());assert span>0
 actual.append(dict(id=j['run_id'],head=j['head_sha'],attempt=r['run_attempt'],seconds=span,started=j['started_at'],completed=j['completed_at'],source_sha256=hashlib.sha256(raw).hexdigest()))
out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
d=dict(capacity=2,blackouts=[[80,115,1]],jobs=[dict(id=f"run-{r['id']}",arrival=0,duration=r['seconds'],deadline=1400 if i<7 else 260,slots=1,after=[]) for i,r in enumerate(actual)])
for n,o in [('actual-jobs',actual),('workload',d)]: (out/(n+'.json')).write_text(json.dumps(o,sort_keys=True,indent=2)+'\n')
