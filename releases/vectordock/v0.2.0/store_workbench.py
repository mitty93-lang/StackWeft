"""VectorDock v0.2.0 portable collection lifecycle and coherent query portfolios."""
import argparse,json,os,sqlite3,tempfile
from pathlib import Path
import vectordock as v
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
LIMIT=25_000_000
def canonical(x):return v.enc(x).encode()
def unique(pairs):
    d={}
    for k,x in pairs:
        if k in d:raise ValueError("duplicate JSON member")
        d[k]=x
    return d
def load(p):
    if not p.is_file() or p.is_symlink():raise ValueError("regular input file required")
    with p.open("rb") as f:b=f.read(LIMIT+1)
    if len(b)>LIMIT:raise ValueError("input limit")
    return b,json.loads(b,object_pairs_hook=unique)
def readonly(p):
    if not p.is_file() or p.is_symlink():raise ValueError("regular database required")
    c=v.dbopen(p,False);c.execute("PRAGMA trusted_schema=OFF");c.execute("BEGIN");return c
def snapshot(c):
    col=[];total=0
    for n,d,m in c.execute("SELECT name,dims,metric FROM collections ORDER BY name"):
        v.rid(n)
        if type(d)is not int or not 1<=d<=512 or m not in v.METRICS:raise ValueError("invalid collection configuration")
        rows=[]
        for i,vec,meta in c.execute("SELECT id,vec,meta FROM items WHERE collection=? ORDER BY id",(n,)):
            rows.append({"id":v.rid(i),"vector":v.vector(json.loads(vec,object_pairs_hook=unique),d,m),"metadata":v.md(json.loads(meta,object_pairs_hook=unique))});total+=1
            if total>10000:raise ValueError("snapshot item limit")
        col.append({"name":n,"dimension":d,"metric":m,"items":rows})
        if len(col)>128:raise ValueError("collection limit")
    if c.execute("SELECT count(*) FROM items").fetchone()[0]!=total:raise ValueError("orphan records")
    result={"schema":"vectordock.portable-store.v2","credit":CREDIT,"collections":col}
    if len(canonical(result))>LIMIT:raise ValueError("snapshot size limit")
    return result
def snapshot_file(p):
    c=readonly(p)
    try:return snapshot(c)
    finally:c.close()
def validate(doc):
    if type(doc)is not dict or set(doc)!={"schema","credit","collections"} or doc["schema"]!="vectordock.portable-store.v2" or doc["credit"]!=CREDIT or type(doc["collections"])is not list or len(doc["collections"])>128:raise ValueError("invalid snapshot")
    names=set();total=0
    for c in doc["collections"]:
        if type(c)is not dict or set(c)!={"name","dimension","metric","items"}:raise ValueError("invalid collection")
        n=v.rid(c["name"]);d=c["dimension"];m=c["metric"]
        if n in names or type(d)is not int or not 1<=d<=512 or m not in v.METRICS or type(c["items"])is not list:raise ValueError("invalid collection")
        names.add(n);total+=len(c["items"])
        if total>10000:raise ValueError("snapshot item limit")
        seen=set()
        for i in c["items"]:
            if type(i)is not dict or set(i)!={"id","vector","metadata"}:raise ValueError("invalid item")
            k=v.rid(i["id"])
            if k in seen:raise ValueError("duplicate item")
            seen.add(k);v.vector(i["vector"],d,m);v.md(i["metadata"])
    return total
def restore(raw,doc,dest,pin):
    if v.sha(raw)!=pin or raw!=canonical(doc):raise ValueError("snapshot pin or canonical bytes mismatch")
    total=validate(doc)
    if dest.exists() or dest.is_symlink() or not dest.parent.is_dir():raise ValueError("fresh database destination required")
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        p=Path(td)/"restore.sqlite";c=v.dbopen(p)
        try:
            for item in doc["collections"]:
                v.create(c,item["name"],item["dimension"],item["metric"])
                if item["items"]:v.put(c,item["name"],item["items"])
        finally:c.close()
        if canonical(snapshot_file(p))!=raw:raise ValueError("restored snapshot mismatches input")
        p.chmod(0o600);os.link(p,dest)
    return {"snapshot_sha256":pin,"collections":len(doc["collections"]),"items":total}
def portfolio(db,doc):
    if type(doc)is not dict or set(doc)!={"queries"} or type(doc["queries"])is not list or not 1<=len(doc["queries"])<=64:raise ValueError("bounded query portfolio required")
    c=readonly(db)
    try:
        snap=snapshot(c);out=[];seen=set()
        for q in doc["queries"]:
            if type(q)is not dict or set(q)!={"id","collection","query","top","where"}:raise ValueError("invalid query")
            k=v.rid(q["id"])
            if k in seen:raise ValueError("duplicate query")
            seen.add(k);out.append({"id":k,**v.query(c,q["collection"],q["query"],q["top"],q["where"])})
        return {"schema":"vectordock.query-portfolio.v2","credit":CREDIT,"snapshot_sha256":v.sha(canonical(snap)),"results":out}
    finally:c.close()
def save(p,data):
    if p.exists() or p.is_symlink() or not p.parent.is_dir():raise ValueError("fresh destination required")
    with tempfile.TemporaryDirectory(dir=p.parent) as td:
        f=Path(td)/"output";f.write_bytes(data);f.chmod(0o600);os.link(f,p)
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    a=s.add_parser("snapshot");a.add_argument("database",type=Path);a.add_argument("output",type=Path)
    a=s.add_parser("restore");a.add_argument("snapshot",type=Path);a.add_argument("database",type=Path);a.add_argument("--sha256",required=True)
    a=s.add_parser("portfolio");a.add_argument("database",type=Path);a.add_argument("queries",type=Path)
    a=s.add_parser("verify");a.add_argument("database",type=Path);a.add_argument("snapshot",type=Path);a.add_argument("--sha256",required=True)
    o=p.parse_args()
    try:
        if o.cmd=="snapshot":
            raw=canonical(snapshot_file(o.database));save(o.output,raw);r={"snapshot_sha256":v.sha(raw),"bytes":len(raw)}
        elif o.cmd=="restore":
            raw,doc=load(o.snapshot);r=restore(raw,doc,o.database,o.sha256)
        elif o.cmd=="portfolio":
            _,doc=load(o.queries);r=portfolio(o.database,doc)
        else:
            raw,doc=load(o.snapshot)
            if v.sha(raw)!=o.sha256 or raw!=canonical(snapshot_file(o.database)):raise ValueError("database or pin differs from snapshot")
            r={"verified":True,"snapshot_sha256":o.sha256,"items":validate(doc)}
        print(v.enc(r),end="");return 0
    except (OSError,ValueError,TypeError,KeyError,ArithmeticError,sqlite3.Error,RecursionError) as e:p.exit(2,str(e)+"\n")
if __name__=="__main__":raise SystemExit(main())
