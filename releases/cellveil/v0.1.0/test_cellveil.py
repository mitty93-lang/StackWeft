import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import cellveil as v
P=Path(__file__).parent
D=P/"verified-run"; W=D/"weights.json"; I=D/"example.csv"; R=D/"example-public.json"
class CellVeilTests(unittest.TestCase):
    def cli(self,*a):
        return subprocess.run([sys.executable,"-B",str(P/"cellveil.py"),*map(str,a)],capture_output=True)
    def test_report_cli_exact(self):
        r=self.cli("report",I);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,R.read_bytes())
    def test_verify_cli_exact(self):
        r=self.cli("verify",I,R);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(D/"example-local-receipt.json").read_bytes())
    def test_tampered_report_refused(self):
        d=json.loads(R.read_bytes());d["cells"][0]["occupancy_band"]=0.98765
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"bad.json";f.write_text(v.dump(d))
            r=self.cli("verify",I,f);self.assertEqual(r.returncode,2);self.assertIn(b"approved transformation",r.stderr)
    def test_fewer_than_five_facilities(self):
        rows=list(csv.reader(io.StringIO(I.read_text())));first=rows[1][0]
        a=io.StringIO();c=csv.writer(a,lineterminator="\n");c.writerow(rows[0])
        c.writerows(r for r in rows[1:] if r[0]==first)
        d=v.release(a.getvalue().encode(),W.read_bytes())
        self.assertTrue(all(x["status"]=="suppressed" and x["occupancy_band"] is None and x["next_snapshot_model_band"] is None for x in d["cells"]))
    def test_no_raw_keys_in_public(self):
        b=R.read_bytes()
        for x in (b"raw_sha256",b"LastUpdated",b"Capacity",b"SystemCodeNumber",b"Occupancy"):
            self.assertNotIn(x,b)
        self.assertNotIn(I.read_bytes().splitlines()[1].split(b",")[0],b)
    def test_rounded_values(self):
        r=json.loads(R.read_bytes())
        for x in r["cells"]:
            for k in ("occupancy_band","next_snapshot_model_band","next_snapshot_persistence_band"):
                t=x[k]
                if t is not None:self.assertAlmostEqual(t*20,round(t*20),places=8)
    def test_conflicting_duplicate_rejected(self):
        b=I.read_bytes();row=b.splitlines()[1].split(b",");row[2]=str(int(row[2])+1).encode()
        with self.assertRaisesRegex(ValueError,"conflicting"):v.ingest(b+b",".join(row)+b"\n")
    def test_exact_duplicates_do_not_multiply_weight(self):
        b=I.read_bytes();line=b.splitlines()[1]
        self.assertEqual(v.release(b,W.read_bytes()),v.release(b+line+b"\n",W.read_bytes()))
    def test_changed_shape_rejected(self):
        with self.assertRaisesRegex(ValueError,"contract"):v.ingest(I.read_bytes().replace(b"Capacity",b"Wrong"))
    def test_private_digest_binds_source(self):
        x=json.loads((D/"example-local-receipt.json").read_bytes());self.assertEqual(x["raw_sha256"],v.sha(I.read_bytes()))
        self.assertEqual(x["weights_sha256"],v.sha(W.read_bytes()))
    def test_real_date_holdout(self):
        e=json.loads((D/"evaluation.json").read_bytes());self.assertLess(e["first_development_date"],e["first_test_date"])
        self.assertGreater(e["test_count"],60);self.assertGreater(e["source_counts"]["rows"],10000)
    def test_real_fixture_exercises_both_forecasts(self):
        r=json.loads(R.read_bytes())
        self.assertTrue(any(x["next_snapshot_model_band"] is not None and x["next_snapshot_persistence_band"] is not None for x in r["cells"]))
    def test_invalid_coefficients(self):
        x=json.loads(W.read_bytes());x["coefficients"][0]=100;self.assertRaises(ValueError,v.validate,x)
if __name__=="__main__":unittest.main()
