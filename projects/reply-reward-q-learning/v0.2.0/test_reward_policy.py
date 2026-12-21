import json, random, subprocess, sys, tempfile, unittest
from pathlib import Path
from reward_policy import Policy, STATES, ACTIONS
SCRIPT=Path(__file__).with_name("reward_policy.py")
def row(i,s,a,o,next_state=None):
    return dict(id=f"{i:032x}",state=s,action=a,outcome=o,next_state=next_state,terminal=next_state is None)
class Tests(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.TemporaryDirectory()
        self.db=Path(self.dir.name)/"policy.sqlite"
        self.p=Policy(self.db)
    def tearDown(self):
        self.p.close();self.dir.cleanup()
    def cli(self,*args,stdin=""):
        return subprocess.run([sys.executable,str(SCRIPT),"--db",str(self.db),*args],input=stdin,text=True,capture_output=True)
    def test_next_state(self):
        self.p.learn(row(1,"learning","example","success"))
        r=self.p.learn(row(2,"quick_fact","direct","success","learning"))
        self.assertEqual(r,{"updated":True,"reward":1,"q":0.28125})
    def test_signed_feedback_and_replay(self):
        bad=row(1,"quick_fact","direct","failure")
        self.assertEqual(self.p.learn(bad)["q"],-.25)
        self.assertEqual(self.p.choose("quick_fact"),"example")
        good=row(2,"quick_fact","steps","success")
        self.assertEqual(self.p.learn(good)["q"],.25)
        self.assertEqual(self.p.choose("quick_fact"),"steps")
        self.assertEqual(self.p.learn(good),{"updated":False})
        with self.assertRaises(ValueError):self.p.learn({**good,"outcome":"failure"})
        self.assertEqual(self.p.values("quick_fact")["steps"],.25)
        self.assertEqual(self.p.choose("quick_fact",["direct"]),"direct")
    def test_real_cli_restart(self):
        a=row(1,"learning","example","success")
        command=self.cli("learn",stdin=json.dumps(a)+"\n")
        self.assertEqual(command.returncode,0,command.stderr)
        self.assertEqual(json.loads(self.cli("choose","learning").stdout)["action"],"example")
        self.assertEqual(json.loads(self.cli("learn",stdin=json.dumps(a)+"\n").stdout),{"updated":False})
        for changed in ({**a,"outcome":{}},{**a,"outcome":"unscored"},{**a,"state":"system_override"},{**a,"terminal":False}):
            self.assertEqual(self.cli("learn",stdin=json.dumps(changed)+"\n").returncode,2)
        self.assertEqual(self.cli("learn",stdin='{"a":0,"a":1}\n').returncode,2)
    def test_shared_scorecard_native(self):
        page=Path(self.dir.name)/"scorecard.html"
        one=row(1,"learning","direct","failure")
        two=row(2,"learning","example","success")
        body="".join(json.dumps(obj)+"\n" for obj in (one,two,two))
        run=self.cli("learn","--scorecard",str(page),stdin=body)
        self.assertEqual(run.returncode,0,run.stderr)
        data=json.loads(self.cli("score").stdout)
        self.assertEqual((data["cookies"],data["peni_eaten"]),(1,1))
        self.assertEqual(data["strategies"]["learning"]["next"],"example")
        html=page.read_text()
        self.assertIn("Chocolate-chip cookies <strong>1</strong>",html)
        self.assertIn("Peni eaten <strong>1</strong>",html)
        self.assertIn("example ← next choice",html)
        self.assertNotIn(one["id"],html)
        self.assertEqual(self.cli("score","--html",str(self.db)).returncode,2)
        self.assertEqual(self.cli("score","--html",str(page)).returncode,0)
        self.assertEqual(page.read_text(),html)
    def test_600_heldout_synthetic(self):
        goal=dict(zip(STATES,ACTIONS))
        check=[s for s in STATES for _ in range(200)]
        self.assertEqual(sum(self.p.choose(s)==goal[s] for s in check),200)
        train=[(s,a) for s in STATES for a in ACTIONS for _ in range(96)]
        random.Random(41).shuffle(train)
        for i,(s,a) in enumerate(train,1):
            self.p.learn(row(i,s,a,"success" if a==goal[s] else "failure"))
        self.assertEqual(sum(self.p.choose(s)==goal[s] for s in check),600)
        for s in STATES:
            for a,q in self.p.values(s).items():
                oracle=(1 if a==goal[s] else -1)*(1-.75**96)
                self.assertAlmostEqual(q,oracle,places=14)
if __name__=="__main__":unittest.main()
