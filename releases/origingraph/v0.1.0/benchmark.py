"""Replay seven pinned public receipts and local archives, then controlled lineage corruption."""
import argparse
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

H = Path(__file__).resolve().parent
LEDGER = '86f097b3b6960b31222313ec9d948b618e60919bb3847ddde8760bc5a8be18a2'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("evidence",type=Path)
    a=p.parse_args()
    paths=json.loads((H/'evidence-ledger.json').read_bytes())
    def run(path):
        r=subprocess.run([sys.executable,"-B",str(H/"origingraph.py"),str(H/"evidence-ledger.json"),
             "--anchor-sha256",LEDGER,str(path)], capture_output=True,check=False)
        if r.returncode not in (0,1):
            raise ValueError(r.stderr.decode())
        return json.loads(r.stdout)["summary"]
    ok=run(a.evidence)
    with tempfile.TemporaryDirectory() as t:
        d=Path(t)
        for k,r in paths.items():
            z=k+".zip"
            shutil.copyfile(a.evidence/z,d/z)
            f="paired-cycle-"+r["slot"]+".json"
            parsed=json.loads((a.evidence/f).read_bytes())
            parsed["scheduled_for"]="2026-12-15T16:35:00Z"
            (d/f).write_text(json.dumps(parsed)+"\n")
        mutations=run(d)
    results={"genuine_anonymous_evidence":ok,"relabelled_receipt_controls":mutations,
             "controls_are_not_real_public_receipts":True}
    print(json.dumps(results,sort_keys=True,indent=2))
    return 0 if (ok,mutations)==({"examined":7,"checksum_baseline_accepted":7,"anchored_lineage_accepted":7},
                                {"examined":7,"checksum_baseline_accepted":7,"anchored_lineage_accepted":0}) else 1

if __name__=="__main__":
    sys.exit(main())
