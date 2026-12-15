import base64
import hashlib
import json
from pathlib import Path
import re
import unittest
from shiftpanel import dump, forecast, page, rows, signals, train

ROOT=Path(__file__).resolve().parent
R=ROOT/'verified-run'
def read(p):return json.loads(p.read_bytes())

class ShiftPanelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(ROOT/'data/orders.csv').read_bytes()
        cls.w,cls.e,cls.x=train(cls.raw)
        cls.s=read(ROOT/'panel.json')

    def test_training_bytes(self):
        for item,v in [('weights',self.w),('evaluation',self.e),('example',self.x)]:
            self.assertEqual(dump(v),(R/(item+'.json')).read_bytes())

    def test_uses_only_prior_order_values(self):
        archive=rows(self.raw)
        n,x,y=signals(archive)[0]
        self.assertEqual(n,6)
        self.assertEqual(x['previous'],archive[4][2])
        self.assertNotEqual(x['previous'],y)
        self.assertEqual((self.e['train_records'],self.e['validation_records'],self.e['heldout_records']),(31,12,12))

    def test_sample_estimate_and_baseline(self):
        self.assertEqual(forecast(self.w,self.x)['estimate'],258.341)
        self.assertLess(self.e['holdout']['estimate'],self.e['holdout']['train_median'])

    def test_invalid_weekday_and_numeric_boundary(self):
        for key,val in [('weekday',9),('recent_median',float('nan')),('previous',-1),('weekday','5')]:
            data=dict(self.x);data[key]=val
            with self.assertRaises(ValueError):
                forecast(self.w,data)

    def test_complete_static_page_and_csp_integrity(self):
        raw=page(self.w,self.s,self.x)
        self.assertEqual(raw,(R/'board.html').read_bytes())
        js=re.search(b'<script>(.*?)</script>',raw,re.S)[1]
        self.assertIn(b"sha256-"+base64.b64encode(hashlib.sha256(js).digest()),raw)
        self.assertNotIn(b'src=',raw)
        self.assertIn(b'aria-live="polite"',raw)

    def test_declarative_spec_remains_text(self):
        spec=dict(self.s,title='This <label> & that')
        output=page(self.w,spec,self.x)
        self.assertIn(b'This &lt;label&gt; &amp; that',output)

    def test_unsupported_panel_keys(self):
        with self.assertRaisesRegex(ValueError,'unsupported panel'):
            page(self.w,dict(self.s,custom_script='not allowed'),self.x)
