"""Reconcile and benchmark historical aggregate Treasury operating cash reports."""
import argparse,collections,datetime as dt,gzip,hashlib,io,json,statistics,sys
from pathlib import Path
ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
PIN='4f1c95edf0c4f0e5aab1bfd8038f31832f6c962baff0cb39fc3140bb42595f22'
NAMES={'Treasury General Account (TGA) Opening Balance':'opening','Total TGA Deposits (Table II)':'deposits','Total TGA Withdrawals (Table II) (-)':'withdrawals','Treasury General Account (TGA) Closing Balance':'closing'}
COLS={'opening','deposits','withdrawals','closing'}
def enc(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p):
 if p.stat().st_size>2_000_000:raise ValueError('input exceeds size limit')
 return p.read_bytes()
def project(raw):
 if sha(raw)!=PIN:raise ValueError('source SHA-256 mismatch')
 d=collections.defaultdict(dict)
 for x in json.loads(raw)['data']:
  n=NAMES.get(x['account_type'])
  if not n:continue
  day=x['record_date'];dt.date.fromisoformat(day)
  if n in d[day]:raise ValueError('duplicate source field')
  d[day][n]=int(x['open_today_bal'])
 result=[{'date':day,**r} for day,r in sorted(d.items())]
 checked(result)
 return result
def checked(rows):
 if type(rows) is not list or not 1<=len(rows)<=5000:raise ValueError('invalid rows')
 prior=''
 for x in rows:
  if type(x) is not dict or set(x)!=COLS|{'date'}:raise ValueError('missing or unexpected fields')
  d=x['date']
  if dt.date.fromisoformat(d).isoformat()!=d or d<=prior:raise ValueError('dates must be unique and ordered')
  if any(type(x[k]) is not int or abs(x[k])>10**9 for k in COLS):raise ValueError('invalid integer millions')
  prior=d
 return rows
def audit(rows,tol):
 if not 0<=tol<=10:raise ValueError('tolerance must be 0–10 million')
 d=[]
 for x in checked(rows):
  err=x['opening']+x['deposits']-x['withdrawals']-x['closing']
  d.append({'date':x['date'],'residual_millions':err,'pass':abs(err)<=tol})
 return {'checked':len(d),'failed':sum(not x['pass'] for x in d),'rows':d}
def bucket(s):
 d=dt.date.fromisoformat(s)
 return f'{d.weekday()}:{int(d.day>=25)}'
def predict(w,f):
 if w.get('attribution')!=ATTR or w.get('source_sha256')!=PIN or set(f)!={'date','prior_closing'} or type(f['prior_closing']) is not int:raise ValueError('invalid model or forecast input')
 return {'date':f['date'],'historical_forecast_millions':f['prior_closing']+w['changes'].get(bucket(f['date']),0)}
def snapshot(p):
 b=read(p)
 if b.startswith(b'\x1f\x8b'):
  with gzip.GzipFile(fileobj=io.BytesIO(b)) as z:b=z.read(2_000_001)
  if len(b)>2_000_000:raise ValueError('expanded data too large')
 return checked(json.loads(b))
def train(rows,out):
 pairs=[(a,b) for a,b in zip(rows,rows[1:]) if (dt.date.fromisoformat(b['date'])-dt.date.fromisoformat(a['date'])).days<=7]
 fit=[(a,b) for a,b in pairs if b['date']<'2024-01-01']
 hold=[(a,b) for a,b in pairs if b['date']>='2024-01-01']
 g=collections.defaultdict(list)
 for a,b in fit:g[bucket(b['date'])].append(b['closing']-a['closing'])
 w={'attribution':ATTR,'source_sha256':PIN,'changes':{k:round(statistics.median(v)) for k,v in g.items() if len(v)>=8}}
 def f(a,b):return {'date':b['date'],'prior_closing':a['closing']}
 e={'train':len(fit),'heldout':len(hold),'heldout_sha256':sha(enc(hold)),
    'model_mae_millions':round(statistics.mean(abs(b['closing']-predict(w,f(a,b))['historical_forecast_millions']) for a,b in hold),6),
    'prior_close_mae_millions':round(statistics.mean(abs(b['closing']-a['closing']) for a,b in hold),6)}
 q=f(*hold[0]);out.mkdir()
 for n,x in [('weights',w),('evaluation',e),('fixture',q),('fixture-result',predict(w,q))]:(out/(n+'.json')).write_bytes(enc(x))
 return e
def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
 a=s.add_parser('project');a.add_argument('source',type=Path)
 a=s.add_parser('audit');a.add_argument('snapshot',type=Path);a.add_argument('--tolerance',type=int,default=2)
 a=s.add_parser('train');a.add_argument('snapshot',type=Path);a.add_argument('out',type=Path)
 a=s.add_parser('predict');a.add_argument('weights',type=Path);a.add_argument('fixture',type=Path)
 q=p.parse_args()
 try:
  n=0
  if q.cmd=='project':r=project(read(q.source))
  elif q.cmd=='audit':r=audit(snapshot(q.snapshot),q.tolerance);n=int(bool(r['failed']))
  elif q.cmd=='train':r=train(snapshot(q.snapshot),q.out)
  else:r=predict(json.loads(read(q.weights)),json.loads(read(q.fixture)))
  sys.stdout.buffer.write(enc(r));return n
 except (ValueError,TypeError,KeyError,OSError,EOFError) as e:print(e,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
