import copy,hashlib,itertools,json,os,subprocess,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
import transitbench as b
import transit_tree as t
import transit_triage as p

SOURCE=os.environ.get("TRANSITBENCH_NASA_SOURCE")
ROOT=Path(p.__file__).resolve().parent
class Replay(unittest.TestCase):
    def test_exact_real_independent_isotonic_and_test_oracle(self):
        self.assertTrue(SOURCE,"set TRANSITBENCH_NASA_SOURCE to the exact NASA CSV")
        w,tr=p.models()
        corpus,_=b.source(SOURCE)
        def native_score(row):
            from struct import pack,unpack
            data=[unpack("f",pack("f",x))[0] for x in b.features(row)]
            n=0
            while len(tr["nodes"][n])==4:
                col,edge,l,r=tr["nodes"][n];n=l if data[col]<=edge else r
            return tr["nodes"][n][0]
        sets={}
        for row,y in corpus:
            if not all(a-1e-8<=x<=z+1e-8 for x,(a,z) in zip(b.features(row),w["ranges"])):continue
            sets.setdefault(b.fold(row["kepid"]),[]).append((native_score(row),y,row["kepid"]))
        dev=sets["dev"];test=sets["test"]
        self.assertFalse({host for _,_,host in dev}&{host for _,_,host in test})
        marks=sorted({x for x,_,_ in dev})
        distinct=[(x,sum(y for s,y,_ in dev if s==x),sum(s==x for s,_,_ in dev)) for x in marks]
        wts=p.check(b.read(p.POLICY))
        # Independent max-min characterization of each fitted bin: exact rational weighted means.
        expected=[]
        for i in range(len(distinct)):
            runs=[]
            for s in range(i+1):
                runs.append(min(Fraction(sum(v[1] for v in distinct[s:e+1]),sum(v[2] for v in distinct[s:e+1])) for e in range(i,len(distinct))))
            expected.append(max(runs))
        self.assertEqual(expected,[p.probability(wts["bins"],x) for x in marks])
        oracle={}
        for x,val in zip(marks,expected,strict=True):oracle[x]=val
        buckets={0:[],1:[]}
        for y in (0,1):
            for f in sorted(set(expected)):
                eligible=[label for score,label,_ in dev if (oracle[score]>=f if y else oracle[score]<=f)]
                good=eligible.count(y)
                if len(eligible)>=30 and 10*good>=9*len(eligible):
                    buckets[y].append((len(eligible),good,f))
        self.assertEqual(buckets[1],[])
        n,v,low=max(buckets[0],key=lambda z:(z[0],z[1],-z[2]))
        self.assertEqual(wts["routes"][0],[low.numerator,low.denominator,n,v])
        accepted=[y for s,y,_ in test if oracle[s]<=low]
        self.assertEqual((len(dev),len(test),len(accepted),accepted.count(0)),(1649,1578,568,531))
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"fit"
            subprocess.run([sys.executable,"-B",str(ROOT/"transit_triage.py"),"fit",SOURCE,str(target)],check=True,capture_output=True)
            for f in ("triage-weights.json","triage-evaluation.json","triage-example.json"):
                self.assertEqual((target/f).read_bytes(),(ROOT/"evidence"/f).read_bytes())
    def test_frozen_receipt_and_pin(self):
        policy=p.sha(p.POLICY); sample=ROOT/"verified-run/example.json"
        cli=[sys.executable,"-B",str(ROOT/"transit_triage.py")]
        with tempfile.TemporaryDirectory() as d:
            receipt=Path(d)/"review.json"
            expected=(ROOT/"evidence/triage-example.json").read_bytes()
            x=subprocess.run(cli+["queue",str(sample),policy,"--out",str(receipt)],capture_output=True,check=True)
            self.assertEqual(receipt.read_bytes(),x.stdout);self.assertEqual(expected,x.stdout)
            v=subprocess.run(cli+["verify",str(sample),policy,str(receipt)],capture_output=True,check=True)
            self.assertTrue(json.loads(v.stdout)["report_verified"])
            self.assertEqual(subprocess.run(cli+["queue",str(sample),"0"*64,"--out",str(receipt)],capture_output=True).returncode,2)
            self.assertEqual(subprocess.run(cli+["queue",str(sample),policy,"--out",str(receipt)],capture_output=True).returncode,2)
            self.assertEqual(receipt.read_bytes(),expected)
            receipt.write_text("{}")
            self.assertEqual(subprocess.run(cli+["verify",str(sample),policy,str(receipt)],capture_output=True).returncode,2)
    def test_policy_blocked_on_lineage_overlap_or_invalid_count(self):
        p0=b.read(p.POLICY)
        for edit in ({"tree_sha256": "0"*64},{"bins":[[0.9,0,0]]},{"routes":[[9,10,100,95],[8,10,100,95]]},
                     {"routes":[[9,10,100,95],[1,3,1,1]]}):
            with self.assertRaises(ValueError):p.check(p0|edit)
    def test_incomplete_input_goes_to_review_without_a_proposal(self):
        row=copy.deepcopy(b.read(ROOT/"verified-run/example.json")["objects"][0]);row["koi_depth"]=None
        answer=p.review(b.read(p.POLICY),{"objects":[row]})
        self.assertEqual(answer["proposed_archive_labels"],[])
        self.assertEqual(answer["review_queue"][0]["reason"],"incomplete_fit")
if __name__=="__main__":unittest.main()
