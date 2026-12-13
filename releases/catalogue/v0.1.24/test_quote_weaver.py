"""QuoteWeaver optimization checks use actual StackWeft catalogue rows."""
import copy,itertools,json,subprocess,sys,unittest
from pathlib import Path
import quote_weaver as q

HERE=Path(__file__).resolve().parent
RAW,CATALOGUE=q.read(HERE/"catalogue-v0.1.24.json")
EX=json.loads((HERE/"quote-license-fee.json").read_text())
INDEX={r["id"]:r for r in CATALOGUE["offerings"]}

class Portfolio(unittest.TestCase):
    def test_real_open_license_portfolio(self):
        r=q.plan(CATALOGUE,EX)
        self.assertEqual((r["selection_state"],r["total_cost"]),("complete",0))
        self.assertEqual([x["id"] for x in r["selected"]],["SWO-0177","SWO-0381","SWO-0414"])
        self.assertEqual(len(r["selected"]),3)

    def test_budget_partial_excludes_unquoted_rows(self):
        a=copy.deepcopy(EX);a["quotes"]=[r for r in a["quotes"] if r["id"]!="SWO-0414"]
        r=q.plan(CATALOGUE,a)
        self.assertEqual(r["selection_state"],"partial")
        self.assertEqual(r["uncovered"],["SW-08-01"])

    def test_invariant_to_quote_order(self):
        self.assertEqual(q.plan(CATALOGUE,EX),q.plan(CATALOGUE,EX|{"quotes":list(reversed(EX["quotes"]))}))

    def test_existing_multi_category_coverage(self):
        r=next(r for r in CATALOGUE["offerings"] if len(r["category_ids"])>1)
        a={"budget":0,"unit":"license only","requirements":r["category_ids"],
           "quotes":[{"id":r["id"],"cost":0,"source":r["source_url"]}]}
        self.assertEqual(len(q.plan(CATALOGUE,a)["selected"]),1)

    def test_exact_minimum_matches_exhaustive_on_live_offerings(self):
        # Perturb local budget inputs to exercise the solver without claiming these are vendor prices.
        for budget in range(6):
            s=copy.deepcopy(EX);s["budget"]=budget
            for i,x in enumerate(s["quotes"],1):x["cost"]=i
            possible=[]
            for n in range(len(s["quotes"])+1):
                for subset in itertools.combinations(s["quotes"],n):
                    cost=sum(x["cost"] for x in subset)
                    ids=tuple(sorted(x["id"] for x in subset))
                    cover=set().union(*(set(INDEX[k]["category_ids"]) for k in ids))&set(s["requirements"])
                    if cost<=budget:possible.append((-len(cover),cost,n,ids))
            r=q.plan(CATALOGUE,s)
            self.assertEqual((-len(r["requirements"]),r["total_cost"],len(r["selected"]),tuple(x["id"] for x in r["selected"])),min(possible))

    def test_malformed_quotes(self):
        for replace in ({"cost":True},{"cost":-1},{"id":"SWO-9999"},{"source":"file:///tmp/x"}):
            s=copy.deepcopy(EX);s["quotes"][0].update(replace)
            with self.subTest(replace=replace),self.assertRaises(ValueError):q.plan(CATALOGUE,s)

    def test_cli_includes_exact_provenance(self):
        p=subprocess.run([sys.executable,str(HERE/"quote_weaver.py"),str(HERE/"quote-license-fee.json")],capture_output=True,check=True)
        r=json.loads(p.stdout)
        self.assertEqual(len(r["catalogue_sha256"]),64)
        self.assertTrue(all(x["quote_source"].startswith("https://") for x in r["selected"]))
