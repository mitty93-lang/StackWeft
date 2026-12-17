"""Produce or verify an exact citation-bearing ReportWeft artifact without publishing it."""
import argparse,hashlib,json,sys
from pathlib import Path
import reportweft as orig
H=lambda b:hashlib.sha256(b).hexdigest()
def generate(indicator,countries,weights,country,start,end,pin):
 raw,w=orig.read(weights)
 if raw!=pin or w['schema']!='reportweft.weights.v1' or w['attribution']!=orig.AUTHOR:raise ValueError('exact independent weight pin required')
 state,d,labels=orig.data(indicator,countries)
 if state!=w['source']:raise ValueError('one or both source snapshots differ')
 md=orig.report(d,labels,country,start,end,w)
 return dict(schema='reportweft.pinned-report/v1',report_md=md,report_sha256=H(md.encode()),source=state,weights_sha256=pin,scope=dict(country=country,start=start,end=end),published=False)
def sample(fixture,weights,fixture_pin,weight_pin):
 fh,x=orig.read(fixture);wh,w=orig.read(weights)
 if fh!=fixture_pin or wh!=weight_pin or w.get("schema")!="reportweft.weights.v1":raise ValueError("exact fixture and weight pins required")
 d={k:{int(y):v for y,v in a.items()} for k,a in x['data'].items()}
 md=orig.report(d,x['labels'],x['country'],x['start'],x['end'],w)
 return dict(schema='reportweft.pinned-example/v1',report_md=md,report_sha256=H(md.encode()),fixture_sha256=fh,weights_sha256=wh,scope='subset_example_not_full_source_replay',published=False)
def main():
 p=argparse.ArgumentParser(description=__doc__);m=p.add_subparsers(dest='mode',required=True)
 a=m.add_parser('report');a.add_argument('indicator',type=Path);a.add_argument('countries',type=Path);a.add_argument('weights',type=Path);a.add_argument('weights_sha256');a.add_argument('country');a.add_argument('start',type=int);a.add_argument('end',type=int)
 b=m.add_parser('example');b.add_argument('fixture',type=Path);b.add_argument('fixture_sha256');b.add_argument('weights',type=Path);b.add_argument('weights_sha256')
 for k in (a,b):k.add_argument('--verify',type=Path)
 a=p.parse_args()
 try:
  o=generate(a.indicator,a.countries,a.weights,a.country,a.start,a.end,a.weights_sha256) if a.mode=='report' else sample(a.fixture,a.weights,a.fixture_sha256,a.weights_sha256)
  data=orig.enc(o).encode()
  if a.verify:
   with a.verify.open('rb') as f: supplied=f.read(65537)
   if supplied!=data:raise ValueError('report envelope differs from exact source replay')
   data=orig.enc(dict(verified=True,envelope_sha256=H(data),scope=o['schema'],published=False)).encode()
  sys.stdout.buffer.write(data)
 except (ValueError,KeyError,OSError,TypeError) as e:p.exit(2,'Held: '+str(e)+'\n')
if __name__=='__main__':main()
