from hashlib import sha256
from pathlib import Path
import tempfile,subprocess,json,sys,zipfile,re,urllib.request,urllib.parse,urllib.error
from snapshot_studio import Studio

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);db=d/"library.sqlite";a=Path("legacy/snapshot-before.csv");b=Path("legacy/snapshot-after.csv")
    h=lambda p:sha256(p.read_bytes()).hexdigest()
    s=Studio(db);s.create("sample",["id"])
    r=s.add("sample",a,h(a));assert r["version"]==1
    r=s.add("sample",b,h(b),1);assert r["version"]==2
    s=Studio(db);v=s.compare("sample",1,2);assert v["totals"]=={"added":1,"removed":1,"changed":1};assert "values" not in v["changed"][0]
    assert s.move("sample","reviewed",2,0)["revision"]==1
    for fn in (lambda:s.move("sample","reviewed",1,0),lambda:s.add("sample",a,"0"*64,1),lambda:s.add("sample",a,h(a))):
        try:fn();raise AssertionError()
        except ValueError:pass
    s.move("sample","reviewed",1,1);restored=d/"restore.csv";s.restore("sample",1,restored);assert restored.read_bytes()==a.read_bytes()
    try:s.restore("sample",2,restored);raise AssertionError()
    except FileExistsError:pass
    e,f=d/"first.zip",d/"second.zip";s.export("sample",e);s.export("sample",f);assert e.read_bytes()==f.read_bytes()
    with zipfile.ZipFile(e) as z:
        assert z.read("versions/2.csv")==b.read_bytes()
        for row in z.read("SHA256SUMS").decode().splitlines():
            digest,name=row.split("  ");assert sha256(z.read(name)).hexdigest()==digest
    malformed=d/"bad.csv";malformed.write_bytes(b'id,data\nabc,"unterminated\n')
    bad_add=dict(dataset="sample",file=str(malformed),expected_sha256=h(malformed),parent=2)
    before=s.list()
    def cli_bad(action,args):
        f=d/"args.json";f.write_text(json.dumps(args))
        r=subprocess.run([sys.executable,"-B","snapshot_studio.py","--db",str(db),"action",action,str(f)],capture_output=True,text=True)
        assert r.returncode==2 and "Studio held:" in r.stderr and "Traceback" not in r.stderr and not r.stdout
    cli_bad("add",bad_add)
    for version in (True,False,1.0,0,-1,"1"):
        cli_bad("compare",dict(dataset="sample",before=version,after=2))
        cli_bad("move",dict(dataset="sample",name="reviewed",version=version,expected_revision=2))
    assert Studio(db).list()==before
    proc=subprocess.Popen([sys.executable,"-O","-B","snapshot_studio.py","--db",str(db),"serve","--port","0"],stdout=subprocess.PIPE,text=True)
    try:
        url=proc.stdout.readline().strip();page=urllib.request.urlopen(url).read().decode()
        token=re.search('name=token value="([^"]+)"',page)[1]
        def post(action,args,token):
            return urllib.request.urlopen(urllib.request.Request(url,data=urllib.parse.urlencode({"action":action,"args":json.dumps(args),"token":token}).encode(),headers={"Origin":url})).read()
        def held(action,args,token):
            try:post(action,args,token);raise AssertionError()
            except urllib.error.HTTPError as ex:assert ex.code==400 and ex.read()==b"Request held"
        held("add",bad_add,token)
        held("compare",dict(dataset="sample",before=True,after=2),token)
        fields=[("action","move"),("args",json.dumps(dict(dataset="sample",name="reviewed",version=2,expected_revision=2))),("token",token),("token","bad")]
        try:
            urllib.request.urlopen(urllib.request.Request(url,data=urllib.parse.urlencode(fields).encode(),headers={"Origin":url}));raise AssertionError()
        except urllib.error.HTTPError as ex:assert ex.code==400 and ex.read()==b"Request held"
        assert Studio(db).list()==before
        try:post("move",dict(dataset="sample",name="reviewed",version=2,expected_revision=2),"bad");raise AssertionError()
        except urllib.error.HTTPError as ex:assert ex.code==400
        assert b"reviewed" in post("move",dict(dataset="sample",name="reviewed",version=2,expected_revision=2),token)
        assert Studio(db).list()["refs"][0]["v"]==2
    finally:proc.terminate();proc.wait(10)
    print("PASS: exact historical native CSV fixture, immutable versions and parent graph, diff counts 1/1/1, stale/wrong pin/overwrite controls, ref rollback and restart, exact CSV restoration and ZIP, real HTTP forms")
