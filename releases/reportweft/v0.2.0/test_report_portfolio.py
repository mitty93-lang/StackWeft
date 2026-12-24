import unittest,subprocess,sys,json,tempfile,zipfile,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_complete_sample_portfolio(self):
    with tempfile.TemporaryDirectory() as t:
        d=Path(t);a=d/'a.zip';b=d/'b.zip';cmd=[sys.executable,'-B',str(P/'report_portfolio.py'),'example']
        z=subprocess.check_output(cmd+[str(a)]);self.assertEqual(z,subprocess.check_output(cmd+[str(b)]));self.assertEqual(a.read_bytes(),b.read_bytes())
        r=json.loads(z);self.assertEqual(r['mode'],'bundled-subset-example');self.assertEqual(r['report_count'],1);self.assertFalse(r['raw_source_included'])
        with zipfile.ZipFile(a) as p:
            self.assertEqual(set(p.namelist()),{'KEN-2021-2023.md','KEN-2021-2023.json','manifest.json'})
            self.assertEqual(p.read('KEN-2021-2023.md'),(P/'verified-run/example-report.md').read_bytes())
        self.assertTrue(json.loads(subprocess.check_output(cmd+[str(a),'--verify']))['verified'])
        self.assertEqual(subprocess.run(cmd+[str(a)],capture_output=True).returncode,2)
        a.write_bytes(a.read_bytes()+b'x');self.assertEqual(subprocess.run(cmd+[str(a),'--verify'],capture_output=True).returncode,2)
        (P/'verified-run/portfolio-example-receipt.json').write_bytes(z)
 def test_full_wrong_source_held(self):
    with tempfile.TemporaryDirectory() as t:
        d=Path(t);f=d/'indicator.json';f.write_text('{}');r=d/'request.json';r.write_text(json.dumps(dict(schema='reportweft.portfolio-request.v1',scopes=[dict(country='KEN',start=2021,end=2023)])))
        o=d/'held.zip';c=[sys.executable,'-B',str(P/'report_portfolio.py'),'full',str(f),str(f),str(r),str(o),'--pin',hashlib.sha256(r.read_bytes()).hexdigest()]
        a=subprocess.run(c,capture_output=True);self.assertEqual((a.returncode,a.stdout),(2,b''));self.assertFalse(o.exists())
