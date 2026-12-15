"""Build a no-synthesis simulation replay library from pinned NOAA hourly observations."""
import argparse,csv,datetime as dt,gzip,hashlib,io,json,os,re,sys,tempfile,zipfile
from collections import defaultdict
from decimal import Decimal as D,InvalidOperation
from pathlib import Path

CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
KINDS=('hot-bright','warm-humid','reference')
def dump(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def read(path,limit):
    if not path.is_file():raise ValueError('missing source file')
    with path.open('rb') as f:b=f.read(limit+1)
    if len(b)>limit:raise ValueError('input exceeds fixed bound')
    return b
def plan_load(p):
    def unique(l):
        d={}
        for k,v in l:
            if k in d:raise ValueError('duplicate plan keys')
            d[k]=v
        return d
    o=json.loads(read(p,100000),object_pairs_hook=unique)
    if set(o)!={'schema','station','month','reference_year','scenario_year','per_kind','source_reference_sha256','source_scenario_sha256'} or o['schema']!='weatherreplay.plan.v1':
        raise ValueError('unsupported replay plan')
    if type(o['station']) is not str or not re.fullmatch('[0-9]{5}',o['station']) or type(o['month']) is not int or not 1<=o['month']<=12 or type(o['per_kind']) is not int or not 1<=o['per_kind']<=5:
        raise ValueError('invalid station, month or event budget')
    if any(type(o[q]) is not int or not 1900<=o[q]<=2099 for q in ('reference_year','scenario_year')) or o['reference_year']>=o['scenario_year']:
        raise ValueError('reference must predate independently selected replay year')
    for n in ('source_reference_sha256','source_scenario_sha256'):
        if not re.fullmatch('[a-f0-9]{64}',o[n]):raise ValueError('invalid input SHA-256')
    return o
def packed(path,h):
    b=read(path,3_000_000)
    if sha(b)!=h:raise ValueError('source SHA-256 mismatch')
    if b.startswith(b'\x1f\x8b'):
        with gzip.GzipFile(fileobj=io.BytesIO(b)) as p:b=p.read(3_000_001)
        if len(b)>3_000_000:raise ValueError('inflated source exceeds bound')
    return b
def days(b,station,year,month):
    target=f'{year:04}{month:02}';slots=defaultdict(dict);bad=set()
    for line in b.decode('ascii').splitlines():
        if not line.strip():continue
        f=line.split()
        if len(f)!=38 or f[0]!=station or not re.fullmatch('[0-9]{8}',f[1]) or not re.fullmatch('[0-2][0-9][0-5][0-9]',f[2]):
            raise ValueError('wrong station or NOAA hourly02 format')
        end=dt.datetime.strptime(f[1]+f[2],'%Y%m%d%H%M')
        if end.minute!=0:raise ValueError('malformed UTC hour end')
        start=end-dt.timedelta(hours=1)
        if start.strftime('%Y%m')!=target:continue
        date,hour=start.date(),start.hour
        if hour in slots[date]:raise ValueError('duplicate UTC hour')
        t,solar,rh=(D(f[k]) for k in [9,13,26])
        # NOAA temperature average is already agency processed; solar and RH have explicit QC flags.
        if not all(v.is_finite() for v in (t,solar,rh)) or not (-80<=t<=65 and 0<=solar<=1600 and 0<=rh<=100) or f[14]!='0' or f[27]!='0':
            bad.add(date)
        slots[date][hour]=(t,solar,rh)
    from calendar import monthrange
    need=monthrange(year,month)[1]
    valid={str(d):[s[h] for h in range(24)] for d,s in sorted(slots.items()) if len(s)==24 and d not in bad}
    return valid,{'calendar_days':need,'complete_qc_days':len(valid),'excluded_days':need-len(valid),'qc_failed_days':len(bad)}
def stat(q):
    return max(v[0] for v in q),sum(v[1] for v in q),sum(v[2] for v in q)/24
def quantile(v,quarters):
    a=sorted(v)
    return a[(len(a)*quarters+3)//4-1]
def label(metrics,threshold):
    t,s,r=metrics;warm,hot,bright,humid=threshold
    if t>=hot and s>=bright:return KINDS[0]
    if t>=warm and r>=humid:return KINDS[1]
    return KINDS[2]
def csvday(day,rows):
    q=io.StringIO(newline='');w=csv.writer(q,lineterminator='\n')
    w.writerow(['utc_interval_start','temperature_c','global_solar_w_m2','relative_humidity_pct'])
    for hr,data in enumerate(rows):w.writerow([f'{day}T{hr:02}:00:00Z',*[str(x) for x in data]])
    return q.getvalue().encode()
def build(x,reference,scenario):
    p,q=x['reference_year'],x['scenario_year'];m=x['month'];n=x['per_kind']
    old,oldcov=days(reference,x['station'],p,m);test,newcov=days(scenario,x['station'],q,m)
    if min(len(old),len(test))<20:raise ValueError('insufficient complete observed days for one or both months')
    z=[stat(v) for v in old.values()]
    threshold=(quantile([a[0] for a in z],2),quantile([a[0] for a in z],3),quantile([a[1] for a in z],3),quantile([a[2] for a in z],3))
    st={k:stat(v) for k,v in test.items()}
    labs={k:label(v,threshold) for k,v in st.items()}
    order=sorted(st,key=lambda k:(-st[k][0],k))
    chosen={key:[k for k in order if labs[k]==key][:n] for key in KINDS}
    base=order[:len(KINDS)*n]
    complete=all(len(v)==n for v in chosen.values())
    data={};records=[]
    for key in KINDS:
        for d in chosen[key]:
            f=f'replay/{key}-{d}.csv'; raw=csvday(d,test[d]);data[f]=raw; a,b,c=st[d]
            records.append({'kind':key,'date':d,'max_temperature_c':str(a),'solar_hourly_sum_wh_per_m2':str(b),
                            'mean_relative_humidity_pct':str(c.quantize(D('.001'))),'path':f,'sha256':sha(raw),'sample_hours':24})
    r={'schema':'weatherreplay.report.v1','status':'READY' if complete else 'HOLD',
       'author':CREDIT,'station':x['station'],'source':'NOAA USCRN hourly02 observational replay, not forecast or synthesized rows',
       'reference_coverage':oldcov,'scenario_coverage':newcov,'plan_sha256':sha(dump(x)),
       'reference_thresholds':dict(zip(['warm_median_c','hot_p75_c','bright_p75_wh_per_m2','humid_p75_pct'],map(str,threshold))),
       'scenario_available':{k:sum(v==k for v in labs.values()) for k in KINDS},
       'chosen_counts':{k:len(v) for k,v in chosen.items()},
       'heat_only_baseline_counts':{k:sum(labs[d]==k for d in base) for k in KINDS},
       'heat_only_baseline_dates':base,'entries':records}
    data['report.json']=dump(r)
    return r,data
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['produce','verify']);p.add_argument('plan',type=Path);p.add_argument('reference',type=Path);p.add_argument('scenario',type=Path);p.add_argument('result',type=Path)
    a=p.parse_args()
    try:
        x=plan_load(a.plan); refs=packed(a.reference,x['source_reference_sha256']); scenes=packed(a.scenario,x['source_scenario_sha256'])
        r,data=build(x,refs,scenes)
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:
            for n,v in sorted(data.items()):
                q=zipfile.ZipInfo(n,(2026,12,15,0,0,0));q.external_attr=0o100644<<16
                z.writestr(q,v,compress_type=zipfile.ZIP_STORED)
        if a.action=='verify':
            if read(a.result,3_000_000)!=b.getvalue():raise ValueError('replay archive differs from trusted source rebuild')
        else:
            with tempfile.TemporaryDirectory(dir=a.result.parent) as d:
                target=Path(d)/'artifact.zip';target.write_bytes(b.getvalue());os.link(target,a.result)
        sys.stdout.buffer.write(dump(r));return 3 if r['status']=='HOLD' else 0
    except (ValueError,TypeError,KeyError,AttributeError,OSError,EOFError,InvalidOperation) as e:
        print(f'weatherreplay: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
