"""SnapshotLoom Studio: local keyed-CSV dataset version library."""
import argparse,csv,hashlib,html,io,json,re,secrets,sqlite3,sys,tempfile,zipfile
from pathlib import Path
from contextlib import closing,contextmanager
from http.server import BaseHTTPRequestHandler,HTTPServer
from urllib.parse import parse_qs,urlsplit
from legacy import snapshot_loom as loom

def sha(raw):return hashlib.sha256(raw).hexdigest()
def ident(v):
    if not isinstance(v,str) or not loom.IDENT.fullmatch(v):raise ValueError("Invalid identifier")
    return v
def jsonbytes(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
def decoded(raw,keys):
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/"snapshot.csv";p.write_bytes(raw)
        try:return loom.load_snapshot(p,keys)
        except csv.Error as exc:raise ValueError("Invalid CSV quoting or structure") from exc
class Studio:
    def __init__(self,p):
        self.path=p
        with self.db(True) as c:
            c.executescript("""CREATE TABLE IF NOT EXISTS datasets(name TEXT PRIMARY KEY,keys TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS versions(dataset TEXT NOT NULL,v INTEGER NOT NULL,parent INTEGER,raw BLOB NOT NULL,raw_sha TEXT NOT NULL,semantic_sha TEXT NOT NULL,
            note TEXT NOT NULL,PRIMARY KEY(dataset,v),FOREIGN KEY(dataset) REFERENCES datasets(name),FOREIGN KEY(dataset,parent) REFERENCES versions(dataset,v));
            CREATE TABLE IF NOT EXISTS refs(dataset TEXT,name TEXT,v INTEGER NOT NULL,revision INTEGER NOT NULL,PRIMARY KEY(dataset,name),FOREIGN KEY(dataset,v) REFERENCES versions(dataset,v));""")
    @contextmanager
    def db(self,write=False):
        c=sqlite3.connect(self.path,timeout=10);c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON")
        try:
            c.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            with c:yield c
        finally:c.close()
    def create(self,dataset,keys):
        ident(dataset)
        if type(keys) is not list or not keys or len(keys)>128 or len(set(keys))!=len(keys):raise ValueError("Unique ordered key columns required")
        for k in keys:ident(k)
        with self.db(True) as c:c.execute("INSERT INTO datasets VALUES(?,?)",(dataset,json.dumps(keys)))
        return {"dataset":dataset,"keys":keys}
    def fetch(self,c,dataset,v):
        if type(v) is not int or v<1:raise ValueError("Positive integer version required")
        r=c.execute("SELECT * FROM versions WHERE dataset=? AND v=?",(dataset,v)).fetchone()
        if not r:raise ValueError("Unknown exact dataset version")
        key=c.execute("SELECT keys FROM datasets WHERE name=?",(dataset,)).fetchone()
        if sha(r["raw"])!=r["raw_sha"]:raise ValueError("Stored raw digest mismatch")
        snap=decoded(r["raw"],json.loads(key[0]))
        if snap["snapshot_sha256"]!=r["semantic_sha"]:raise ValueError("Stored semantic digest mismatch")
        return r,snap
    def add(self,dataset,file,expected_sha256,parent=None,note=""):
        ident(dataset)
        if not isinstance(note,str) or len(note)>2000:raise ValueError("Version note length limit")
        if parent is not None and (type(parent)is not int or parent<1):raise ValueError("Invalid parent")
        with Path(file).open("rb") as f:raw=f.read(loom.MAX_BYTES+1)
        if len(raw)>loom.MAX_BYTES or sha(raw)!=expected_sha256:raise ValueError("CSV size or exact source digest mismatch")
        with self.db(True) as c:
            r=c.execute("SELECT keys FROM datasets WHERE name=?",(dataset,)).fetchone()
            if not r:raise ValueError("Unknown dataset")
            current=c.execute("SELECT COALESCE(MAX(v),0) FROM versions WHERE dataset=?",(dataset,)).fetchone()[0]
            if current and parent is None:raise ValueError("Explicit existing parent required")
            if parent is not None:self.fetch(c,dataset,parent)
            snap=decoded(raw,json.loads(r[0]))
            c.execute("INSERT INTO versions VALUES(?,?,?,?,?,?,?)",(dataset,current+1,parent,raw,expected_sha256,snap["snapshot_sha256"],note))
        return {"dataset":dataset,"version":current+1,"parent":parent,**loom.describe(snap)}
    def compare(self,dataset,before,after,include_values=False):
        if type(include_values)is not bool:raise ValueError("Explicit Boolean required")
        with self.db() as c:
            _,a=self.fetch(c,dataset,before);_,b=self.fetch(c,dataset,after)
            return loom.compare(a,b,include_values)
    def move(self,dataset,name,version,expected_revision):
        ident(name)
        if type(expected_revision)is not int or expected_revision<0:raise ValueError("Invalid ref revision")
        with self.db(True) as c:
            self.fetch(c,dataset,version)
            prev=c.execute("SELECT revision FROM refs WHERE dataset=? AND name=?",(dataset,name)).fetchone()
            if (prev[0] if prev else 0)!=expected_revision:raise ValueError("Stale ref revision")
            c.execute("INSERT INTO refs VALUES(?,?,?,?) ON CONFLICT(dataset,name) DO UPDATE SET v=excluded.v,revision=excluded.revision",(dataset,name,version,expected_revision+1))
        return {"ref":name,"version":version,"revision":expected_revision+1}
    def restore(self,dataset,version,output):
        with self.db() as c:r,_=self.fetch(c,dataset,version);raw=r["raw"]
        with Path(output).open("xb") as f:f.write(raw)
        return {"bytes":len(raw),"sha256":sha(raw),"version":version}
    def list(self):
        with self.db() as c:
            return {"datasets":[dict(r) for r in c.execute("SELECT * FROM datasets ORDER BY name")],
                    "versions":[dict(r) for r in c.execute("SELECT dataset,v,parent,raw_sha,semantic_sha,note FROM versions ORDER BY dataset,v")],
                    "refs":[dict(r) for r in c.execute("SELECT * FROM refs ORDER BY dataset,name")]}
    def export(self,dataset,output):
        with self.db() as c:
            ds=c.execute("SELECT * FROM datasets WHERE name=?",(dataset,)).fetchone()
            if not ds:raise ValueError("Unknown dataset")
            files={};rows=[]
            for (v,) in c.execute("SELECT v FROM versions WHERE dataset=? ORDER BY v",(dataset,)):
                r,s=self.fetch(c,dataset,v);files[f"versions/{v}.csv"]=r["raw"];rows.append({k:r[k] for k in r.keys() if k!="raw"})
            files["dataset.json"]=jsonbytes({"dataset":dict(ds),"versions":rows,"refs":[dict(r) for r in c.execute("SELECT * FROM refs WHERE dataset=? ORDER BY name",(dataset,))]})
            files["SHA256SUMS"]="".join(f"{sha(b)}  {n}\n" for n,b in sorted(files.items())).encode()
        out=io.BytesIO()
        with zipfile.ZipFile(out,"w") as z:
            for n,b in sorted(files.items()):i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
        data=out.getvalue()
        with Path(output).open("xb") as f:f.write(data)
        return {"bytes":len(data),"sha256":sha(data)}
ACTIONS={"create","add","compare","move","restore","list","export"}
def dispatch(s,action,args):
    if action not in ACTIONS or type(args)is not dict:raise ValueError("Unknown action")
    return getattr(s,action)(**args)
def serve(s,port):
    token=secrets.token_hex(32)
    def page(message=""):
        e=lambda x:html.escape(str(x),quote=True)
        examples={"create":{"dataset":"example","keys":["id"]},"add":{"dataset":"example","file":"/local/example.csv","expected_sha256":"...","parent":None,"note":""},
                  "compare":{"dataset":"example","before":1,"after":2},"move":{"dataset":"example","name":"reviewed","version":2,"expected_revision":0},
                  "restore":{"dataset":"example","version":1,"output":"/new/path.csv"},"export":{"dataset":"example","output":"/new/archive.zip"}}
        forms="".join(f'<form method=post><h2>{a}</h2><input type=hidden name=token value="{token}"><input type=hidden name=action value="{a}"><textarea name=args rows=5 cols=65>{e(json.dumps(v))}</textarea><button>Submit</button></form>' for a,v in examples.items())
        return ('<!doctype html><meta charset=utf-8><title>SnapshotLoom Studio</title><style>body{font:16px system-ui;max-width:900px;margin:auto}form{border:1px solid #999;padding:1em;margin:1em}</style><h1>SnapshotLoom Studio</h1><p>Adam Joseph Rivers, CEO &amp; Founder, Synthicsoft Labs LLC</p><pre>'+e(message)+'</pre><h2>Current version library</h2><pre>'+e(json.dumps(s.list(),indent=2))+'</pre>'+forms).encode()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*_):pass
        def write(self,code,data):
            self.send_response(code);self.send_header("Content-Type","text/html; charset=utf-8");self.send_header("Cache-Control","no-store")
            self.send_header("Content-Security-Policy","default-src 'none';style-src 'unsafe-inline';form-action 'self';frame-ancestors 'none'");self.end_headers();self.wfile.write(data)
        def valid(self):return self.headers.get("Host")==f"127.0.0.1:{self.server.server_port}"
        def do_GET(self):
            if not self.valid() or self.path!="/":self.write(404,b"Held");return
            self.write(200,page())
        def do_POST(self):
            try:
                if not self.valid() or self.headers.get("Origin")!=f"http://127.0.0.1:{self.server.server_port}" or self.path!="/":raise ValueError()
                n=int(self.headers["Content-Length"])
                if not 0<n<=32768:raise ValueError()
                fields=parse_qs(self.rfile.read(n).decode(),keep_blank_values=True,strict_parsing=True,max_num_fields=3)
                if set(fields)!={"token","action","args"} or any(len(v)!=1 for v in fields.values()):raise ValueError()
                if fields["token"][0]!=token:raise ValueError()
                out=dispatch(s,fields["action"][0],json.loads(fields["args"][0]));self.write(200,page(json.dumps(out,indent=2)))
            except (ValueError,KeyError,TypeError,OSError,sqlite3.Error):self.write(400,b"Request held")
    with HTTPServer(("127.0.0.1",port),Handler) as svr:
        print(f"http://127.0.0.1:{svr.server_port}",flush=True);svr.serve_forever()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",required=True)
    sub=p.add_subparsers(dest="cmd",required=True);a=sub.add_parser("action");a.add_argument("name",choices=sorted(ACTIONS));a.add_argument("json",type=Path)
    a=sub.add_parser("serve");a.add_argument("--port",type=int,default=8792)
    x=p.parse_args()
    try:
        s=Studio(x.db)
        if x.cmd=="serve":serve(s,x.port);return
        if x.json.stat().st_size>65536:raise ValueError("Action input too large")
        print(json.dumps(dispatch(s,x.name,json.loads(x.json.read_bytes()))))
    except (ValueError,OSError,sqlite3.Error,TypeError,KeyError) as e:p.exit(2,f"Studio held: {e}\n")
if __name__=="__main__":main()
