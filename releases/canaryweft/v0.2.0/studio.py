"""CanaryWeft Review Studio — archived paired regression evaluation, not deployment."""
import argparse,csv,hashlib,html,io,json,re,secrets,sqlite3,sys,tempfile,zipfile
from contextlib import contextmanager,closing
from pathlib import Path
from decimal import DecimalException
from http.server import HTTPServer,BaseHTTPRequestHandler
from urllib.parse import parse_qs
from legacy import regression_gate as native
LIMIT=32_000_000
ROOT=Path(__file__).resolve().parent
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(o):return json.dumps(o,sort_keys=True,indent=2,allow_nan=False).encode()
def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("Duplicate JSON key")
        result[k]=v
    return result
def parse(b):return json.loads(b,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("Invalid JSON number")))
def strid(v):
    if type(v)is not str or not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_.-]{0,99}",v):raise ValueError("Invalid policy or review identifier")
    return v
def pin(v):
    if type(v)is not str or not re.fullmatch("[0-9a-f]{64}",v):raise ValueError("Exact SHA-256 required")
    return v
def policy(v):
    if type(v)is not dict or set(v)!={"max_mae_increase","min_cases","required_segments","unit"}:raise ValueError("Invalid policy shape")
    if type(v["max_mae_increase"])is not str or native.number(v["max_mae_increase"])<0:raise ValueError("Nonnegative decimal threshold required")
    if type(v["min_cases"])is not int or not 1<=v["min_cases"]<=250000:raise ValueError("Invalid minimum")
    s=v["required_segments"]
    if type(s)is not list or not 1<=len(s)<=1000 or any(type(x)is not str or not x or len(x)>200 or x!=x.strip() or any(ord(c)<32 for c in x) for x in s) or len(set(s))!=len(s):raise ValueError("Explicit unique required segments needed")
    if type(v["unit"])is not str or not v["unit"].strip() or len(v["unit"])>80:raise ValueError("Explicit measurement unit required")
    return v
def evaluated(raw,p):
    policy(p)
    if len(raw)>LIMIT:raise ValueError("Source too large")
    with tempfile.TemporaryDirectory() as t:
        f=Path(t)/"cases.csv";f.write_bytes(raw)
        report=native.gate(f,native.number(p["max_mae_increase"]),p["min_cases"])
    observed=set(report["segments"]);required=set(p["required_segments"])
    missing=sorted(required-observed)
    return {"native":report,"missing_required_segments":missing,"decision":"pass" if report["passed"] and not missing else "hold"}
def engine_pin():return sha((ROOT/"legacy"/"regression_gate.py").read_bytes())
@contextmanager
def db(path,write=False):
    with closing(sqlite3.connect(path,timeout=10)) as c:
        c.row_factory=sqlite3.Row;c.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        with c:yield c
class Studio:
    def __init__(self,path):
        self.path=path
        with db(path,True) as c:c.executescript("CREATE TABLE IF NOT EXISTS policies(name TEXT PRIMARY KEY, body BLOB NOT NULL, hash TEXT NOT NULL);CREATE TABLE IF NOT EXISTS sources(hash TEXT PRIMARY KEY, raw BLOB NOT NULL);CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,body BLOB NOT NULL);")
    def save_policy(self,name,settings):
        strid(name);b=enc(policy(settings));h=sha(b)
        with db(self.path,True) as c:
            row=c.execute("SELECT body,hash FROM policies WHERE name=?",(name,)).fetchone()
            if row and (row[0]!=b or row[1]!=h):raise ValueError("Policy name already bound")
            c.execute("INSERT OR IGNORE INTO policies VALUES(?,?,?)",(name,b,h))
        return {"name":name,"policy_sha256":h}
    def ingest(self,file,expected_sha256):
        pin(expected_sha256)
        with Path(file).open("rb") as f:raw=f.read(LIMIT+1)
        if len(raw)>LIMIT or sha(raw)!=expected_sha256:raise ValueError("Source size or digest mismatch")
        # Run original parser even before policy selection.
        evaluated(raw,{"max_mae_increase":"0","min_cases":1,"required_segments":["placeholder"],"unit":"unassigned"})
        with db(self.path,True) as c:c.execute("INSERT OR IGNORE INTO sources VALUES(?,?)",(expected_sha256,raw))
        return {"source_sha256":expected_sha256,"bytes":len(raw)}
    def load_policy(self,c,name,h):
        strid(name);pin(h)
        row=c.execute("SELECT body,hash FROM policies WHERE name=?",(name,)).fetchone()
        if not row or sha(row[0])!=h or row[1]!=h:raise ValueError("Policy pin mismatch")
        return policy(parse(row[0]))
    def load_source(self,c,h):
        pin(h);r=c.execute("SELECT raw FROM sources WHERE hash=?",(h,)).fetchone()
        if not r or sha(r[0])!=h:raise ValueError("Source pin mismatch")
        return r[0]
    def run(self,name,policy_sha256,source_sha256):
        with db(self.path) as c:p=self.load_policy(c,name,policy_sha256);raw=self.load_source(c,source_sha256)
        body={"schema":"canaryweft.run.v1","credit":CREDIT,"name":name,"policy":p,"policy_sha256":policy_sha256,"source_sha256":source_sha256,"engine_sha256":engine_pin(),"result":evaluated(raw,p)}
        b=enc(body);k=sha(b)
        with db(self.path,True) as c:c.execute("INSERT OR IGNORE INTO runs VALUES(?,?)",(k,b))
        return {"run_id":k,"result":body["result"]}
    def list(self):
        with db(self.path) as c:return {"policies":[dict(r) for r in c.execute("SELECT name,hash FROM policies ORDER BY name")],"sources":[r[0] for r in c.execute("SELECT hash FROM sources ORDER BY hash")],"runs":[r[0] for r in c.execute("SELECT id FROM runs ORDER BY id")]}
    def load_run(self,c,k):
        pin(k);r=c.execute("SELECT body FROM runs WHERE id=?",(k,)).fetchone()
        if not r or sha(r[0])!=k:raise ValueError("Run unavailable")
        body=parse(r[0]);raw=self.load_source(c,body["source_sha256"])
        validate_run(body,raw)
        p=self.load_policy(c,body["name"],body["policy_sha256"])
        if enc(p)!=enc(body["policy"]):raise ValueError("Stored policy mismatch")
        return body,raw
    def review(self,run_id):
        with db(self.path) as c:return self.load_run(c,run_id)[0]
    def compare(self,left,right):
        if left==right:raise ValueError("Select distinct runs")
        with db(self.path) as c:a,_=self.load_run(c,left);b,_=self.load_run(c,right)
        if a["source_sha256"]!=b["source_sha256"]:raise ValueError("Same source needed to compare policies")
        return {"left":left,"right":right,"source_sha256":a["source_sha256"],"left_policy":a["policy"],"right_policy":b["policy"],"left_decision":a["result"]["decision"],"right_decision":b["result"]["decision"],"left_missing":a["result"]["missing_required_segments"],"right_missing":b["result"]["missing_required_segments"]}
    def export(self,run_id,output):
        with db(self.path) as c:o,raw=self.load_run(c,run_id)
        files={"run.json":enc(o),"paired.csv":raw,"report.html":report(o)}
        files["SHA256SUMS"]="".join(f"{sha(b)}  {n}\n" for n,b in sorted(files.items())).encode()
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            for n,b in sorted(files.items()):i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
        with Path(output).open("xb") as f:f.write(buf.getvalue())
        return {"run_id":run_id,"sha256":sha(buf.getvalue())}
def validate_run(o,raw):
    if type(o)is not dict or set(o)!={"schema","credit","name","policy","policy_sha256","source_sha256","engine_sha256","result"} or o["schema"]!="canaryweft.run.v1" or o["credit"]!=CREDIT:raise ValueError("Invalid run schema")
    strid(o["name"]);p=policy(o["policy"])
    if sha(enc(p))!=pin(o["policy_sha256"]) or sha(raw)!=pin(o["source_sha256"]) or engine_pin()!=o["engine_sha256"] or enc(evaluated(raw,p))!=enc(o["result"]):raise ValueError("Native replay mismatch")
def report(o):
    e=lambda x:html.escape(str(x),quote=True)
    return ("<!doctype html><meta charset=utf-8><title>CanaryWeft Review Studio</title><h1>CanaryWeft Review Studio — paired archived evaluation</h1><p>"+e(CREDIT)+"</p><p>Review gate only; no deployment or hardware claim.</p><pre>"+e(enc(o).decode())+"</pre>").encode()
def verify(file):
    with zipfile.ZipFile(file) as z:
        if sorted(z.namelist())!=["SHA256SUMS","paired.csv","report.html","run.json"] or any(i.file_size>LIMIT for i in z.infolist()):raise ValueError("Invalid export")
        fs={n:z.read(n) for n in z.namelist()}
    if fs["SHA256SUMS"]!="".join(f"{sha(fs[n])}  {n}\n" for n in ["paired.csv","report.html","run.json"]).encode():raise ValueError("Manifest mismatch")
    o=parse(fs["run.json"]);validate_run(o,fs["paired.csv"])
    if enc(o)!=fs["run.json"] or report(o)!=fs["report.html"]:raise ValueError("Report mismatch")
    return {"run_id":sha(fs["run.json"]),"decision":o["result"]["decision"]}
ACT=("save_policy","ingest","run","list","review","compare","export")
def dispatch(s,a,x):
    if a not in ACT or type(x)is not dict:raise ValueError("Invalid action")
    return getattr(s,a)(**x)
def serve(s,port):
    token=secrets.token_hex(32)
    def page(result):
        e=lambda x:html.escape(str(x),quote=True)
        examples={"save_policy":{"name":"review-v1","settings":{"max_mae_increase":"0","min_cases":30,"required_segments":["under-15C","15-to-25C","25C-and-up"],"unit":"MW"}},"ingest":{"file":"legacy/paired-holdout.csv","expected_sha256":"..."},"run":{"name":"review-v1","policy_sha256":"...","source_sha256":"..."},"review":{"run_id":"..."},"compare":{"left":"...","right":"..."},"export":{"run_id":"...","output":"evidence.zip"}}
        forms="".join(f'<form method=post><h2>{a}</h2><input type=hidden name=action value="{a}"><input type=hidden name=token value="{token}"><textarea name=args rows=5 cols=80>{e(json.dumps(v))}</textarea><button>Submit</button></form>' for a,v in examples.items())
        return ("<!doctype html><meta charset=utf-8><title>CanaryWeft</title><h1>CanaryWeft Review Studio</h1><p>"+e(CREDIT)+"</p><pre>"+e(enc(result).decode())+"</pre>"+forms).encode()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*_):pass
        def response(self,code,b):
            self.send_response(code);self.send_header("Content-Type","text/html; charset=utf-8");self.send_header("Cache-Control","no-store");self.send_header("Content-Security-Policy","default-src 'none';form-action 'self';frame-ancestors 'none'");self.end_headers();self.wfile.write(b)
        def valid(self):return self.path=="/" and self.headers.get("Host")==f"127.0.0.1:{self.server.server_port}"
        def do_GET(self):
            if self.valid():self.response(200,page(s.list()))
            else:self.response(404,b"Held")
        def do_POST(self):
            try:
                if not self.valid() or self.headers.get("Origin")!=f"http://127.0.0.1:{self.server.server_port}":raise ValueError()
                n=int(self.headers["Content-Length"])
                if not 0<n<=65536:raise ValueError()
                f=parse_qs(self.rfile.read(n).decode(),strict_parsing=True,keep_blank_values=True,max_num_fields=3)
                if set(f)!={"action","token","args"} or any(len(v)!=1 for v in f.values()) or f["token"][0]!=token:raise ValueError()
                self.response(200,page(dispatch(s,f["action"][0],parse(f["args"][0]))))
            except (ValueError,TypeError,KeyError,OSError,csv.Error,sqlite3.Error,DecimalException,RecursionError):self.response(400,b"Request held")
    with HTTPServer(("127.0.0.1",port),Handler) as svr:
        print(f"http://127.0.0.1:{svr.server_port}",flush=True);svr.serve_forever()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",default="canaryweft.sqlite");s=p.add_subparsers(dest="cmd",required=True);a=s.add_parser("action");a.add_argument("name",choices=ACT);a.add_argument("args",type=Path);v=s.add_parser("verify");v.add_argument("file");b=s.add_parser("serve");b.add_argument("--port",type=int,default=8794);x=p.parse_args()
    try:
        if x.cmd=="verify":o=verify(x.file)
        else:
            app=Studio(x.db)
            if x.cmd=="serve":serve(app,x.port);return
            if x.args.stat().st_size>65536:raise ValueError("Action input exceeds limit")
            o=dispatch(app,x.name,parse(x.args.read_bytes()))
        print(enc(o).decode())
    except (ValueError,TypeError,KeyError,OSError,csv.Error,sqlite3.Error,DecimalException,RecursionError,zipfile.BadZipFile):p.exit(2,"Request held: invalid source, policy, evidence, or local state\n")
if __name__=="__main__":main()
