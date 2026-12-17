import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
import thermolite_bands as bands

P=Path(__file__).resolve().parent
D=P/"verified-run"
ENV={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
def call(*a):
    return subprocess.run([sys.executable,P/"thermolite_bands.py",*a],capture_output=True,env=ENV)

class Bands(unittest.TestCase):
    def test_genuine_frozen_workflow(self):
        r=call("bands",D/"example.csv")
        self.assertEqual((r.returncode,r.stdout),(0,(D/"example-bands.json").read_bytes()))
        a=call("audit",D/"example.csv",D/"example-bands.json",D/"example-outcomes.csv")
        self.assertEqual((a.returncode,a.stdout),(0,(D/"example-band-audit.json").read_bytes()))
        q=json.loads(a.stdout)["records"]
        self.assertTrue(any(r["inside"] and any(r["inside"].values()) for r in q))
        self.assertTrue(any(not r["inside"] and r["measured_micro_c"] is None for r in q))
        self.assertTrue(any(r["inside"] and not all(r["inside"].values()) for r in q))
    def test_tampered_forecast_has_no_audit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"changed.json"
            p.write_bytes((D/"example-bands.json").read_bytes()+b"\n")
            r=call("audit",D/"example.csv",p,D/"example-outcomes.csv")
            self.assertEqual((r.returncode,r.stdout),(2,b""))
            self.assertIn(b"exact forecast replay",r.stderr)
    def test_outside_support_and_missing_are_not_normal(self):
        f={"input_sha256":"a","weights_sha256":"b","samples":[
            {"origin_utc":"t0","status":"missing_exact_previous_hour"},
            {"origin_utc":"t1","target_utc":"t2","status":"outside_fit_support"},
            {"origin_utc":"t2","target_utc":"t3","status":"model","estimate_c":20.0,"drift_c":20.0}]}
        r=bands.apply(f,{"radius_micro_c":[300000,300000]},{"t2":20.0,"t3":20.3})["records"]
        self.assertEqual([x["inside"] for x in r],[{},{},{"estimate_c":True,"drift_c":True}])
    def test_rank_preserves_ties_and_never_interpolates(self):
        self.assertEqual(bands.empirical_radius(list(range(10))),8)
        self.assertEqual(bands.empirical_radius([0]*8+[2,2]),2)
        with self.assertRaises(ValueError):
            bands.empirical_radius([])
    def test_wrong_archive_refused_before_output(self):
        r=call("reproduce",D/"example.csv")
        self.assertEqual((r.returncode,r.stdout),(2,b""))
        self.assertIn(b"pinned original",r.stderr)

if __name__=="__main__":unittest.main()
