from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import unittest
from authorized_feed import Feed, LocalExecutable

ROOT=Path(__file__).resolve().parent
def event(n,text="synthetic confidential marker"):
    return {"id":f"00000000-0000-4000-8000-{n:012x}","model":"assistant-a","sequence":n,
            "role":"assistant","visibility":"public_reply","text":text}

class TestFeed(unittest.TestCase):
    def test_actual_native_auto_fallback_and_resume(self):
        with TemporaryDirectory() as t:
            t=Path(t); p=t/"primary"; f=t/"fallback"; j=t/"journal.db"
            p.write_text("#!/bin/sh\nsleep 2\n");p.chmod(0o700)
            f.write_text("#!/bin/sh\nprintf '[\"F011\",\"F011\"]\\n'\n");f.chmod(0o700)
            args=[sys.executable,"-B",str(ROOT/"authorized_feed.py"),"--authorize-local-visible-feed","--journal",str(j),
                  "--primary",str(p),"--fallback",str(f),"--timeout",".12"]
            def cli(obj):
                return subprocess.run(args,input=json.dumps(obj).encode(),capture_output=True,timeout=4)
            first=cli(event(1));self.assertEqual(first.returncode,0,first.stderr)
            data=list(map(json.loads,first.stdout.splitlines()))
            self.assertEqual((data[0]["route"],data[0]["sequence"],data[0]["status"]),("fallback",1,"recorded"))
            self.assertEqual([h["title"] for h in data[0]["style_hits"]],["Empty commentary","Empty commentary"])
            self.assertEqual(data[-1]["summary"]["classifier_route_failures"],1)
            self.assertEqual(data[-1]["summary"]["donkey_punch"],2)
            resumed=cli(event(1));self.assertEqual(json.loads(resumed.stdout.splitlines()[0])["status"],"duplicate")
            self.assertNotIn(event(1)["id"].encode(),j.read_bytes())
            self.assertNotIn(event(1)["text"].encode(),j.read_bytes())
            invalid=event(2);invalid["model"]="private-name";self.assertEqual(cli(invalid).returncode,2)

    def test_classifier_outside_write_lock_and_bounded_pending(self):
        with TemporaryDirectory() as t:
            path=Path(t)/"j.db";started=threading.Event();release=threading.Event()
            def blocked(_):started.set();release.wait(timeout=3);return ["F011"]
            a=Feed(path,blocked,authorized=True)
            runner=threading.Thread(target=a.record,args=(event(1),));runner.start()
            self.assertTrue(started.wait(2))
            b=Feed(path,lambda _:[],authorized=True)
            self.assertEqual(b.record(event(1))["status"],"busy")
            self.assertEqual(b.record(event(2))["status"],"backpressure")
            self.assertEqual(b.snapshot()["pending"],[{"sequence":1,"attempts":1,"exhausted":False}])
            release.set();runner.join(timeout=3);self.assertFalse(runner.is_alive())
            c=Feed(path,lambda _:["F999"],lambda _:None,authorized=True)
            for _ in range(3):self.assertEqual(c.record(event(2))["status"],"pending")
            self.assertEqual(c.record(event(2))["status"],"pending_exhausted")
            self.assertEqual(c.snapshot()["classifier_route_failures"],6)
            self.assertEqual(c.snapshot()["successes"],0)

    def test_output_cap(self):
        with TemporaryDirectory() as t:
            p=Path(t)/"loud";p.write_text("#!/bin/sh\nyes repetitive\n");p.chmod(0o700)
            with self.assertRaisesRegex(ValueError,"output limit"):LocalExecutable(p,1)("synthetic")

if __name__=="__main__":unittest.main()
