import gzip,hashlib,json,math,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from lexweft import ROOT,Index,load_model,parse_records,vector
WEIGHTS=ROOT/"verified-run/weights.json"
DATA=ROOT/"data/faq-test.jsonl.gz"
QUERIES=ROOT/"data/queries-test.json"
ATTR="Adam Joseph Rivers"

def replay(model,docs,queries,alpha,method):
    idx=Index(model,docs)
    ranks=[]
    for q in queries:
        rank,_,_=idx.ranked(q["query"],alpha,method)
        ids=[r[1] for r in rank]
        ranks.append(ids.index(q["record"])+1 if q["record"] in ids else None)
    return {"count":len(ranks),"hit1":sum(r==1 for r in ranks),"hit5":sum(r is not None and r<=5 for r in ranks),
            "mrr":round(math.fsum(1/r for r in ranks if r)/len(ranks),8)}

class LexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=load_model(WEIGHTS)
        cls.docs=parse_records(DATA)
        cls.q=json.loads(QUERIES.read_text())

    def cli(self,*args):
        return subprocess.run([sys.executable,str(ROOT/"lexweft.py"),*map(str,args)],
                              env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"},capture_output=True,text=True)

    def test_all_holdout_methods(self):
        expected=json.loads((ROOT/"verified-run/evaluation.json").read_text())
        self.assertEqual(hashlib.sha256(DATA.read_bytes()).hexdigest(),expected["corpus_sha256"])
        self.assertEqual(hashlib.sha256(QUERIES.read_bytes()).hexdigest(),expected["queries_sha256"])
        for method in ("hybrid","dense","lexical"):
            self.assertEqual(replay(self.m,self.docs,self.q,expected["selected"]["dense_share"],method),
                             expected["holdout"][method])

    def test_source_integrity(self):
        src=ROOT/"data/upstream"
        pins=json.loads((src/"pins.json").read_text())
        for k,sha in pins.items():
            file=src/(k.replace("/","_")+".gz")
            self.assertEqual(hashlib.sha256(gzip.decompress(file.read_bytes())).hexdigest(),sha)
        self.assertEqual(len(pins),18)
        self.assertEqual(set(q["record"] for q in self.q),{d["id"] for d in self.docs})
        self.assertTrue(all(d["id"].startswith(("faq/programming.rst:","faq/library.rst:")) for d in self.docs))

    def test_exact_search_source(self):
        status=self.cli("search","How can I sort one list by values from another list?","--top","3")
        self.assertEqual(status.returncode,0,status.stderr)
        out=json.loads(status.stdout)
        self.assertEqual(out["results"][2]["id"],"faq/programming.rst:1443")
        self.assertTrue(out["results"][2]["source"].endswith("programming.rst#L1443"))

    def test_embed_usable_normalized(self):
        status=self.cli("embed",self.q[0]["query"])
        self.assertEqual(status.returncode,0,status.stderr)
        out=json.loads(status.stdout)
        self.assertEqual(len(out["embedding"]),48)
        self.assertAlmostEqual(math.hypot(*out["embedding"]),1.0,places=7)

    def test_batch_matches_direct(self):
        status=self.cli("batch",QUERIES,"--top","2")
        self.assertEqual(status.returncode,0,status.stderr)
        a=json.loads(status.stdout)
        self.assertEqual(len(a["searches"]),89)
        for n,q in zip((0,50,88),[self.q[i]["query"] for i in (0,50,88)],strict=True):
            direct=json.loads(self.cli("search",q,"--top","2").stdout)
            self.assertEqual({k:v for k,v in a["searches"][n].items() if k!="query_number"},direct)

    def test_no_vocabulary_signal(self):
        a=json.loads(self.cli("search","and the an").stdout)
        self.assertEqual(a["results"],[])
        self.assertEqual(a["known_tokens"],0)

    def test_own_corpus_no_uri_fetch(self):
        with tempfile.TemporaryDirectory() as temp:
            dest=Path(temp,"corpus.jsonl")
            doc=dict(self.docs[0],source="evidence:local-not-a-fetch")
            dest.write_text(json.dumps(doc)+"\n")
            terms=dict(self.q[0])
            x=json.loads(self.cli("search",terms["query"],"--corpus",dest).stdout)
            self.assertEqual(x["results"][0]["source"],doc["source"])
            with dest.open("a") as f: f.write(json.dumps(doc)+"\n")
            self.assertEqual(self.cli("search",terms["query"],"--corpus",dest).returncode,2)

    def test_reject_corrupted_weights(self):
        obj=json.loads(WEIGHTS.read_text())
        obj["matrix_i16_le"]="AAAA"
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,"bad.json");p.write_text(json.dumps(obj))
            err=self.cli("--weights",p,"embed",self.q[0]["query"])
            self.assertEqual(err.returncode,2)
            self.assertIn("matrix shape",err.stderr)

    def test_malformed_gzip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,"bad.jsonl.gz");p.write_bytes(b"notgzip")
            self.assertEqual(self.cli("search","python files","--corpus",p).returncode,2)
