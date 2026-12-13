import csv,io,json,subprocess,sys,unittest,wave
from pathlib import Path
import digitcaption as d
P=Path(__file__).resolve().parent
V=P/"verified-run"
class DigitCaption(unittest.TestCase):
    def setUp(self):
        self.data=(V/"example.wav").read_bytes()
        self.w=json.loads((V/"weights.json").read_text())
        self.expected=json.loads((V/"example-result.json").read_text())
    def cmd(self,*values):
        return subprocess.run([sys.executable,str(P/"digitcaption.py"),*map(str,values)],check=False,capture_output=True,text=True)
    def test_exact_inference(self):
        self.assertEqual(d.predict(d.parse_weights(self.w),d.features(self.data)),self.expected)
    def test_json_cli_and_replay(self):
        r=self.cmd(V/"example.wav")
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(r.stdout,self.cmd(V/"example.wav").stdout)
        got=json.loads(r.stdout)["results"][0]
        self.assertEqual(got["text"],self.expected["text"])
    def test_csv_batch_review(self):
        r=self.cmd(V/"example.wav",V/"example.wav","--format","csv","--review-margin","50")
        self.assertEqual(r.returncode,0,r.stderr)
        got=list(csv.DictReader(io.StringIO(r.stdout)))
        self.assertEqual([x["index"] for x in got],["0","1"])
        self.assertEqual([x["text"] for x in got],[self.expected["text"]]*2)
        self.assertEqual([x["review"] for x in got],["True","True"])
    def test_reject_truncated_recording(self):
        with self.assertRaises((ValueError,wave.Error,EOFError)):d.features(self.data[:120])
    def test_reject_wrong_sample_rate(self):
        raw=bytearray(self.data)
        chunk=raw.index(b"fmt ")
        raw[chunk+12:chunk+16]=(16000).to_bytes(4,"little")
        with self.assertRaisesRegex(ValueError,"8 kHz"):d.features(raw)
    def test_reject_bad_weight_dimensions(self):
        self.w["coef"][0].pop()
        with self.assertRaises(ValueError):d.parse_weights(self.w)
    def test_reject_nonfinite_and_batch_size(self):
        self.w["mean"][0]=float("nan")
        with self.assertRaises(ValueError):d.parse_weights(self.w)
        with self.assertRaisesRegex(ValueError,"32 WAV"):d.actual(None,["not read"]*33)
    def test_heldout_provenance(self):
        ev=json.loads((V/"evaluation.json").read_text())
        groups=[set(ev["split"][n]["speakers"]) for n in ("train","validation","test")]
        self.assertFalse(any(groups[i]&groups[j] for i in range(3) for j in range(i+1,3)))
        self.assertEqual(ev["test"]["correct"],474)
        self.assertEqual(ev["test"]["centroid_correct"],404)
        self.assertEqual(ev["test"]["total"],500)
