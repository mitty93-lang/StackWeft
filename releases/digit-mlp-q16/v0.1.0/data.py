# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
import csv,hashlib,json,random
import numpy as np

CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
DATASETS={"optdigits.tra":"e1b683cc211604fe8fd8c4417e6a69f31380e0c61d4af22e93cc21e9257ffedd",
          "optdigits.tes":"6ebb3d2fee246a4e99363262ddf8a00a3c41bee6014c373ed9d9216ba7f651b8"}
DOI="https://doi.org/10.24432/C50P49"


def parse(data):
    rows={};duplicates=0
    for n,row in enumerate(csv.reader(data.decode("ascii").splitlines()),1):
        if len(row)!=65:raise ValueError(f"invalid input row {n}")
        vals=list(map(int,row));x,y=tuple(vals[:-1]),vals[-1]
        if not 0<=y<=9 or min(x)<0 or max(x)>16:raise ValueError(f"out-of-range value on row {n}")
        if x in rows:
            if rows[x]!=y:raise ValueError("conflicting labels for identical inputs")
            duplicates+=1
        rows[x]=y
    return rows,duplicates


def read_source(path, expected):
    with path.open("rb") as f:
        data=f.read(1048577)
    if len(data)>1048576:raise ValueError("dataset exceeds 1 MiB")
    if hashlib.sha256(data).hexdigest()!=expected:raise ValueError("dataset hash mismatch")
    return parse(data)


def partitions(root):
    tr,duplicates_train=read_source(root/"optdigits.tra",DATASETS["optdigits.tra"])
    te,duplicates_test=read_source(root/"optdigits.tes",DATASETS["optdigits.tes"])
    overlap=len(tr.keys() & te.keys())
    te={x:y for x,y in te.items() if x not in tr}
    rng=random.Random(811);a,v={},{}
    for y in range(10):
        group=sorted(x for x,c in tr.items() if c==y)
        rng.shuffle(group);k=len(group)//5
        for x in group[:k]:v[x]=y
        for x in group[k:]:a[x]=y
    assert not (a.keys()&v.keys() or a.keys()&te.keys() or v.keys()&te.keys())
    return a,v,te,{"training_duplicates_removed":duplicates_train,"test_duplicates_removed":duplicates_test,"cross_split_duplicates_removed_from_test":overlap}


def arrays(rows):
    return np.asarray(list(rows.keys()),dtype=np.float64)/16,np.asarray(list(rows.values()),dtype=np.int64)


def fingerprint(rows):
    return hashlib.sha256(json.dumps(sorted(rows.items()),separators=(",",":")).encode()).hexdigest()


