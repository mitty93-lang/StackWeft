import unittest,tempfile,subprocess,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import localbatch as lb
from demo_workflow import cmd,native
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_atomic_stale_and_native(self):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); db=root/"proof.sqlite"; d=H/"demo"; pins=lb.decode((d/"pins.json").read_bytes());out={}
        cmd(db,"init")
        def gate(*a):
            return subprocess.run([sys.executable,"-B",str(H/"guarded_rollback.py"),str(db),*map(str,a)],capture_output=True,timeout=30)
        for m,files in (("sparseloom",[d/"sparseloom-batch.json"]),("weightvault",sorted(d.glob("weightvault-batch-*.json")))):
            for v in ("published","comparison"):
                cmd(db,"register",m,v,d/"models"/f"{m}-{v}","--pin",pins[f"{m}-{v}"])
            cmd(db,"promote",m,"published")
            orig=[]
            for i,f in enumerate(files):
                j=f"{m}-old-{i}";cmd(db,"submit",j,m,f);r=cmd(db,"run",j)
                self.assertEqual(r["result"],native(m,d/"models"/f"{m}-published",f,root));orig.append(r)
            cmd(db,"promote",m,"comparison")
            old=gate("inspect",m);self.assertEqual(old.returncode,0,old.stderr);plan=root/(m+".json");plan.write_bytes(old.stdout)
            pin=lb.digest(old.stdout)
            # An ABA switch restores the same names and pins; event identity changes.
            cmd(db,"rollback",m);cmd(db,"promote",m,"comparison")
            snapshot=cmd(db,"inventory")
            self.assertEqual(gate("apply",plan,"--pin",pin).returncode,2)
            self.assertEqual(cmd(db,"inventory"),snapshot)
            fresh=gate("inspect",m);self.assertEqual(fresh.returncode,0,fresh.stderr);plan.write_bytes(fresh.stdout);pin=lb.digest(fresh.stdout)
            self.assertEqual(gate("apply",plan,"--pin","0"*64).returncode,2)
            queued=f"{m}-queued";cmd(db,"submit",queued,m,files[0])
            with ThreadPoolExecutor(2) as ex: results=list(ex.map(lambda _:gate("apply",plan,"--pin",pin),range(2)))
            self.assertEqual(sorted(r.returncode for r in results),[0,2])
            receipt=lb.decode(next(r.stdout for r in results if r.returncode==0))
            self.assertEqual(receipt["version"],"published")
            self.assertEqual(gate("apply",plan,"--pin",pin).returncode,2)
            events=cmd(db,"inventory")["events"];self.assertEqual(len(events),len(snapshot["events"])+1)
            self.assertEqual(cmd(db,"run",queued)["result"],native(m,d/"models"/f"{m}-comparison",files[0],root))
            for i,f in enumerate(files):
                j=f"{m}-restored-{i}";cmd(db,"submit",j,m,f);r=cmd(db,"run",j)
                self.assertEqual(r["receipt"]["result_sha256"],orig[i]["receipt"]["result_sha256"])
                self.assertEqual(r["result"],native(m,d/"models"/f"{m}-published",f,root))
                self.assertEqual(cmd(db,"result",f"{m}-old-{i}"),orig[i])
            out[m]={"restored_rows":sum(x["receipt"]["rows"] for x in orig),"batches":len(files),"rollback_event":receipt["event"],"concurrent_successes":1,"concurrent_rejections":1,"stale_aba_rejected":True,"replay_rejected":True,"wrong_pin_rejected":True,"queued_version_preserved":True}
        (H/"GUARD-RESULT.json").write_bytes(lb.enc(out))
if __name__=="__main__":unittest.main()
