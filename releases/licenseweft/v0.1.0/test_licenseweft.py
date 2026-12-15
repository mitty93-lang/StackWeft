import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from licenseweft import branches,spdx,evaluate
H=Path(__file__).parent;D=H/'data'
class Policy(unittest.TestCase):
    def test_actual_modes_match_exact_release_pynames(self):
        for n,k in [('constrained',9),('broadened',11)]:
           r=subprocess.run([sys.executable,'-B',str(H/'demo.py'),n],capture_output=True,timeout=10)
           self.assertEqual(r.returncode,3,r.stderr);self.assertEqual(r.stdout,(D/(n+'-result.json')).read_bytes())
           p=json.loads(r.stdout)['packages'];self.assertEqual(sum(z['decision']=='ELIGIBLE' for z in p),k)
           self.assertEqual(len(p),16);self.assertTrue(all(x['decision']=='HOLD' for x in p if x['expression'] is None))
           z=next(x for x in p if x['name']=='cryptography');self.assertEqual(z['selected'],['BSD-3-Clause'])
           n0=next(x for x in p if x['name']=='numpy');self.assertEqual(n0['decision'],'ELIGIBLE' if k==11 else 'HOLD')
    def test_precedence_and_boolean_branches(self):
        _,L,E=spdx()
        self.assertEqual(branches('MIT OR Apache-2.0 AND BSD-3-Clause',L,E),[['MIT'],['Apache-2.0','BSD-3-Clause']])
        self.assertEqual(branches('(MIT OR Apache-2.0) AND BSD-3-Clause',L,E),[['Apache-2.0','BSD-3-Clause'],['BSD-3-Clause','MIT']])
    def test_with_exception_never_flattened_and_refs_held(self):
        _,L,E=spdx()
        self.assertEqual(branches('GPL-2.0-only WITH Classpath-exception-2.0',L,E),[['GPL-2.0-only WITH Classpath-exception-2.0']])
        a=json.loads((D/'registry-fixture.json').read_bytes());p=json.loads((D/'broadened-policy.json').read_bytes())
        a['packages'][0]['expression']='LicenseRef-Missing-Proof'
        self.assertEqual(evaluate(a,p)['packages'][0]['decision'],'HOLD')
        a['packages'][0]['expression']='MIT WITH Classpath-exception-2.0'
        self.assertEqual(evaluate(a,p)['packages'][0]['decision'],'HOLD')
    def test_bad_tokens_and_later_version_attachment(self):
        _,L,E=spdx()
        for k in ['Missing-License','MIT OR','(MIT AND BSD-3-Clause','(MIT) WITH Classpath-exception-2.0','GPL-2.0 +','LicenseRef-Other+']:
            with self.assertRaises(ValueError):branches(k,L,E)
        self.assertEqual(branches('GPL-2.0+',L,E),[['GPL-2.0+']])
    def test_unapproved_manifest_digest_fails_without_decision(self):
        p=subprocess.run([sys.executable,'-B',str(H/'licenseweft.py'),str(D/'registry-fixture.json'),str(D/'constrained-policy.json'),'--manifest-sha256','0'*64,'--policy-sha256','0'*64],capture_output=True,timeout=10)
        self.assertEqual(p.returncode,2);self.assertIn(b'SHA-256 mismatch',p.stderr);self.assertFalse(p.stdout)
    def test_combinations_exceed_documented_limit(self):
        _,L,E=spdx()
        tokens=sorted(k for k in L if not k.endswith('+'))[:26]
        d=' AND '.join(f'({tokens[i]} OR {tokens[i+1]})' for i in range(0,26,2))
        with self.assertRaisesRegex(ValueError,'branches'):branches(d,L,E)
