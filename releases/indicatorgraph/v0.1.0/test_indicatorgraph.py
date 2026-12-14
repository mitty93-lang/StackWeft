import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
import indicatorgraph as g
P=Path(__file__).resolve().parent;R=P/'verified-run'
D=g.read(P/'wdi-topic-snapshot.json'); W=g.read(R/'weights.json');X=g.read(R/'example.json');Q=g.read(R/'example-result.json')
def cli(*a):return subprocess.run([sys.executable,'-B',str(P/'indicatorgraph.py'),*map(str,a)],capture_output=True)
class Tests(unittest.TestCase):
    def test_real_review_path(self):
        v=cli('review',R/'example.json')
        self.assertEqual(v.returncode,0,v.stderr)
        self.assertEqual(v.stdout,(R/'example-result.json').read_bytes())
        self.assertEqual([x['status'] for x in Q],['provisional_review','official'])
    def test_real_review_export(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'approved.json'
            q=cli('export-review',R/'example-result.json',R/'approval-example.json',p)
            self.assertEqual(q.returncode,0,q.stderr)
            self.assertEqual(p.read_bytes(),(R/'approval-result.json').read_bytes())
            self.assertEqual(cli('export-review',R/'example-result.json',R/'approval-example.json',p).returncode,2)
    def test_official_cannot_be_reassigned(self):
        row=Q[1];d=[{'key':row['key'],'topic_id':row['relations'][0]['topic_id'],'approved':True}]
        with self.assertRaisesRegex(ValueError,'official'):g.export_review(D,Q,d)
    def test_false_approval_exports_no_edges(self):
        x=g.read(R/'approval-example.json');x[0]['approved']=False
        self.assertEqual(g.export_review(D,Q,x)['edges'],[])
    def test_code_title_mismatch(self):
        x=copy.deepcopy(X);x[1]['title']+=' x'
        with self.assertRaisesRegex(ValueError,'do not match'):g.review(D,W,x)
    def test_official_graph_paths(self):
        p=g.show(D,'NY.GDP.MKTP.CD')
        self.assertEqual(p['source_status'],'official')
        self.assertTrue(any(r['relation']=='official_topic' for r in p['paths']))
        t=g.by_topic(D,p['topics'][0])
        self.assertIn(p['code'],{x['code'] for x in t['indicators']})
    def test_actual_search(self):
        r=g.search(D,'renewable energy',5)
        self.assertEqual(len(r),5)
        self.assertIn('renewable',r[0]['matched'])
    def test_stale_model_or_snapshot(self):
        x=copy.deepcopy(W);x['snapshot_sha256']='f'*64
        with self.assertRaisesRegex(ValueError,'do not match'):g.review(D,x,X)
    def test_graph_counts(self):
        ns=g.graph(D)
        self.assertEqual((len(ns),len(D['topics']),sum(len(n['topics']) for n in ns.values())),(1498,21,1930))
    def test_prefix_families_not_leaked(self):
        e=g.read(R/'evaluation.json');p=[set(o['families']) for o in e['partitions'].values()]
        self.assertEqual(len(set.union(*p)),sum(map(len,p)))
    def test_frozen_baselines(self):
        e=g.read(R/'evaluation.json')['holdout']
        self.assertEqual([e[k]['top3_hit'] for k in ('model','keyword','popular')],[252,181,135])
