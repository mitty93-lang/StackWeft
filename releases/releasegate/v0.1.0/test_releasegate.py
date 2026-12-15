import pathlib, subprocess, sys, tempfile, unittest, sqlite3
import localbatch as l
H=pathlib.Path(__file__).resolve().parent
B=H/'models/sparseloom-comparison'; C=H/'models/sparseloom-published'; A=H/'sl-source.zip'
def cli(*a):
 return subprocess.run([sys.executable,'-B',str(H/'releasegate.py'),*map(str,a)],capture_output=True,timeout=20)
class Cases(unittest.TestCase):
 def test_historical_replay(self):
  for file,b,c in [('healthy',B,C),('regression',C,B)]:
   r=cli('replay',H/(file+'-result.json'),b,c,A)
   self.assertEqual(r.returncode,0,r.stderr)
   self.assertTrue(l.decode(r.stdout)['replayed'])
 def test_real_healthy_and_regression(self):
  with tempfile.TemporaryDirectory() as t:
   db=pathlib.Path(t)/'r.db'
   good=cli('gate',H/'healthy.json',B,C,A,db)
   bad=cli('gate',H/'regression.json',C,B,A,db)
   self.assertEqual((good.returncode,bad.returncode),(0,3))
   self.assertEqual(l.decode(cli('verify-register',db).stdout)['entries'],2)
   with sqlite3.connect(db) as c:c.execute("UPDATE decisions SET report=X'00' WHERE seq=1")
   self.assertEqual(cli('verify-register',db).returncode,2)
 def test_pin_misalignment_no_decision(self):
  with tempfile.TemporaryDirectory() as t:
   db=pathlib.Path(t)/'r.db'
   r=cli('gate',H/'healthy.json',C,B,A,db)
   self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'');self.assertFalse(db.exists())
 def test_holdout_support_and_resource_fail_closed(self):
  with tempfile.TemporaryDirectory() as t:
   r=pathlib.Path(t);pol=l.decode((H/'healthy.json').read_bytes())
   pol['holdout']='0'*64;(r/'p').write_bytes(l.enc(pol))
   self.assertEqual(cli('gate',r/'p',B,C,A,r/'d').returncode,2);self.assertFalse((r/'d').exists())
   pol=l.decode((H/'healthy.json').read_bytes());pol.update({'peak_limit_bytes':1,'min_cohort':300})
   (r/'p').write_bytes(l.enc(pol));x=cli('gate',r/'p',B,C,A,r/'d')
   self.assertEqual(x.returncode,3);d=l.decode(x.stdout)
   self.assertIn('peak_python_allocations',d['reasons'])
   self.assertTrue(any(a.startswith('insufficient:') for a in d['reasons']))
 def test_external_head_catches_consistent_truncation(self):
  with tempfile.TemporaryDirectory() as t:
   db=pathlib.Path(t)/'r.db'
   self.assertEqual(cli('gate',H/'healthy.json',B,C,A,db).returncode,0)
   full=l.decode(cli('gate',H/'regression.json',C,B,A,db).stdout)['register']['head_sha256']
   self.assertEqual(cli('verify-register',db,'--expected-head',full).returncode,0)
   with sqlite3.connect(db) as c:c.execute("DELETE FROM decisions WHERE seq=2")
   self.assertEqual(cli('verify-register',db).returncode,0)
   self.assertEqual(cli('verify-register',db,'--expected-head',full).returncode,2)
 def test_malformed_policy(self):
  with tempfile.TemporaryDirectory() as t:
   r=pathlib.Path(t);(r/'p').write_text('{"schema":"nope"}')
   self.assertEqual(cli('gate',r/'p',B,C,A,r/'d').returncode,2)
