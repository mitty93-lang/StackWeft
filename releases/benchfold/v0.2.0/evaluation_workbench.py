"""BenchFold frozen chronological evaluation, row export and reproducible report."""
import argparse,csv,hashlib,io,json,os,statistics,tempfile,zipfile
from pathlib import Path
from html import escape
import benchfold as b
AUTHOR="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SOURCE="f204db2c753b0937caac3cb35258562c14f073e4bbc76be24b4c51ce22767a93"
NAMES=("all","bill","size","majority")
CLASSES=("Adelie","Chinstrap","Gentoo")
def enc(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p,limit):
    if not p.is_file() or p.is_symlink():raise ValueError("regular input file required")
    with p.open("rb") as f:x=f.read(limit+1)
    if len(x)>limit:raise ValueError("input size limit")
    return x
def compute(data):
    if sha(data)!=SOURCE:raise ValueError("source differs from frozen public dataset")
    with tempfile.TemporaryDirectory() as td:
        src=Path(td)/"source.csv";src.write_bytes(data);out=Path(td)/"replay"
        e=b.train(src,out);rows=b.load(src);files={p.name:p.read_bytes() for p in out.iterdir()}
    w=json.loads(files["weights.json"]);maj=statistics.mode(y for x,y in rows[2007]+rows[2008])
    held=[];mats={k:{y:{z:0 for z in CLASSES} for y in CLASSES} for k in NAMES}
    for n,(x,y) in enumerate(rows[2009],1):
        preds={k:b.predict(w["models"][k],x) for k in NAMES[:-1]};preds["majority"]=maj
        held.append({"row":n,"observed":y,**preds,**dict(zip(b.COLS,x))})
        for k,p in preds.items():mats[k][y][p]+=1
    stats={}
    for k in NAMES:
        matrix=mats[k];detail={}
        for label in CLASSES:
            support=sum(matrix[label].values());predicted=sum(matrix[y][label] for y in CLASSES);tp=matrix[label][label]
            detail[label]={"support":support,"predicted":predicted,"correct":tp,"recall":tp/support if support else None,"precision":tp/predicted if predicted else None}
        hits=sum(matrix[y][y] for y in CLASSES)
        if hits!=(e["majority"] if k=="majority" else e["holdout"][k]):raise ArithmeticError("native score mismatch")
        stats[k]={"correct":hits,"total":len(held),"accuracy":hits/len(held),"confusion":matrix,"per_class":detail}
    chosen=w["chosen"];comparisons={}
    for k in NAMES:
        comparison={"both_correct":0,"selected_only":0,"comparator_only":0,"neither_correct":0}
        for r in held:
            a=r[chosen]==r["observed"];c=r[k]==r["observed"]
            s="both_correct" if a and c else "selected_only" if a else "comparator_only" if c else "neither_correct"
            comparison[s]+=1
        comparisons[k]=comparison
    evidence={"schema":"benchfold.evaluation-workbench.v2","credit":AUTHOR,"dataset_sha256":SOURCE,"native":e,"selected":chosen,"models":stats,"paired_comparison":comparisons,"scope":"frozen historical recorded adult morphology; later-observation split, no individual identity guarantee"}
    buf=io.StringIO(newline="");writer=csv.DictWriter(buf,fieldnames=list(held[0]),lineterminator="\n");writer.writeheader();writer.writerows(held)
    html=["<!doctype html><html lang='en'><meta charset='utf-8'><title>BenchFold chronological evaluation</title><style>body{font:16px system-ui;max-width:920px;margin:3rem auto;padding:0 1rem;color:#162d3a}table{border-collapse:collapse;width:100%;margin-bottom:2rem}th,td{padding:.65rem;border-bottom:1px solid #b5c6cd;text-align:left}caption{text-align:left;font-weight:bold}code{overflow-wrap:anywhere}</style><main><h1>BenchFold chronological evaluation</h1><p>109 training rows (2007), 114 development rows (2008), 119 held-out rows (2009). Feature selection predates holdout evaluation. No claims about individual identity separation.</p><table><caption>Held-out model comparison</caption><tr><th>Model</th><th>Correct</th><th>Accuracy</th></tr>"]
    for k,r in stats.items():html.append(f"<tr><th>{escape(k)}</th><td>{r['correct']} / {r['total']}</td><td>{r['accuracy']:.2%}</td></tr>")
    html.append("</table>")
    for k,r in stats.items():
        html.append(f"<table><caption>{escape(k)} confusion matrix (rows observed, columns predicted)</caption><tr><th>Observed</th>"+"".join(f"<th>{c}</th>" for c in CLASSES)+"</tr>")
        for y in CLASSES:html.append(f"<tr><th>{y}</th>"+"".join(f"<td>{r['confusion'][y][z]}</td>" for z in CLASSES)+"</tr>")
        html.append("</table>")
    html.append(f"<p>Source SHA-256 <code>{SOURCE}</code></p><p>{escape(AUTHOR)}. Data: Horst, Hill and Gorman, palmerpenguins (CC0).</p></main></html>")
    files.update({"report.json":enc(evidence),"heldout.csv":buf.getvalue().encode(),"report.html":"\n".join(html).encode()})
    return files,evidence
def bundle(data,reference):
    files,e=compute(data)
    for name in ("weights.json","evaluation.json","example.json","example-result.json"):
        if files[name]!=read(reference/name,2_000_000):raise ValueError("native frozen replay mismatch: "+name)
    receipt={"schema":"benchfold.bundle.v2","source_sha256":SOURCE,"credit":AUTHOR,"files":{k:{"sha256":sha(v),"bytes":len(v)} for k,v in files.items()}}
    files["receipt.json"]=enc(receipt)
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w") as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo(k,(2020,1,1,0,0,0));i.external_attr=0o100644<<16;z.writestr(i,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    return buf.getvalue(),e
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("operation",choices=["evaluate","verify"]);p.add_argument("data",type=Path);p.add_argument("bundle",type=Path);p.add_argument("--reference",type=Path,default=Path(__file__).resolve().parent/"verified-run");p.add_argument("--sha256");a=p.parse_args()
    try:
        raw=read(a.data,2_000_000);result,ev=bundle(raw,a.reference)
        if a.operation=="evaluate":
            if a.bundle.exists() or a.bundle.is_symlink() or a.bundle.suffix.lower()!=".zip" or not a.bundle.parent.is_dir():raise ValueError("fresh ZIP destination required")
            with tempfile.TemporaryDirectory(dir=a.bundle.parent) as td:
                f=Path(td)/"result.zip";f.write_bytes(result)
                if read(a.data,2_000_000)!=raw:raise ValueError("source changed during run")
                os.link(f,a.bundle)
        else:
            candidate=read(a.bundle,2_000_000)
            if a.sha256!=sha(candidate) or candidate!=result:raise ValueError("bundle pin or exact replay mismatch")
        print(enc({"bundle_sha256":sha(result),"selected":ev["selected"],"scores":{k:v["correct"] for k,v in ev["models"].items()},"heldout":119}).decode(),end="")
    except (OSError,ValueError,ArithmeticError,TypeError,KeyError,RecursionError) as e:p.exit(2,str(e)+"\n")
if __name__=="__main__":main()
