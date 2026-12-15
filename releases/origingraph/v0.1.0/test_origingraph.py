from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SAMPLE = HERE / "demo"
RECEIPT = "paired-cycle-20261215T2235Z.json"

class TestCLI(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir=Path(self.tmp.name)
        shutil.copytree(SAMPLE,self.dir,dirs_exist_ok=True)
        self.anchor=hashlib.sha256((self.dir/"ledger.json").read_bytes()).hexdigest()

    def run_cli(self):
        return subprocess.run([sys.executable,"-B",str(HERE/"origingraph.py"),str(self.dir/"ledger.json"),
                    "--anchor-sha256",self.anchor,str(self.dir)],capture_output=True,text=True,check=False)

    def write_receipt(self, mutate, repin=False):
        f=self.dir/RECEIPT
        d=json.loads(f.read_bytes())
        mutate(d)
        f.write_text(json.dumps(d)+"\n")
        if repin:
            a=self.dir/"ledger.json"
            ledger=json.loads(a.read_bytes())
            ledger["licenseweft"]["receipt"]=hashlib.sha256(f.read_bytes()).hexdigest()
            a.write_text(json.dumps(ledger)+"\n")
            self.anchor=hashlib.sha256(a.read_bytes()).hexdigest()

    def verdict(self,*expected):
        r=self.run_cli()
        proof=json.loads(r.stdout)
        s=proof["summary"]
        self.assertEqual((r.returncode,s["checksum_baseline_accepted"],s["anchored_lineage_accepted"]),expected)
        return proof

    def test_anonymous_source_receipt(self):
        p=self.verdict(0,1,1)
        self.assertEqual(p["prov_inspired"]["activity"]["sw:slot-20261215T2235Z"]["sw:scheduledFor"],"2026-12-15T22:35:00Z")
        self.assertEqual(len(p["prov_inspired"]["wasDerivedFrom"]),1)
        self.assertEqual(self.run_cli().stdout,self.run_cli().stdout)

    def test_receipt_change_escapes_archive_only(self):
        self.write_receipt(lambda d:d.update(scheduled_for="2026-12-15T16:35:00Z"))
        p=self.verdict(1,1,0)
        self.assertEqual(p["releases"]["licenseweft"]["reason"],"receipt digest mismatch")
        self.assertEqual(p["prov_inspired"]["wasDerivedFrom"],{})

    def test_reanchored_wrong_slot(self):
        self.write_receipt(lambda d:d.update(scheduled_for="2026-12-15T16:35:00Z"),True)
        self.assertEqual(self.verdict(1,1,0)["releases"]["licenseweft"]["reason"],"UTC cycle mismatch")

    def test_reanchored_wrong_artifact_and_paths(self):
        for k,value,want in [('commit','a'*40,'index artifact commit'),('zip','../anything.zip','archive path')]:
            with self.subTest(key=k):
                shutil.copytree(SAMPLE,self.dir,dirs_exist_ok=True)
                self.write_receipt(lambda d:d["release"].update({k:value}),True)
                self.assertIn(want,self.verdict(1,1,0)["releases"]["licenseweft"]["reason"])

    def test_tampered_archive(self):
        with (self.dir/"licenseweft.zip").open("ab") as f:
            f.write(b"x")
        self.verdict(1,0,0)

    def test_wrong_anchor_fail_closed(self):
        self.anchor="0"*64
        r=self.run_cli()
        self.assertEqual(r.returncode,2)
        self.assertIn("externally supplied",r.stderr)

    @unittest.skipUnless(os.name=="posix","symlink fixture requires POSIX")
    def test_refuse_symlink(self):
        p=self.dir/"licenseweft.zip"
        p.unlink()
        p.symlink_to(SAMPLE/"licenseweft.zip")
        self.assertEqual(self.verdict(1,0,0)["releases"]["licenseweft"]["reason"],"symlink refused")

if __name__=="__main__":
    unittest.main()
