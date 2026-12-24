import tempfile,subprocess,json,sys,csv,zipfile,urllib.request,urllib.parse,urllib.error,re
from pathlib import Path
from fractions import Fraction
from studio import sha,enc,parse,report
with tempfile.TemporaryDirectory() as t:
    d=Path(t);db=d/"db";a=d/"args.json";fixture=Path("legacy/paired-holdout.csv");source=sha(fixture.read_bytes())
    def cli(ax,x,status=0):
        a.write_bytes(enc(x));p=subprocess.run([sys.executable,"-B","studio.py","--db",str(db),"action",ax,str(a)],capture_output=True,text=True)
        assert p.returncode==status,(p.stdout,p.stderr)
        if status:assert not p.stdout and "Traceback" not in p.stderr
        else:return parse(p.stdout)
    policy={"max_mae_increase":"0","min_cases":30,"required_segments":["under-15C","15-to-25C","25C-and-up"],"unit":"MW"}
    ph=cli("save_policy",{"name":"base","settings":policy})["policy_sha256"]
    cli("save_policy",{"name":"base","settings":{**policy,"min_cases":31}},2)
    cli("save_policy",{"name":"boolean","settings":{**policy,"min_cases":True}},2)
    cli("ingest",{"file":str(fixture),"expected_sha256":"0"*64},2)
    cli("ingest",{"file":str(fixture),"expected_sha256":source})
    run=cli("run",{"name":"base","policy_sha256":ph,"source_sha256":source})
    assert run["result"]["decision"]=="pass" and run["result"]["native"]==parse(Path("legacy/paired-result.json").read_bytes())
    rows=list(csv.DictReader(fixture.open()))
    expected=sum(abs(Fraction(r["observed"])-Fraction(r["candidate"]))-abs(Fraction(r["observed"])-Fraction(r["baseline"])) for r in rows)/len(rows)
    assert len(rows)==1968 and abs(Fraction(run["result"]["native"]["overall"]["candidate_minus_baseline_mae"])-expected)<Fraction(1,10**65)
    p2=cli("save_policy",{"name":"required-new","settings":{**policy,"required_segments":policy["required_segments"]+["not-present"]}})["policy_sha256"]
    r2=cli("run",{"name":"required-new","policy_sha256":p2,"source_sha256":source})
    assert r2["result"]["native"]["passed"] and r2["result"]["decision"]=="hold" and r2["result"]["missing_required_segments"]==["not-present"]
    assert cli("compare",{"left":run["run_id"],"right":r2["run_id"]})["right_decision"]=="hold"
    # Actual archived rows; swap predictions in one segment only as a clearly synthetic control.
    swapped=d/"swap.csv"
    with swapped.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader()
        for row in rows:
            if row["segment"]=="under-15C":row["baseline"],row["candidate"]=row["candidate"],row["baseline"]
            w.writerow(row)
    sp=sha(swapped.read_bytes());cli("ingest",{"file":str(swapped),"expected_sha256":sp})
    r3=cli("run",{"name":"base","policy_sha256":ph,"source_sha256":sp})
    assert r3["result"]["decision"]=="hold" and r3["result"]["native"]["overall"]["status"]=="pass" and r3["result"]["native"]["segments"]["under-15C"]["status"]=="regression"
    cli("compare",{"left":run["run_id"],"right":r3["run_id"]},2)
    out=d/"out.zip";cli("export",{"run_id":run["run_id"],"output":str(out)})
    cli("export",{"run_id":run["run_id"],"output":str(d/"copy.zip")});assert out.read_bytes()==(d/"copy.zip").read_bytes()
    cli("export",{"run_id":run["run_id"],"output":str(out)},2)
    def verify(f,expected):
        p=subprocess.run([sys.executable,"-B","studio.py","verify",str(f)],capture_output=True,text=True);assert p.returncode==expected and "Traceback" not in p.stderr
    verify(out,0)
    with zipfile.ZipFile(out) as z:fs={k:z.read(k) for k in z.namelist()}
    o=parse(fs["run.json"]);o["result"]["native"]["overall"]["cases"]=True;fs["run.json"]=enc(o);fs["report.html"]=report(o);fs["SHA256SUMS"]="".join(f"{sha(fs[k])}  {k}\n" for k in ["paired.csv","report.html","run.json"]).encode()
    bad=d/"bad.zip"
    with zipfile.ZipFile(bad,"w") as z:
        for k,b in fs.items():z.writestr(k,b)
    verify(bad,2)
    proc=subprocess.Popen([sys.executable,"-O","-B","studio.py","--db",str(db),"serve","--port","0"],stdout=subprocess.PIPE,text=True)
    try:
        url=proc.stdout.readline().strip();page=urllib.request.urlopen(url).read().decode();token=re.search('name=token value="([^"]+)"',page)[1]
        def post(token,body,status):
            q=urllib.request.Request(url,data=urllib.parse.urlencode(dict(action="review",args=body,token=token)).encode(),headers={"Origin":url})
            try:
                with urllib.request.urlopen(q) as r:assert r.status==status and b"1968" in r.read()
            except urllib.error.HTTPError as ex:assert ex.code==status and ex.read()==b"Request held"
        post("bad",json.dumps({"run_id":run["run_id"]}),400)
        post(token,'{"run_id":"bad","run_id":"'+run["run_id"]+'"}',400)
        post(token,json.dumps({"run_id":run["run_id"]}),200)
    finally:proc.terminate();proc.wait(5)
    assert sha(fixture.read_bytes())==source
print("PASS: exact 1,968 row native archive and independent rational delta; required missing segment holds, swapped single segment holds despite aggregate pass; persistent immutable pinned policy/runs, same-source compare, deterministic scoped export/replay, hostile CLI and actual optimized HTTP")
