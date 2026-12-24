"""DataCheck Studio: offline fictional CSV quality reviews."""
import argparse,base64,csv,hashlib,html,io,json,os,re,sqlite3,sys,tempfile,zipfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'native'))
from snapshot_loom import load_snapshot
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.datacheck.v1"
CAP=256*1024
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(o):return (json.dumps(o,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def pairs(x):
 d={}
 for k,v in x:
  if k in d:raise ValueError("duplicate JSON field")
  d[k]=v
 return d
def parse(b):return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("nonfinite JSON number")))
def fields(o,k):
 if type(o)is not dict or set(o)!=set(k.split()):raise ValueError("unexpected fields")
def label(s):
 if type(s)is not str or not re.fullmatch("[A-Za-z_][A-Za-z0-9_.-]{0,39}",s):raise ValueError("invalid column/rule label")
 return s
def fictional(s):
 if type(s)is not str or not re.fullmatch("fictional-[A-Za-z0-9][A-Za-z0-9_-]{0,39}",s):raise ValueError("fictional identifier required")
 return s
def number(n,lo,hi):
 if type(n)is not int or not lo<=n<=hi:raise ValueError("bounded integer required")
 return n
def read(p):
 p=Path(p)
 if p.is_symlink() or not p.is_file():raise ValueError("regular source required")
 with p.open('rb') as f:b=f.read(CAP+1)
 if len(b)>CAP:raise ValueError("input cap")
 return b
def native_pin():
 d=ROOT/'native';m=(d/'SOURCE-SHA256SUMS').read_bytes()
 for row in m.decode().splitlines():
  h,n=row.split('  ',1);p=d/n
  if not p.resolve().is_relative_to(d.resolve()) or sha(p.read_bytes())!=h:raise ValueError("native source integrity")
 return sha(m)
def validate_contract(o):
 fields(o,"contract_id keys columns rules row_count_min row_count_max");fictional(o['contract_id'])
 for k in ('keys','columns'):
  if type(o[k])is not list or not 1<=len(o[k])<=32 or len(o[k])!=len(set(map(label,o[k]))):raise ValueError("column list required")
 if not set(o['keys'])<=set(o['columns']):raise ValueError("keys outside schema")
 lo=number(o['row_count_min'],0,2048);number(o['row_count_max'],lo,2048)
 if type(o['rules'])is not list or not 1<=len(o['rules'])<=64:raise ValueError("rules limit")
 ids=set()
 for r in o['rules']:
  if type(r)is not dict or r.get('kind') not in ('required','integer_range','enum','unique'):raise ValueError("invalid rule")
  kind=r['kind'];fields(r,'id column kind'+(' min max' if kind=='integer_range' else ' values' if kind=='enum' else ''))
  rid=label(r['id']);column=label(r['column'])
  if rid in ids or column not in o['columns']:raise ValueError("duplicate or unknown rule")
  ids.add(rid)
  if kind=='integer_range':
   low=number(r['min'],-10**9,10**9);number(r['max'],low,10**9)
  if kind=='enum':
   if type(r['values'])is not list or not 1<=len(r['values'])<=32 or len(set(map(fictional,r['values'])))!=len(r['values']):raise ValueError("invalid fictional enum")
 return o
def evaluate(contract_raw,csv_raw):
 c=validate_contract(parse(contract_raw));pin=native_pin()
 with tempfile.TemporaryDirectory() as t:
  f=Path(t)/'data.csv';f.write_bytes(csv_raw);s=load_snapshot(f,c['keys'])
 rows=s['rows']
 if len(rows)>2048 or len(s['columns'])>32:raise ValueError("classroom data cap")
 # Key values must be opaque declared fictional IDs; every nonblank nonnumeric cell uses a fictional label.
 for k,r in rows.items():
  for x in k:fictional(x)
  for x in r.values():
   if len(x)>80:raise ValueError("cell cap")
   if x.strip() and not re.fullmatch('-?(?:0|[1-9][0-9]{0,9})',x):fictional(x)
 actual=set(s['columns']);expected=set(c['columns']);out=[]
 for rule in c['rules']:
  rid,col,kind=rule['id'],rule['column'],rule['kind'];count=len(rows)
  if col not in actual:
   out.append({"id":rid,"column":col,"kind":kind,"status":"missing_column","failed_rows":None,"evaluated_rows":0});continue
  vals=[r[col] for r in rows.values()]
  if kind=='required':fails=sum(not v.strip() for v in vals)
  elif kind=='integer_range':fails=sum(not re.fullmatch('-?(?:0|[1-9][0-9]{0,9})',v) or not rule['min']<=int(v)<=rule['max'] for v in vals)
  elif kind=='enum':fails=sum(v not in rule['values'] for v in vals)
  else:
   groups=Counter(vals);fails=sum(n for value,n in groups.items() if n>1)
  out.append({"id":rid,"column":col,"kind":kind,"status":"pass" if fails==0 else "fail","failed_rows":fails,"evaluated_rows":count})
 count=len(rows);schema={"missing":sorted(expected-actual),"unexpected":sorted(actual-expected)}
 return {"schema":SCHEMA,"native_manifest_sha256":pin,"contract_id":c['contract_id'],"contract_sha256":sha(contract_raw),"csv_sha256":sha(csv_raw),"semantic_sha256":s['snapshot_sha256'],"row_count":count,"row_count_pass":c["row_count_min"]<=count<=c["row_count_max"],"schema_fields":schema,"rules":out,"ready":not any(schema.values()) and c["row_count_min"]<=count<=c["row_count_max"] and all(x["status"]=="pass" for x in out),"scope":"Fictional classroom data quality only; aggregate counts, no record or cell values."}
def unpack(b):
 x=parse(b);fields(x,"contract csv")
 data=[]
 for k in ("contract","csv"):
  if type(x[k])is not str:raise ValueError("invalid packet")
  r=base64.b64decode(x[k],validate=True)
  if len(r)>CAP or base64.b64encode(r).decode()!=x[k]:raise ValueError("packet encoding")
  data.append(r)
 if enc(x)!=b:raise ValueError("noncanonical packet")
 return data
def bundle(o):
 e=lambda x:html.escape(str(x),quote=True)
 result=o['result'];rows=[]
 for r in result['rules']:rows.append('<tr>'+''.join('<td>'+e(r[k])+'</td>' for k in ('id','column','kind','status','failed_rows','evaluated_rows'))+'</tr>')
 page=('<!doctype html><meta charset=utf-8><title>DataCheck Studio</title><style>body{font:16px system-ui;max-width:900px;margin:auto}td,th{padding:.4rem;border:1px solid #aaa}table{border-collapse:collapse}</style><h1>Fictional CSV quality review</h1><p>'+e(CREDIT)+'</p><p>Rows: '+e(result['row_count'])+' · ready: '+e(result['ready'])+'</p><p>Missing columns: '+e(result['schema_fields']['missing'])+' · unexpected: '+e(result['schema_fields']['unexpected'])+'</p><table><tr><th>Rule</th><th>Column</th><th>Kind</th><th>Status</th><th>Failed rows</th><th>Evaluated rows</th></tr>'+''.join(rows)+'</table>').encode()
 b=io.StringIO();w=csv.writer(b,lineterminator='\n');keys=['id','column','kind','status','failed_rows','evaluated_rows'];w.writerow(keys)
 for r in result['rules']:w.writerow([r[k] for k in keys])
 f={"review.json":enc(o),"report.html":page,"quality.csv":b.getvalue().encode()}
 f["SHA256SUMS"]="".join(f"{sha(x)}  {n}\n" for n,x in sorted(f.items())).encode();buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w') as z:
  for n,x in sorted(f.items()):
   i=zipfile.ZipInfo(n);i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,x)
 return buf.getvalue()
class Studio:
 def __init__(self,db):self.db=Path(db)
 def init(self):
  fd=os.open(self.db,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
  try:
   with sqlite3.connect(self.db) as c:
    c.executescript("CREATE TABLE packets(v INTEGER PRIMARY KEY,body BLOB,h TEXT);CREATE TABLE reviews(id TEXT PRIMARY KEY,v INTEGER,body BLOB);CREATE TABLE approvals(id TEXT PRIMARY KEY,body BLOB);CREATE TABLE seal(id INTEGER PRIMARY KEY,body TEXT);")
    c.execute("INSERT INTO seal VALUES(1,?)",(self.seal(c),))
  except Exception:self.db.unlink();raise
  return {"created":True}
 def conn(self):
  if self.db.is_symlink() or not self.db.is_file():raise ValueError("existing local workspace required")
  return sqlite3.connect(self.db,timeout=10)
 def seal(self,c):
  h=hashlib.sha256();counts={}
  for n,q in [('packets','SELECT v,body,h FROM packets ORDER BY v'),('reviews','SELECT id,v,body FROM reviews ORDER BY id'),('approvals','SELECT id,body FROM approvals ORDER BY id')]:
   count=0;h.update(enc(n))
   for row in c.execute(q):
    count+=1
    if count>128:raise ValueError("workspace record cap")
    vals=[]
    for x in row:
     if type(x)is bytes:vals.append({"b":base64.b64encode(x).decode()})
     elif type(x)is int:vals.append({"i":x})
     elif type(x)is str:vals.append({"s":x})
     else:raise ValueError("invalid row type")
    h.update(enc(vals))
   counts[n]=count
  h.update(enc(counts));return json.dumps({"schema":SCHEMA,"counts":counts,"sha256":h.hexdigest()},sort_keys=True)
 def reseal(self,c):
  if c.execute("UPDATE seal SET body=? WHERE id=1",(self.seal(c),)).rowcount!=1:raise ValueError("workspace seal missing")
 def state(self,c):
  if c.execute("SELECT * FROM seal").fetchall()!=[(1,self.seal(c))]:raise ValueError("workspace seal mismatch")
  packets={};reviews={};approvals={};seen=set()
  for v,b,h in c.execute("SELECT v,body,h FROM packets ORDER BY v"):
   if v!=len(packets)+1 or sha(b)!=h:raise ValueError("packet binding")
   cr,dr=unpack(b);result=evaluate(cr,dr);k=(sha(enc(parse(cr))),result['semantic_sha256'])
   if k in seen:raise ValueError("duplicate contract/data")
   seen.add(k);packets[v]=(cr,dr,h)
  for k,v,b in c.execute("SELECT id,v,body FROM reviews"):
   if v not in packets or sha(b)!=k:raise ValueError("review binding")
   o=parse(b);fields(o,"schema credit revision packet_sha256 result")
   cr,dr,h=packets[v]
   if o['schema']!=SCHEMA or o['credit']!=CREDIT or type(o['revision'])is not int or o['revision']!=v or o['packet_sha256']!=h or enc(o)!=b or enc(evaluate(cr,dr))!=enc(o['result']):raise ValueError("native replay mismatch")
   reviews[k]=o
  for k,b in c.execute("SELECT id,body FROM approvals"):
   o=parse(b);fields(o,"review_sha256 revision disposition")
   if k not in reviews or o['review_sha256']!=k or type(o['revision'])is not int or o['revision']!=reviews[k]['revision'] or o['disposition']!='reviewed_quality' or enc(o)!=b:raise ValueError("acknowledgment binding")
   approvals[k]=o
  return packets,reviews,approvals
 def intake(self,expected,contract,csvpath,cp,dp):
  number(expected,0,127);cr,dr=read(contract),read(csvpath)
  if sha(cr)!=cp or sha(dr)!=dp:raise ValueError("source pin mismatch")
  vresult=evaluate(cr,dr);b=enc({"contract":base64.b64encode(cr).decode(),"csv":base64.b64encode(dr).decode()});h=sha(b)
  with self.conn() as c:
   c.execute("BEGIN IMMEDIATE");p,r,a=self.state(c)
   newpair=(sha(enc(parse(cr))),vresult['semantic_sha256'])
   if len(p)!=expected or any(newpair==(sha(enc(parse(oldc))),evaluate(oldc,oldd)['semantic_sha256']) for oldc,oldd,_ in p.values()):raise ValueError("stale or duplicate normalized contract/data")
   c.execute("INSERT INTO packets VALUES(?,?,?)",(expected+1,b,h));self.reseal(c)
  return {"revision":expected+1,"packet_sha256":h}
 def list(self):
  with self.conn() as c:
   c.execute("BEGIN");p,r,a=self.state(c);return {"packets":[{"revision":v,"sha256":h} for v,(_,_,h) in sorted(p.items())],"reviews":[{"digest":k,"revision":o['revision'],"acknowledged":k in a} for k,o in sorted(r.items())]}
 def review(self,v):
  number(v,1,128)
  with self.conn() as c:
   c.execute("BEGIN IMMEDIATE");p,r,a=self.state(c)
   if v not in p:raise ValueError("unknown revision")
   cr,dr,h=p[v];o={"schema":SCHEMA,"credit":CREDIT,"revision":v,"packet_sha256":h,"result":evaluate(cr,dr)};b=enc(o);k=sha(b)
   if k not in r:c.execute("INSERT INTO reviews VALUES (?,?,?)",(k,v,b));self.reseal(c)
  return {"review_sha256":k,"result":o['result']}
 def approve(self,k):
  with self.conn() as c:
   c.execute("BEGIN IMMEDIATE");p,r,a=self.state(c)
   if k not in r or k in a or r[k]['revision']!=len(p):raise ValueError("stale or duplicate review")
   o={"review_sha256":k,"revision":r[k]['revision'],"disposition":"reviewed_quality"};c.execute("INSERT INTO approvals VALUES(?,?)",(k,enc(o)));self.reseal(c)
  return o
 def checked_bundle(self,k):
  with self.conn() as c:
   c.execute("BEGIN");p,r,a=self.state(c)
   if k not in a:raise ValueError("review acknowledgment required")
   return bundle(r[k])
 def export(self,k,path):
  b=self.checked_bundle(k)
  with Path(path).open("xb") as f:f.write(b)
  return {"sha256":sha(b)}
 def verify(self,k,path):
  b=self.checked_bundle(k)
  with Path(path).open("rb") as f:
   if f.read(len(b)+1)!=b:raise ValueError("archive mismatch")
  return {"sha256":sha(b),"verified":True}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("db");s=p.add_subparsers(dest="cmd",required=True);s.add_parser("init");s.add_parser("list")
 a=s.add_parser("intake");a.add_argument("expected",type=int)
 for n in ("contract","csv","contract_pin","csv_pin"):a.add_argument(n)
 a=s.add_parser("review");a.add_argument("revision",type=int)
 a=s.add_parser("approve");a.add_argument("digest")
 for n in ("export","verify"):
  a=s.add_parser(n);a.add_argument("digest");a.add_argument("path")
 x=p.parse_args()
 try:
  d=Studio(x.db)
  if x.cmd=="init":r=d.init()
  elif x.cmd=="list":r=d.list()
  elif x.cmd=="intake":r=d.intake(x.expected,x.contract,x.csv,x.contract_pin,x.csv_pin)
  elif x.cmd=="review":r=d.review(x.revision)
  elif x.cmd=="approve":r=d.approve(x.digest)
  else:r=getattr(d,x.cmd)(x.digest,x.path)
  print(enc(r).decode(),end='')
 except (ValueError,TypeError,KeyError,OSError,sqlite3.Error,csv.Error,RecursionError,UnicodeError,ArithmeticError) as e:p.exit(2,f"DataCheck held: {e}\n")
if __name__=="__main__":main()
