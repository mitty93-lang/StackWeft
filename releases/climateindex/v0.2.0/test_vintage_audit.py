import csv
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

R=Path(__file__).resolve().parent
BIN=R/"climateindex.py"
REPORT=R/"evidence/vintage-audit.json"

def cli(*args):
    return subprocess.run([sys.executable,"-I","-B",str(BIN),*map(str,args)],cwd=R,capture_output=True)

def csv_exact(path):
    lines=path.read_text(encoding="utf-8-sig").splitlines()
    header=next(i for i,x in enumerate(lines) if x.startswith("Date,Value"))
    return {r["Date"]:Decimal(r["Value"]) for r in csv.DictReader(lines[header:])}

class VintageAudit(unittest.TestCase):
    def test_cli_matches_checked_in_report_and_receipt(self):
        r=cli("vintage-audit")
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(r.stdout,REPORT.read_bytes())
        verify=cli("vintage-verify",REPORT)
        self.assertEqual(verify.returncode,0,verify.stderr)
        v=json.loads(verify.stdout)
        self.assertEqual(v["receipt_sha256"],hashlib.sha256(r.stdout).hexdigest())
        self.assertEqual((v["overlap_months"],v["later_months"]),(1560,12))
        self.assertFalse(v["refit_performed"] or v["default_changed"])

    def test_independent_exact_decimal_data_and_all_six_methods(self):
        old=csv_exact(R/"data/noaa-conus.csv")
        new=csv_exact(R/"data/noaa-conus-2025-extension.csv")
        later=csv_exact(R/"data/noaa-conus-2025-separate.csv")
        self.assertEqual({k:new[k] for k in old},old)
        self.assertEqual({k:new[k] for k in new.keys()-old.keys()},later)
        w=json.loads((R/"verified-run/weights.json").read_text(),parse_float=Decimal)
        audit=json.loads(REPORT.read_bytes(),parse_float=Decimal)
        self.assertEqual(len(audit["later"]["rows"]),12)
        self.assertEqual(audit["overlap"],{"months":1560,"recorded_values_changed":0,"changes":[]})
        for name,co in w["coefficients"].items():
            errors=[]
            for (k,v),record in zip(sorted(later.items()),audit["later"]["rows"],strict=True):
                intercept,slope=co[int(k[4:])-1]
                predicted=(intercept+slope*Decimal(int(k[:4])-w["fit_end"])).quantize(Decimal("0.00000001"))
                self.assertEqual(record["month"],k[:4]+"-"+k[4:])
                self.assertEqual(record["observed_f"],v)
                self.assertLessEqual(abs(record["reference_f"][name]-predicted),Decimal("0.00000001"))
                errors.append(abs(predicted-v))
            self.assertLessEqual(abs(audit["later"]["metrics"]["mae_f"][name]-sum(errors)/12),Decimal("0.00000001"))
        self.assertEqual(w["default"],"pooled")
        self.assertGreater(audit["later"]["pooled_minus_linear40_mae_f"],0)

    def test_2025_stays_opt_in_and_new_files_do_not_refit(self):
        r=cli("slice","2025-01","2025-12","--data",R/"data/noaa-conus-2025-extension.csv","--reference")
        self.assertEqual(r.returncode,2)
        with tempfile.TemporaryDirectory() as d:
            r=cli("train",R/"data/noaa-conus-2025-extension.csv",Path(d)/"never-train")
            self.assertEqual(r.returncode,2)
            self.assertFalse((Path(d)/"never-train").exists())

    def test_new_but_modified_vintage_and_tampered_receipt_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"edited.csv"
            old=(R/"data/noaa-conus-2025-extension.csv").read_bytes()
            p.write_bytes(old.replace(b"202501,29.14",b"202501,29.15"))
            self.assertNotEqual(old,p.read_bytes())
            self.assertEqual(cli("vintage-audit","--extended",p).returncode,2)
            self.assertEqual(cli("vintage-audit","--separate",p).returncode,2)
            q=Path(d)/"forged.json"; obj=json.loads(REPORT.read_bytes());obj["frozen"]["selected_method"]="linear40"
            q.write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n")
            self.assertEqual(cli("vintage-verify",q).returncode,2)

    def test_frozen_weights_remain_pinned_even_when_schema_is_valid(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"different_weights.json"
            obj=json.loads((R/"verified-run/weights.json").read_bytes())
            obj["coefficients"]["linear40"][0][0] += .01
            p.write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n")
            self.assertEqual(cli("vintage-audit","--frozen-weights",p).returncode,2)

if __name__=="__main__":unittest.main()
