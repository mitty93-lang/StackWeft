import hashlib,json,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
H=Path(__file__).parent
P='33c8618953935d1796d3105de36ad5e6aad6c689';C='5ac08ab7cf40427e47e3b25feb2329c4cc1ba18e'
M='wine-gaussian-nb-v0.1.0'
W=Path('releases/real-data-benchmark/v0.1.0/verified-run/weights.json')
PINS={'33c8618':('6ccd7bb17f3c605e10368cb6e96a0c20fd3747bdb72dfaeeaf7fb4eefe44564f','9b31980368b5f6600959bb856bebcc1fd702888f4368c8cc64df5d8df5bbb3a4'),
      '5ac08ab':('b91b39a40e4970e5f9230b7186eb0f77389e27d7020170e19339eab9149b5d27','444bf60e53e2f16c29206c8efb0ea76ff0b0c3e92605ea79493b051649b19e70')}
def args(commit,expected):
    pre=commit[:7];a,b=PINS[pre]
    return ['import',commit,expected,H/'inputs'/(pre+'-models-index.json'),a,H/'inputs'/(pre+'-publication-index.json'),b]
class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.db=self.root/'inventory.db'
    def cli(self,*a,ok=True):
        r=subprocess.run([sys.executable,'-B',str(H/'roster.py'),str(self.db),*map(str,a)],capture_output=True,timeout=20)
        self.assertEqual(r.returncode,0 if ok else 2,r.stderr.decode());return json.loads(r.stdout) if ok else r.stderr.decode()
    def load(self):
        self.assertEqual(self.cli(*args(P,'none'))['model_count'],127)
        return self.cli(*args(C,P))
    def test_real_history_addition_only(self):
        o=self.load();self.assertEqual(o['model_count'],128)
        self.assertEqual(o['diff'],{'added':['phasedesk-v0.1.0'],'absent_from_new_snapshot':[],'changed':[],'unchanged':127})
        self.assertTrue(self.cli(*args(C,P))['replayed'])
        self.assertEqual(self.cli('report','2026-12-15')['states'],{'unassigned':128})
    def test_stale_import_rolls_back(self):
        self.cli(*args(P,'none'))
        self.assertIn('stale',self.cli(*args(C,'none'),ok=False))
        self.assertEqual(self.cli('report','2026-12-15')['commit'],P)
    def test_bad_data_digest_rolls_back(self):
        a=args(P,'none');a[4]='0'*64
        self.assertIn('SHA-256',self.cli(*a,ok=False))
        self.assertIn('no imported',self.cli('report','2026-12-15',ok=False))
    def test_attestation_lifecycle_and_expiry(self):
        self.load()
        review=[C,M,'fixture-owner','2026-12-15','2026-12-20','attested','demo evidence for public original weights']
        self.assertIn('witness',self.cli('review',*review,ok=False))
        self.assertEqual(self.cli('witness',C,H/'fixture')['counts'],{'matched':2,'missing':126})
        self.cli('review',*review)
        self.assertEqual(self.cli('report','2026-12-15')['states'],{'attested':1,'unassigned':127})
        self.assertEqual(self.cli('report','2026-12-21')['states']['overdue'],1)
        self.assertEqual(self.cli('report','2026-12-14')['states'],{'unassigned':128})
        self.assertIn('stale',self.cli('review',P,*review[1:],ok=False))
    def test_negative_witness_reopens_attestation(self):
        self.load();q=self.root/'local';shutil.copytree(H/'fixture',q)
        self.cli('witness',C,q)
        self.cli('review',C,M,'fixture-owner','2026-12-15','2026-12-20','attested','demo evidence')
        p=q/W;p.write_bytes(p.read_bytes()+b'\n')
        self.assertEqual(self.cli('witness',C,q)['counts'],{'mismatch':2,'missing':126})
        self.assertEqual(self.cli('report','2026-12-15')['states']['needs_new_witness'],1)
    def test_symlink_evidence_never_attests(self):
        self.load();q=self.root/'local';p=q/W;p.parent.mkdir(parents=True)
        p.symlink_to(H/'fixture'/W)
        self.assertEqual(self.cli('witness',C,q)['counts'],{'missing':126,'unsafe_path':2})
    def test_review_survives_same_model_evidence(self):
        self.cli(*args(P,'none'));self.cli('witness',P,H/'fixture')
        self.cli('review',P,M,'fixture-owner','2026-12-15','2026-12-20','attested','demo evidence')
        self.cli(*args(C,P))
        self.assertEqual(self.cli('report','2026-12-15')['states']['needs_new_witness'],1)
        self.cli('witness',C,H/'fixture')
        self.assertEqual(self.cli('report','2026-12-15')['states']['attested'],1)
    def test_dates_canonical_for_due_and_sorting(self):
        self.load()
        self.assertIn('YYYY-MM-DD',self.cli('review',C,M,'fixture-owner','20261215','2026-12-20','hold','fixture',ok=False))
        self.assertIn('YYYY-MM-DD',self.cli('report','20261215',ok=False))
