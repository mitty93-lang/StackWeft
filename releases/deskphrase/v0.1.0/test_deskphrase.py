import json,subprocess,sys,tempfile,unittest
from pathlib import Path
import deskphrase as d
H=Path(__file__).parent;P=H/'verified-run';W=P/'weights.json'
NOW='2026-03-01T12:00:00+00:00'
def cli(*args):return subprocess.run([sys.executable,'-B',str(H/'deskphrase.py'),*map(str,args)],capture_output=True)
def route(text,*flags):return cli('route',W,text,'--now',NOW,*flags)
class DeskTests(unittest.TestCase):
    def test_exact_model_batch(self):
        r=cli('predict',W,P/'fixture.json')
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(P/'fixture-result.json').read_bytes())
    def test_local_clock_dates(self):
        self.assertEqual(json.loads(route('what time is it').stdout)['value'],NOW)
        self.assertEqual(json.loads(route('what is the date').stdout)['value'],'2026-03-01')
    def test_positive_preview_and_idempotent_store(self):
        with tempfile.TemporaryDirectory() as t:
            store=Path(t)/'timers.sqlite'
            p=route('set a timer for four minutes');self.assertEqual(p.returncode,0,p.stderr)
            self.assertEqual(json.loads(p.stdout)['due_utc'],'2026-03-01T12:04:00+00:00')
            self.assertFalse(store.exists())
            a=route('set a timer for four minutes','--apply',store);self.assertEqual(a.returncode,0,a.stderr)
            b=route('please set a 4 minute timer','--apply',store);self.assertEqual(b.returncode,0,b.stderr)
            x,y=map(lambda c:json.loads(c.stdout),(a,b));self.assertEqual(x['id'],y['id'])
            self.assertEqual((x['inserted'],y['inserted']),(True,False))
            self.assertEqual(len(json.loads(cli('list',store).stdout)['timers']),1)
    def test_cancellation_persists(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'timers.sqlite';a=route('set a timer for four minutes','--apply',p)
            i=json.loads(a.stdout)['id']
            self.assertTrue(json.loads(cli('cancel',p,i).stdout)['cancelled'])
            self.assertFalse(json.loads(cli('cancel',p,i).stdout)['cancelled'])
            z=json.loads(cli('list',p).stdout)['timers'][0];self.assertEqual(z['status'],'cancelled')
            self.assertEqual(json.loads(route('set a timer for four minutes','--apply',p).stdout)['status'],'cancelled')
    def test_unsupported_no_store(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'never.sqlite'
            for phrase in ('set a timer for 150 hours','set a timer for 5 minutes and text a friend','what time is it in London','start a timer for 2 minutes; stop it'):
                with self.subTest(phrase=phrase):
                    r=route(phrase,'--apply',p);self.assertEqual(r.returncode,1,r.stderr);self.assertFalse(p.exists())
    def test_wrong_pin_rejects_before_training(self):
        r=cli('train',P/'fixture.json','never-created')
        self.assertEqual(r.returncode,2);self.assertFalse(r.stdout);self.assertIn(b'SHA-256 mismatch',r.stderr)
    def test_corrupt_store_does_not_become_new_store(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'bad.sqlite';p.write_bytes(b'junk')
            r=route('set a timer for four minutes','--apply',p)
            self.assertEqual(r.returncode,2);self.assertEqual(p.read_bytes(),b'junk')
    def test_benchmark_and_guard(self):
        e=json.loads((P/'evaluation.json').read_bytes())
        self.assertEqual(e['holdout']['correct'],1221);self.assertEqual(e['holdout']['total'],1270)
        self.assertEqual(e['holdout']['unsupported_routed'],43)
        self.assertEqual(e['guarded_holdout_actions']['unsupported'],0)
    def test_no_scheduler_network_actions(self):
        symbols=set(d.operate.__code__.co_names)|set(d.plan.__code__.co_names)
        self.assertFalse(symbols&{'subprocess','socket','urlopen','eval','exec'})
