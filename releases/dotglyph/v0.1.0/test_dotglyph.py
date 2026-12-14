import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
from dotglyph import open_data, render, sha, synth

ROOT=Path(__file__).resolve().parent
RUN=ROOT/'verified-run'
MODEL=json.loads((RUN/'weights.json').read_bytes())
T='{http://www.w3.org/2000/svg}'


class DotGlyphTest(unittest.TestCase):
    def test_data_real_and_bound(self):
        rows,sha256,dups=open_data(ROOT/'data/semeion.data.gz')
        self.assertEqual((sum(map(len,rows.values())),dups),(1593,0))
        self.assertEqual(sha256,MODEL['source_sha256'])

    def test_exact_sprite_bytes(self):
        self.assertEqual(render(MODEL,'0427',912),(RUN/'sample.svg').read_bytes())

    def test_svg_dimensions_labels_and_passive_elements(self):
        doc=ET.fromstring(render(MODEL,'0427',912))
        self.assertEqual(doc.attrib['viewBox'],'0 0 74 20')
        self.assertEqual([g.attrib['data-digit'] for g in doc.findall(T+'g')],list('0427'))
        self.assertTrue(set(x.tag for x in doc.iter())<={T+k for k in ('svg','title','g','rect')})
        for g in doc.findall(T+'g'):
            self.assertTrue(g.findall(T+'rect'))
            self.assertTrue(all(0<=int(r.get('x'))<16 and 0<=int(r.get('y'))<16 for r in g))

    def test_contrast_and_style(self):
        a=synth(MODEL,'00',912)
        self.assertNotEqual(a[0],a[1])
        self.assertEqual(synth(MODEL,'0',912)[0],a[0])
        self.assertNotEqual(synth(MODEL,'0',913)[0],a[0])
        self.assertTrue(all(0<=v<=255 for s in a for v in s))

    def test_example_not_an_exact_archived_binary_tile(self):
        rows,_,_=open_data(ROOT/'data/semeion.data.gz')
        for digit,pixels in zip('0427',synth(MODEL,'0427',912)):
            thresholded=bytes(int(p>=128) for p in pixels)
            self.assertNotIn(thresholded,rows[digit])

    def test_invalid_prompt_and_seed(self):
        for digits,seed in [('',0),('<svg>',0),('１２',0),('0'*33,0),('8',-1)]:
            with self.assertRaises(ValueError):
                render(MODEL,digits,seed)

    def test_reconstruction_evidence(self):
        ev=json.loads((RUN/'evaluation.json').read_bytes())
        self.assertEqual(ev['heldout_records'],314)
        self.assertLess(ev['holdout']['rank6_pixel_mse'],ev['holdout']['mean_pixel_mse'])
        self.assertTrue(ev['heldout_sha256'])
