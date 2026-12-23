"""Report aggregate paired native prediction transitions from pinned committed results."""
import argparse,sqlite3,sys
from pathlib import Path
from collections import Counter
from fractions import Fraction as F
from math import ceil,isfinite
import localbatch as lb

def scan(workspace,plan,dbpin,planpin):
    if workspace.is_symlink() or not workspace.is_file() or workspace.stat().st_size>150_000_000:raise ValueError("bounded regular database required")
    if any(Path(str(workspace)+x).exists() for x in ("-wal","-shm","-journal")):raise ValueError("settled snapshot required")
    data=workspace.read_bytes();pb=lb.bounded(plan)
    if lb.digest(data)!=dbpin or lb.digest(pb)!=planpin:raise ValueError("independent pin mismatch")
    p=lb.decode(pb);lb.fields(p,("schema","pairs"))
    if p["schema"]!="stackweft.localbatch-impact.v1" or type(p["pairs"])is not list or not 1<=len(p["pairs"])<=100:raise ValueError("invalid comparison scope")
    c=sqlite3.connect(":memory:");c.deserialize(data);c.row_factory=sqlite3.Row;c.execute("PRAGMA trusted_schema=OFF");c.execute("PRAGMA query_only=ON")
    if c.execute("PRAGMA user_version").fetchone()[0]!=1:raise ValueError("unsupported database")
    transitions=Counter();deltas=Counter();seen=set();proof=[]
    try:
        for item in p["pairs"]:
            lb.fields(item,("before","after"));a,b=map(lb.nz,(item["before"],item["after"]))
            if a==b or a in seen or b in seen:raise ValueError("duplicate pair scope")
            seen.update((a,b));x,y=lb.result(c,a),lb.result(c,b);u,v=x["receipt"],y["receipt"]
            for k in ("model","input_sha256","rows","data_source_sha256","adapter"):
                if u[k]!=v[k]:raise ValueError("pair mismatch: "+k)
            if u["version"]==v["version"] or u["model_manifest_sha256"]==v["model_manifest_sha256"]:raise ValueError("distinct versions required")
            for r in (u,v):
                m=lb.lookup(c,r["model"],r["version"])
                manifest=lb.manifest(bytes(m["manifest"]),r["model_manifest_sha256"])
                lb.verify_contents(manifest,lb.zip_read(bytes(m["contents"]),manifest))
                if m["pin"]!=r["model_manifest_sha256"] or manifest["adapter"]!=r["adapter"] or manifest["provenance_sha256"]!=r["data_source_sha256"]:raise ValueError("receipt registry mismatch")
            if u["adapter"]=="sparseloom-json-v1":
                ar,br=x["result"]["predictions"],y["result"]["predictions"]
                if len(ar)!=len(br) or len(ar)!=u["rows"]:raise ValueError("row mismatch")
                for j,k in zip(ar,br):transitions[(j["class"],k["class"])]+=1
            elif u["adapter"]=="weightvault-f64-v1":
                ar,br=x["result"]["rows"],y["result"]["rows"]
                if len(ar)!=len(br) or len(ar)!=u["rows"]:raise ValueError("row mismatch")
                for j,k in zip(ar,br):
                    old,new=j["historical_reference_reactions"],k["historical_reference_reactions"]
                    if type(old) not in (int,float) or type(new) not in (int,float) or not isfinite(old) or not isfinite(new):raise ValueError("invalid numeric output")
                    deltas[F(str(new))-F(str(old))]+=1
            else:raise ValueError("unsupported adapter")
            proof.append({"before_result":u["result_sha256"],"after_result":v["result_sha256"],"rows":u["rows"]})
    finally:c.close()
    if workspace.read_bytes()!=data or plan.read_bytes()!=pb:raise ValueError("snapshot changed during inspection")
    n=sum(deltas.values());m=sum(transitions.values())
    sorted_d=sorted(deltas.items())
    def quantile(p):
        if not n:return None
        threshold=ceil(p*n);cnt=0
        for x,w in sorted_d:
            cnt+=w
            if cnt>=threshold:return str(x)
    return {"schema":"stackweft.localbatch-impact-result.v1","pairs":proof,"class_rows":m,"changed_classes":sum(w for (a,b),w in transitions.items() if a!=b),
      "class_transitions":[{"before":a,"after":b,"rows":w} for (a,b),w in sorted(transitions.items())],
      "numeric_rows":n,"numeric_increased":sum(w for x,w in deltas.items() if x>0),"numeric_decreased":sum(w for x,w in deltas.items() if x<0),
      "numeric_equal":deltas[0],"numeric_delta_quantiles":{"p10":quantile(F(1,10)),"median":quantile(F(1,2)),"p90":quantile(F(9,10))},
      "numeric_mean_delta":str(sum(x*w for x,w in deltas.items())/n) if n else None,
      "scope":"aggregate version-output impact only, no accuracy or promotion judgment"}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path);p.add_argument("plan",type=Path);p.add_argument("--db-sha256",required=True);p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:sys.stdout.buffer.write(lb.enc(scan(a.workspace,a.plan,a.db_sha256,a.plan_sha256)));return 0
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error,AttributeError) as e:p.exit(2,str(e)+"\n")
if __name__=="__main__":raise SystemExit(main())
