import unittest,tempfile,subprocess,sys
from pathlib import Path
from collections import Counter
from fractions import Fraction as F
import localbatch as lb
from demo_workflow import cmd,native
from impact import scan
H=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 def test_native_versions(self):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);db=root/"proof.sqlite";p=root/"plan.json";d=H/"demo";pins=lb.decode((d/"pins.json").read_bytes())
        cmd(db,"init");pairs=[];cls=Counter();num=[]
        for adapter,files in (("sparseloom",[d/"sparseloom-batch.json"]),("weightvault",sorted(d.glob("weightvault-batch-*.json")))):
            results={}
            for version in ("published","comparison"):
                pack=d/"models"/(adapter+"-"+version);cmd(db,"register",adapter,version,pack,"--pin",pins[adapter+"-"+version]);cmd(db,"promote",adapter,version)
                for i,f in enumerate(files):
                    j=f"{adapter}-{version}-{i}";cmd(db,"submit",j,adapter,f);r=cmd(db,"run",j);direct=native(adapter,pack,f,root);self.assertEqual(r["result"],direct);results[version,i]=direct
            for i,f in enumerate(files):
                pairs.append({"before":f"{adapter}-published-{i}","after":f"{adapter}-comparison-{i}"})
                a,b=results["published",i],results["comparison",i]
                if adapter=="sparseloom":
                    for x,y in zip(a["predictions"],b["predictions"]):cls[(x["class"],y["class"])]+=1
                else:
                    for x,y in zip(a["rows"],b["rows"]):num.append(F(str(y["historical_reference_reactions"]))-F(str(x["historical_reference_reactions"])))
        plan={"schema":"stackweft.localbatch-impact.v1","pairs":pairs}
        p.write_bytes(lb.enc(plan));frozen=db.read_bytes();pin=lb.digest(frozen)
        def call(dp=pin,pp=None):
            return subprocess.run([sys.executable,"-B",str(H/"impact.py"),str(db),str(p),"--db-sha256",dp,"--plan-sha256",pp or lb.digest(p.read_bytes())],capture_output=True)
        r=call();self.assertEqual(r.returncode,0,r.stderr);z=lb.decode(r.stdout)
        self.assertEqual(z,scan(db,p,pin,lb.digest(p.read_bytes())));self.assertEqual(z["class_rows"],237);self.assertEqual(z["numeric_rows"],3976)
        self.assertEqual({(x["before"],x["after"]):x["rows"] for x in z["class_transitions"]},cls)
        self.assertEqual(z["numeric_increased"],sum(x>0 for x in num));self.assertEqual(z["numeric_decreased"],sum(x<0 for x in num))
        self.assertEqual(F(z["numeric_mean_delta"]),sum(num)/len(num))
        s=sorted(num);self.assertEqual([F(z["numeric_delta_quantiles"][k]) for k in ("p10","median","p90")],[s[(len(s)*p+q-1)//q-1] for p,q in ((1,10),(1,2),(9,10))])
        self.assertEqual(call("0"*64).returncode,2);self.assertEqual(call(pp="0"*64).returncode,2)
        p.write_bytes(lb.enc({**plan,"pairs":[pairs[0],pairs[0]]}));self.assertEqual(call().returncode,2)
        p.write_bytes(lb.enc({**plan,"pairs":[{"before":pairs[0]["before"],"after":pairs[1]["after"]}]}));self.assertEqual(call().returncode,2)
        self.assertEqual(db.read_bytes(),frozen);(H/"IMPACT-RESULT.json").write_bytes(lb.enc(z))
if __name__=="__main__":unittest.main()
