"""Replay a pinned WeightVault inference batch and compare independent tensor/JSON paths."""
import argparse,json,hashlib,struct,sys
from pathlib import Path
import weightvault as w
H=lambda x:hashlib.sha256(x).hexdigest()
def load(p,n):
 with p.open('rb') as f:b=f.read(n+1)
 if len(b)>n:raise ValueError('input too large')
 return b
def replay(directory,batch,checkpoint_pin,batch_pin):
 manifest=load(directory/'manifest.json',10000)
 if H(manifest)!=checkpoint_pin or H(batch)!=batch_pin:raise ValueError('independent checkpoint and batch hashes required')
 data=json.loads(batch)
 out=w.predict(directory,data)
 _,schema,t=w.qualify(directory)
 # Decode the same numerical coefficient table independently from the matching portable JSON.
 j=json.loads(load(directory/'weights.json',20000))
 ref=dict(zip(j['keys'],j['weights'],strict=True))
 mode=j['mode'];count={}
 def independent(x):
  k=x['type'];h=x['hour'];e=x['weekend']
  suffix=str(int(e)) if mode=='weekend' else str(h//6)
  token=k if mode=='type' else k+':'+suffix
  key=mode+'|'+token
  if mode=='global':chosen='global'
  elif key in ref:chosen=key
  elif k in ref:chosen=k
  else:chosen='global'
  kind=('intentional_global_mode' if mode=='global' else 'global_fallback') if chosen=='global' else ('type_fallback' if chosen==k else 'specialized')
  count[kind]=count.get(kind,0)+1
  return ref[chosen]
 vals=[independent(x) for x in data]
 if vals!=[x['historical_reference_reactions'] for x in out['rows']]:raise ValueError('independent coefficient paths disagree')
 blob=(json.dumps(vals,separators=(',',':'),allow_nan=False)+'\n').encode()
 return dict(schema='weightvault.pinned-inference-replay-v1',checkpoint_manifest_sha256=checkpoint_pin,input_sha256=batch_pin,predictions_sha256=H(blob),route_counts=count,rows=len(vals),values_returned=False,authorship_authenticated=False,weights_changed=False)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkpoint',type=Path);p.add_argument('batch',type=Path);p.add_argument('checkpoint_sha256');p.add_argument('batch_sha256');p.add_argument('--verify',type=Path);a=p.parse_args()
 try:
  o=replay(a.checkpoint,load(a.batch,250000),a.checkpoint_sha256,a.batch_sha256)
  b=(json.dumps(o,sort_keys=True,indent=2)+'\n').encode()
  if a.verify:
   if load(a.verify,100000)!=b:raise ValueError('saved receipt differs from exact replay')
   b=(json.dumps(dict(verified=True,receipt_sha256=H(b)),sort_keys=True)+'\n').encode()
  sys.stdout.buffer.write(b)
 except (ValueError,TypeError,KeyError,OSError,struct.error) as e:p.exit(2,'Held: '+str(e)+'\n')
if __name__=='__main__':main()
