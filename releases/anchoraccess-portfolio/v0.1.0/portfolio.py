"""AnchorAccess Portfolio Desk: explicit local static-document revision review."""
import argparse,hashlib,html,io,json,os,re,sys,tempfile,zipfile
from pathlib import Path,PurePosixPath
from stat import S_IFREG,S_IFMT
ROOT=Path(__file__).resolve().parent
UP=ROOT/'upstream'
CREDIT='Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'
MANIFEST='5f9005664248aeaa7700fade40d8d184b670cdf3ecaf9e1786317b3351de35f6'
SCHEMA='anchoraccess.portfolio.v1'
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return (json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def dec(raw):
 def unique(pairs):
  d={}
  for k,v in pairs:
   if k in d:raise ValueError('duplicate JSON field')
   d[k]=v
  return d
 return json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def keys(x,names):
 if type(x)is not dict or set(x)!=set(names.split()):raise ValueError('unexpected fields')
def pin(x):
 if type(x)is not str or not re.fullmatch('[0-9a-f]{64}',x):raise ValueError('exact SHA-256 required')
 return x
def read(path,limit):
 p=Path(path)
 if p.is_symlink()or not p.is_file():raise ValueError('regular local input required')
 with p.open('rb')as f:b=f.read(limit+1)
 if len(b)>limit:raise ValueError('input limit exceeded')
 return b
def native():
 m=read(UP/'SHA256SUMS',4096)
 if UP.is_symlink()or sha(m)!=MANIFEST:raise ValueError('native source manifest mismatch')
 selected={'anchoraccess.py','LICENSE','PROVENANCE.md','RULES.md','W3C-EVIDENCE.json'}
 for line in m.decode('ascii').splitlines():
  h,n=line.split('  ',1)
  if n in selected:
   if sha(read(UP/n,4_000_000))!=h:raise ValueError('native selected source mismatch')
   selected.remove(n)
 if selected:raise ValueError('missing original selected source')
 sys.path.insert(0,str(UP));import anchoraccess
 return anchoraccess
def relpath(name):
 if type(name)is not str or len(name)>170 or not re.fullmatch(r'[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*(?:/[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*)*\.html?',name):raise ValueError('explicit safe relative HTML path required')
 return PurePosixPath(name)
def file_at(root,name):
 p=relpath(name);r=Path(root)
 if r.is_symlink()or not r.is_dir():raise ValueError('regular local folder required')
 for i in range(1,len(p.parts)+1):
  if r.joinpath(*p.parts[:i]).is_symlink():raise ValueError('linked input not accepted')
 return r.joinpath(*p.parts)
def matrix(before,after,request):
 req=dec(request);keys(req,'title pages')
 title= req['title'];pages=req['pages']
 if type(title)is not str or not 1<=len(title)<=100 or title.strip()!=title or not title.isprintable()or type(pages)is not list or not 1<=len(pages)<=40:raise ValueError('title or page count invalid')
 a=native();rows=[];seen=set();total={'before_findings':0,'after_findings':0,'introduced':0,'resolved':0,'retained':0,'removed_findings':0,'new_pages':0,'removed_pages':0};nbytes=0
 for row in pages:
  keys(row,'path before_sha256 after_sha256');name=row['path'];relpath(name)
  if name.casefold()in seen:raise ValueError('duplicate or cross-platform alias path')
  seen.add(name.casefold())
  b,h=row['before_sha256'],row['after_sha256']
  if b is None and h is None:raise ValueError('page cannot be absent in both')
  reports=[]
  for root,expected in ((before,b),(after,h)):
   f=file_at(root,name)
   if expected is None:
    if f.exists()or f.is_symlink():raise ValueError('declared absent but page exists')
    reports.append(None);continue
   raw=read(f,4_000_000);nbytes+=len(raw)
   if nbytes>32_000_000:raise ValueError('combined page bytes limit')
   if sha(raw)!=pin(expected):raise ValueError('page pin mismatch')
   reports.append(a.audit(raw,name))
  rb,ra=reports;bc=len(rb['findings'])if rb else 0;ac=len(ra['findings'])if ra else 0
  total['before_findings']+=bc;total['after_findings']+=ac
  if rb is not None and ra is not None:
   d=a.compare(rb,ra);status='unchanged_bytes'if b==h else 'compared'
   intro,resolved,retained=d['introduced'],d['resolved'],d['retained']
  elif rb is None:
   import collections
   counts=collections.Counter(a.fingerprint(f)for f in ra['findings'])
   intro=[{'rule':k[0],'node':k[1],'detail':k[2],'count':v}for k,v in sorted(counts.items())];resolved=[];retained=0;status='new_page';total['new_pages']+=1
  else:
   intro=[];resolved=[];retained=0;status='removed_page';total['removed_pages']+=1;total['removed_findings']+=bc
  total['introduced']+=sum(x['count']for x in intro);total['resolved']+=sum(x['count']for x in resolved);total['retained']+=retained
  rows.append(dict(row,status=status,before_findings=bc,after_findings=ac,introduced=intro,resolved=resolved,retained=retained))
 if total['before_findings']!=total['resolved']+total['retained']+total['removed_findings']or total['after_findings']!=total['introduced']+total['retained']:raise ValueError('finding conservation mismatch')
 return {'schema':SCHEMA,'credit':CREDIT,'title':title,'request_sha256':sha(request),'pages':rows,'totals':total,'review_status':'new_findings'if total['introduced']else 'no_new_findings','raw_source_html_included':False}
def output(before,after,request):
 r=matrix(before,after,read(request,64000));data=enc(r);e=lambda v:html.escape(str(v),quote=True)
 h=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><title>'+e(r['title'])+'</title><style>body{font:16px system-ui;padding:1em;max-width:900px;margin:auto}table{border-collapse:collapse}td,th{border:1px solid #aaa;padding:.5em}small{overflow-wrap:anywhere}</style></head><body><main><h1>'+e(r['title'])+'</h1><p>'+e(CREDIT)+'</p><p>Offline static accessibility candidates. Removed pages are not counted as fixes. No browser, screen reader or WCAG conformance result.</p><h2>Portfolio summary</h2><ul>']
 for k,v in r['totals'].items():h.append('<li>'+e(k)+': '+e(v)+'</li>')
 h.append('</ul><h2>Reviewed pages</h2><table><caption>Exact selected page comparison</caption><thead><tr><th scope="col">Page</th><th scope="col">Status</th><th scope="col">Before</th><th scope="col">After</th><th scope="col">New</th><th scope="col">Fixed on matched page</th></tr></thead><tbody>')
 for x in r['pages']:h.append('<tr><th scope="row">'+e(x['path'])+'</th><td>'+e(x['status'])+'</td><td>'+e(x['before_findings'])+'</td><td>'+e(x['after_findings'])+'</td><td>'+e(sum(y['count']for y in x['introduced']))+'</td><td>'+e(sum(y['count']for y in x['resolved']))+'</td></tr>')
 h.append('</tbody></table><h2>Changed finding candidates</h2>')
 for x in r['pages']:
  h.append('<article><h3>'+e(x['path'])+'</h3><small>Before '+e(x['before_sha256'])+'<br>After '+e(x['after_sha256'])+'</small>')
  for k in ('introduced','resolved'):
   h.append('<h4>'+e(k)+'</h4><ul>')
   for f in x[k]:h.append('<li>'+e(f['rule'])+' × '+e(f['count'])+' — '+e(f['node'])+' '+e(f['detail'])+'</li>')
   h.append('</ul>')
  h.append('</article>')
 h.append('</main></body></html>');files={'portfolio.json':data,'review.html':''.join(h).encode()};files['SHA256SUMS']=''.join(f'{sha(v)}  {k}\n'for k,v in sorted(files.items())).encode();buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w')as z:
  for k,v in sorted(files.items()):
   zi=zipfile.ZipInfo(k,(2020,1,1,0,0,0));zi.create_system=3;zi.external_attr=0o100600<<16;z.writestr(zi,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 return r,sha(data),buf.getvalue()
def write(path,data):
 p=Path(path)
 if p.exists()or p.is_symlink()or not p.parent.is_dir():raise ValueError('fresh local output required')
 with tempfile.TemporaryDirectory(dir=p.parent)as t:
  q=Path(t)/'review.zip';q.write_bytes(data);q.chmod(0o600);os.link(q,p)
def main():
 ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='action',required=True)
 for mode in ('preview','export','verify'):
  q=sub.add_parser(mode)
  for arg in ('before','after','request'):q.add_argument(arg)
  if mode=='export':q.add_argument('confirmation');q.add_argument('output')
  if mode=='verify':q.add_argument('output')
 a=ap.parse_args()
 try:
  r,c,b=output(a.before,a.after,a.request)
  if a.action=='preview':result={'confirmation':c,'review':r}
  else:
   if a.action=='export':
    if pin(a.confirmation)!=c:raise ValueError('confirmation mismatch')
    write(a.output,b)
   elif read(a.output,32_000_000)!=b:raise ValueError('exact portfolio replay mismatch')
   result={'status':'verified','sha256':sha(b),'bytes':len(b),'review_status':r['review_status'],'totals':r['totals']}
  print(json.dumps(result,indent=2,ensure_ascii=True));return 0
 except (OSError,TypeError,ValueError,KeyError,UnicodeError,RecursionError,OverflowError)as e:ap.exit(2,'Held: '+ascii(str(e))+'\n')
if __name__=='__main__':raise SystemExit(main())
