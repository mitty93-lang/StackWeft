import tempfile,unittest,subprocess,sqlite3,sys,json
from pathlib import Path
import fleetfueldesk as f
R=Path('verified-run')
class Test(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup); self.d=Path(self.t.name);self.db=self.d/'fleet.sqlite'
 def call(self,*a):
  return subprocess.run([sys.executable,'-B','fleetfueldesk.py',str(a[0]),str(self.db),*map(str,a[1:])],capture_output=True)
 def enter(self):
  self.assertEqual(self.call('import',R/'fixture-specs.json').returncode,0)
  self.assertEqual(self.call('register',R/'fixture-roster.json').returncode,0)
 def save(self,n,v):
  p=self.d/n;p.write_text(f.enc(v));return p
 def test_full_report(self):
  self.enter();p=self.call('report',R/'weights.json')
  self.assertEqual((p.returncode,p.stdout),(0,(R/'fixture-report.json').read_bytes()))
 def test_batch_unknown_rolls_back(self):
  self.enter();before=self.call('report',R/'weights.json').stdout;r=f.load(R/'fixture-roster.json')
  a=[{'asset':r[0]['asset'],'certified_id':r[1]['certified_id']},{'asset':'invalid','certified_id':-1}]
  self.assertEqual(self.call('register',self.save('bad.json',a)).returncode,2)
  self.assertEqual(self.call('report',R/'weights.json').stdout,before)
 def test_conflict(self):
  self.enter();r=f.load(R/'fixture-specs.json')[0];r['mpg']+=1
  self.assertEqual(self.call('import',self.save('bad.json',[r])).returncode,2)
 def test_duplicate_row(self):
  a=f.load(R/'fixture-specs.json')[0];self.assertEqual(self.call('import',self.save('dup.json',[a,a])).returncode,2)
 def test_readonly(self):
  self.enter();b=self.db.read_bytes();self.assertEqual(self.call('report',R/'weights.json').returncode,0);self.assertEqual(self.db.read_bytes(),b)
 def test_idempotent(self):
  self.enter();self.enter()
  with sqlite3.connect(self.db) as c:self.assertEqual(c.execute('SELECT count(*) FROM roster').fetchone()[0],16)
 def test_no_roster(self):
  self.call('import',R/'fixture-specs.json')
  self.assertEqual(self.call('report',R/'weights.json').returncode,2)
 def test_scope_and_units(self):
  self.enter();r=json.loads(self.call('report',R/'weights.json').stdout)
  self.assertEqual(r['scope'],'historical certified configurations, not actual fleet consumption')
  for v in r['vehicles']:self.assertEqual(v['certified_us_gallons_per_100_miles'],round(100/v['certified_combined_mpg'],6))
 def test_benchmark(self):
  e=f.load(R/'evaluation.json');self.assertGreater(e['heldout_rows'],90);self.assertEqual(e['selected'],min(e['development_mae'],key=lambda k:(e['development_mae'][k],f.MODES.index(k))))
