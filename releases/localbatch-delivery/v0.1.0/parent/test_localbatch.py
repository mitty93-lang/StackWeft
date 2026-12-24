from contextlib import closing
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import localbatch as b
from demo_workflow import demo
H=Path(__file__).resolve().parent
D=H/"demo";PS=b.decode((D/"pins.json").read_bytes())
def c(db,*a):
    return subprocess.run([sys.executable,"-B",str(H/"localbatch.py"),str(db),*map(str,a)],capture_output=True,timeout=20)
class Integration(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.w=Path(self.t.name);self.db=self.w/"store.sqlite"
    def ok(self,*a):
        q=c(self.db,*a);self.assertEqual(q.returncode,0,q.stderr);return b.decode(q.stdout)
    def bad(self,*a):
        q=c(self.db,*a);self.assertEqual(q.returncode,2,q.stderr);self.assertEqual(q.stdout,b"");return q.stderr
    def register(self,m,v):
        return self.ok("register",m,v,D/"models"/f"{m}-{v}","--pin",PS[f"{m}-{v}"])
    def boot(self,m="sparseloom"):
        self.ok("init");self.register(m,"published");self.ok("promote",m,"published")
    def test_two_real_complete_workflows(self):
        r=demo(self.w/"clean")
        self.assertEqual({k:v["heldout_rows"] for k,v in r["evidence"].items()},{"sparseloom":237,"weightvault":3976})
        self.assertEqual(r,b.decode((H/"evidence"/"workflow-receipt.json").read_bytes()))
    def test_wrong_artifact_pin_and_corrupted_member(self):
        self.ok("init")
        copy=self.w/"pack";shutil.copytree(D/"models"/"weightvault-published",copy)
        self.bad("register","source","r1",copy,"--pin","0"*64)
        f=copy/"model.safetensors"; raw=f.read_bytes();f.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
        self.assertIn(b"digest mismatch",self.bad("register","source","r1",copy,"--pin",PS["weightvault-published"]))
        self.assertEqual(self.ok("inventory")["models"],[])
    def test_unapproved_schema_with_consistent_hash_fails(self):
        self.ok("init");copy=self.w/"pack";shutil.copytree(D/"models"/"sparseloom-published",copy)
        m=copy/"registry-manifest.json";t=b.decode(m.read_bytes());t["adapter"]="arbitrary-import"
        m.write_bytes(b.enc(t))
        self.assertIn(b"unsupported",self.bad("register","source","one",copy,"--pin",b.digest(m.read_bytes())))
    def test_invalid_shape_has_no_job_or_result(self):
        self.boot();x=self.w/"bad.json";x.write_text('{"rows":[[[10000,1]]]}')
        self.assertIn(b"in range",self.bad("submit","badpos","sparseloom",x))
        self.bad("status","badpos")
    def test_invalid_weightvault_values_fail_closed(self):
        self.boot("weightvault");x=self.w/"bad.json";x.write_text('{"rows":[{"type":"link","hour":24,"weekend":false}]}')
        self.assertIn(b"WeightVault row",self.bad("submit","badtime","weightvault",x));self.bad("status","badtime")
    def test_conflicting_job_id_and_exact_replay(self):
        self.boot();a=D/"sparseloom-batch.json";r=self.ok("submit","j","sparseloom",a)
        self.assertEqual(self.ok("submit","j","sparseloom",a),r)
        different=self.w/"other.json";different.write_bytes(b.enc({"rows":b.decode(a.read_bytes())["rows"][:2]}))
        self.bad("submit","j","sparseloom",different)
        out=self.ok("run","j");self.assertEqual(self.ok("run","j"),out)
        self.assertEqual(self.ok("submit","j","sparseloom",a)["status"],"complete")
        with closing(sqlite3.connect(self.db)) as q:self.assertIsNone(q.execute("SELECT body FROM job WHERE id='j'").fetchone()[0])
    def test_real_interruption_transaction_restarts_without_partial(self):
        self.boot()
        self.ok("submit","break-me","sparseloom",D/"sparseloom-batch.json")
        # Exit after score completion but before command can write its transaction result.
        probe='''import os,sys
import localbatch as b
o=b.Adapter.score
def interrupted(self,payload):
 o(self,payload);os._exit(71)
b.Adapter.score=interrupted
raise SystemExit(b.main([sys.argv[1],"run","break-me"]))
'''
        interrupted=subprocess.run([sys.executable,"-B","-c",probe,str(self.db)],cwd=H,capture_output=True,timeout=20)
        self.assertEqual(interrupted.returncode,71)
        self.assertEqual(interrupted.stdout,b"")
        self.assertEqual(self.ok("status","break-me")["status"],"queued")
        self.bad("result","break-me")
        self.assertEqual(self.ok("run","break-me")["receipt"]["rows"],237)
    def test_revoked_pending_version_cannot_score_or_restore(self):
        m="sparseloom";self.boot(m);self.register(m,"comparison")
        self.ok("promote",m,"comparison")
        self.ok("submit","blocked",m,D/"sparseloom-batch.json")
        self.ok("rollback",m);self.ok("revoke",m,"comparison")
        self.bad("run","blocked");self.bad("result","blocked")
        self.bad("rollback",m)
        self.assertEqual(self.ok("inventory")["active"][0]["version"],"published")
    def test_state_tamper_blocks_new_inference(self):
        m="sparseloom";self.boot(m);self.ok("submit","pending",m,D/"sparseloom-batch.json")
        with closing(sqlite3.connect(self.db)) as q:q.execute("UPDATE model SET contents=X'000102'");q.commit()
        self.bad("run","pending");self.assertEqual(self.ok("status","pending")["status"],"queued")
    def test_cannot_replace_or_cross_register_type(self):
        m="sparseloom";self.boot(m)
        x=D/"models"/"sparseloom-comparison";w=D/"models"/"weightvault-published"
        self.assertIn(b"immutable",self.bad("register",m,"published",x,"--pin",PS["sparseloom-comparison"]))
        self.assertIn(b"incompatible",self.bad("register",m,"new",w,"--pin",PS["weightvault-published"]))
    def test_invalid_user_json_rejected(self):
        self.boot();x=self.w/"bad.json";x.write_text('{"rows":[[]],"rows":[[]]}')
        self.assertIn(b"duplicate JSON",self.bad("submit","dup","sparseloom",x))
    def test_duplicate_init_refuses_to_change_database(self):
        self.boot()
        self.bad("init")
        self.assertEqual(self.ok("inventory")["active"][0]["version"],"published")
