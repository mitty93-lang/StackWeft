"""ReadingGuide Editions Studio: explicit local participant/facilitator handoffs."""
import argparse,hashlib,html,io,json,os,re,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
UPSTREAM="17637c1bb6349ad6d1b1566e923cd4566090b8c1304518edacd70a7d685f0f7d"
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return (json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def unique(pairs):
 d={}
 for k,v in pairs:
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
 u=ROOT/'upstream';m=u/'SHA256SUMS';b=read(m,8192)
 if u.is_symlink()or sha(b)!=UPSTREAM:raise ValueError("native source manifest mismatch")
 for line in b.decode().splitlines():
  h,n=line.split('  ',1);q=u/n
  if any(p.is_symlink()for p in (q,q.parent))or sha(read(q,2_000_000))!=h:raise ValueError("native source mismatch")
 sys.path.insert(0,str(u));import guide
 return guide
def parent(packet,expected,notes,plan,gid,version):
 g=native();pin(expected);g.valid_id(gid)
 if type(version)is not int or not 1<=version<=200:raise ValueError("invalid guide version")
 nb=read(notes,2_000_000);pb=read(plan,2_000_000);native_notes=g.notes(nb);spec=g.plan(pb,native_notes)
 rec={'guide':gid,'version':version,'parent':version-1 or None,'notes_sha256':sha(nb),'plan_sha256':sha(pb),'material':g.material(native_notes,spec)}
 raw=read(packet,4_000_000)
 if sha(raw)!=expected or raw!=g.bundle(rec):raise ValueError("original reading guide exact replay mismatch")
 return rec
def section_data(rec):
 entries=[]
 for i,s in enumerate(rec['material']['sections'],1):
  n=s['note'];q=s['question']
  entries.append({'position':i,'heading':s['heading'],'note_id':n['id'],'note_revision':n['rev'],'reading_title':n['title'],'reading':n['note'],'question':q,'question_sha256':sha(q.encode('utf-8'))})
 return entries
def facilitator_plan(raw,expected,entries):
 d=dec(raw);keys(d,"guide_sha256 sections")
 if d['guide_sha256']!=expected:raise ValueError("facilitator guide pin mismatch")
 if type(d['sections'])is not list or len(d['sections'])!=len(entries):raise ValueError("one explicit facilitator record required per guide section")
 out={}
 for a in d['sections']:
  keys(a,"note_id note_revision question_sha256 discussion_points")
  n=a['note_id'];rev=pin(a['note_revision']);q=pin(a['question_sha256']);points=a['discussion_points']
  if type(n)is not str or n in out or type(points)is not list or not 1<=len(points)<=8:raise ValueError("invalid facilitator section")
  if any(type(x)is not str or not 1<=len(x)<=1000 or x!=x.strip()or not x.isprintable()for x in points):raise ValueError("invalid authored discussion points")
  out[n]=(rev,q,points)
 for s in entries:
  n=s['note_id']
  if n not in out or out[n][:2]!=(s['note_revision'],s['question_sha256']):raise ValueError("facilitator section provenance mismatch")
 return out
def payload(role,parent_path,expected,notes,plan,gid,version,keypath=None):
 rec=parent(parent_path,expected,notes,plan,gid,version);entries=section_data(rec)
 r={'schema':'readingguide.edition.v1','credit':CREDIT,'role':role,'guide':gid,'version':version,'guide_sha256':expected,'notes_sha256':rec['notes_sha256'],'plan_sha256':rec['plan_sha256'],'title':rec['material']['title'],'sections':entries}
 if role=='facilitator':
  if keypath is None:raise ValueError("explicit authored facilitator file required")
  k=read(keypath,300000);p=facilitator_plan(k,expected,entries);r['facilitator_sha256']=sha(k)
  for s in entries:s['discussion_points']=p[s['note_id']][2]
 elif role!='participant'or keypath is not None:raise ValueError("participant cannot accept a facilitator key")
 jb=enc(r);es=lambda s:html.escape(str(s),quote=True)
 heading='Participant reading edition' if role=='participant'else 'Facilitator edition — keep separate'
 h=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\';style-src \'unsafe-inline\'"><title>'+es(heading)+'</title><style>body{font:16px/1.6 system-ui;max-width:850px;margin:auto;padding:1rem}article{border:1px solid #bbb;padding:1rem;margin:1rem 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit}small{overflow-wrap:anywhere}@media print{article{break-inside:avoid}}</style></head><body><main><h1>'+es(heading)+'</h1><h2>'+es(r['title'])+'</h2><p>'+es(CREDIT)+'</p>']
 for x in entries:
  h.append('<article><h3>'+str(x['position'])+'. '+es(x['heading'])+'</h3><p><strong>'+es(x['reading_title'])+'</strong></p><pre>'+es(x['reading'])+'</pre><h4>Discussion question</h4><pre>'+es(x['question'])+'</pre>')
  if role=='facilitator':h.append('<h4>Teacher-authored discussion points</h4><ul>'+''.join('<li>'+es(v)+'</li>'for v in x['discussion_points'])+'</ul>')
  else:h.append('<p>Response notes: __________________________________</p>')
  h.append('<small>Source note '+es(x['note_id'])+' · revision '+es(x['note_revision'])+' · question '+es(x['question_sha256'])+'</small></article>')
 h.append('</main></body></html>');files={'edition.json':jb,'reading.html':''.join(h).encode()}
 files['SHA256SUMS']=''.join(f'{sha(b)}  {n}\n'for n,b in sorted(files.items())).encode()
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w')as z:
  for n,b in sorted(files.items()):
   i=zipfile.ZipInfo(n,(2020,1,1,0,0,0));i.create_system=3;i.external_attr=0o100600<<16;z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 return r,sha(jb),buf.getvalue()
def write(p,b):
 p=Path(p)
 if p.exists()or p.is_symlink()or not p.parent.is_dir():raise ValueError("fresh output required")
 with tempfile.TemporaryDirectory(dir=p.parent)as d:
  q=Path(d)/'edition';q.write_bytes(b);q.chmod(0o600);os.link(q,p)
def main():
 p=argparse.ArgumentParser(description=__doc__);subs=p.add_subparsers(dest='action',required=True)
 for name in ('preview','export','verify'):
  q=subs.add_parser(name);q.add_argument('role',choices=['participant','facilitator']);q.add_argument('guide_packet');q.add_argument('guide_sha256');q.add_argument('notes');q.add_argument('plan');q.add_argument('guide');q.add_argument('version',type=int);q.add_argument('--facilitator-file')
  if name=='export':q.add_argument('confirmation');q.add_argument('output')
  if name=='verify':q.add_argument('edition')
 a=p.parse_args()
 try:
  r,c,b=payload(a.role,a.guide_packet,a.guide_sha256,a.notes,a.plan,a.guide,a.version,a.facilitator_file)
  if a.action=='preview':out={'confirmation':c,'edition':r}
  else:
   if a.action=='export':
    if pin(a.confirmation)!=c:raise ValueError("edition confirmation mismatch")
    write(a.output,b)
   elif read(a.edition,4_000_000)!=b:raise ValueError("edition differs from exact independent replay")
   out={'status':'verified','role':a.role,'bytes':len(b),'sha256':sha(b),'sections':len(r['sections'])}
  print(json.dumps(out,indent=2,ensure_ascii=True));return 0
 except (ValueError,TypeError,KeyError,UnicodeError,OSError,ArithmeticError,RecursionError,zipfile.BadZipFile,RuntimeError)as e:p.exit(2,"Held: "+ascii(str(e))+'\n')
if __name__=='__main__':raise SystemExit(main())
