"""FoldFence Studio — exact split-leakage audit and human quarantine disposition."""
import argparse,csv,hashlib,html,io,json,secrets,sqlite3,sys,tempfile,zipfile
from contextlib import contextmanager,closing
from pathlib import Path
from http.server import HTTPServer,BaseHTTPRequestHandler
from urllib.parse import parse_qs
from legacy import foldfence as ff

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
def sha(b):return hashlib.sha256(b).hexdigest()
def data(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
def unique_pairs(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError("Duplicate JSON field")
        result[key]=value
    return result
def illegal_constant(value):raise ValueError("Nonfinite JSON number")
def parse_json(raw):
    return json.loads(raw,object_pairs_hook=unique_pairs,parse_constant=illegal_constant)
def integer(v,minimum=1):
    if type(v)is not int or v<minimum:raise ValueError("Invalid exact integer")
    return v
@contextmanager
def db(path,write=False):
    with closing(sqlite3.connect(path,timeout=10)) as c:
        c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON")
        c.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        with c:yield c
def audit(raw,settings):
    csv.field_size_limit(128*1024)
    if type(settings)is not dict or set(settings)!={"key","label","split","delimiter"}:raise ValueError("Exact audit settings required")
    k,l,s,d=(settings[x] for x in ("key","label","split","delimiter"))
    if d not in (",",";","|","\t") or (k is not None and (type(k)is not list or any(type(x)is not str for x in k))) or any(x is not None and type(x)is not str for x in (l,s)):raise ValueError("Invalid settings")
    with tempfile.TemporaryDirectory() as t, closing(sqlite3.connect(":memory:")) as c:
        p=Path(t)/"input.csv";p.write_bytes(raw)
        header,report=ff.audit(c,ff.csv_rows(p,d),k,l,s)
        rows=[json.loads(r[0]) for r in c.execute("SELECT fields FROM r ORDER BY row_id")]
        kept=[r[0] for r in c.execute("SELECT row_id FROM keep ORDER BY row_id")]
    return header,report,rows,kept
class Studio:
    def __init__(self,path):
        self.path=path
        with db(path,True) as c:
            c.executescript("""CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,source BLOB NOT NULL,pin TEXT NOT NULL,settings BLOB NOT NULL,report BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS decisions(run TEXT NOT NULL,group_id INTEGER NOT NULL,revision INTEGER NOT NULL,selection INTEGER,reason TEXT NOT NULL,PRIMARY KEY(run,group_id,revision),FOREIGN KEY(run) REFERENCES runs(id));""")
    def load(self,c,run):
        r=c.execute("SELECT * FROM runs WHERE id=?",(run,)).fetchone()
        if not r or sha(r["source"])!=r["pin"] or sha(data([r["pin"],json.loads(r["settings"])]))!=run:raise ValueError("Run identity unavailable")
        h,a,rows,kept=audit(r["source"],json.loads(r["settings"]))
        if data(a)!=r["report"]:raise ValueError("Stored report mismatch")
        return r,h,a,rows,kept
    def ingest(self,file,expected_sha256,settings):
        with Path(file).open("rb") as f:raw=f.read(ff.MAX_BYTES+1)
        if len(raw)>ff.MAX_BYTES or sha(raw)!=expected_sha256:raise ValueError("Source size or digest mismatch")
        h,a,rows,kept=audit(raw,settings);run=sha(data([expected_sha256,settings]))
        with db(self.path,True) as c:
            c.execute("INSERT OR IGNORE INTO runs VALUES(?,?,?,?,?)",(run,raw,expected_sha256,data(settings),data(a)));self.load(c,run)
        return {"run":run,"report":a}
    def list(self):
        with db(self.path) as c:return {"runs":[{"run":r[0],"source_sha256":r[1],"summary":json.loads(r[2])["summary"]} for r in c.execute("SELECT id,pin,report FROM runs ORDER BY id")]}
    def history(self,c,run,a):
        groups={x["first_row"]:set(x["row_ids"]) for x in a["review"]}
        revisions={}
        rows=[dict(r) for r in c.execute("SELECT group_id,revision,selection,reason FROM decisions WHERE run=? ORDER BY group_id,revision",(run,))]
        for row in rows:
            g=integer(row["group_id"]); rev=integer(row["revision"]); selection=row["selection"]; reason=row["reason"]
            if g not in groups or rev!=revisions.get(g,0)+1:raise ValueError("Invalid persisted history")
            if selection is not None and integer(selection) not in groups[g]:raise ValueError("Persisted selection not in exact quarantine")
            if type(reason)is not str or not reason.strip() or len(reason)>500:raise ValueError("Invalid persisted reason")
            revisions[g]=rev
        return rows
    def review(self,run):
        with db(self.path) as c:
            r,h,a,rows,kept=self.load(c,run)
            return {"run":run,"report":a,"history":self.history(c,run,a)}
    def decide(self,run,group_id,selection,expected_revision,reason):
        integer(group_id);integer(expected_revision,0)
        if selection is not None:integer(selection)
        if type(reason)is not str or not reason.strip() or len(reason)>500:raise ValueError("Explicit reason required")
        with db(self.path,True) as c:
            r,h,a,rows,kept=self.load(c,run)
            self.history(c,run,a)
            g=next((x for x in a["review"] if x["first_row"]==group_id),None)
            if g is None or selection is not None and selection not in g["row_ids"]:raise ValueError("Selection not in exact quarantine")
            rev=c.execute("SELECT COALESCE(MAX(revision),0) FROM decisions WHERE run=? AND group_id=?",(run,group_id)).fetchone()[0]
            if rev!=expected_revision:raise ValueError("Stale decision revision")
            c.execute("INSERT INTO decisions VALUES(?,?,?,?,?)",(run,group_id,rev+1,selection,reason))
        return {"group_id":group_id,"revision":rev+1,"selection":selection}
    def export(self,run,output,expected_history_sha256):
        with db(self.path) as c:
            r,h,a,rows,kept=self.load(c,run);hist=self.history(c,run,a)
            if sha(data(hist))!=expected_history_sha256:raise ValueError("History changed or pin mismatch")
            latest={x["group_id"]:x for x in hist}
            if set(latest)!={x["first_row"] for x in a["review"]}:raise ValueError("Unresolved quarantine groups")
            selected=sorted(kept+[x["selection"] for x in latest.values() if x["selection"] is not None])
            # Chosen retained records are original values. No label or split reassignment.
            out=io.StringIO(newline="");w=csv.writer(out,delimiter=json.loads(r["settings"])["delimiter"],lineterminator="\n");w.writerow(h);w.writerows(rows[i-1] for i in selected)
            files={"retained.csv":out.getvalue().encode(),"audit.json":data(a),"decisions.json":data(hist),"receipt.json":data({"run":run,"source_sha256":r["pin"],"settings":json.loads(r["settings"]),"history_sha256":expected_history_sha256,"retained_row_ids":selected,"retained_csv_sha256":sha(out.getvalue().encode())})}
        files["SHA256SUMS"]="".join(f"{sha(b)}  {n}\n" for n,b in sorted(files.items())).encode()
        buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,"w") as z:
            for n,b in sorted(files.items()):
                i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
        with Path(output).open("xb") as f:f.write(buffer.getvalue())
        return {"sha256":sha(buffer.getvalue()),"rows":len(selected)}
ACTIONS=("ingest","list","review","decide","export")
def dispatch(s,a,x):
    if a not in ACTIONS or type(x)is not dict:raise ValueError("Invalid action")
    result=getattr(s,a)(**x)
    if a=="review":result["history_sha256"]=sha(data(result["history"]))
    return result
def serve(s,port):
    token=secrets.token_hex(32)
    def page(result):
        e=lambda v:html.escape(str(v),quote=True)
        examples={"ingest":{"file":"legacy/fixtures/wine-excerpt.csv","expected_sha256":"...","settings":{"key":None,"label":"quality","split":"demo_fold","delimiter":";"}},"review":{"run":"..."},"decide":{"run":"...","group_id":1,"selection":None,"expected_revision":0,"reason":"Keep excluded"},"export":{"run":"...","output":"review.zip","expected_history_sha256":"..."}}
        forms="".join(f'<form method=post><h2>{a}</h2><input type=hidden name=action value="{a}"><input type=hidden name=token value="{token}"><textarea name=args rows=5 cols=80>{e(json.dumps(v))}</textarea><button>Submit</button></form>' for a,v in examples.items())
        return ('<!doctype html><meta charset=utf-8><title>FoldFence Studio</title><h1>FoldFence Studio</h1><p>'+e(CREDIT)+'</p><pre>'+e(json.dumps(result,indent=2))+'</pre>'+forms).encode()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*_):pass
        def reply(self,code,b):
            self.send_response(code);self.send_header("Content-Type","text/html; charset=utf-8");self.send_header("Cache-Control","no-store");self.send_header("Content-Security-Policy","default-src 'none';form-action 'self';frame-ancestors 'none'");self.end_headers();self.wfile.write(b)
        def valid(self):return self.path=="/" and self.headers.get("Host")==f"127.0.0.1:{self.server.server_port}"
        def do_GET(self):
            if self.valid():self.reply(200,page(s.list()))
            else:self.reply(404,b"Held")
        def do_POST(self):
            try:
                if not self.valid() or self.headers.get("Origin")!=f"http://127.0.0.1:{self.server.server_port}":raise ValueError()
                n=int(self.headers["Content-Length"])
                if not 0<n<=32768:raise ValueError()
                f=parse_qs(self.rfile.read(n).decode(),strict_parsing=True,keep_blank_values=True,max_num_fields=3)
                if set(f)!={"action","token","args"} or any(len(v)!=1 for v in f.values()) or f["token"][0]!=token:raise ValueError()
                self.reply(200,page(dispatch(s,f["action"][0],parse_json(f["args"][0]))))
            except (ValueError,TypeError,KeyError,OSError,csv.Error,sqlite3.Error,RecursionError):self.reply(400,b"Request held")
    with HTTPServer(("127.0.0.1",port),Handler) as svr:
        print(f"http://127.0.0.1:{svr.server_port}",flush=True);svr.serve_forever()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",required=True);sub=p.add_subparsers(dest="command",required=True);a=sub.add_parser("action");a.add_argument("name",choices=ACTIONS);a.add_argument("args",type=Path);b=sub.add_parser("serve");b.add_argument("--port",type=int,default=8793);x=p.parse_args()
    try:
        s=Studio(x.db)
        if x.command=="serve":serve(s,x.port)
        else:
            if x.args.stat().st_size>65536:raise ValueError("Action input too large")
            print(json.dumps(dispatch(s,x.name,parse_json(x.args.read_bytes())),indent=2))
    except (ValueError,TypeError,KeyError,OSError,csv.Error,sqlite3.Error,RecursionError):p.exit(2,"Request held: invalid data, selection, source pin or state\n")
if __name__=="__main__":main()
