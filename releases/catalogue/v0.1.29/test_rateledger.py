import copy
import json
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path
import rateledger as r

P=Path(__file__).resolve().parent

class RateLedgerQualification(unittest.TestCase):
    def setUp(self):
        self.deck=json.loads((P/"rates.json").read_text())
        self.usage=json.loads((P/"usage.json").read_text())

    def test_measured_accounting(self):
        actual=r.settle(self.deck,self.usage,{})
        self.assertEqual(actual["distinct_events"],6)
        rows={x["group"]:x for x in actual["usage_by_group_and_sku"]}
        self.assertEqual(rows["warmed"]["measured_units"],"8.8892")
        self.assertEqual(rows["warmed"]["billed_units"],"9.2")
        self.assertEqual(rows["warmed"]["estimated_charge"],"0.0002208")
        self.assertEqual(rows["cold"]["billed_units"],"13")
        self.assertEqual(rows["cold"]["estimated_charge"],"0.000312")

    def test_actual_cli_pass_and_fail(self):
        cmd=[sys.executable,str(P/"rateledger.py"),str(P/"rates.json"),str(P/"usage.json")]
        for budget,code in [("0.0002208",0),("0.00022079",2)]:
            got=subprocess.run(cmd+["--budget","warmed","USD",budget],capture_output=True,text=True,check=False)
            self.assertEqual(got.returncode,code,got.stderr)
            result=json.loads(got.stdout)
            self.assertEqual(result["passed"],code==0)
            self.assertEqual(len(result["rates_sha256"]),64)

    def test_identical_replay_and_conflict(self):
        event=copy.deepcopy(self.usage["events"][0])
        self.usage["events"].append(event)
        d=r.settle(self.deck,self.usage,{})
        self.assertEqual(d["distinct_events"],6)
        self.assertEqual(d["identical_replays"],1)
        event["group"]="other"
        with self.assertRaisesRegex(ValueError,"conflicting duplicate"):r.settle(self.deck,self.usage,{})

    def test_unknown_tariff_and_unit(self):
        event=self.usage["events"][0]
        event["unit"]="input_token"
        with self.assertRaisesRegex(ValueError,"unit mismatch"):r.settle(self.deck,self.usage,{})
        event["sku"]="unrated"
        with self.assertRaisesRegex(ValueError,"unknown tariff"):r.settle(self.deck,self.usage,{})

    def test_no_float_nan_exponent_or_ambiguous_prices(self):
        for value in [float("nan"),"NaN","1e-6","-0.1",0.1," 0.1"]:
            self.deck["rates"][0]["unit_price"]=value
            with self.assertRaisesRegex(ValueError,"invalid decimal"):r.settle(self.deck,self.usage,{})

    def test_rates_are_versioned_and_only_https_sources(self):
        self.deck["rates"].append(copy.deepcopy(self.deck["rates"][0]))
        with self.assertRaisesRegex(ValueError,"duplicate SKU"):r.settle(self.deck,self.usage,{})
        self.deck["rates"].pop()
        self.deck["rates"][0]["source"]="file:///etc/passwd"
        with self.assertRaisesRegex(ValueError,"expected HTTPS"):r.settle(self.deck,self.usage,{})

    def test_missing_budget_currency_never_nets(self):
        with self.assertRaisesRegex(ValueError,"unknown group and currency"):
            r.settle(self.deck,self.usage,{("warmed","JPY"):Decimal(1)})

    def test_duplicate_json_member(self):
        with self.assertRaisesRegex(ValueError,"duplicate JSON"):
            json.loads('{"schema":"1","schema":"2"}',object_pairs_hook=r.one_key)
