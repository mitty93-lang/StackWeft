import json,sys,subprocess,tempfile,unittest
from pathlib import Path
import vectordock as v
from store_workbench import canonical,snapshot_file,portfolio,restore
class Workbench(unittest.TestCase):
 def test_native_full_roundtrip(self):
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);db=p/"a.sqlite";dest=p/"b.sqlite";c=v.dbopen(db)
        w=json.loads(Path("verified-run/weights.json").read_text());q=json.loads(Path("verified-run/fixture-query.json").read_text())
        for m in v.METRICS:
            v.create(c,m,len(q),m);v.put(c,m,w["vectors"])
        v.create(c,"empty",2,"l2");c.close()
        snap=snapshot_file(db);raw=canonical(snap);pin=v.sha(raw)
        r=restore(raw,snap,dest,pin);self.assertEqual(r["items"],len(w["vectors"])*3);self.assertEqual(canonical(snapshot_file(dest)),raw)
        request={"queries":[{"id":m,"collection":m,"query":q,"top":5,"where":{"year":2001}} for m in v.METRICS]}
        self.assertEqual(portfolio(db,request),portfolio(dest,request))
        for record,m in zip(portfolio(db,request)["results"],v.METRICS):
            self.assertEqual(record["hits"],v.rank(w["vectors"],q,m,5,{"year":2001}))
        with self.assertRaises(ValueError):restore(raw,snap,dest,pin)
        with self.assertRaises(ValueError):restore(raw,snap,p/"wrong.db","0"*64)
        self.assertFalse((p/"wrong.db").exists())
 def test_native_cli(self):
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);db=p/"a.sqlite";d=p/"b.sqlite";snap=p/"s.json";q=p/"q.json"
        c=v.dbopen(db);v.create(c,"a",2,"l2");v.put(c,"a",[{"id":"first","vector":[1,2],"metadata":{"year":2020}}]);c.close()
        q.write_text('{"queries":[{"id":"q","collection":"a","query":[1,2],"top":1,"where":{}}]}')
        def call(*args):return subprocess.run([sys.executable,"-B","store_workbench.py",*map(str,args)],capture_output=True)
        s=call("snapshot",db,snap);self.assertEqual(s.returncode,0,s.stderr);pin=json.loads(s.stdout)["snapshot_sha256"]
        self.assertEqual(call("restore",snap,d,"--sha256",pin).returncode,0)
        self.assertEqual(call("verify",d,snap,"--sha256",pin).returncode,0)
        self.assertEqual(call("portfolio",db,q).stdout,call("portfolio",d,q).stdout)
        c=v.dbopen(d);v.delete(c,"a","first");c.close()
        self.assertEqual(call("verify",d,snap,"--sha256",pin).returncode,2)
 def test_duplicate_item_and_query(self):
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)/"a.db";c=v.dbopen(d);v.create(c,"test",1,"l2");v.put(c,"test",[{"id":"x","vector":[1],"metadata":{}}]);c.close()
        snap=snapshot_file(d);snap["collections"][0]["items"]*=2;raw=canonical(snap)
        with self.assertRaises(ValueError):restore(raw,snap,Path(td)/"b.db",v.sha(raw))
        q={"id":"q","collection":"test","query":[1],"top":1,"where":{}}
        with self.assertRaises(ValueError):portfolio(d,{"queries":[q,q]})
