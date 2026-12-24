"""Local English/German interface-label translation memory review workspace."""
import argparse,contextlib,hashlib,html,io,json,os,re,sqlite3,sys,zipfile
from pathlib import Path
from legacy import lexbridge as native
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
MEM_SHA="c8643f3246e1fffab3ae30115ba0c4f0099b1718a1985fdc5ecc73165fd02366"
WEIGHT_SHA="5675ca427a6fdc81d52d50dacee9479ab591d26f85f308701381bdd1829ebee0"
ROOT=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(v):return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate JSON field")
        d[k]=v
    return d
def reject(_):raise ValueError("nonfinite JSON")
def parse(b):return json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject)
def pin(v):
    if type(v)is not str or not re.fullmatch("[0-9a-f]{64}",v):raise ValueError("exact SHA256 required")
    return v
def integer(v,lo=0):
    if type(v)is not int or not lo<=v<=1000000:raise ValueError("invalid integer")
    return v
def ident(v):
    if type(v)is not str or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,63}",v):raise ValueError("invalid project identifier")
    return v
def raw(path,cap=262144,expected=None):
    p=Path(path)
    if p.is_symlink() or not p.is_file():raise ValueError("explicit regular local file required")
    with p.open("rb") as f:b=f.read(cap+1)
    if len(b)>cap or expected is not None and sha(b)!=expected:raise ValueError("size or pin mismatch")
    return b
def model():
    mem=raw(ROOT/"legacy/verified-run/memory.json",500000,MEM_SHA)
    w=raw(ROOT/"legacy/verified-run/weights.json",100000,WEIGHT_SHA)
    return parse(w),parse(mem)
def analyze(b):
    d=parse(b)
    if type(d)is not dict or not 1<=len(d)<=100:raise ValueError("1–100 supported source labels")
    w,m=model()
    return native.audit(w,d,m)
def pin_history(rows):
    return sha(wire(rows))
@contextlib.contextmanager
def db(path,write=False,check_schema=True):
    p=Path(path)
    if p.is_symlink() or not p.is_file():raise ValueError("initialize local database first")
    with contextlib.closing(sqlite3.connect(p,timeout=10)) as c:
        c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON");c.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        if check_schema and {r[1] for r in c.execute("PRAGMA table_info(projects)")}!={"id","head","inventory"}:raise ValueError("unpinned database schema")
        with c:yield c
def init(path):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    with db(path,True,False) as c:c.executescript("""CREATE TABLE projects(id TEXT PRIMARY KEY,head INTEGER NOT NULL,inventory TEXT NOT NULL);
    CREATE TABLE snapshots(project TEXT NOT NULL,rev INTEGER NOT NULL,source BLOB NOT NULL,pin TEXT NOT NULL,suggestions BLOB NOT NULL,decision_head INTEGER NOT NULL,decision_pin TEXT NOT NULL,PRIMARY KEY(project,rev),FOREIGN KEY(project) REFERENCES projects(id));
    CREATE TABLE decisions(project TEXT NOT NULL,rev INTEGER NOT NULL,seq INTEGER NOT NULL,key TEXT NOT NULL,source TEXT NOT NULL,mode TEXT NOT NULL,choice INTEGER,translation TEXT,PRIMARY KEY(project,rev,seq),FOREIGN KEY(project,rev) REFERENCES snapshots(project,rev));""")
    return {"initialized":True}
def validate_decision(row,suggestions):
    by_key={x["key"]:x for x in suggestions}; k=row["key"]
    if k not in by_key or row["source"]!=by_key[k]["source"]:raise ValueError("source label mismatch")
    mode=row["mode"]; choice=row["choice"]; trans=row["translation"]
    if mode=="skip":
        if choice is not None or trans is not None:raise ValueError("skip must omit translation")
    elif mode=="candidate":
        i=integer(choice)
        if i>=len(by_key[k]["suggestions"]) or trans!=by_key[k]["suggestions"][i]["translation"]:raise ValueError("candidate choice mismatch")
    elif mode=="manual":
        if choice is not None or not native.plain(trans):raise ValueError("manual translation must be supported plain text")
    else:raise ValueError("unknown explicit review mode")
def history(c,project):
    ident(project); p=c.execute("SELECT * FROM projects WHERE id=?",(project,)).fetchone()
    if p is None:raise ValueError("unknown project")
    inv=[];out=[]
    for s in c.execute("SELECT * FROM snapshots WHERE project=? ORDER BY rev",(project,)):
        n=integer(s["rev"],1)
        if n!=len(out)+1 or sha(s["source"])!=s["pin"]:raise ValueError("source history mismatch")
        a=analyze(s["source"])
        if wire(a)!=s["suggestions"]:raise ValueError("stored suggestions mismatch")
        rows=[dict(r) for r in c.execute("SELECT seq,key,source,mode,choice,translation FROM decisions WHERE project=? AND rev=? ORDER BY seq",(project,n))]
        for i,r in enumerate(rows,1):
            if integer(r["seq"],1)!=i:raise ValueError("invalid decision sequence")
            validate_decision(r,a)
        if integer(s["decision_head"])!=len(rows) or s["decision_pin"]!=pin_history(rows):raise ValueError("invalid decision inventory")
        inv.append([n,s["pin"],sha(s["suggestions"]),len(rows),pin_history(rows)])
        latest={r["key"]:r for r in rows}
        out.append({"revision":n,"source_sha256":s["pin"],"messages":parse(s["source"]),"suggestions":a,"decisions":rows,"current":latest,"complete":set(latest)=={x["key"] for x in a},"decision_head":len(rows)})
    if integer(p["head"])!=len(out) or p["inventory"]!=pin_history(inv):raise ValueError("invalid project inventory")
    if c.execute("SELECT COUNT(*) FROM decisions d LEFT JOIN snapshots s ON d.project=s.project AND d.rev=s.rev WHERE d.project=? AND s.rev IS NULL",(project,)).fetchone()[0]:raise ValueError("orphan decision")
    return inv,out
def public_snapshot(project,s):
    r={"schema":"stackweft.lexbridge.studio.v1","project":project,**s,"memory_sha256":MEM_SHA,"weights_sha256":WEIGHT_SHA,"credit":CREDIT}
    r["receipt_sha256"]=sha(wire(r));return r
class Studio:
    def __init__(self,path):self.path=Path(path)
    def create(self,project):
        ident(project)
        with db(self.path,True) as c:c.execute("INSERT INTO projects VALUES(?,?,?)",(project,0,pin_history([])))
        return {"project":project}
    def list(self):
        with db(self.path) as c:
            return {"projects":[{"project":p,"revisions":len(history(c,p)[1])} for p in [r[0] for r in c.execute("SELECT id FROM projects ORDER BY id")]]}
    def ingest(self,project,source,sha256,expected_revision):
        ident(project);integer(expected_revision);b=raw(source,expected=pin(sha256));a=analyze(b)
        with db(self.path,True) as c:
            inv,h=history(c,project)
            if len(h)!=expected_revision or h and h[-1]["source_sha256"]==sha(b):raise ValueError("stale or duplicate source revision")
            n=len(h)+1; empty=pin_history([]);c.execute("INSERT INTO snapshots VALUES(?,?,?,?,?,?,?)",(project,n,b,sha(b),wire(a),0,empty))
            inv.append([n,sha(b),sha(wire(a)),0,empty]);c.execute("UPDATE projects SET head=?,inventory=? WHERE id=?",(n,pin_history(inv),project))
        return {"project":project,"revision":n,"source_sha256":sha(b),"labels":len(a)}
    def show(self,project,revision):
        integer(revision,1)
        with db(self.path) as c:
            inv,h=history(c,project)
            if revision>len(h):raise ValueError("unknown revision")
            return public_snapshot(project,h[revision-1])
    def choose(self,project,revision,key,source,mode,choice,translation,expected_sequence):
        ident(project);integer(revision,1);integer(expected_sequence)
        with db(self.path,True) as c:
            inv,h=history(c,project)
            if not h or len(h)!=revision or h[-1]["decision_head"]!=expected_sequence:raise ValueError("stale review")
            s=h[-1];r={"seq":expected_sequence+1,"key":key,"source":source,"mode":mode,"choice":choice,"translation":translation}
            validate_decision(r,s["suggestions"]);c.execute("INSERT INTO decisions VALUES(?,?,?,?,?,?,?,?)",(project,revision,r["seq"],key,source,mode,choice,translation))
            rows=s["decisions"]+[r];q=pin_history(rows);c.execute("UPDATE snapshots SET decision_head=?,decision_pin=? WHERE project=? AND rev=?",(r["seq"],q,project,revision))
            inv[-1]=[revision,s["source_sha256"],sha(wire(s["suggestions"])),r["seq"],q];c.execute("UPDATE projects SET inventory=? WHERE id=?",(pin_history(inv),project))
        return {"project":project,"revision":revision,"sequence":r["seq"],"key":key,"mode":mode}
    def bundle(self,project,revision,expected_receipt_sha256):
        r=self.show(project,revision)
        if r["receipt_sha256"]!=pin(expected_receipt_sha256) or not r["complete"]:raise ValueError("unreviewed or stale report")
        approved={k:x["translation"] for k,x in r["current"].items() if x["mode"]!="skip"}
        if not approved:raise ValueError("no explicitly approved labels")
        decisions=[{"key":k,"source":r["messages"][k],"translation":v,"approved":True} for k,v in sorted(approved.items())]
        ftl=native.export(r["messages"],decisions)
        if native.parse(ftl)!=approved:raise ValueError("native patch roundtrip differs")
        # Quoted source and human translation remain inside the private bundle. Keep explicit provenance/terms for MPL suggestions.
        esc=lambda x:html.escape(str(x))
        rows="".join("<tr>"+"".join("<td>"+esc(v)+"</td>" for v in (k,r["messages"][k],x["mode"],x["translation"] or ""))+"</tr>" for k,x in sorted(r["current"].items()))
        page=("<!doctype html><html lang=en><meta charset=utf-8><title>Localization review</title><h1>"+esc(project)+" revision "+str(revision)+"</h1><table><tr><th>Key</th><th>Source</th><th>Disposition</th><th>Translation</th></tr>"+rows+"</table><p>"+CREDIT+"</p><p>Mozilla-authored translation-memory strings retain MPL 2.0; see NOTICE and corresponding source archive in the original product.</p></html>").encode()
        header="# Mozilla-authored reused strings retain MPL 2.0. See NOTICE and corresponding source archive.\n# User-authored translations retain their own rights.\n"
        ftl=header+ftl
        corpus=raw(ROOT/"legacy/firefox-string-sources.zip",400000,"83407c70a3ca4ba29d9fe4158abfd6a6eff34eba7a462f10e929761fb27dd154")
        files={"review.json":wire(r),"translated.ftl":ftl.encode(),"review.html":page,"NOTICE":raw(ROOT/"legacy/NOTICE",10000,"ba04e5adc4a2697c0d609e7a890169dcd8b09a676aa230e815db72d8e5760cc9"),"MPL-source-provenance.md":raw(ROOT/"legacy/PROVENANCE.md",10000,"685308161d7ee9e16dbe73ea5f266f1de68705a3b8205348a4bd5ba6dcdf50e7"),"firefox-string-sources.zip":corpus}
        files["SHA256SUMS"]="".join(f"{sha(b)}  {n}\n" for n,b in sorted(files.items())).encode()
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            for n,b in sorted(files.items()):
                i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
        return buf.getvalue()
    def export(self,project,revision,expected_receipt_sha256,output):
        b=self.bundle(project,revision,expected_receipt_sha256)
        with Path(output).open("xb") as f:f.write(b)
        return {"archive_sha256":sha(b)}
    def verify(self,project,revision,expected_receipt_sha256,archive):
        b=self.bundle(project,revision,expected_receipt_sha256)
        if raw(archive,len(b))!=b:raise ValueError("archive differs")
        return {"archive_sha256":sha(b),"verified":True}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("db");q=p.add_subparsers(dest="cmd",required=True);q.add_parser("init")
    for a in ("create","ingest","list","show","choose","export","verify"):q.add_parser(a).add_argument("args",type=Path)
    x=p.parse_args()
    try:
        if x.cmd=="init":r=init(x.db)
        else:
            args=parse(raw(x.args))
            if type(args)is not dict:raise ValueError("action object required")
            r=getattr(Studio(x.db),x.cmd)(**args)
        print(wire(r).decode(),end="")
    except (ValueError,TypeError,KeyError,OSError,OverflowError,RecursionError,sqlite3.Error):p.exit(2,"Action rejected: invalid input or inconsistent local review\n")
if __name__=="__main__":main()
