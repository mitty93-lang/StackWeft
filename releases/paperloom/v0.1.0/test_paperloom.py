import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import paperloom as p
D=Path(__file__).parent
Z=D/"verified-run"
I=Z/"example.json"
R=Z/"example-result.json"
W=Z/"weights.json"
C=Z/"example-choices.json"

class PaperLoomTest(unittest.TestCase):
    def cli(self,*a):
        return subprocess.run([sys.executable,"-B",str(D/"paperloom.py"),*map(str,a)],capture_output=True)
    def test_actual_review(self):
        r=self.cli("review",I);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,R.read_bytes())
    def test_actual_export(self):
        r=self.cli("export",I,R,C);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(Z/"example-tags.json").read_bytes())
    def test_hash_binds_receipt(self):
        with tempfile.TemporaryDirectory() as t:
            x=Path(t)/"receipt";x.write_bytes(R.read_bytes()+b" ")
            r=self.cli("export",I,x,C);self.assertEqual(r.returncode,2);self.assertIn(b"exact review",r.stderr)
    def test_tampered_receipt_rejected(self):
        r=json.loads(R.read_bytes());r['records'][0]['status']='unverified'
        with self.assertRaisesRegex(ValueError,'replay'):
            p.approved(I.read_bytes(),W.read_bytes(),p.dump(r).encode(),C.read_bytes())
    def test_unknown_tag_rejected(self):
        c=json.loads(C.read_bytes());c["choices"][next(iter(c["choices"]))]=["UNKNOWN"]
        with self.assertRaisesRegex(ValueError,"known tags"):
            p.approved(I.read_bytes(),W.read_bytes(),R.read_bytes(),p.dump(c).encode())
    def test_no_unreviewed_input_export(self):
        c=json.loads(C.read_bytes());c["choices"].pop(next(iter(c["choices"])))
        with self.assertRaisesRegex(ValueError,"explicit review"):
            p.approved(I.read_bytes(),W.read_bytes(),R.read_bytes(),p.dump(c).encode())
    def test_id_collision(self):
        x=json.loads(I.read_bytes());x.append(x[0]);self.assertRaises(ValueError,p.records,p.dump(x).encode())
    def test_no_matching_tokens(self):
        x=p.review(b'[{"id":"plain","title":"xqzy zzzqm"}]',W.read_bytes())
        self.assertEqual(x['records'][0]["status"],"needs_manual_tagging");self.assertEqual(x['records'][0]["shortlist"],[])
    def test_no_source_text_in_export(self):
        r=json.loads((Z/"example-tags.json").read_bytes())
        self.assertTrue(all(set(x)=={"id","tags"} for x in r["records"]))
    def test_data_partition_metrics(self):
        e=json.loads((Z/"evaluation.json").read_bytes())
        self.assertGreater(e["cohorts"]["test_eligible"],49)
        q=e["test"][e["selected"]];self.assertEqual(q["rows"],e["cohorts"]["test_eligible"])
        self.assertLessEqual(q["true_labels_in_top3"],q["supported_true_labels"])
    def test_duplicate_json_key_refused(self):
        self.assertRaisesRegex(ValueError,"duplicate key",p.records,b'[{"id":"a","id":"b","title":"A"}]')

if __name__=="__main__": unittest.main()
