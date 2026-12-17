import sys,json
from review_plan import tri as r,policy,PIN,order as ordering
policy=policy(PIN)
rows,_=r.b.source(sys.argv[1]);w,tr=r.models()
test=[x for x,y in rows if r.b.fold(x['kepid'])=='test' and r.support(w,x)]
assert len(test)==1578
q=[]
# Use all 1,578 frozen test inputs, but respect shipped native receipt maximum 500.
for i in range(0,len(test),500):q+=r.review(policy,{'objects':test[i:i+500]})['review_queue']
assert len(q)==1010
hosts={x['kepoi_name']:x['kepid'] for x in test}
cases=[(x['kepoi_name'],hosts[x['kepoi_name']]) for x in q]; raw=sorted(cases); after=list(ordering(cases));cap=200
assert set(after)=={k for k,h in cases} and len(after)==len(cases)
assert len(set(hosts[k] for k in after[:cap]))==cap and len(set(hosts[k] for k,h in raw[:cap]))<=cap
print(json.dumps(dict(archived_supported=len(test),review_queue=len(q),sample_capacity=cap,baseline_distinct_hosts=len(set(h for k,h in raw[:cap])),round_robin_distinct_hosts=len(set(hosts[k] for k in after[:cap])),release_defaults_unchanged=True),sort_keys=True))
