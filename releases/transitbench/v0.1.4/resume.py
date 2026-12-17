"""Read manually acknowledged progress for an exact saved TransitBench plan; stdout only."""
import argparse,json,hashlib,sys
from datetime import datetime,timezone
def enc(o):return (json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(o):return hashlib.sha256(enc(o)).hexdigest()
def hook(p):
 d={}
 for k,v in p:
  if k in d:raise ValueError('duplicate JSON key')
  d[k]=v
 return d
def stamp(x):
 if type(x) is not str:raise ValueError('UTC timestamp required')
 t=datetime.strptime(x,'%Y-%m-%dT%H:%M:%SZ')
 if t.strftime('%Y-%m-%dT%H:%M:%SZ')!=x:raise ValueError('noncanonical UTC')
 return t
def resume(plan,ack,plan_pin,ack_pin,at):
 if sha(plan)!=plan_pin or sha(ack)!=ack_pin:raise ValueError('plan or acknowledgment pin mismatch')
 if set(plan)!={'schema','original_receipt_sha256','capacity','selected','deferred','needs_input_review','original_proposal_count','dispatch_performed','labels_changed'} or plan['schema']!='transitbench-human-review-plan-v1' or plan['dispatch_performed'] is not False or plan['labels_changed'] is not False:raise ValueError('unexpected source scope')
 if set(ack)!={'plan','completed','purpose','window'} or ack['plan']!=plan_pin or ack['purpose']!='manual_progress_only':raise ValueError('acknowledgment not scoped to this plan')
 if type(ack['window']) is not list or len(ack['window'])!=2:raise ValueError('window required')
 a,b=map(stamp,ack['window']);t=stamp(at)
 if not a<=t<b:raise ValueError('acknowledgment not active')
 groups=[plan[k] for k in ('selected','deferred','needs_input_review')]
 if any(type(g) is not list or any(type(x) is not str for x in g) for g in groups):raise ValueError('malformed plan')
 allids=sum(groups,[])
 if len(set(allids))!=len(allids) or type(plan['capacity']) is not int or not 1<=plan['capacity']<=500 or len(groups[0])>plan['capacity']:raise ValueError('invalid plan roster')
 done=ack['completed']
 if type(done) is not list or any(type(x) is not str for x in done) or len(set(done))!=len(done) or not set(done)<=set(groups[0]):raise ValueError('mark only selected records once')
 return dict(schema='transitbench-local-progress-v1',plan_sha256=plan_pin,acknowledgment_sha256=ack_pin,manual_completed_count=len(done),remaining_selected=[x for x in groups[0] if x not in done],deferred=groups[1],needs_input_review=groups[2],labels_changed=False,dispatch_performed=False)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--plan-sha256',required=True);p.add_argument('--ack-sha256',required=True)
 p.add_argument('--as-of',help='historical replay time; default actual current UTC')
 a=p.parse_args()
 try:
  raw=sys.stdin.buffer.read(262145)
  if len(raw)>262144:raise ValueError('bounded input required')
  d=json.loads(raw,object_pairs_hook=hook)
  if set(d)!={'plan','ack'}:raise ValueError('expected only plan and ack')
  t=a.as_of or datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
  out=resume(d['plan'],d['ack'],a.plan_sha256,a.ack_sha256,t)
  if a.as_of:
   for k in ('remaining_selected','deferred','needs_input_review'):out[k+'_count']=len(out.pop(k))
   out['historical_replay']=True
  else:out['historical_replay']=False
  sys.stdout.buffer.write(enc(out))
 except (ValueError,TypeError,KeyError,OSError) as e:p.exit(2,'Held: '+str(e)+'\n')
if __name__=='__main__':main()
