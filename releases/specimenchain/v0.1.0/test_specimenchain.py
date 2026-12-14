import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import specimenchain as s
P=Path(__file__).parent;D=P/"verified-run"
W=D/"weights.json";I=D/"example.json";R=D/"example-result.json"
class Specimens(unittest.TestCase):
    def test_actual_cli_retrieval(self):
        r=subprocess.run([sys.executable,"-B",str(P/"specimenchain.py"),"retrieve",str(I)],capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,R.read_bytes())
    def test_full_original_checkpoint_cli(self):
        r=subprocess.run([sys.executable,"-B",str(P/"specimenchain.py"),"verify",str(P/"data/upstream.csv"),str(D)],capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)["result"],"fully_reproduced")
    def test_changed_artifact_is_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            t=Path(t)
            for f in s.FILES:(t/f).write_bytes((D/f).read_bytes())
            (t/"example-result.json").write_bytes((D/"example-result.json").read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"example-result.json"):
                s.verify((P/"data/upstream.csv").read_bytes(),t)
    def test_lineage_binds_every_public_derivative(self):
        a=json.loads((D/"lineage.json").read_bytes());nodes=a["nodes"]
        for f in s.FILES[:-1]:
            b=(D/f).read_bytes();self.assertEqual(nodes[f]["sha256"],s.sha(b));self.assertEqual(nodes[f]["bytes"],len(b));self.assertTrue(nodes[f]["parents"])
    def test_receipt_exact_source_identity(self):
        p=json.loads((D/"prepared.json").read_bytes());r=json.loads((D/"lineage.json").read_bytes())
        self.assertEqual(p["source_sha256"],r["nodes"]["upstream.csv"]["sha256"]);self.assertEqual(p["source_doi"],s.DOI)
    def test_weights_bind_prepared_snapshot(self):
        self.assertEqual(json.loads(W.read_bytes())["prepared_sha256"],s.sha((D/"prepared.json").read_bytes()))
    def test_retrieval_rejects_wrong_shape(self):
        a=json.loads(I.read_bytes());a[0].pop()
        with self.assertRaisesRegex(ValueError,"shape"):s.infer(s.dump(a).encode(),W.read_bytes())
    def test_retrieval_rejects_non_numeric(self):
        a=json.loads(I.read_bytes());a[0][0]=True
        with self.assertRaisesRegex(ValueError,"range"):s.infer(s.dump(a).encode(),W.read_bytes())
    def test_retrieval_uses_only_known_codes(self):
        q=json.loads(R.read_bytes());w=json.loads(W.read_bytes());c={int(k) for k in w["fit"]["categories"]}
        self.assertTrue(all(len(x["candidate_group_codes"])==2 and set(x["candidate_group_codes"])<=c for x in q["rows"]))
    def test_reproducible_snapshot_split(self):
        p=json.loads((D/"prepared.json").read_bytes());r=json.loads((D/"evaluation.json").read_bytes())
        a,b,c,z=s.split(p);self.assertEqual(r["heldout_sha256"],s.sha(s.dump(c).encode()))
        groups=[{s.key(row[2]) for row in u} for u in (a,b,c)]
        self.assertFalse(groups[0]&groups[1] or groups[0]&groups[2] or groups[1]&groups[2])
    def test_duplicate_keys_invalid(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):s.parse(b'{"schema": "one", "schema": "two"}')
    def test_rejects_nonpositive_covariance(self):
        w=json.loads(W.read_bytes());w["fit"]["categories"][next(iter(w["fit"]["categories"]))]["variance"][0]=0
        with self.assertRaisesRegex(ValueError,"variance"):s.validate(w)
    def test_fit_reports_holdout_candidates(self):
        d=json.loads((D/"evaluation.json").read_bytes())
        self.assertGreater(d["test"][d["selected"]]["count"],25)
        self.assertEqual(d["test"][d["selected"]]["count"],d["test"]["sepal_only"]["count"])
    def test_corrupt_expected_data_digest(self):
        w=json.loads(W.read_bytes());w["prepared_sha256"]="not a digest"
        with self.assertRaisesRegex(ValueError,"digest"):s.validate(w)
if __name__=="__main__":unittest.main()
