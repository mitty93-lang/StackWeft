"""ReadingGuide Studio: turn a locally curated fictional reading notebook into a reviewable classroom reader."""
import argparse,contextlib,hashlib,io,json,os,re,sqlite3,sys,tempfile,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'native'))
import shelfthread as native
CREDIT='Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'
VERSION='0.1.0'
def enc(x):return native.enc(x).encode('utf-8')
def sha(x):return hashlib.sha256(x).hexdigest()
def pairs(items):
 out={}
 for k,v in items:
  if k in out:raise ValueError('duplicate JSON key')
  out[k]=v
 return out
def decode(b):return json.loads(b.decode('utf-8'),object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def raw(p,limit=2_000_000):
 p=Path(p)
 if p.is_symlink() or not p.is_file():raise ValueError('regular source file required')
 with p.open('rb') as f:b=f.read(limit+1)
 if len(b)>limit:raise ValueError('file exceeds limit')
 return b
def valid_id(x):
 if type(x)is not str or not re.fullmatch(r'[a-z][a-z0-9-]{0,39}',x):raise ValueError('simple lowercase ID expected')
 return x
def txt(x,n):
 if type(x)is not str or not 1<=len(x)<=n or x!=x.strip() or any(ord(c)<32 and c not in '\n\t' for c in x):raise ValueError('invalid text')
 return x
def plain(x,n):
 txt(x,n)
 if '\n' in x or '\t' in x:raise ValueError('single line required')
 return x
def notes(b):
 x=decode(b)
 if type(x)is not dict or set(x)!={'schema','credit','entries'} or x['schema']!='shelfthread.selected-notes.v2' or x['credit']!=CREDIT or type(x['entries'])is not list or not 1<=len(x['entries'])<=100:raise ValueError('invalid native selected notes')
 out={}
 for e in x['entries']:
  if type(e)is not dict or set(e)!={'id','title','note','tags','rev'} or type(e['tags'])is not list or any(type(t)is not str for t in e['tags']):raise ValueError('invalid entry')
  ident=valid_id(e['id']);plain(e['title'],300);txt(e['note'],12000)
  original=native.entry(ident,e['title'],e['note'],e['tags'])
  if enc(original)!=enc(e) or ident in out:raise ValueError('invalid native digest or duplicate note')
  out[ident]=e
 return out
def plan(b,n):
 x=decode(b)
 if type(x)is not dict or set(x)!={'title','sections'} or type(x['sections'])is not list or not 1<=len(x['sections'])<=30:raise ValueError('invalid guide plan')
 plain(x['title'],120);seen=set()
 for s in x['sections']:
  if type(s)is not dict or set(s)!={'note','heading','question'}:raise ValueError('invalid plan section')
  ident=valid_id(s['note']);plain(s['heading'],120);txt(s['question'],1000)
  if ident not in n or ident in seen:raise ValueError('unknown or duplicate section note')
  seen.add(ident)
 return x
def material(n,p):
 return {'title':p['title'],'sections':[{'heading':s['heading'],'question':s['question'],'note':n[s['note']]} for s in p['sections']]}
def markdown(m):
 # Indented code literals safely display arbitrary input as plain text in Markdown.
 def block(s):return '\n'.join('    '+l for l in s.split('\n'))
 result=['# Classroom Reading Guide','',block(m['title']),'','Fictional classroom materials; notes are supplied by the teacher.','']
 for i,s in enumerate(m['sections'],1):
  e=s['note'];result += [f'## Section {i}','',block(s['heading']),'','Reading note:', '',block(e['title']),'',block(e['note']),'','Discussion question:','',block(s['question']),'','Source note ID and revision:', '',block(e['id']+' / '+e['rev']),'']
 return ('\n'.join(result)+CREDIT+'\n').encode()
def bundle(record):
 m=record['material'];pdf=markdown(m)
 meta={'schema':'readingguide.packet.v1','credit':CREDIT,'guide':record['guide'],'version':record['version'],'parent':record['parent'],'notes_sha256':record['notes_sha256'],'plan_sha256':record['plan_sha256'],'material':m,'markdown_sha256':sha(pdf)}
 files={'guide.md':pdf,'review.json':enc(meta)}
 files['manifest.json']=enc({'schema':'readingguide.files.v1','files':{k:sha(v) for k,v in sorted(files.items())}})
 out=io.BytesIO()
 with zipfile.ZipFile(out,'w') as z:
  for k,v in sorted(files.items()):
   i=zipfile.ZipInfo(k,(2020,1,1,0,0,0));i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v,compresslevel=9)
 return out.getvalue()
@contextlib.contextmanager
def connect(p):
 p=Path(p)
 if p.is_symlink() or (p.exists() and not p.is_file()):raise ValueError('regular local workspace required')
 if not p.exists():raise ValueError('initialize workspace first')
 c=sqlite3.connect(p,timeout=3);c.execute('PRAGMA trusted_schema=OFF');c.execute('BEGIN IMMEDIATE')
 try:
  validate(c);yield c;c.commit()
 except BaseException:c.rollback();raise
 finally:c.close()
def rows(c):
 return list(c.execute('SELECT guide,version,record FROM records ORDER BY guide,version'))
def validate(c):
 r=rows(c)
 if len(r)>200:raise ValueError('workspace exceeds record bound')
 expected=c.execute('SELECT count,digest FROM seal WHERE id=1').fetchall()
 if expected!=[(len(r),sha(enc(r)))]:raise ValueError('workspace seal mismatch')
 prev={}
 for gid,v,s in r:
  valid_id(gid);x=decode(s.encode('utf-8'))
  if type(x)is not dict or set(x)!={'guide','version','parent','notes_sha256','plan_sha256','material'} or type(v)is not int or v!=prev.get(gid,0)+1 or type(x['version'])is not int or x['version']!=v or x['guide']!=gid or enc(x)!=s.encode('utf-8') or (x['parent'] is not None if v==1 else type(x['parent'])is not int or x['parent']!=v-1):raise ValueError('invalid record history')
  for k in ('notes_sha256','plan_sha256'):
   if type(x[k])is not str or not re.fullmatch('[0-9a-f]{64}',x[k]):raise ValueError('invalid source pin')
  m=x['material']
  if type(m)is not dict or set(m)!={'title','sections'} or type(m['sections'])is not list:raise ValueError('invalid material')
  es=[s['note'] for s in m['sections']]
  ni=notes(enc({'schema':'shelfthread.selected-notes.v2','credit':CREDIT,'entries':es}))
  pi=plan(enc({'title':m['title'],'sections':[{'note':s['note']['id'],'heading':s['heading'],'question':s['question']} for s in m['sections']]}),ni)
  if enc(material(ni,pi))!=enc(m):raise ValueError('invalid material record')
  prev[gid]=v
 return r
def initialize(p):
 p=Path(p)
 fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
 try:
  with sqlite3.connect(p) as c:
   c.execute('CREATE TABLE records(guide TEXT, version INTEGER, record TEXT NOT NULL,PRIMARY KEY(guide,version))')
   c.execute('CREATE TABLE seal(id INTEGER PRIMARY KEY CHECK(id=1),count INTEGER NOT NULL,digest TEXT NOT NULL)')
   c.execute('INSERT INTO seal VALUES(1,0,?)',(sha(enc([])),))
 except BaseException:p.unlink();raise
def exact_write(p,b):
 p=Path(p)
 if p.is_symlink() or p.exists() or not p.parent.is_dir():raise ValueError('choose a new output file')
 with tempfile.TemporaryDirectory(dir=p.parent) as d:
  t=Path(d)/'new';t.write_bytes(b);t.chmod(0o600);os.link(t,p)
def create(db,gid,np,pp,expected):
 valid_id(gid);nb=raw(np);pb=raw(pp);n=notes(nb);p=plan(pb,n);m=material(n,p)
 with connect(db) as c:
  old=c.execute('SELECT version,record FROM records WHERE guide=? ORDER BY version DESC LIMIT 1',(gid,)).fetchone()
  latest=old[0] if old else 0
  if latest!=expected:raise ValueError('stale guide revision')
  if old and enc(decode(old[1].encode())['material'])==enc(m):raise ValueError('unchanged selected material')
  if len(rows(c))>=200:raise ValueError('workspace full')
  x={'guide':gid,'version':latest+1,'parent':latest or None,'notes_sha256':sha(nb),'plan_sha256':sha(pb),'material':m}
  c.execute('INSERT INTO records VALUES(?,?,?)',(gid,latest+1,enc(x).decode()));r=rows(c);c.execute('UPDATE seal SET count=?,digest=? WHERE id=1',(len(r),sha(enc(r))))
  return {'guide':gid,'version':latest+1,'sections':len(m['sections']),'notes_sha256':sha(nb),'plan_sha256':sha(pb)}
def record(db,gid,v):
 valid_id(gid)
 if type(v)is not int or not 1<=v<=200:raise ValueError('invalid version')
 with connect(db) as c:
  r=c.execute('SELECT record FROM records WHERE guide=? AND version=?',(gid,v)).fetchone()
  if r is None:raise ValueError('unknown guide version')
  return decode(r[0].encode())
def verify(p,np,pp,gid,v):
 valid_id(gid)
 if type(v)is not int or not 1<=v<=200:raise ValueError('invalid version')
 nb=raw(np);pb=raw(pp);n=notes(nb);spec=plan(pb,n)
 x={'guide':gid,'version':v,'parent':v-1 or None,'notes_sha256':sha(nb),'plan_sha256':sha(pb),'material':material(n,spec)}
 supplied=raw(p,4_000_000)
 if supplied!=bundle(x):raise ValueError('packet differs from independent source replay')
 return {'verified':True,'sha256':sha(supplied),'sections':len(spec['sections'])}
def main():
 a=argparse.ArgumentParser(description=__doc__);sub=a.add_subparsers(dest='cmd',required=True)
 p=sub.add_parser('init');p.add_argument('db')
 p=sub.add_parser('draft');p.add_argument('db');p.add_argument('guide');p.add_argument('notes');p.add_argument('plan');p.add_argument('--expected',required=True,type=int)
 p=sub.add_parser('inspect');p.add_argument('db');p.add_argument('guide');p.add_argument('version',type=int)
 p=sub.add_parser('export');p.add_argument('db');p.add_argument('guide');p.add_argument('version',type=int);p.add_argument('output')
 p=sub.add_parser('verify');p.add_argument('packet');p.add_argument('notes');p.add_argument('plan');p.add_argument('guide');p.add_argument('version',type=int)
 z=a.parse_args()
 try:
  if z.cmd=='init':initialize(z.db);r={'created':True,'credit':CREDIT}
  elif z.cmd=='draft':r=create(z.db,z.guide,z.notes,z.plan,z.expected)
  elif z.cmd=='inspect':r=record(z.db,z.guide,z.version)
  elif z.cmd=='export':
   b=bundle(record(z.db,z.guide,z.version));exact_write(z.output,b);r={'sha256':sha(b),'bytes':len(b)}
  else:r=verify(z.packet,z.notes,z.plan,z.guide,z.version)
  print(enc(r).decode(),end='');return 0
 except (ValueError,OSError,KeyError,TypeError,sqlite3.Error,RecursionError) as e:a.exit(2,'Held: '+str(e)+'\n')
if __name__=='__main__':raise SystemExit(main())
