# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Fetch and validate the pinned, openly licensed UCI source files."""
import argparse,hashlib
from pathlib import Path
from urllib.request import urlopen

ASSETS={"optdigits.tra":"e1b683cc211604fe8fd8c4417e6a69f31380e0c61d4af22e93cc21e9257ffedd",
        "optdigits.tes":"6ebb3d2fee246a4e99363262ddf8a00a3c41bee6014c373ed9d9216ba7f651b8"}
BASE="https://archive.ics.uci.edu/ml/machine-learning-databases/optdigits/"

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);a=p.parse_args()
    a.output.mkdir(exist_ok=True)
    for name,wanted in ASSETS.items():
        path=a.output/name
        if path.exists():
            if hashlib.sha256(path.read_bytes()).hexdigest()!=wanted:raise ValueError("existing data has wrong digest: "+name)
            continue
        with urlopen(BASE+name,timeout=20) as r:
            if not r.geturl().startswith(BASE):raise ValueError("unexpected source redirect")
            data=r.read(1500001)
        if len(data)>1500000 or hashlib.sha256(data).hexdigest()!=wanted:raise ValueError("upstream data digest mismatch: "+name)
        with path.open("xb") as f:f.write(data)
        print(name,wanted)

if __name__=="__main__":main()
