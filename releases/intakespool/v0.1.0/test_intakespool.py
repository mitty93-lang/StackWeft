import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

import intakespool as i

R=i.RUN
class TestIntakeSpool(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.dir=Path(self.t.name);self.db=self.dir/"spool.sqlite"
        self.source=R/"example.csv";self.raw=self.source.read_bytes();self.pin=i.hashb(self.raw)
    def cli(self,*args):
        return subprocess.run([sys.executable,"-B",str(R.parent/"intakespool.py"),*map(str,args)],text=True,capture_output=True)
    def load(self,year=2015,source=None,pin=None,*args):
        return self.cli("load",self.db,year,source or self.source,pin or self.pin,*args)
    def test_frozen_load(self):
        p=self.load();self.assertEqual((p.returncode,p.stdout),(0,(R/"example-load.json").read_text()))
    def test_replay(self):
        self.assertEqual(self.load().returncode,0)
        p=self.load();self.assertEqual(p.returncode,0);self.assertEqual(json.loads(p.stdout)["status"],"replayed")
        with sqlite3.connect(self.db) as c:
            self.assertEqual(c.execute("SELECT count(*) FROM samples").fetchone()[0],16)
    def test_frozen_audit(self):
        self.assertEqual(self.load().returncode,0)
        p=self.cli("audit",self.db,2015);self.assertEqual((p.returncode,p.stdout),(0,(R/"example-audit.json").read_text()))
    def test_read_only_audit(self):
        self.assertEqual(self.load().returncode,0);before=self.db.read_bytes()
        self.assertEqual(self.cli("audit",self.db,2015).returncode,0);self.assertEqual(self.db.read_bytes(),before)
    def test_missing_pin(self):
        self.assertEqual(self.load(2015,self.source,"0"*64).returncode,2)
    def test_checkpoint_guard(self):
        self.assertEqual(self.load().returncode,0)
        self.assertEqual(self.load(2016).returncode,2)
        self.assertEqual(self.load(2016,self.source,self.pin,"--expected-parent",2015).returncode,0)
        self.assertEqual(self.load(2014,self.source,self.pin,"--expected-parent",2016).returncode,2)
    def test_conflicting_source(self):
        self.assertEqual(self.load().returncode,0)
        f=self.dir/"other.csv";raw=b"\n".join(self.raw.splitlines()[:-1])+b"\n";f.write_bytes(raw)
        self.assertEqual(self.load(2015,f,i.hashb(raw)).returncode,2)
        with sqlite3.connect(self.db) as c:
            self.assertEqual(c.execute("SELECT count(*) FROM samples").fetchone()[0],16)
    def test_malformed_input(self):
        f=self.dir/"bad.csv";raw=self.raw.replace(b"AT,AP",b"XX,AP",1);f.write_bytes(raw)
        self.assertEqual(self.load(2015,f,i.hashb(raw)).returncode,2)
        self.assertEqual(self.cli("audit",self.db,2015).returncode,2)
    def test_digest_detects_row_tampering(self):
        self.assertEqual(self.load().returncode,0)
        with sqlite3.connect(self.db) as c:
            altered=list(i.parse(self.raw)[0]);altered[-1]+=2
            c.execute("UPDATE samples SET value=? WHERE i=1",(i.encode(altered),))
        self.assertEqual(self.cli("audit",self.db,2015).returncode,2)
    def test_header_order(self):
        rows=self.raw.decode().splitlines()
        rev="\n".join(",".join(reversed(x.split(","))) for x in rows)+"\n"
        self.assertEqual(i.parse(self.raw),i.parse(rev.encode()))
    def test_reject_bad_value(self):
        raw=self.raw.splitlines();row=raw[1].split(b",");row[-1]=b"NaN";raw[1]=b",".join(row)
        with self.assertRaises(ValueError):i.parse(b"\n".join(raw)+b"\n")
    def test_frozen_outcomes(self):
        e=json.loads((R/"evaluation.json").read_text());w,_=i.weights(R/"weights.json")
        self.assertEqual(sum(e["years"].values()),36733)
        self.assertEqual(e["heldout_rows"],e["years"]["2015"])
        self.assertEqual(e["refit_rows"],sum(e["years"][str(y)] for y in i.YEARS[:-1]))
        self.assertEqual(w["selected"],min(e["development_mae_mg_m3"],key=lambda k:(e["development_mae_mg_m3"][k],i.MODES.index(k.split(":")[0]),int(k.split(":")[1]))).split(":")[0])
        self.assertEqual(w["source_sha256"],"55fdb1acc25f05bd9c77aac285c424e9154ffb0dbf1bbadb56b69a1142231295")
    def test_corrupt_weight_shape(self):
        self.assertEqual(self.load().returncode,0)
        x=json.loads((R/"weights.json").read_text());x["models"]["linear"]["sds"][0]=0
        w=self.dir/"bad.json";w.write_text(i.encode(x))
        self.assertEqual(self.cli("audit",self.db,2015,"--weights",w).returncode,2)

if __name__=="__main__":
    unittest.main()

