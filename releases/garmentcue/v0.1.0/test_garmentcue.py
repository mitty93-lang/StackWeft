import csv,io,json,subprocess,sys,unittest
from pathlib import Path
import numpy as np
from PIL import Image
import garmentcue as g
P=Path(__file__).resolve().parent
V=P/"verified-run"
class GarmentCue(unittest.TestCase):
    def setUp(self):
        self.img=(V/"example.png").read_bytes()
        self.obj=json.loads((V/"weights.json").read_text())
        self.expected=json.loads((V/"example-result.json").read_text())
    def cmd(self,*args):
        return subprocess.run([sys.executable,str(P/"garmentcue.py"),*map(str,args)],capture_output=True,text=True,check=False)
    def test_example_exact(self):
        self.assertEqual(g.prediction(g.weights(self.obj),g.pixels(self.img,"dark")[None,:])[0],self.expected)
    def test_cli_replay(self):
        path=V/"example.png"; r=self.cmd(path)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(r.stdout,self.cmd(path).stdout)
        self.assertEqual(json.loads(r.stdout)["results"][0]["label"],"ankle boot")
    def test_csv_and_review_flag(self):
        r=self.cmd(V/"example.png",V/"example.png","--format","csv","--review-margin","10")
        self.assertEqual(r.returncode,0,r.stderr)
        a=list(csv.DictReader(io.StringIO(r.stdout)))
        self.assertEqual([q["index"] for q in a],["0","1"])
        self.assertEqual([q["review"] for q in a],["True","True"])
    def test_reject_malformed(self):
        with self.assertRaises(OSError): g.pixels(self.img[:15],"dark")
    def test_reject_unsupported_format(self):
        with Image.open(io.BytesIO(self.img)) as im:
            b=io.BytesIO();im.save(b,format="TIFF")
        with self.assertRaisesRegex(ValueError,"PNG"):g.pixels(b.getvalue(),"dark")
    def test_reject_invalid_weights(self):
        self.obj["scales"][0]=0
        with self.assertRaises(ValueError):g.weights(self.obj)
        self.obj["scales"][0]=1;self.obj["coef"][0][0]=float("inf")
        with self.assertRaises(ValueError):g.weights(self.obj)
    def test_light_dark_conversion(self):
        self.assertTrue(np.all(g.pixels(self.img,"dark").astype(int)+g.pixels(self.img,"light").astype(int)==255))
    def test_provenance_and_split(self):
        e=json.loads((V/"evaluation.json").read_text())
        self.assertEqual(len(e["source_sha256"]),4)
        self.assertEqual(e["evaluation"]["held_out_rows"],10000)
        self.assertEqual(sum(map(sum,e["evaluation"]["confusion"])),10000)
        self.assertEqual(e["evaluation"]["correct"],8450)
