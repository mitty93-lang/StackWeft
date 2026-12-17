import sys,json,hashlib
from pathlib import Path
from decimal import Decimal,ROUND_HALF_UP
from datetime import datetime,timedelta
import argparse
import thermolite_bands as b
H=lambda x:hashlib.sha256(x).hexdigest()
D=Path(__file__).resolve().parent/"verified-run"
def episodes(rows,key):
    runs=[];previous=None
    for x in rows:
        if x["inside"].get(key) is not False:previous=None;continue
        at=datetime.fromisoformat(x["target_utc"])
        if previous is not None and at-previous==timedelta(minutes=15): runs[-1]+=1
        else:runs.append(1)
        previous=at
    return runs
def operator(raw):
    if H(raw)!=b.ARCHIVE:raise ValueError("expected exact public UCI original archive (see README)")
    w=(D/"weights.json").read_bytes()
    ev=json.loads((D/"evaluation.json").read_bytes())
    return b.study(raw,w,ev),w
def report(a):
    study,w=operator(a)
    if study!=json.loads((D/"band-study.json").read_bytes()):raise ValueError("bundled study mismatch")
    _,late=b.core.source(a)
    f=b.forecast(b.core.serialize_csv(late),w)
    actual={b.core.timestamp(t):v[0] for t,v in late.items()}
    r=b.apply(f,study,actual)['records']
    fs={x.get('target_utc'):x for x in f['samples'] if x.get('target_utc')}
    I=lambda x:int((Decimal(str(x))*10**6).to_integral_value(rounding=ROUND_HALF_UP))
    def one(k,rad):
     misses=[]; checks=0
     for x in r:
      if k not in x['inside']:continue
      t=x['target_utc'];obs=I(actual[t]);mid=I(fs[t][k]);delta=obs-mid
      assert x['inside'][k]==(abs(delta)<=rad) and x['bands_micro_c'][k]==[mid-rad,mid+rad]
      checks+=1
      if abs(delta)>rad:misses.append((datetime.fromisoformat(t),delta))
     runs=[]
     for t,d in misses:
      if runs and t-runs[-1][-1][0]==timedelta(minutes=15):runs[-1].append((t,d))
      else:runs.append([(t,d)])
     assert [len(x) for x in runs]==episodes(r,k)
     assert checks==1200
     return dict(checked_residuals=checks,misses=len(misses),episodes=len(runs),max_consecutive_samples=max(map(len,runs)),above=sum(d>0 for _,d in misses),below=sum(d<0 for _,d in misses))
    o={k:one(k,rad) for k,rad in zip(b.METHODS,study['radius_micro_c'])}
    o['interval_semantics']='exact observed 15-minute neighbors only; missing times break runs'
    o['other_forecast_records_not_evaluated']=len(r)-1200
    from collections import Counter
    times=sorted(late)
    delta=Counter(str(int((y-x).total_seconds())) for x,y in zip(times,times[1:]))
    if max(delta,key=delta.get)!='900':raise ValueError('unexpected observed sampling geometry')
    o['observed_spacing_seconds_counts']=dict(delta)
    o['weights_changed']=False
    return o

def main():
    p=argparse.ArgumentParser(description='Read-only ThermoLite archived excursion review')
    p.add_argument('uci_zip',type=Path);a=p.parse_args()
    try:print(json.dumps(report(b.take(a.uci_zip,2_000_000)),sort_keys=True,separators=(',',':')))
    except (ValueError,OSError) as e:p.exit(2,f'Held: {e}\n')
if __name__=='__main__':main()
