"""LocalBatch Co-Review Desk: explicit passive recipient reconciliation, no scoring."""
import argparse,csv,hashlib,html,io,json,os,re,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
UPSTREAM="a7398a7f444e1e7f0f76f028dd6f3a79e634a6dad375ab7159bfe2ba9e5b8299"
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return (json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def unique(items):
 d={}
 for k,v in items:
  if k in d:raise ValueError("duplicate JSON field")
  d[k]=v
 return d
def dec(b):return json.loads(b.decode('utf-8'),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite JSON")))
def keys(x,fields):
 if type(x)is not dict or set(x)!=set(fields.split()):raise ValueError("unexpected fields")
def pin(x):
 if type(x)is not str or not re.fullmatch("[0-9a-f]{64}",x):raise ValueError("exact lowercase SHA-256 required")
 return x
def read(p,limit):
 p=Path(p)
 if p.is_symlink()or not p.is_file():raise ValueError("regular local file required")
 with p.open('rb')as f:b=f.read(limit+1)
 if len(b)>limit:raise ValueError("input too large")
 return b
def native():
 u=ROOT/'upstream';b=read(u/'SHA256SUMS',4096)
 if u.is_symlink()or sha(b)!=UPSTREAM:raise ValueError("native manifest mismatch")
 for line in b.decode().splitlines():
  h,n=line.split('  ',1)
  if Path(n).name!=n or sha(read(u/n,2_000_000))!=h:raise ValueError("native file mismatch")
 sys.path.insert(0,str(u));import workbench
 return workbench
def two_selections(delivery,delivery_pin,left,left_pin,right,right_pin):
 w=native();packet=w.load_packet(delivery,pin(delivery_pin))
 def read_selection(path,p):
  raw=read(path,100000)
  if sha(raw)!=pin(p):raise ValueError("independent selection pin mismatch")
  return w.selection(packet,w.strict(raw))
 l=read_selection(left,left_pin);r=read_selection(right,right_pin)
 # Distinct author roles are labels only; equal bytes are allowed and never authenticate identity.
 def by(rows):return {(x['source_name'],x['source_row']):x for x in rows}
 ld,rd=by(l),by(r);order={n:i for i,n in enumerate(packet['ordered'])};rows=[]
 if len(set(ld)|set(rd))>2000:raise ValueError("combined selected row bound")
 for k in sorted(set(ld)|set(rd),key=lambda k:(order[k[0]],k[1])):
  a=ld.get(k);b=rd.get(k);x=a or b
  lt=a['tag']if a else None;rt=b['tag']if b else None
  status="left_only"if b is None else "right_only"if a is None else "agreement"if lt==rt else "conflict_hold"
  fields={n:x[n]for n in ('source_name','source_sha256','source_row','model_row','model','version','model_pin')}
  rows.append(dict(fields,left_tag=lt,right_tag=rt,status=status))
 report={'schema':'stackweft.co-review.comparison.v1','credit':CREDIT,'delivery_sha256':delivery_pin,'left_selection_sha256':left_pin,'right_selection_sha256':right_pin,'delivery_rows':packet['receipt']['rows'],'selected_union_rows':len(rows),'unselected_rows':packet['receipt']['rows']-len(rows),'status_counts':{n:sum(x['status']==n for x in rows)for n in ('agreement','conflict_hold','left_only','right_only')},'rows':rows}
 return report
def resolution(report,raw):
 d=dec(raw);keys(d,"comparison_sha256 decisions")
 if d['comparison_sha256']!=sha(enc(report)):raise ValueError("comparison provenance mismatch")
 conflicts={(x['source_name'],x['source_row']):x for x in report['rows']if x['status']=='conflict_hold'}
 if type(d['decisions'])is not list or len(d['decisions'])!=len(conflicts):raise ValueError("one explicit choice required per conflict")
 choices={}
 for x in d['decisions']:
  keys(x,"source_name source_row choice")
  if type(x['source_name'])is not str or type(x['source_row'])is not int:raise ValueError("invalid decision row")
  k=(x['source_name'],x['source_row'])
  if k not in conflicts or k in choices or x['choice'] not in ('left','right','hold'):raise ValueError("invalid conflict choice")
  choices[k]=x['choice']
 return choices
def payload(report,raw):
 choices=resolution(report,raw);out=[]
 for x in report['rows']:
  k=(x['source_name'],x['source_row']);state=x['status'];choice=choices.get(k)
  tag=x['left_tag']if choice=='left'else x['right_tag']if choice=='right'else None
  disposition='explicit_left'if choice=='left'else 'explicit_right'if choice=='right'else 'hold'if choice=='hold'else 'no_reconciliation_needed'if state=='agreement'else 'one_side_only'
  out.append(dict(x,conflict_choice=choice,selected_conflict_tag=tag,disposition=disposition))
 r={'schema':'stackweft.co-review.report.v1','credit':CREDIT,'comparison_sha256':sha(enc(report)),'resolution_sha256':sha(raw),'delivery_sha256':report['delivery_sha256'],'left_selection_sha256':report['left_selection_sha256'],'right_selection_sha256':report['right_selection_sha256'],'delivery_rows':report['delivery_rows'],'selected_union_rows':report['selected_union_rows'],'unselected_rows':report['unselected_rows'],'status_counts':report['status_counts'],'conflicts_chosen':sum(v in ('left','right')for v in choices.values()),'conflicts_held':sum(v=='hold'for v in choices.values()),'rows':out,'approval_created':False,'prediction_values_included':False}
 data=enc(r);buf=io.StringIO(newline='');w=csv.DictWriter(buf,fieldnames=list(out[0]),lineterminator='\n');w.writeheader();w.writerows(out)
 es=lambda v:html.escape('—'if v is None else str(v),quote=True)
 h=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\';style-src \'unsafe-inline\'"><title>LocalBatch co-review</title><style>body{font:16px system-ui;margin:1rem}table{border-collapse:collapse}td,th{padding:.4rem;border:1px solid #888;text-align:left}div{overflow:auto}code{overflow-wrap:anywhere}</style></head><body><main><h1>LocalBatch co-review</h1><p>'+es(CREDIT)+'</p><p>Manual review annotations only. No model approval, inference or prediction values are included.</p><p>Delivery SHA-256: <code>'+es(r['delivery_sha256'])+'</code></p><p>Selected rows '+str(r['selected_union_rows'])+' / '+str(r['delivery_rows'])+'; remaining conflicts held '+str(r['conflicts_held'])+'</p><div><table><caption>Exact source-relative annotations</caption><thead><tr><th scope="col">Source</th><th scope="col">Row</th><th scope="col">Model</th><th scope="col">Left tag</th><th scope="col">Right tag</th><th scope="col">Status</th><th scope="col">Choice</th><th scope="col">Chosen tag</th></tr></thead><tbody>']
 for x in out:
  h.append('<tr>'+''.join('<td>'+es(x[k])+'</td>'for k in ('source_name','source_row','model','left_tag','right_tag','status','conflict_choice','selected_conflict_tag'))+'</tr>')
 h.append('</tbody></table></div></main></body></html>');files={'reconciliation.json':data,'annotations.csv':buf.getvalue().encode(),'review.html':''.join(h).encode()}
 files['SHA256SUMS']=''.join(f'{sha(v)}  {k}\n'for k,v in sorted(files.items())).encode()
 zbuf=io.BytesIO()
 with zipfile.ZipFile(zbuf,'w')as z:
  for n,b in sorted(files.items()):
   i=zipfile.ZipInfo(n,(2020,1,1,0,0,0));i.create_system=3;i.external_attr=0o100600<<16;z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 return r,sha(data),zbuf.getvalue()
def write(p,b):
 p=Path(p)
 if p.exists()or p.is_symlink()or not p.parent.is_dir()or p.parent.is_symlink():raise ValueError("fresh destination required")
 with tempfile.TemporaryDirectory(dir=p.parent)as d:
  q=Path(d)/'review';q.write_bytes(b);q.chmod(0o600);os.link(q,p)
def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
 for name in ('compare','preview','export','verify'):
  q=s.add_parser(name);q.add_argument('delivery');q.add_argument('delivery_sha256');q.add_argument('left');q.add_argument('left_sha256');q.add_argument('right');q.add_argument('right_sha256')
  if name!='compare':q.add_argument('resolution')
  if name=='export':q.add_argument('confirmation');q.add_argument('output')
  if name=='verify':q.add_argument('packet')
 a=p.parse_args()
 try:
  report=two_selections(a.delivery,a.delivery_sha256,a.left,a.left_sha256,a.right,a.right_sha256)
  if a.cmd=='compare':out={'comparison_sha256':sha(enc(report)),'comparison':report}
  else:
   r,c,b=payload(report,read(a.resolution,200000))
   if a.cmd=='preview':out={'confirmation':c,'reconciliation':r}
   else:
    if a.cmd=='export':
     if pin(a.confirmation)!=c:raise ValueError("explicit reconciliation confirmation mismatch")
     write(a.output,b)
    elif read(a.packet,4_000_000)!=b:raise ValueError("reconciliation differs from exact source replay")
    out={'status':'verified','bytes':len(b),'sha256':sha(b),'selected_union_rows':r['selected_union_rows'],'conflicts_held':r['conflicts_held']}
  print(json.dumps(out,ensure_ascii=True,indent=2));return 0
 except (ValueError,TypeError,KeyError,UnicodeError,OSError,OverflowError,ArithmeticError,RecursionError,zipfile.BadZipFile,RuntimeError)as e:p.exit(2,"Held: "+ascii(str(e))+'\n')
if __name__=='__main__':raise SystemExit(main())
