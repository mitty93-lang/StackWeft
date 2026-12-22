"""LocalBatch: a pinned-model registry and durable offline batch inference."""
from __future__ import annotations
import argparse
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sqlite3
import struct
import sys
import zipfile

from vendor import sparseloom as sp,weightvault as wv
CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
LIMIT=2_000_000
MAX_ROWS=1000
FORMATS={"weightvault-f64-v1":("model.safetensors","schema.json","weights.json","manifest.json","evaluation.json"),
         "sparseloom-json-v1":("weights.json","evaluation.json")}
HEX=re.compile("[0-9a-f]{64}")
ID=re.compile("[a-z0-9][a-z0-9_.-]{0,63}")
DDL=(
 "CREATE TABLE model (name TEXT NOT NULL, version TEXT NOT NULL, adapter TEXT NOT NULL, pin TEXT NOT NULL, manifest BLOB NOT NULL, contents BLOB NOT NULL, revoked INTEGER NOT NULL DEFAULT 0 CHECK(revoked IN (0,1)), PRIMARY KEY(name,version))",
 "CREATE TABLE active (name TEXT PRIMARY KEY, version TEXT NOT NULL, previous TEXT, FOREIGN KEY(name,version) REFERENCES model(name,version), FOREIGN KEY(name,previous) REFERENCES model(name,version))",
 "CREATE TABLE event (event_id INTEGER PRIMARY KEY AUTOINCREMENT, verb TEXT NOT NULL, name TEXT NOT NULL, version TEXT NOT NULL, other TEXT)",
 "CREATE TABLE job (id TEXT PRIMARY KEY, name TEXT NOT NULL, version TEXT NOT NULL, fingerprint TEXT NOT NULL, row_count INTEGER NOT NULL, body BLOB, status TEXT NOT NULL CHECK(status IN ('queued','complete')), result BLOB, receipt BLOB, FOREIGN KEY(name,version) REFERENCES model(name,version), CHECK((status='queued' AND body IS NOT NULL AND result IS NULL AND receipt IS NULL) OR (status='complete' AND body IS NULL AND result IS NOT NULL AND receipt IS NOT NULL)))"
)

def enc(x):return (json.dumps(x,ensure_ascii=True,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def digest(x):return sha256(x).hexdigest()
def nz(s):
    if not isinstance(s,str) or not ID.fullmatch(s):raise ValueError("identifier must be 1–64 lowercase ASCII letters, digits or ._-")
    return s
def pin(s):
    if not isinstance(s,str) or not HEX.fullmatch(s):raise ValueError("expected lowercase SHA-256")
    return s
def fields(o,k):
    if type(o) is not dict or set(o)!=set(k):raise ValueError("unexpected document fields")
def decode(b):
    if len(b)>LIMIT:raise ValueError("JSON exceeds size limit")
    def uniq(p):
        d={}
        for k,v in p:
            if k in d:raise ValueError("duplicate JSON fields")
            d[k]=v
        return d
    def bad(value):raise ValueError("nonfinite JSON constant")
    return json.loads(b,object_pairs_hook=uniq,parse_constant=bad)
def bounded(p,limit=LIMIT):
    if p.is_symlink() or not p.is_file() or p.stat().st_size>limit:raise ValueError("expected a bounded regular file")
    with p.open("rb") as f:b=f.read(limit+1)
    if len(b)>limit:raise ValueError("file exceeds size limit")
    return b
def manifest(raw,expected):
    if digest(raw)!=pin(expected):raise ValueError("artifact manifest does not match trusted pin")
    m=decode(raw)
    fields(m,("schema","adapter","provenance_sha256","files"))
    if m["schema"]!="stackweft.localbatch.manifest.v1" or type(m["adapter"]) is not str or m["adapter"] not in FORMATS:
        raise ValueError("unsupported adapter or manifest")
    pin(m["provenance_sha256"])
    fields(m["files"],FORMATS[m["adapter"]])
    for n,x in m["files"].items():
        fields(x,("bytes","sha256"));pin(x["sha256"])
        if type(x["bytes"]) is not int or not 1<=x["bytes"]<=LIMIT:raise ValueError("invalid artifact member size")
    return m
def verify_contents(m,files):
    if set(files)!=set(m["files"]):raise ValueError("artifact members differ")
    for n,b in files.items():
        if m["files"][n]!={"bytes":len(b),"sha256":digest(b)}:raise ValueError("artifact digest mismatch: "+n)

@dataclass
class Adapter:
    fmt: str
    obj: object
    def inputs(self,d):
        fields(d,("rows",));r=d["rows"]
        if not isinstance(r,list) or not 1<=len(r)<=MAX_ROWS:raise ValueError("batch must have 1–1000 rows")
        if self.fmt=="sparseloom-json-v1":
            for row in r:sp.sparse(row,self.obj.w)
        else:
            for x in r:
                fields(x,("type","hour","weekend"))
                if type(x["type"]) is not str or x["type"] not in wv.KINDS or type(x["hour"]) is not int or not 0<=x["hour"]<=23 or type(x["weekend"]) is not bool:raise ValueError("invalid WeightVault row")
        return r
    def score(self,d):
        r=self.inputs(d)
        if self.fmt=="sparseloom-json-v1":return {"predictions":[self.obj.predict(x) for x in r]}
        mode,weights=self.obj
        return {"model":mode,"rows":[{"historical_reference_reactions":wv.value(weights,mode,x["type"],x["hour"],x["weekend"])} for x in r]}

def make_adapter(m,f):
    verify_contents(m,f);e=decode(f["evaluation.json"]);p=m["provenance_sha256"]
    if m["adapter"]=="sparseloom-json-v1":
        if not isinstance(e,dict) or e.get("sha256_source")!=p:raise ValueError("source provenance pin mismatch")
        return Adapter(m["adapter"],sp.Classifier(decode(f["weights.json"])))
    if not isinstance(e,dict) or e.get("source_sha256")!=p:raise ValueError("source provenance pin mismatch")
    # Narrow WeightVault F64 schema; no arbitrary model graphs or pickle.
    w=decode(f["manifest.json"]);s=decode(f["schema.json"]);j=decode(f["weights.json"])
    fields(w,("schema","attribution","files"))
    files={a:f[a] for a in f if a!="manifest.json"}
    if w["schema"]!="weightvault.manifest.v1" or w["attribution"]!=CREDIT:raise ValueError("invalid WeightVault manifest")
    verify_contents(w,files)
    fields(s,("schema","attribution","mode","keys"))
    if s["schema"]!="weightvault.model.v1" or s["attribution"]!=CREDIT or s["mode"] not in wv.MODES:raise ValueError("invalid WeightVault schema")
    v=wv.decode(f["model.safetensors"]);k=s["keys"]
    if type(k) is not list or len(k)!=len(v) or any(type(a) is not str or not re.fullmatch(r"[a-z]+(?:\|[a-z]+:[0-9]+)?",a) for a in k) or len(k)!=len(set(k)) or "global" not in k:raise ValueError("invalid coefficient keys")
    if j!={"attribution":CREDIT,"keys":k,"mode":s["mode"],"weights":list(v)}:raise ValueError("portable JSON does not match native tensor payload")
    return Adapter(m["adapter"],(s["mode"],dict(zip(k,v))))

def load_pack(path,expected):
    if path.is_symlink() or not path.is_dir():raise ValueError("artifact directory required")
    raw=bounded(path/"registry-manifest.json");m=manifest(raw,expected)
    if {p.name for p in path.iterdir()}!=set(m["files"])|{"registry-manifest.json"}:raise ValueError("unapproved artifact directory member")
    f={n:bounded(path/n) for n in m["files"]}
    return raw,m,f,make_adapter(m,f)

def open_db(path,init=False):
    if path.is_symlink() or (not init and not path.is_file()):raise ValueError("initialize an explicit nonsymlink workspace database first")
    c=sqlite3.connect(path,timeout=12,isolation_level=None)
    c.row_factory=sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA trusted_schema=OFF")
    if init:
        with tx(c):
            if c.execute("PRAGMA user_version").fetchone()[0]!=0 or c.execute("SELECT count(*) FROM sqlite_master").fetchone()[0]!=0:
                raise ValueError("workspace already initialized or unrelated SQLite database")
            for q in DDL:c.execute(q)
            c.execute("PRAGMA user_version=1")
    elif c.execute("PRAGMA user_version").fetchone()[0]!=1:
        c.close();raise ValueError("unsupported workspace")
    return c
@contextmanager
def tx(c):
    c.execute("BEGIN IMMEDIATE")
    try:
        yield
        c.commit()
    except BaseException:
        c.rollback();raise
def lookup(c,n,v):
    r=c.execute("SELECT * FROM model WHERE name=? AND version=?",(n,v)).fetchone()
    if r is None:raise ValueError("unregistered model version")
    return r
def stored(r):
    if r["revoked"]:raise ValueError("registered version has been revoked")
    raw=bytes(r["manifest"]);m=manifest(raw,r["pin"])
    if r["adapter"]!=m["adapter"]:raise ValueError("stored adapter mismatch")
    f=zip_read(bytes(r["contents"]),m);return m,make_adapter(m,f)

def zip_pack(f):
    from io import BytesIO
    b=BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        for n,x in sorted(f.items()):
            z.writestr(zipfile.ZipInfo(n,date_time=(2026,12,15,0,0,0)),x)
    return b.getvalue()
def zip_read(b,m):
    from io import BytesIO
    with zipfile.ZipFile(BytesIO(b)) as z:
        members=z.infolist()
        if len(members)!=len(m["files"]) or {x.filename for x in members}!=set(m["files"]) or any(x.file_size!=m["files"][x.filename]["bytes"] for x in members):raise ValueError("stored archive shape changed")
        return {i.filename:z.read(i) for i in members}

def event(c,verb,n,v,other=None):
    return c.execute("INSERT INTO event(verb,name,version,other) VALUES(?,?,?,?)",(verb,n,v,other)).lastrowid

def register(c,name,version,directory,expected):
    n,v=nz(name),nz(version)
    raw,m,f,_=load_pack(directory,expected); blob=zip_pack(f)
    with tx(c):
        row=c.execute("SELECT version,pin,revoked FROM model WHERE name=? AND version=?",(n,v)).fetchone()
        if row:
            if row["pin"]!=expected or row["revoked"]:raise ValueError("immutable or revoked version cannot be replaced")
            return {"name":n,"version":v,"pin":expected,"status":"already_registered"}
        # One compatibility contract per logical model.
        fmts={x[0] for x in c.execute("SELECT DISTINCT adapter FROM model WHERE name=?",(n,))}
        if fmts and fmts!={m["adapter"]}:raise ValueError("incompatible adapter for this logical model")
        c.execute("INSERT INTO model(name,version,adapter,pin,manifest,contents) VALUES(?,?,?,?,?,?)",(n,v,m["adapter"],expected,raw,blob))
        event(c,"register",n,v)
    return {"name":n,"version":v,"pin":expected,"status":"registered"}

def promote(c,name,version=None,rollback=False):
    n=nz(name)
    with tx(c):
        old=c.execute("SELECT version,previous FROM active WHERE name=?",(n,)).fetchone()
        prior=old["version"] if old else None
        v=old["previous"] if rollback and old else None if rollback else nz(version)
        if v is None:raise ValueError("no previous model version")
        stored(lookup(c,n,v))
        if prior==v:return {"name":n,"version":v,"previous":old["previous"],"status":"already_active"}
        c.execute("INSERT INTO active(name,version,previous) VALUES(?,?,?) ON CONFLICT(name) DO UPDATE SET version=excluded.version,previous=excluded.previous",(n,v,prior))
        i=event(c,"rollback" if rollback else "promote",n,v,prior)
    return {"name":n,"version":v,"previous":prior,"event":i}

def revoke(c,name,version):
    n,v=nz(name),nz(version)
    with tx(c):
        r=lookup(c,n,v)
        if c.execute("SELECT 1 FROM active WHERE name=? AND version=?",(n,v)).fetchone():raise ValueError("promote a different version before revoking the active one")
        if not r["revoked"]:
            c.execute("UPDATE model SET revoked=1 WHERE name=? AND version=?",(n,v));event(c,"revoke",n,v)
    return {"name":n,"version":v,"revoked":True}

def submit(c,job,name,d):
    j,n=nz(job),nz(name);body=enc(d)
    if len(body)>LIMIT:raise ValueError("serialized batch exceeds size limit")
    b=digest(body)
    with tx(c):
        old=c.execute("SELECT name,version,fingerprint,status,row_count FROM job WHERE id=?",(j,)).fetchone()
        if old:
            if old["name"]!=n or old["fingerprint"]!=b:raise ValueError("job ID already belongs to different input")
            return {"job":j,"model":n,"version":old["version"],"status":old["status"],"rows":old["row_count"]}
        a=c.execute("SELECT version FROM active WHERE name=?",(n,)).fetchone()
        if not a:raise ValueError("choose an active model before submitting")
        v=a[0]
        m,q=stored(lookup(c,n,v));k=len(q.inputs(d))
        c.execute("INSERT INTO job(id,name,version,fingerprint,row_count,body,status) VALUES(?,?,?,?,?,?,'queued')",(j,n,v,b,k,body))
    return {"job":j,"model":n,"version":v,"status":"queued","rows":k}

def jo(c,j):
    r=c.execute("SELECT * FROM job WHERE id=?",(nz(j),)).fetchone()
    if r is None:raise ValueError("unknown job")
    return r
def status(c,j):
    r=jo(c,j)
    return {"job":j,"model":r["name"],"version":r["version"],"input_sha256":r["fingerprint"],"status":r["status"],"rows":r["row_count"]}
def result(c,j):
    r=jo(c,j)
    if r["status"]!="complete":raise ValueError("job has no committed result")
    out=bytes(r["result"]);receipt=decode(bytes(r["receipt"]))
    if receipt["job"]!=j or receipt["model"]!=r["name"] or receipt["version"]!=r["version"] or receipt["input_sha256"]!=r["fingerprint"] or receipt["result_sha256"]!=digest(out):
        raise ValueError("stored result receipt mismatch")
    return {"receipt":receipt,"result":decode(out)}
def run(c,j):
    # One writer transaction spans computation and publication. Restart after interruption
    # leaves only the already committed queued job and its immutable model reference.
    with tx(c):
        r=jo(c,j)
        if r["status"]=="complete":return result(c,j)
        b=bytes(r["body"])
        if digest(b)!=r["fingerprint"]:raise ValueError("stored job input changed")
        model=lookup(c,r["name"],r["version"]);m,a=stored(model)
        out=enc(a.score(decode(b)))
        if len(out)>LIMIT:raise ValueError("result exceeds size limit")
        receipt={"job":j,"model":r["name"],"version":r["version"],"input_sha256":r["fingerprint"],"result_sha256":digest(out),"model_manifest_sha256":model["pin"],
                 "data_source_sha256":m["provenance_sha256"],"rows":r["row_count"],"adapter":m["adapter"],"status":"complete"}
        c.execute("UPDATE job SET body=NULL,result=?,receipt=?,status='complete' WHERE id=?",(out,enc(receipt),j))
        return {"receipt":receipt,"result":decode(out)}
def inventory(c):
    return {"models":[dict(x) for x in c.execute("SELECT name,version,adapter,pin,revoked FROM model ORDER BY name,version")],
      "active":[dict(x) for x in c.execute("SELECT * FROM active ORDER BY name")],
      "events":[dict(x) for x in c.execute("SELECT * FROM event ORDER BY event_id")]}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path);sub=p.add_subparsers(dest="cmd",required=True)
    for k in ("init","inventory"):sub.add_parser(k)
    a=sub.add_parser("register");a.add_argument("name");a.add_argument("version");a.add_argument("directory",type=Path);a.add_argument("--pin",required=True)
    for k in ("promote","revoke"):
        a=sub.add_parser(k);a.add_argument("name");a.add_argument("version")
    a=sub.add_parser("rollback");a.add_argument("name")
    a=sub.add_parser("submit");a.add_argument("job");a.add_argument("name");a.add_argument("input",type=Path)
    for k in ("run","status","result"):
        a=sub.add_parser(k);a.add_argument("job")
    args=p.parse_args(argv)
    c=None
    try:
        c=open_db(args.workspace,args.cmd=="init")
        if args.cmd=="init":r={"status":"initialized","schema":1}
        elif args.cmd=="register":r=register(c,args.name,args.version,args.directory,args.pin)
        elif args.cmd=="promote":r=promote(c,args.name,args.version)
        elif args.cmd=="rollback":r=promote(c,args.name,rollback=True)
        elif args.cmd=="revoke":r=revoke(c,args.name,args.version)
        elif args.cmd=="submit":r=submit(c,args.job,args.name,decode(bounded(args.input)))
        elif args.cmd=="inventory":r=inventory(c)
        elif args.cmd=="run":r=run(c,args.job)
        elif args.cmd=="status":r=status(c,args.job)
        else:r=result(c,args.job)
        sys.stdout.buffer.write(enc(r));return 0
    except (ValueError,KeyError,TypeError,OverflowError,RecursionError,OSError,sqlite3.Error,zipfile.BadZipFile,struct.error) as e:
        print(f"localbatch: {e}",file=sys.stderr);return 2
    finally:
        if c is not None:c.close()
if __name__=="__main__":raise SystemExit(main())
