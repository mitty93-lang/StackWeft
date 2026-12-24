import hashlib,json,sys,subprocess,unittest
from pathlib import Path
P=Path(__file__).resolve().parent
class Envelope(unittest.TestCase):
 def test_example_exact(self):
  f=P/'verified-run/example.json';w=P/'verified-run/weights.json'
  h=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
  args=[sys.executable,'-B',str(P/'report_envelope.py'),'example',str(f),h(f),str(w),h(w)]
  a=subprocess.run(args,capture_output=True);self.assertEqual(a.returncode,0,a.stderr)
  o=json.loads(a.stdout);self.assertEqual(o['report_md'],(P/'verified-run/example-report.md').read_text())
  self.assertEqual(o['scope'],'subset_example_not_full_source_replay')
  b=subprocess.run(args+['--verify',str(P/'verified-run/example-envelope.json')],capture_output=True)
  self.assertEqual(b.returncode,0,b.stderr);self.assertTrue(json.loads(b.stdout)['verified'])
 def test_wrong_pin(self):
  w=P/'verified-run/weights.json'
  r=subprocess.run([sys.executable,'-B',str(P/'report_envelope.py'),'example',str(P/'verified-run/example.json'),'0'*64,str(w),hashlib.sha256(w.read_bytes()).hexdigest()],capture_output=True)
  self.assertEqual((r.returncode,r.stdout),(2,b''))
