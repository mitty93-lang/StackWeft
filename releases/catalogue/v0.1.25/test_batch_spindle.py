# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
import io, json, subprocess, sys, unittest
from pathlib import Path
from batch_spindle import plan, jobs

ROOT=Path(__file__).resolve().parent
def job(k,i=4,o=2,model="a"):
    return model,i,o,str(k)

class PlannerTests(unittest.TestCase):
    def test_greedy_padding(self):
        v=[job(1,2),job(2,100),job(3,3),job(4,101)]
        self.assertLess(plan(v,500,2,10)["padding_tokens"],plan(v,500,2,2)["padding_tokens"])

    def test_multiple_models(self):
        x=plan([job(1,model="a"),job(2,model="b")],4096,32,50)
        self.assertEqual([b["jobs"] for b in x["batches"]],[["1"],["2"]])

    def test_preserves_window_boundaries(self):
        x=plan([job(k) for k in (4,3,2,1)],1000,200,2)
        self.assertEqual([b["jobs"] for b in x["batches"]],[["3","4"],["1","2"]])

    def test_reserves_padded_input_and_output(self):
        self.assertEqual(plan([job(1,5,4),job(2,4,4)],17,8,2)["batch_count"],2)
        self.assertEqual(plan([job(1,5,4),job(2,4,4)],18,8,2)["batch_count"],1)

    def test_rejects_over_budget_single(self):
        with self.assertRaisesRegex(ValueError,"single job"):
            plan([job(1,100,0)],99,10,20)

    def test_duplicate(self):
        row=b'{"id":"x","model":"m","input_tokens":12,"output_limit":1}\n'
        with self.assertRaisesRegex(ValueError,"duplicate"):
            list(jobs(io.BytesIO(row+row)))

    def test_bool_rejected(self):
        with self.assertRaisesRegex(ValueError,"input_tokens"):
            list(jobs(io.BytesIO(b'{"id":"x","model":"m","input_tokens":true,"output_limit":1}')))

    def test_duplicate_json_field(self):
        with self.assertRaisesRegex(ValueError,"duplicate JSON field"):
            list(jobs(io.BytesIO(b'{"id":"x","id":"y","model":"m","input_tokens":10,"output_limit":0}')))

    def test_load(self):
        rows=[job(k, i=1+k%63, o=k%15,model="a"+str(k%5)) for k in range(30000)]
        r=plan(rows,800,16,256)
        self.assertEqual(len(set(k for b in r["batches"] for k in b["jobs"])),30000)
        self.assertTrue(all(b["occupied_tokens"]<=800 and len(b["jobs"])<=16 for b in r["batches"]))

    def test_example_cli(self):
        v=subprocess.run([sys.executable,str(ROOT/"batch_spindle.py"),str(ROOT/"batch-jobs.jsonl"),"--tokens","128"],
                         text=True,capture_output=True,check=True)
        self.assertEqual(json.loads(v.stdout)["batches"][0]["jobs"],["caption-01","caption-02"])

if __name__=="__main__": unittest.main()
