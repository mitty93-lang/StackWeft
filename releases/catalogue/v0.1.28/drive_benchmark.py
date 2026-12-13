"""Reproduce measured blocked-holdout quantization using UCI Drive data."""
import argparse
from collections import defaultdict
import hashlib
import io
from pathlib import Path
import struct
import zipfile
from edge_weight import eval_pair, read, wire

ARCHIVE = "fbce04b326362156f007838cec6b12ab462113a467e7cc529f43471065460c77"
MEMBER = "366b8c5c564a5a4d07600db9180d2871f51489104b554f6320781514059f35a9"

def benchmark(archive, source, model, quantized):
    blob=Path(archive).read_bytes()
    if hashlib.sha256(blob).hexdigest()!=ARCHIVE: raise ValueError("wrong UCI archive")
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        text=z.read("Sensorless_drive_diagnosis.txt")
    if hashlib.sha256(text).hexdigest()!=MEMBER: raise ValueError("wrong UCI source bytes")
    cls=defaultdict(list)
    for i,line in enumerate(text.splitlines()):
        vals=list(map(float,line.split()))
        cls[int(vals[-1])].append((i,vals[:-1]))
    seen=set(); test=[]
    for label in sorted(cls):
        rows=cls[label]; a=int(len(rows)*.6); b=int(len(rows)*.8)
        for mode, group in enumerate((rows[:a-64],rows[a+64:b-64],rows[b+64:])):
            for index,features in group:
                k=struct.pack("<48d",*features)
                if k in seen: continue
                seen.add(k)
                if mode==2: test.append((index,features))
    idx=hashlib.sha256(b"".join(struct.pack("<q",i) for i,v in test)).hexdigest()
    source=read(source)
    data=[[(x-m)/s for x,m,s in zip(v,source["mean"],source["scale"])] for _,v in test]
    out=eval_pair(read(model),read(quantized),data,2,.97,.4)
    out.update(source_sha256=MEMBER,holdout_index_sha256=idx)
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive"); p.add_argument("original_weights")
    args=p.parse_args()
    print(wire(benchmark(args.archive,args.original_weights,"drive-affine.json","drive-int8.json")).decode().rstrip())
