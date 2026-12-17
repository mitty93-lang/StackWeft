"""Create or replay a bounded, host-diverse human review plan from exact TransitBench evidence."""
import argparse,hashlib,json,sys
from collections import defaultdict,deque
from pathlib import Path
import transit_triage as tri
b=tri.b
PIN='84996e268a5985645c1c8c70c2f569e32ec56c054670a33713793ac2d3d4271f'
def policy(pin):
 if pin!=PIN or tri.sha(tri.POLICY)!=PIN:raise ValueError('exact previous triage policy required')
 return tri.check(b.read(tri.POLICY))
def order(cases):
 grouped=defaultdict(deque)
 for name,host in sorted(cases):grouped[host].append(name)
 ordered=sorted(grouped,key=lambda k:grouped[k][0]);q=deque(ordered)
 while q:
  h=q.popleft()
  yield grouped[h].popleft()
  if grouped[h]:q.append(h)
def handoff(doc,receipt,p,pin,capacity):
 if type(capacity) is not int or not 1<=capacity<=500:raise ValueError('choose explicit review capacity 1..500')
 if p!=policy(pin) or tri.review(p,doc)!=receipt:raise ValueError('receipt differs from exact batch replay')
 hosts={x['kepoi_name']:x['kepid'] for x in doc['objects']}
 eligible=[(x['kepoi_name'],hosts[x['kepoi_name']]) for x in receipt['review_queue'] if x['calibration'] is not None]
 unsupported=sorted(x['kepoi_name'] for x in receipt['review_queue'] if x['calibration'] is None)
 ranked=list(order(eligible));prior_props=len(receipt['proposed_archive_labels'])
 return dict(schema='transitbench-human-review-plan-v1',original_receipt_sha256=b.sha(receipt),
             capacity=capacity,selected=ranked[:capacity],deferred=ranked[capacity:],
             needs_input_review=unsupported,original_proposal_count=prior_props,
             dispatch_performed=False,labels_changed=False)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('batch');p.add_argument('receipt');p.add_argument('policy_sha256');p.add_argument('capacity',type=int);p.add_argument('--verify')
 a=p.parse_args()
 try:
  obj=handoff(b.read(a.batch),b.read(a.receipt),policy(a.policy_sha256),a.policy_sha256,a.capacity)
  if a.verify:
   if b.read(a.verify)!=obj:raise ValueError('plan differs from exact replay')
   obj={'verified':True,'dispatch_performed':False,'plan_sha256':b.sha(obj)}
  sys.stdout.write(b.pack(obj).decode())
 except (ValueError,KeyError,TypeError,OSError) as e:p.exit(2,'Held: '+str(e)+'\n')
if __name__=='__main__':main()
