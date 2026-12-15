import itertools,json,subprocess,sys,tempfile,unittest
from decimal import Decimal as D,localcontext
from pathlib import Path
H=Path(__file__).parent; DATA=H/'data'
def cli(p,*args):return subprocess.run([sys.executable,'-B',str(H/'paletteassist.py'),str(p),*args],capture_output=True,timeout=10)
def check(x,y):
 with localcontext() as c:
    c.prec=45
    def lum(hex0):
       v=[D(int(hex0[i:i+2],16))/255 for i in (1,3,5)]
       def linear(q):return q/D('12.92') if q<=D('.04045') else ((q+D('.055'))/D('1.055'))**D('2.4')
       return sum(linear(q)*w for q,w in zip(v,map(D,['.2126','.7152','.0722'])))
    a,b=sorted([lum(x),lum(y)]);return (b+D('.05'))/(a+D('.05'))
class Palette(unittest.TestCase):
 def test_compile_reconciles_independent_decimal_path(self):
    p=json.loads((DATA/'compiled.json').read_bytes())
    r=cli(DATA/'compiled.json');self.assertIn(r.returncode,[0,3],r.stderr)
    self.assertEqual(r.stdout,(DATA/'compiled-result.json').read_bytes())
    rows=json.loads(r.stdout)['original_checks'];self.assertEqual(len(rows),24)
    for q in rows:
       a,b=(p['tokens'][q[k]]['current'] for k in ('foreground','background'))
       ref=check(a,b)
       self.assertAlmostEqual(q['ratio'],float(ref),places=10)
       self.assertEqual(q['pass'],ref>=D('4.5'))
 def test_theoretical_reference_and_threshold_not_rounded(self):
    from paletteassist import ratio,run
    self.assertEqual(ratio('#000000','#ffffff'),21.)
    self.assertEqual(ratio('#ffffff','#ffffff'),1.)
    p=json.loads((DATA/'compiled.json').read_bytes())
    p['tokens']={'white':{'current':'#ffffff','alternatives':[],'importance':1},'gray':{'current':'#777777','alternatives':[],'importance':1}}
    p['checks']=[{'id':'boundary','rule':'text-aa','foreground':'gray','background':'white'}]
    r=run(p,False)
    self.assertLess(r['original_checks'][0]['ratio'],4.5)
    self.assertEqual(r['status'],'HOLD')
 def test_global_repair_deterministic_and_independent(self):
    p=json.loads((DATA/'proposed.json').read_bytes());r=cli(DATA/'proposed.json','--repair')
    self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(DATA/'proposal-repair.json').read_bytes())
    q=json.loads(r.stdout);x=q['repair_result'];k=sorted(a for a,v in p['tokens'].items() if v['alternatives'])
    bg={a:v['current'] for a,v in p['tokens'].items() if not v['alternatives']}
    options=[dict(zip(k,c)) for c in itertools.product(['#000000','#ffffff'],repeat=len(k))]
    # Each foreground is a shared token across three states. Compute all 24 predicate tables independently.
    allowed={(a['id'],v):check(v,bg[a['background']])>=D('4.5') for a in p['checks'] for v in ['#000000','#ffffff']}
    possible=[o for o in options if all(allowed[a['id'],o[a['foreground']]] for a in p['checks'])]
    self.assertEqual(x['valid_assignments'],len(possible))
    self.assertEqual(len(q['changes']),min(sum(v=='#000000' for v in o.values()) for o in possible))
    self.assertEqual(x['candidate_space'],256)
 def test_unrepaired_proposal_holds(self):
    self.assertEqual(cli(DATA/'proposed.json').returncode,3)
 def test_unsatisfiable_constraints_hold_without_a_patch(self):
    p=json.loads((DATA/'proposed.json').read_bytes())
    p['tokens']['light-label']['alternatives']=[]
    with tempfile.TemporaryDirectory() as d:
      path=Path(d)/'locked.json';path.write_text(json.dumps(p));r=cli(path,'--repair')
      self.assertEqual(r.returncode,3);q=json.loads(r.stdout)
      self.assertIsNone(q['repair_result']['selected']);self.assertEqual(q['changes'],{})
 def test_tampered_and_invalid_schema_never_solve(self):
    with tempfile.TemporaryDirectory() as d:
      p=Path(d)/'bad.json';p.write_text('{"schema":2,"schema":3}')
      self.assertEqual(cli(p,'--repair').returncode,2)
      v=json.loads((DATA/'compiled.json').read_bytes());v['tokens']['primary-default-fg']['current']='#ffffff77'
      p.write_text(json.dumps(v));self.assertEqual(cli(p,'--repair').returncode,2)
 def test_exact_upstream_derivation_and_digest(self):
    with tempfile.TemporaryDirectory() as d:
      p=Path(d);dest=p/'replay'
      a=[sys.executable,'-B',str(H/'derive.py')]
      r=subprocess.run([*a,str(H/'bootstrap.css'),str(dest)],capture_output=True,timeout=10)
      self.assertEqual(r.returncode,0,r.stderr)
      for f in DATA.glob('*.json'):self.assertEqual(f.read_bytes(),(dest/f.name).read_bytes())
      bad=p/'edited.css';bad.write_bytes((H/'bootstrap.css').read_bytes()+b'\n')
      self.assertNotEqual(subprocess.run([*a,str(bad),str(dest)],capture_output=True,timeout=10).returncode,0)
