import csv,hashlib,json,sys,tempfile,subprocess,urllib.request,urllib.parse,urllib.error,re,zipfile,html,sqlite3
from pathlib import Path
from studio import Studio,dispatch,sha,data
with tempfile.TemporaryDirectory() as t:
    p=Path(t);db=p/"audit.sqlite";args=p/"args.json"
    original=Path("legacy/fixtures/wine-excerpt.csv");pin=sha(original.read_bytes())
    def cli(a,payload,expected=0):
        args.write_text(json.dumps(payload));r=subprocess.run([sys.executable,"-B","studio.py","--db",str(db),"action",a,str(args)],capture_output=True,text=True)
        assert r.returncode==expected,(r.stdout,r.stderr)
        if not expected:return json.loads(r.stdout)
        assert not r.stdout and "Traceback" not in r.stderr
    settings=dict(key=None,label="quality",split="demo_fold",delimiter=";")
    run=cli("ingest",dict(file=str(original),expected_sha256=pin,settings=settings))["run"]
    assert cli("ingest",dict(file=str(original),expected_sha256=pin,settings=settings))["run"]==run
    review=cli("review",dict(run=run))
    assert review["report"]==json.loads(Path("legacy/example-report.json").read_bytes())
    exp=dict(run=run,output=str(p/"out.zip"),expected_history_sha256=review["history_sha256"])
    cli("export",exp,2);assert not (p/"out.zip").exists()
    base=dict(run=run,group_id=1,selection=2,expected_revision=0,reason="fixture disposition")
    cli("decide",base,2);cli("decide",{**base,"selection":True},2)
    cli("decide",{**base,"selection":3})
    cli("decide",{**base,"selection":None},2)
    cli("export",exp,2)
    review=cli("review",dict(run=run))
    exp["expected_history_sha256"]=review["history_sha256"]
    result=cli("export",exp);assert result["rows"]==3
    with zipfile.ZipFile(p/"out.zip") as z:
        assert z.testzip() is None
        for line in z.read("SHA256SUMS").decode().splitlines():
            h,n=line.split("  ");assert sha(z.read(n))==h
        assert json.loads(z.read("receipt.json"))["retained_row_ids"]==[2,3,4]
        expected=list(csv.reader(original.open(),delimiter=";"))
        import io
        assert list(csv.reader(io.StringIO(z.read("retained.csv").decode()),delimiter=";"))==[expected[i] for i in (0,2,3,4)]
    cli("export",{**exp,"output":str(p/"second.zip")})
    assert (p/"out.zip").read_bytes()==(p/"second.zip").read_bytes()
    cli("export",exp,2)
    assert sha(original.read_bytes())==pin
    r=subprocess.Popen([sys.executable,"-O","-B","studio.py","--db",str(db),"serve","--port","0"],stdout=subprocess.PIPE,text=True)
    try:
        url=r.stdout.readline().strip();page=urllib.request.urlopen(url).read().decode();token=re.search('name=token value="([^"]+)"',page)[1]
        def post(a,payload,token,status):
            q=urllib.request.Request(url,data=urllib.parse.urlencode(dict(action=a,args=json.dumps(payload),token=token)).encode(),headers={"Origin":url})
            try:
                with urllib.request.urlopen(q) as response:assert response.status==status
            except urllib.error.HTTPError as e:assert e.code==status and e.read()==b"Request held"
        post("decide",{**base,"selection":None,"expected_revision":1},"invalid",400)
        duplicate=json.dumps({**base,"selection":None,"expected_revision":1})[:-1]+',"selection":3}'
        request=urllib.request.Request(url,data=urllib.parse.urlencode(dict(action="decide",args=duplicate,token=token)).encode(),headers={"Origin":url})
        try:
            urllib.request.urlopen(request)
            raise AssertionError("duplicate action parsed")
        except urllib.error.HTTPError as e:assert e.code==400 and e.read()==b"Request held"
        post("decide",{**base,"selection":None,"expected_revision":1},token,200)
    finally:r.terminate();r.wait(5)
    review=cli("review",dict(run=run));assert len(review["history"])==2
    raw=json.dumps({**base,"selection":None,"expected_revision":2})[:-1]+',"selection":3}'
    args.write_text(raw)
    r=subprocess.run([sys.executable,"-B","studio.py","--db",str(db),"action","decide",str(args)],capture_output=True)
    assert r.returncode==2 and not r.stdout
    assert cli("review",dict(run=run))==review
    # Independent corrupt copies: malformed persisted selections and revision gaps may neither review nor export.
    for statement in ("UPDATE decisions SET selection=2 WHERE revision=2","UPDATE decisions SET revision=4 WHERE revision=2"):
        corrupt=p/("corrupt-"+str(len(list(p.glob("corrupt-*"))))+".sqlite")
        with sqlite3.connect(db) as original,sqlite3.connect(corrupt) as target:
            original.backup(target)
            target.execute(statement)
        bad=Studio(corrupt)
        with sqlite3.connect(corrupt) as c:
            c.row_factory=sqlite3.Row
            history=[dict(row) for row in c.execute("SELECT group_id,revision,selection,reason FROM decisions WHERE run=? ORDER BY group_id,revision",(run,))]
        for action in (lambda:dispatch(bad,"review",{"run":run}),lambda:bad.export(run,p/"corrupted.zip",sha(data(history))),lambda:bad.decide(run,1,3,2,"repair")):
            try:action();raise AssertionError("corrupt history accepted")
            except ValueError:pass
        assert not (p/"corrupted.zip").exists()
    assert cli("export",{**exp,"output":str(p/"excluded.zip"),"expected_history_sha256":review["history_sha256"]})["rows"]==2
print("PASS actual CLI + loopback forms: native measured 4 rows, hold 2 crossing folds; explicit 3 or 0 selection, history CAS, stale/invalid/export holds, retained row identities, deterministic export and restart")
