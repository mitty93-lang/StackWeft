"""Pin and explain where the two frozen climate references gain or lose absolute error."""
import argparse,hashlib,json,sys
from pathlib import Path
from decimal import Decimal as D
from collections import defaultdict
import climateindex as b
import vintage_audit as v
def explain(raw):
 d=json.loads(raw); periods=defaultdict(list)
 for r in d['later']['rows']:
  month=r['month']; y,m=map(int,month.split('-'))
  observed=D(str(r['observed_f']))
  pp=D(str(r['reference_f']['pooled']));ll=D(str(r['reference_f']['linear40']))
  e=abs(observed-pp)-abs(observed-ll)
  periods[f'{y:04d}-Q{(m-1)//3+1}'].append((month,e))
 rows=[dict(period=k,months=len(xs),pooled_lower=sum(z<0 for _,z in xs),linear40_lower=sum(z>0 for _,z in xs),ties=sum(z==0 for _,z in xs),absolute_error_difference_f=str(sum(z for _,z in xs))) for k,xs in sorted(periods.items())]
 total=sum(D(x['absolute_error_difference_f']) for x in rows)
 return dict(schema='climateindex.frozen-reference-error-account.v1',vintage_receipt_sha256=hashlib.sha256(raw).hexdigest(),quarters=rows,annual_absolute_error_difference_f=str(total),pooled_minus_linear40_mean_abs_error_f=str((total/D(12)).quantize(D('0.00000001'))),refit_performed=False,default_changed=False,scope='retrospective accounting, not a model selection rule')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('receipt',type=Path);p.add_argument('sha256');p.add_argument('--verify',type=Path);a=p.parse_args()
 try:
  if a.receipt.stat().st_size>1_000_000:raise ValueError('bounded receipt required')
  raw=a.receipt.read_bytes()
  if hashlib.sha256(raw).hexdigest()!=a.sha256:raise ValueError('independent receipt digest mismatch')
  paths=argparse.Namespace(old=b.DEFAULT_DATA,extended=v.ROOT/'data/noaa-conus-2025-extension.csv',separate=v.ROOT/'data/noaa-conus-2025-separate.csv',frozen_weights=b.DEFAULT_MODEL)
  if raw!=b.format_json(v.audit(paths)).encode():raise ValueError('exact source and model replay required')
  out=(json.dumps(explain(raw),sort_keys=True,indent=2)+'\n').encode()
  if a.verify:
   if a.verify.stat().st_size>100_000 or a.verify.read_bytes()!=out:raise ValueError('exact quarterly report differs')
   out=(json.dumps(dict(verified=True,report_sha256=hashlib.sha256(out).hexdigest()),sort_keys=True)+'\n').encode()
  sys.stdout.buffer.write(out)
 except (OSError,ValueError,KeyError,TypeError) as e:p.exit(2,'Held: '+str(e)+'\n')
if __name__=='__main__':main()
