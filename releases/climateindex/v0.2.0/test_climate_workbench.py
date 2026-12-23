import csv,hashlib,json,subprocess,sys,tempfile,unittest
from collections import defaultdict
from fractions import Fraction as F
from decimal import Decimal as D
from pathlib import Path
P=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_full_native_workbench(self):
    with tempfile.TemporaryDirectory() as t:
        a=Path(t)/'first';b=Path(t)/'second';args=[sys.executable,'-B',str(P/'climate_workbench.py')]
        x=subprocess.check_output(args+[str(a)]);y=subprocess.check_output(args+[str(b)]);self.assertEqual(x,y)
        d=json.loads(x);self.assertEqual((d['source_months'],d['historical_holdout_months'],d['later_months'],d['yearly_rows']),(1572,180,12,16));self.assertTrue(d['original_fit_reproduced_exact'])
        for n,h in d['files'].items():self.assertEqual(hashlib.sha256((a/n).read_bytes()).hexdigest(),h);self.assertEqual((a/n).read_bytes(),(b/n).read_bytes())
        rows=list(csv.DictReader((a/'historical-months.csv').read_text().splitlines()));self.assertEqual(len(rows),1572)
        check=defaultdict(lambda:defaultdict(list))
        for r in rows:
            y=r['month'][:4]
            if r['phase'] in ('holdout','later-vintage'):
                for m in d['methods']:check[y][m].append(abs(F(r['observed_f'])-F(r[m])))
            else:self.assertTrue(all(not r[m] for m in d['methods']))
        for r in csv.DictReader((a/'yearly-mae.csv').read_text().splitlines()):
            for m in d['methods']:
                vals=check[r['year']][m];v=sum(vals,F(0))/len(vals)
                self.assertEqual(D(r[m]),(D(v.numerator)/D(v.denominator)).quantize(D('0.00000001')))
        self.assertEqual(subprocess.run(args+[str(a)],capture_output=True).returncode,2)
        (P/'evidence/workbench-receipt.json').write_bytes((a/'receipt.json').read_bytes())
