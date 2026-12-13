import json
from pathlib import Path
import subprocess
import sys
import unittest
from stackweft import validate

P=Path(__file__).resolve().parent

class CatalogueQualification(unittest.TestCase):
    def test_exact_source_additions(self):
        document=validate(json.loads((P/'catalogue-v0.1.28.json').read_text()))
        fresh=json.loads((P/'cross-domain-round19.json').read_text())
        by={c['id']:c for c in document['categories']}
        self.assertEqual(document['offerings'][-30:],fresh)
        self.assertEqual(len(document['offerings']),646)
        self.assertEqual(len({r['source_url'].lower().rstrip('/') for r in document['offerings']}),646)
        self.assertEqual([r['id'] for r in fresh],[f'SWO-{i:04}' for i in range(617,647)])
        self.assertEqual(len({by[r['category_ids'][0]]['domain'] for r in fresh}),30)
        self.assertEqual({by[r['category_ids'][0]]['type'] for r in fresh},{'product','service','resource','tool'})

    def test_cli_query(self):
        cmd=[sys.executable,str(P/'stackweft.py'),'--category','SW-09-02','--offerings','--format','json']
        text=subprocess.check_output(cmd,text=True)
        json.loads(text)
        self.assertIn('GPTQModel quantization library',text)

    def test_ledger_conserves_universe(self):
        document=json.loads((P/'catalogue-v0.1.28.json').read_text())
        ledger=json.loads((P/'implementation-coverage.json').read_text())
        complete=set(ledger['qualified_increment_evidence'])
        missing=set(ledger['without_verified_first_party_increment'])
        self.assertFalse(complete & missing)
        self.assertEqual(complete|missing,{x['id'] for x in document['categories']})
        self.assertEqual(ledger['complete_taxonomy_ids'],[])
