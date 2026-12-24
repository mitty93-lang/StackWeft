"""TrialStamp Studio: local experiment tracking, evidence comparison and version registry."""
import argparse, base64, csv, hashlib, html, io, json, math, re, secrets, sqlite3, sys, zipfile
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from legacy import trialstamp
ROOT=Path(__file__).resolve().parent
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
MAX=8*1024*1024
class Invalid(ValueError):pass
class Conflict(Invalid):pass
def j(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(",",":"))
def h(b):return hashlib.sha256(b).hexdigest()
def now():return datetime.now(timezone.utc).isoformat()
def text(x,limit=120):
 if not isinstance(x,str) or not 1<=len(x)<=limit or not x.isprintable():raise Invalid("Invalid text")
 return x
def key(x):
 if not isinstance(x,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}",x):raise Invalid("Use a short alphanumeric key")
 return x
def number(v):
 if type(v) not in (int,float) or not -1e100<=v<=1e100 or not math.isfinite(v):raise Invalid("Finite numeric value required")
 return v
def object_json(v):
 if not isinstance(v,(dict,list)):raise Invalid("JSON object or array required")
 try:b=j(v).encode()
 except (ValueError,TypeError,RecursionError) as e:raise Invalid("Invalid JSON") from e
 if len(b)>MAX:raise Invalid("JSON exceeds maximum size")
 return b
class Studio:
 def __init__(self,path):
  self.path=Path(path)
  with self.db() as c:
   c.executescript("""CREATE TABLE IF NOT EXISTS experiments(id INTEGER PRIMARY KEY,name TEXT UNIQUE NOT NULL,description TEXT NOT NULL,created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY,experiment INTEGER NOT NULL REFERENCES experiments(id),name TEXT NOT NULL,status TEXT NOT NULL,created TEXT NOT NULL,ended TEXT,revision INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS params(run INTEGER REFERENCES runs(id),key TEXT,value TEXT,PRIMARY KEY(run,key));
CREATE TABLE IF NOT EXISTS tags(run INTEGER REFERENCES runs(id),key TEXT,value TEXT,PRIMARY KEY(run,key));
CREATE TABLE IF NOT EXISTS metrics(run INTEGER REFERENCES runs(id),key TEXT,step INTEGER,value REAL,PRIMARY KEY(run,key,step));
CREATE TABLE IF NOT EXISTS artifacts(run INTEGER REFERENCES runs(id),name TEXT,sha256 TEXT,data BLOB,PRIMARY KEY(run,name));
CREATE TABLE IF NOT EXISTS receipts(run INTEGER REFERENCES runs(id),name TEXT,artifact TEXT,body TEXT,PRIMARY KEY(run,name));
CREATE TABLE IF NOT EXISTS versions(model TEXT,version INTEGER,run INTEGER REFERENCES runs(id),artifact TEXT,sha256 TEXT,created TEXT,PRIMARY KEY(model,version));
CREATE TABLE IF NOT EXISTS aliases(model TEXT,alias TEXT,version INTEGER,revision INTEGER,PRIMARY KEY(model,alias),FOREIGN KEY(model,version) REFERENCES versions(model,version));
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,kind TEXT,entity TEXT,detail TEXT,created TEXT);""")
 @contextmanager
 def db(self,write=False):
  c=sqlite3.connect(self.path,timeout=10);c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON")
  try:
   c.execute("BEGIN IMMEDIATE" if write else "BEGIN")
   with c:yield c
  finally:c.close()
 def event(self,c,kind,entity,detail):c.execute("INSERT INTO events(kind,entity,detail,created) VALUES(?,?,?,?)",(kind,str(entity),j(detail),now()))
 def experiment(self,name,description=""):
  name=text(name);description=text(description,2000) if description else ""
  try:
   with self.db(True) as c:
    i=c.execute("INSERT INTO experiments(name,description,created) VALUES(?,?,?)",(name,description,now())).lastrowid;self.event(c,"experiment",i,{"name":name});return i
  except sqlite3.IntegrityError as e:raise Conflict("Experiment name already exists") from e
 def start(self,experiment,name):
  with self.db(True) as c:
   if not c.execute("SELECT 1 FROM experiments WHERE id=?",(experiment,)).fetchone():raise Invalid("Unknown experiment")
   i=c.execute("INSERT INTO runs(experiment,name,status,created) VALUES(?,?,'running',?)",(experiment,text(name),now())).lastrowid;self.event(c,"start",i,{"experiment":experiment});return i
 def run(self,c,i):
  r=c.execute("SELECT * FROM runs WHERE id=?",(i,)).fetchone()
  if not r:raise Invalid("Unknown run")
  return dict(r)
 def openrun(self,c,i,revision):
  r=self.run(c,i)
  if type(revision) is not int or r["revision"]!=revision:raise Conflict("Stale run revision")
  if r["status"]!="running":raise Conflict("Run already ended")
  return r
 def bump(self,c,i):c.execute("UPDATE runs SET revision=revision+1 WHERE id=?",(i,))
 def log(self,run,revision,params=None,metrics=None,tags=None):
  params={} if params is None else params;metrics=[] if metrics is None else metrics;tags={} if tags is None else tags
  if not isinstance(params,dict) or not isinstance(metrics,list) or not isinstance(tags,dict) or len(params)>1000 or len(tags)>1000 or len(metrics)>10000:raise Invalid("Invalid log batch")
  if not (params or tags or metrics):raise Invalid("Empty log")
  with self.db(True) as c:
   self.openrun(c,run,revision)
   for k,v in params.items():
    k=key(k);b=object_json([v]).decode()
    if len(b)>4096:raise Invalid("Parameter too large")
    old=c.execute("SELECT value FROM params WHERE run=? AND key=?",(run,k)).fetchone()
    if old and old[0]!=b:raise Conflict("Parameter immutable")
    c.execute("INSERT OR IGNORE INTO params VALUES(?,?,?)",(run,k,b))
   for k,v in tags.items():c.execute("INSERT INTO tags VALUES(?,?,?) ON CONFLICT(run,key) DO UPDATE SET value=excluded.value",(run,key(k),text(v,4096)))
   for m in metrics:
    if not isinstance(m,dict) or set(m)!={"key","step","value"} or type(m["step"]) is not int or not 0<=m["step"]<=10**9:raise Invalid("Invalid metric")
    try:c.execute("INSERT INTO metrics VALUES(?,?,?,?)",(run,key(m["key"]),m["step"],number(m["value"])))
    except sqlite3.IntegrityError as e:raise Conflict("Metric key/step already logged") from e
   self.bump(c,run);self.event(c,"log",run,{"parameters":list(params),"metrics":len(metrics),"tags":list(tags)});return revision+1
 def artifact(self,run,revision,name,encoded):
  name=key(name)
  if not name.endswith(".json"):raise Invalid("Only inert JSON artifacts supported")
  if not isinstance(encoded,str) or len(encoded)>MAX*4//3+8:raise Invalid("Invalid artifact")
  try:b=base64.b64decode(encoded,validate=True)
  except ValueError as e:raise Invalid("Invalid artifact encoding") from e
  if len(b)>MAX:raise Invalid("Artifact too large")
  object_json(json.loads(b,parse_constant=lambda _:(_ for _ in ()).throw(Invalid("Non-finite JSON"))))
  with self.db(True) as c:
   self.openrun(c,run,revision)
   try:c.execute("INSERT INTO artifacts VALUES(?,?,?,?)",(run,name,h(b),b))
   except sqlite3.IntegrityError as e:raise Conflict("Artifact name already exists") from e
   self.bump(c,run);self.event(c,"artifact",run,{"name":name,"sha256":h(b)});return revision+1
 def evidence(self,run,revision,name,artifact,receipt):
  name=key(name);artifact=key(artifact);trialstamp.verify(receipt)
  with self.db(True) as c:
   self.openrun(c,run,revision)
   a=c.execute("SELECT data,sha256 FROM artifacts WHERE run=? AND name=?",(run,artifact)).fetchone()
   if not a or h(a[0])!=a[1] or receipt["weights_sha256"]!=a[1]:raise Invalid("Receipt and artifact hash differ")
   try:c.execute("INSERT INTO receipts VALUES(?,?,?,?)",(run,name,artifact,j(receipt)))
   except sqlite3.IntegrityError as e:raise Conflict("Receipt name already exists") from e
   self.bump(c,run);self.event(c,"evidence",run,{"name":name,"receipt_sha256":receipt["receipt_sha256"]});return revision+1
 def finish(self,run,revision,status="finished"):
  if status not in ("finished","failed","canceled"):raise Invalid("Invalid terminal status")
  with self.db(True) as c:
   self.openrun(c,run,revision);c.execute("UPDATE runs SET status=?,ended=? WHERE id=?",(status,now(),run));self.bump(c,run);self.event(c,"finish",run,{"status":status});return revision+1
 def getreceipt(self,c,run,name):
  r=c.execute("SELECT artifact,body FROM receipts WHERE run=? AND name=?",(run,name)).fetchone()
  if not r:raise Invalid("Unknown receipt")
  a=c.execute("SELECT data,sha256 FROM artifacts WHERE run=? AND name=?",(run,r[0])).fetchone()
  q=json.loads(r[1]);trialstamp.verify(q)
  if h(a[0])!=a[1] or a[1]!=q["weights_sha256"]:raise Invalid("Artifact altered")
  return r[0],q
 def compare(self,left,left_receipt,right,right_receipt):
  with self.db() as c:
   self.run(c,left);self.run(c,right)
   return trialstamp.compare(self.getreceipt(c,left,left_receipt)[1],self.getreceipt(c,right,right_receipt)[1])
 def register(self,model,run,receipt):
  model=key(model)
  with self.db(True) as c:
   if self.run(c,run)["status"]!="finished":raise Invalid("Only finished runs qualify for registry")
   artifact,q=self.getreceipt(c,run,receipt)
   v=c.execute("SELECT COALESCE(MAX(version),0)+1 FROM versions WHERE model=?",(model,)).fetchone()[0]
   c.execute("INSERT INTO versions VALUES(?,?,?,?,?,?)",(model,v,run,artifact,q["weights_sha256"],now()));self.event(c,"register",model,{"version":v,"run":run});return v
 def alias(self,model,alias,version,expected_revision):
  model=key(model);alias=key(alias)
  if type(expected_revision) is not int or expected_revision<0:raise Invalid("Expected alias revision required")
  with self.db(True) as c:
   if not c.execute("SELECT 1 FROM versions WHERE model=? AND version=?",(model,version)).fetchone():raise Invalid("Unknown version")
   prior=c.execute("SELECT version,revision FROM aliases WHERE model=? AND alias=?",(model,alias)).fetchone()
   if (prior[1] if prior else 0)!=expected_revision:raise Conflict("Stale alias revision")
   c.execute("INSERT INTO aliases VALUES(?,?,?,?) ON CONFLICT(model,alias) DO UPDATE SET version=excluded.version,revision=excluded.revision",(model,alias,version,expected_revision+1))
   self.event(c,"alias",model,{"alias":alias,"from":prior[0] if prior else None,"to":version});return expected_revision+1
 def detail(self,c,i):
  r=self.run(c,i);r["params"]={x[0]:json.loads(x[1])[0] for x in c.execute("SELECT key,value FROM params WHERE run=? ORDER BY key",(i,))}
  r["tags"]=dict(c.execute("SELECT key,value FROM tags WHERE run=? ORDER BY key",(i,)))
  for name,sql in (("metrics","SELECT key,step,value FROM metrics WHERE run=? ORDER BY key,step"),("artifacts","SELECT name,sha256,length(data) AS bytes FROM artifacts WHERE run=? ORDER BY name"),("receipts","SELECT name,artifact,body FROM receipts WHERE run=? ORDER BY name")):
   r[name]=[dict(x) for x in c.execute(sql,(i,))]
  for rec in r["receipts"]:rec["body"]=json.loads(rec["body"])
  return r
 def snapshot(self,search=""):
  with self.db() as c:
   ex=[dict(x) for x in c.execute("SELECT * FROM experiments ORDER BY id")]
   runs=[self.detail(c,x[0]) for x in c.execute("SELECT id FROM runs WHERE instr(lower(name),lower(?))>0 OR ?='' ORDER BY id",(search,search))]
   return {"experiments":ex,"runs":runs,"versions":[dict(x) for x in c.execute("SELECT * FROM versions ORDER BY model,version")],"aliases":[dict(x) for x in c.execute("SELECT * FROM aliases ORDER BY model,alias")]}
 def export(self,experiment):
  with self.db() as c:
   ex=c.execute("SELECT * FROM experiments WHERE id=?",(experiment,)).fetchone()
   if not ex:raise Invalid("Unknown experiment")
   runs=[self.detail(c,x[0]) for x in c.execute("SELECT id FROM runs WHERE experiment=? ORDER BY id",(experiment,))]
   versions=[dict(x) for x in c.execute("SELECT v.* FROM versions v JOIN runs r ON r.id=v.run WHERE r.experiment=? ORDER BY v.model,v.version",(experiment,))]
   aliases=[dict(x) for x in c.execute("SELECT a.* FROM aliases a JOIN versions v ON a.model=v.model AND a.version=v.version JOIN runs r ON r.id=v.run WHERE r.experiment=? ORDER BY a.model,a.alias",(experiment,))]
   files={"experiment.json":j({"experiment":dict(ex),"runs":runs,"versions":versions,"aliases":aliases,"credit":CREDIT}).encode()}
   for a in c.execute("SELECT a.* FROM artifacts a JOIN runs r ON r.id=a.run WHERE r.experiment=?",(experiment,)):
    if h(a["data"])!=a["sha256"]:raise Invalid("Stored artifact hash mismatch")
    files[f"artifacts/{a['run']}/{a['name']}"]=a["data"]
   out=io.StringIO(newline="");w=csv.writer(out);w.writerow(["run","metric","step","value"])
   for run in runs:
    for m in run["metrics"]:w.writerow([run["id"],m["key"],m["step"],m["value"]])
   files["metrics.csv"]=out.getvalue().encode()
   files["SHA256SUMS"]="".join(f"{h(b)}  {n}\n" for n,b in sorted(files.items())).encode()
   b=io.BytesIO()
   with zipfile.ZipFile(b,"w") as z:
    for n,data in sorted(files.items()):
     zi=zipfile.ZipInfo(n,(1980,1,1,0,0,0));zi.external_attr=0o100644<<16;zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,data)
   return b.getvalue()
 def demo(self):
  e=self.experiment("Archived UCI forest-area experiment","Historical 134 held-out rows; exact source/cohort and receipts, not new predictions")
  for name,weights in (("median","baseline-weights.json"),("ridge","weights.json")):
   r=self.start(e,name);receipt=json.loads((ROOT/"legacy/verified-run"/(name+"-receipt.json")).read_text())
   self.log(r,0,{"recipe":name},[{"key":"heldout_mae_log1p","step":0,"value":receipt["measurement"]["value"]}])
   self.artifact(r,1,"weights.json",base64.b64encode((ROOT/"legacy/verified-run"/weights).read_bytes()).decode())
   self.evidence(r,2,"heldout","weights.json",receipt);self.finish(r,3);self.register("forest-area",r,"heldout")
  self.alias("forest-area","reviewed",2,0);return e
ACTIONS={"experiment","start","log","artifact","evidence","finish","compare","register","alias","demo","snapshot"}
def dispatch(studio,action,args):
 if action not in ACTIONS or not isinstance(args,dict):raise Invalid("Unknown action")
 return getattr(studio,action)(**args)
def e(x):return html.escape(str(x),quote=True)
def htmlpage(s,token,search="",result=None):
 data=s.snapshot(search)
 def form(action,label,fields):
  controls=[]
  for name,typ,default in fields:
   if name=="encoded":controls.append('<label>Local JSON artifact<input type="file" id="artifact-file" accept=".json"></label>')
   if typ=="area":controls.append(f'<label>{e(name)}<textarea name="{e(name)}">{e(default)}</textarea></label>')
   else:controls.append(f'<label>{e(name)}<input name="{e(name)}" type="{typ}" value="{e(default)}"></label>')
  return f'<form method="post"><input type="hidden" name="token" value="{e(token)}"><input type="hidden" name="action" value="{action}"><h3>{e(label)}</h3>'+''.join(controls)+'<button>Submit</button></form>'
 f=[]
 f.append(form("experiment","New experiment",[("name","text",""),("description","area","")]))
 f.append(form("start","Start run",[("experiment","number",1),("name","text","")]))
 f.append(form("log","Log parameters, tags, metric history",[("run","number",1),("revision","number",0),("params","area","{}"),("metrics","area",'[{"key":"loss","step":0,"value":0.5}]'),("tags","area","{}")]))
 f.append(form("artifact","Store exact JSON bytes as base64",[("run","number",1),("revision","number",1),("name","text","weights.json"),("encoded","area","")]))
 f.append(form("evidence","Attach TrialStamp receipt",[("run","number",1),("revision","number",2),("name","text","heldout"),("artifact","text","weights.json"),("receipt","area","{}")]))
 f.append(form("finish","Finish run",[("run","number",1),("revision","number",3),("status","text","finished")]))
 f.append(form("compare","Compare comparable evidence",[("left","number",1),("left_receipt","text","heldout"),("right","number",2),("right_receipt","text","heldout")]))
 f.append(form("register","Register exact model version",[("model","text","my-model"),("run","number",1),("receipt","text","heldout")]))
 f.append(form("alias","Move model alias with expected revision",[("model","text","my-model"),("alias","text","reviewed"),("version","number",1),("expected_revision","number",0)]))
 ex=''.join(f'<li>#{x["id"]} {e(x["name"])} — {e(x["description"])} · <a href="/export?experiment={x["id"]}">Export ZIP</a></li>' for x in data["experiments"])
 rows=''
 for r in data["runs"]:
  ms=''.join(f'<tr><td>{e(m["key"])}</td><td>{m["step"]}</td><td>{m["value"]}</td></tr>' for m in r["metrics"])
  rows+=f'<details open><summary>Run #{r["id"]} · {e(r["name"])} · {r["status"]} · revision {r["revision"]}</summary><p>Experiment #{r["experiment"]} · {e(r["created"])}</p><h4>Parameters and tags</h4><pre>{e(j(r["params"]))}\n{e(j(r["tags"]))}</pre><h4>Metric history</h4><table><thead><tr><th>Metric</th><th>Step</th><th>Value</th></tr></thead><tbody>{ms}</tbody></table><h4>Evidence and artifacts</h4><pre>{e(j(r["artifacts"]))}\n{e(j(r["receipts"]))}</pre></details>'
 registry=e(j({"versions":data["versions"],"aliases":data["aliases"]}))
 return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TrialStamp Studio</title><link rel="stylesheet" href="/style.css"><script src="/app.js" defer></script></head><body><header><h1>TrialStamp Studio</h1><p>Experiment tracking · evidence · local model registry</p></header><main><section><h2>Experiments</h2><ul>{ex}</ul>{form("demo","Import archived forest-area demo",[])}<h2>Runs</h2><form method="get"><label>Search name<input name="search" value="{e(search)}"></label><button>Search</button></form>{rows}<h2>Registry</h2><pre>{registry}</pre><h2>Last operation</h2><pre>{e(j(result)) if result is not None else "Ready"}</pre></section><aside><h2>Actions</h2>{''.join(f)}</aside></main><footer>{CREDIT}</footer></body></html>'''.encode()
NUM={"experiment","run","revision","left","right","version","expected_revision"}
JSON={"params","metrics","tags","receipt"}
def serve(s,port):
 token=secrets.token_urlsafe(32)
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*args):pass
  def reply(self,status,b,ctype,attachment=None):
   self.send_response(status);self.send_header("Content-Type",ctype);self.send_header("Content-Length",str(len(b)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.send_header("X-Frame-Options","DENY");self.send_header("Referrer-Policy","no-referrer");self.send_header("Content-Security-Policy","default-src 'none'; style-src 'self'; script-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
   if attachment:self.send_header("Content-Disposition",f'attachment; filename="{attachment}"')
   self.end_headers();self.wfile.write(b)
  def check(self,post=False):
   host=f"127.0.0.1:{self.server.server_port}"
   if self.headers.get("Host")!=host or (post and self.headers.get("Origin")!=f"http://{host}"):raise Invalid("Loopback origin required")
  def do_GET(self):
   try:
    self.check();u=urlsplit(self.path);q=parse_qs(u.query)
    if u.path=="/":self.reply(200,htmlpage(s,token,q.get("search",[""])[0]),"text/html; charset=utf-8")
    elif u.path=="/style.css":self.reply(200,(ROOT/"style.css").read_bytes(),"text/css; charset=utf-8")
    elif u.path=="/app.js":self.reply(200,(ROOT/"app.js").read_bytes(),"text/javascript; charset=utf-8")
    elif u.path=="/export":self.reply(200,s.export(int(q["experiment"][0])),"application/zip","experiment.zip")
    else:self.reply(404,b"Not found","text/plain")
   except (ValueError,KeyError,TypeError) as err:self.reply(400,str(err).encode(),"text/plain; charset=utf-8")
  def do_POST(self):
   try:
    self.check(True)
    if self.path!="/" or self.headers.get("Content-Type")!="application/x-www-form-urlencoded":raise Invalid("Invalid request")
    n=int(self.headers.get("Content-Length","0"))
    if not 0<n<=MAX*4:raise Invalid("Invalid body size")
    values=parse_qs(self.rfile.read(n).decode(),keep_blank_values=True)
    if any(len(x)!=1 for x in values.values()):raise Invalid("Duplicate field")
    d={k:v[0] for k,v in values.items()}
    if not secrets.compare_digest(d.pop("token",""),token):raise Invalid("Invalid local token")
    action=d.pop("action");args={k:int(v) if k in NUM else json.loads(v) if k in JSON else v for k,v in d.items()}
    result=dispatch(s,action,args);self.reply(200,htmlpage(s,token,result=result),"text/html; charset=utf-8")
   except (ValueError,TypeError,KeyError) as err:self.reply(409 if isinstance(err,Conflict) else 400,str(err).encode(),"text/plain; charset=utf-8")
 http=ThreadingHTTPServer(("127.0.0.1",port),Handler);print(f"TrialStamp Studio · {CREDIT}\nhttp://127.0.0.1:{http.server_port}",flush=True)
 try:http.serve_forever()
 finally:http.server_close()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",default="trialstamp.sqlite");sub=p.add_subparsers(dest="cmd",required=True)
 q=sub.add_parser("serve");q.add_argument("--port",type=int,default=8791)
 q=sub.add_parser("action");q.add_argument("action",choices=sorted(ACTIONS));q.add_argument("file",type=Path)
 q=sub.add_parser("export");q.add_argument("experiment",type=int);q.add_argument("file",type=Path)
 q=sub.add_parser("add-artifact");q.add_argument("run",type=int);q.add_argument("revision",type=int);q.add_argument("file",type=Path)
 a=p.parse_args();s=Studio(a.db)
 try:
  if a.cmd=="serve":serve(s,a.port);return
  if a.cmd=="action":
   if a.file.stat().st_size>MAX*2:raise Invalid("Input too large")
   out=dispatch(s,a.action,json.loads(a.file.read_bytes()))
  elif a.cmd=="add-artifact":
   if a.file.stat().st_size>MAX:raise Invalid("Input too large")
   out=s.artifact(a.run,a.revision,a.file.name,base64.b64encode(a.file.read_bytes()).decode())
  else:
   b=s.export(a.experiment)
   with a.file.open("xb") as f:f.write(b)
   out={"sha256":h(b),"bytes":len(b)}
  print(j(out))
 except (ValueError,TypeError,OSError) as err:p.exit(2,str(err)+"\n")
if __name__=="__main__":main()
