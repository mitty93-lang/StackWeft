import copy,hashlib,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
import transitbench as b
from transit_tree import validate
R=Path(__file__).resolve().parent
E=R/"evidence"
V=R/"verified-run"
PIN=hashlib.sha256((E/"tree-weights.json").read_bytes()).hexdigest()
def cli(*x):return subprocess.run([sys.executable,"-I","-B",str(R/"transitbench.py"),*map(str,x)],cwd=R,capture_output=True)

class TreeTests(unittest.TestCase):
 def test_both_models_and_path_on_actual_example(self):
  obj=cli("tree-review",V/"example.json",PIN)
  self.assertEqual((obj.returncode,obj.stdout),(0,(E/"tree-example-review.json").read_bytes()))
  payload=json.loads(obj.stdout)
  self.assertTrue(all(v["split_path"] and len(v["split_path"])<=5 for v in payload["objects"]))
  self.assertEqual(cli("tree-verify",V/"example.json",PIN,E/"tree-example-review.json").returncode,0)
 def test_frozen_baseline_is_not_replaced(self):
  out=cli("review",V/"example.json")
  self.assertEqual((out.returncode,out.stdout),(0,(V/"example-result.json").read_bytes()))
 def test_unsupported_and_forged_receipt_are_held(self):
  with tempfile.TemporaryDirectory() as d:
   q=Path(d)/"too_deep.json";doc=b.read(V/"example.json");doc["objects"][0]["koi_depth"]=10**10;b.once(q,doc)
   run=cli("tree-review",q,PIN);self.assertEqual(run.returncode,0,run.stderr)
   item=json.loads(run.stdout)["objects"][0]
   self.assertEqual((item["tree_status"],item["tree_score"],item["split_path"]),("outside_fit_support",None,[]))
   wrong=Path(d)/"edited.json";review=b.read(E/"tree-example-review.json");review["objects"][0]["tree_status"]="edited";b.once(wrong,review)
   self.assertEqual(cli("tree-verify",V/"example.json",PIN,wrong).returncode,2)
 def test_cycle_and_rehashed_different_tree_held(self):
  base=b.read(V/"weights.json");model=b.read(E/"tree-weights.json")
  cycle=copy.deepcopy(model);cycle["nodes"][0][2]=0
  with self.assertRaises(ValueError):validate(cycle,base)
  with tempfile.TemporaryDirectory() as d:
   model["nodes"][next(i for i,n in enumerate(model["nodes"]) if len(n)==1)]=[0.111]
   wrong=Path(d)/"fake.json";b.once(wrong,model)
   self.assertEqual(cli("tree-review",V/"example.json",b.sha(model),"--tree",wrong).returncode,2)
 def test_external_source_rebuild_and_both_runtime_parity(self):
  src=os.environ.get("TRANSITBENCH_PUBLIC_CSV")
  if not src:self.skipTest("set separately pinned authentic public NASA DR25 snapshot path")
  with tempfile.TemporaryDirectory() as tmp:
   d=Path(tmp)/"rebuild";q=cli("tree-fit",src,d)
   self.assertEqual(q.returncode,0,q.stderr)
   for k in ("tree-weights.json","tree-evaluation.json","tree-example-review.json"):
    self.assertEqual((d/k).read_bytes(),(E/k).read_bytes())
   report=json.loads(q.stdout)
   self.assertEqual(report["portable_exact"],1578)
   self.assertTrue(report["host_groups_disjoint"])
   self.assertFalse(report["candidate_default"])
