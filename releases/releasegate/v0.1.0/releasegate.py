"""Offline model-change decision evidence for approved SparseLoom packs."""
import argparse, math, os, platform, re, sqlite3, sys, time, tracemalloc
from pathlib import Path
from collections import Counter
import localbatch as l
from vendor import sparseloom as s
SCHEMA='stackweft.releasegate.policy.v1'
def bounded_ratio(n,d): return round(n/d,10)
def check(policy):
 l.fields(policy,('schema','baseline','candidate','source','holdout','min_cohort','max_accuracy_drop','max_recall_drop','p95_limit_ms','peak_limit_bytes'))
 if policy['schema']!=SCHEMA:raise ValueError('unknown policy')
 for x in ('baseline','candidate','source','holdout'):l.pin(policy[x])
 if policy['baseline']==policy['candidate']:raise ValueError('versions must be distinct')
 for x in ('max_accuracy_drop','max_recall_drop'):
  if type(policy[x]) not in (int,float) or not 0<=policy[x]<=1:raise ValueError('invalid drop threshold')
 for x in ('min_cohort','p95_limit_ms','peak_limit_bytes'):
  if type(policy[x]) is not int or not 1<=policy[x]<=100_000_000:raise ValueError('invalid resource/support threshold')
 return policy
def evaluate(p,b,c,archive):
 if l.digest(l.bounded(archive))!=p['source']:raise ValueError('source pin mismatch')
 a,dev,held,_=s.split(s.benchmark_rows(archive))
 if s.sha(s.enc(held))!=p['holdout']:raise ValueError('holdout mismatch')
 models=[]
 for k,v in [('baseline',b),('candidate',c)]:
  _,m,f,x=l.load_pack(v,p[k])
  if x.fmt!='sparseloom-json-v1' or m['provenance_sha256']!=p['source']:raise ValueError('incompatible source or model format')
  native=l.decode(f['weights.json'])
  if native['source_sha256']!=s.sha(s.enc(a)) or l.decode(f['evaluation.json'])['heldout_sha256']!=p['holdout']:raise ValueError('fit or original holdout binding mismatch')
  models.append(x)
 truth=[y for y,_ in held]
 if models[0].obj.classes!=models[1].obj.classes or set(truth)!=set(models[0].obj.classes):raise ValueError('label coverage or order mismatch')
 data={'rows':[x for _,x in held]}
 pred=[[z['class'] for z in m.score(data)['predictions']] for m in models]
 counts=Counter(truth)
 wins=Counter((x==y,z==y) for x,z,y in zip(*pred,truth))
 cohorts={}
 reasons=[]
 for y in sorted(counts):
  n=counts[y];v=[sum(assigned==label==y for assigned,label in zip(j,truth)) for j in pred]
  cohorts[y]={'support':n,'baseline_correct':v[0],'candidate_correct':v[1],'recall_delta':bounded_ratio(v[1]-v[0],n)}
  if n<p['min_cohort']:reasons.append('insufficient:'+y)
  if (v[0]-v[1])/n>p['max_recall_drop']:reasons.append('recall:'+y)
 bc=wins[True,True]+wins[True,False];cc=wins[True,True]+wins[False,True]
 if (bc-cc)/len(held)>p['max_accuracy_drop']:reasons.append('accuracy')
 top={'rows':len(held),'baseline_correct':bc,'candidate_correct':cc,'baseline_only':wins[True,False],'candidate_only':wins[False,True],'cohorts':cohorts,
      'source_sha256':p['source'],'holdout_sha256':p['holdout'],'predictions_sha256':l.digest(l.enc(pred))}
 return top,reasons,models,data
def measure(models,data):
 out=[]
 for m in models:
  result=m.score(data);times=[]
  for _ in range(11):
   t=time.perf_counter_ns();now=m.score(data);times.append(time.perf_counter_ns()-t)
   if now!=result:raise ValueError('unstable prediction')
  tracemalloc.start()
  try:
   now=m.score(data); _,peak=tracemalloc.get_traced_memory()
  finally:tracemalloc.stop()
  if now!=result:raise ValueError('unstable measured prediction')
  out.append({'p50_ns':sorted(times)[5],'p95_ns':max(times),'peak_python_bytes':peak,'sample_count':11})
 return dict(zip(('baseline','candidate'),out))
def decision(p,quality,why,measures):
 m=measures['candidate'];reasons=why[:]
 if m['p95_ns']>p['p95_limit_ms']*1_000_000:reasons.append('p95_latency')
 if m['peak_python_bytes']>p['peak_limit_bytes']:reasons.append('peak_python_allocations')
 return {'schema':'stackweft.releasegate.report.v1','attribution':l.CREDIT,'policy':p,'quality':quality,'timing':measures,'decision':'HOLD' if reasons else 'PASS','reasons':reasons}
def ledger(path,write=None):
 c=sqlite3.connect(path)
 try:
  with c:
   c.execute('CREATE TABLE IF NOT EXISTS decisions(seq INTEGER PRIMARY KEY, prior TEXT NOT NULL, digest TEXT NOT NULL UNIQUE, report BLOB NOT NULL)')
   c.execute('BEGIN IMMEDIATE')
   last='0'*64
   for idx,(i,p,d,r) in enumerate(c.execute('SELECT seq,prior,digest,report FROM decisions ORDER BY seq'),1):
    if idx!=i or p!=last or l.digest(p.encode()+r)!=d:raise ValueError('change register chain mismatch')
    last=d
   if write is not None:
    r=l.enc(write);d=l.digest(last.encode()+r)
    c.execute('INSERT INTO decisions(prior,digest,report) VALUES(?,?,?)',(last,d,r));last=d
   return {'entries':c.execute('SELECT count(*) FROM decisions').fetchone()[0],'head_sha256':last}
 finally:c.close()
def main():
 a=argparse.ArgumentParser(description=__doc__); sub=a.add_subparsers(dest='cmd',required=True)
 p=sub.add_parser('replay');p.add_argument('record',type=Path);p.add_argument('baseline',type=Path);p.add_argument('candidate',type=Path);p.add_argument('archive',type=Path)
 p=sub.add_parser('gate')
 for k in ('policy','baseline','candidate','archive','register'):p.add_argument(k,type=Path)
 v=sub.add_parser('verify-register');v.add_argument('register',type=Path);v.add_argument('--expected-head')
 x=a.parse_args()
 try:
  if x.cmd=='verify-register':
   if not x.register.is_file(): raise ValueError('register not found')
   z=ledger(x.register)
   if x.expected_head is not None and z['head_sha256']!=l.pin(x.expected_head):raise ValueError('external head pin mismatch')
   z['external_head_verified']=x.expected_head is not None
  elif x.cmd=='replay':
   r=l.decode(l.bounded(x.record));p=check(r['policy']);q,why,_,_=evaluate(p,x.baseline,x.candidate,x.archive)
   for v in r['timing'].values():
    l.fields(v,('p50_ns','p95_ns','peak_python_bytes','sample_count'))
    if any(type(y) is not int or y<=0 for y in v.values()) or v['p95_ns']<v['p50_ns'] or v['sample_count']!=11:raise ValueError('invalid measured resource evidence')
   if set(r['timing'])!={'baseline','candidate'}:raise ValueError('missing resource evidence')
   d=decision(p,q,why,r['timing']);r.pop('register',None)
   if d!=r:raise ValueError('record does not replay')
   z={'replayed':True,'decision':d['decision'],'measurement_reused':True,'report_sha256':l.digest(l.enc(d))}
  else:
   p=check(l.decode(l.bounded(x.policy)));q,why,m,data=evaluate(p,x.baseline,x.candidate,x.archive)
   z=decision(p,q,why,measure(m,data));z['register']=ledger(x.register,z)
  sys.stdout.buffer.write(l.enc(z))
  return 3 if x.cmd=='gate' and z.get('decision')=='HOLD' else 0
 except (ValueError,KeyError,TypeError,OSError,sqlite3.Error,RecursionError,OverflowError,l.zipfile.BadZipFile) as e:
  print(e,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
