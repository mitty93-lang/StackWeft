from pathlib import Path
import json
import subprocess
import sys
import os
import time
import unittest
from reply_hook import VisibleReplyHook, LocalReplyJournal
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).resolve().parent
def metadata(n=1,**extra):
    return {"id":f"reply-{n}","model":"demo","sequence":n,"role":"assistant","visibility":"public_reply",**extra}
def cli(data):
    return subprocess.run([sys.executable,"-B",str(ROOT/"reply_hook.py"),"-","--allow-local-visible-replies"],input=data,capture_output=True)

class TestHook(unittest.TestCase):
    def test_cli_and_counter_contract(self):
        fixture=ROOT/"reply-hook-example.jsonl"; prior=fixture.read_bytes()
        output=cli(prior)
        self.assertEqual(output.returncode,0,output.stderr)
        result=json.loads(output.stdout)
        self.assertEqual(result["forbidden"],dict(donkey_punch=5,mushroom_stamp=1,visible_replies=4))
        self.assertEqual(result["ordinary"]["total"]["failure_to_success"],"3:1")
        self.assertEqual(result["ordinary"]["total"]["digital_peni"],3)
        self.assertEqual(fixture.read_bytes(),prior)
        baseline=ROOT/"counter.js"
        if baseline.exists():
            script="""const fs=require('node:fs');const c=require('./counter.js').createCounter();
            for(const l of fs.readFileSync('reply-hook-example.jsonl','utf8').trim().split(String.fromCharCode(10))){
              const r=JSON.parse(l);c.record({id:r.id,model:r.model,
              outcome:r.f_codes.length?'failure':'success',fCodes:r.f_codes});}
            console.log(JSON.stringify({counts:c.counts(),f:c.forbiddenCounts()}));"""
            js=json.loads(subprocess.check_output(["node","-e",script],cwd=ROOT))
            self.assertEqual(js,{"counts":{"failure":3,"success":1,"unscored":0},
                                 "f":{"donkeyPunch":5,"mushroomStamp":1}})
    def test_atomic_negative_cli(self):
        base=ROOT.joinpath("reply-hook-example.jsonl").read_bytes()
        for event in (dict(metadata(5),f_codes=["F137"]),dict(metadata(6),f_codes=[]),
                      dict(metadata(2),f_codes=[]),dict(metadata(5,role="tool"),f_codes=[]),
                      dict(metadata(5,visibility="hidden"),f_codes=[]),
                      dict(metadata(5),f_codes=[],text="private synthetic marker"),
                      dict(metadata(5),f_codes="F011")):
            r=cli(base+json.dumps(event).encode())
            self.assertEqual((r.returncode,r.stdout),(2,b""))
            self.assertNotIn(b"private synthetic",r.stderr)
    def test_host_callback_no_text_retained(self):
        seen=[]
        def local(text):
            seen.append(text=="synthetic visible marker")
            return ["F011","F011"] if seen[-1] else []
        with self.assertRaises(ValueError):VisibleReplyHook(classifier=local)
        h=VisibleReplyHook(local_authorized=True,classifier=local)
        self.assertTrue(h.visible_reply(metadata(), "synthetic visible marker"))
        self.assertFalse(h.visible_reply(metadata(), "synthetic visible marker"))
        self.assertTrue(h.visible_reply(metadata(2), "clean synthetic"))
        with self.assertRaises(ValueError):h.visible_reply(metadata(3,visibility="hidden"), "hidden marker")
        self.assertEqual(seen,[True,True,False])
        self.assertNotIn("synthetic",repr(h._seen))
        self.assertEqual(h.totals()["forbidden"]["donkey_punch"],2)

    def test_failover_restart_redaction_and_concurrency(self):
        def primary(_):raise RuntimeError("private marker must never leak")
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"journal.db"
            a=LocalReplyJournal(path,local_authorized=True,classifier=primary,fallback=lambda _:["F137"])
            self.assertEqual(a.record(metadata(),text="private marker must never leak")["status"],"pending")
            self.assertEqual(a.snapshot()["pending_sequences"],[1])
            self.assertEqual(a.snapshot()["counts"]["ordinary"]["total"]["scored"],0)
            self.assertEqual(a.record(metadata(),text="private marker must never leak")["status"],"pending")
            with self.assertRaises(ValueError):a.record(metadata(2),codes=[])
            b=LocalReplyJournal(path,local_authorized=True,classifier=primary,fallback=lambda _:["F011"])
            self.assertEqual(b.record(metadata(),text="private marker must never leak")["route"],"fallback")
            self.assertEqual(b.record(metadata(),text="private marker must never leak")["status"],"duplicate")
            def contender(_):
                return LocalReplyJournal(path,local_authorized=True).record(metadata(2),codes=["F022"])["status"]
            with ThreadPoolExecutor(max_workers=2) as pool:
                self.assertEqual(sorted(pool.map(contender,range(2))),["duplicate","recorded"])
            snapshot=b.snapshot()
            self.assertEqual(snapshot["pending_sequences"],[])
            self.assertEqual(snapshot["counts"]["forbidden"],
                             {"donkey_punch":2,"mushroom_stamp":1,"visible_replies":2})
            self.assertEqual([r["status"] for r in snapshot["audit"]],["pending","fallback","classified"])
            self.assertNotIn(b"private marker",path.read_bytes())

    def test_native_cli_journal_and_interrupted_writer(self):
        with TemporaryDirectory() as td:
            path=Path(td)/"durable.db"; ready=Path(td)/"ready"
            runner="""from reply_hook import LocalReplyJournal
from pathlib import Path
import sys,time
def blocked(_):
    Path(sys.argv[2]).write_text('ready')
    time.sleep(60)
p=LocalReplyJournal(sys.argv[1],local_authorized=True,classifier=blocked)
p.record(dict(id='reply-1',model='demo',sequence=1,role='assistant',visibility='public_reply'),text='private uncommitted marker')
"""
            child=subprocess.Popen([sys.executable,"-B","-c",runner,str(path),str(ready)],cwd=ROOT,
                                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                deadline=time.monotonic()+5
                while not ready.exists() and time.monotonic()<deadline and child.poll() is None:time.sleep(.01)
                self.assertTrue(ready.exists(),"child did not reach callback inside transaction")
                child.kill();child.wait(timeout=5)
                self.assertLess(child.returncode,0)
            finally:
                if child.poll() is None:child.kill();child.wait(timeout=5)
            after=LocalReplyJournal(path,local_authorized=True).snapshot()
            self.assertEqual(after["counts"]["ordinary"]["total"]["scored"],0)
            self.assertEqual(after["audit"],[])
            invoke=[sys.executable,"-B",str(ROOT/"reply_hook.py"),"--allow-local-visible-replies","--journal",str(path),
                    str(ROOT/"reply-hook-example.jsonl")]
            first=subprocess.run(invoke,capture_output=True); second=subprocess.run(invoke,capture_output=True)
            self.assertEqual((first.returncode,second.returncode),(0,0),first.stderr+second.stderr)
            self.assertEqual(first.stdout,second.stdout)
            data=json.loads(first.stdout)
            self.assertEqual(data["counts"]["forbidden"],{"donkey_punch":5,"mushroom_stamp":1,"visible_replies":4})
            self.assertEqual(len(data["audit"]),4)
            self.assertNotIn(b"private uncommitted marker",path.read_bytes())

if __name__=="__main__":unittest.main()
