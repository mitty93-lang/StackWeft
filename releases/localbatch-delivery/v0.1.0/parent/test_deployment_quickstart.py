import unittest,tempfile,subprocess,sys,zipfile,json,csv,io
from pathlib import Path
import localbatch as lb
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_native_quickstart(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td)/"deployment"
   def run():return subprocess.run([sys.executable,"-B",str(H/"deployment_quickstart.py"),str(root)],capture_output=True,timeout=120)
   r=run();self.assertEqual(r.returncode,0,r.stderr);z=lb.decode(r.stdout);self.assertEqual(z["rows"],4213);self.assertEqual(z["source_datasets"],5);self.assertTrue(z["restored_replay_exact"])
   self.assertEqual(lb.digest((root/"results.zip").read_bytes()),z["result_bundle_sha256"]);self.assertEqual(lb.digest((root/"backup.sqlite").read_bytes()),z["backup_sha256"])
   with zipfile.ZipFile(root/"results.zip") as arc:
    m=json.loads(arc.read("manifest.json"));self.assertEqual(sum(len(list(csv.DictReader(io.StringIO(arc.read(x["csv"]).decode())))) for x in m["datasets"]),4213)
   before=(root/"receipt.json").read_bytes();self.assertEqual(run().returncode,2);self.assertEqual((root/"receipt.json").read_bytes(),before)
   (H/"QUICKSTART-RESULT.json").write_bytes(r.stdout)
if __name__=="__main__":unittest.main()
