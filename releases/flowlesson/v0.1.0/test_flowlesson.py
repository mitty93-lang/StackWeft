import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path

H=Path(__file__).resolve().parent
R=H/"verified-run"
def dig(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class TestLesson(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.d=Path(t.name)
        self.w=R/"weights.json";self.a=R/"answer.json";self.x=R/"exercise.json"
    def process(self,name="forecast",wrong=False,estimate="10000"):
        args=[sys.executable,"-B",str(H/"flowlesson.py"),name,str(self.w),"--weights-sha256","0"*64 if wrong else dig(self.w),str(self.x)]
        if name=="score":args += [str(self.a),"--answer-sha256",dig(self.a),"--estimate-cfs",estimate]
        return subprocess.run(args,capture_output=True,check=False)
    def changed(self,p,mut):
        x=json.loads(p.read_bytes()); mut(x); z=self.d/p.name;z.write_text(json.dumps(x));return z
    def test_blind_forecast_exact(self):
        r=self.process()
        self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,(R/"forecast.json").read_bytes())
        self.assertNotIn(b"observed_cfs",r.stdout)
    def test_scoring_exact(self):
        r=self.process("score");self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,(R/"score.json").read_bytes())
    def test_wrong_weight_pin(self):self.assertEqual(self.process(wrong=True).returncode,2)
    def test_wrong_site(self):
        self.x=self.changed(self.x,lambda x:x.update(site="00000000"));self.assertEqual(self.process().returncode,2)
    def test_feature_leak_future_day(self):
        self.x=self.changed(self.x,lambda x:x["history"][-1].update(date=x["target_date"]));self.assertEqual(self.process().returncode,2)
    def test_target_answer_mismatch(self):
        self.a=self.changed(self.a,lambda x:x.update(target_date="2018-01-01"));self.assertEqual(self.process("score").returncode,2)
    def test_nonfinite_user_submission(self):self.assertEqual(self.process("score",estimate="nan").returncode,2)
    def test_declared_holdout_useful(self):
        d=json.loads((R/"evaluation.json").read_bytes());self.assertTrue(d["qualified"])
        for x in ("persistence","seasonal_median"):
            self.assertLess(d["test"]["fit"]["mae_cfs"],d["test"][x]["mae_cfs"])
        self.assertEqual(d["splits"]["test"]["rows"],1851)
    def test_wrong_weight_shape_even_with_matching_digest(self):
        self.w=self.changed(self.w,lambda d:d["beta"].pop());self.assertEqual(self.process().returncode,2)
