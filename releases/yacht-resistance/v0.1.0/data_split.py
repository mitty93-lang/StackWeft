"""Deterministic grouped split of licensed Delft data."""
from collections import defaultdict
import hashlib
from pathlib import Path
import random

def dataset(path):
    data=Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest()!="00dfecc0fc01ddd4c90b558a3ac11b246df8ebcfea130724223475a9a67f0ea1":raise ValueError("Unexpected source digest.")
    rows=sorted({tuple(map(float,line.split())) for line in data.decode().splitlines() if line.strip()})
    if any(len(row)!=7 for row in rows):raise ValueError("Invalid Delft record.")
    groups=defaultdict(list)
    for row in rows:groups[row[:5]].append(row)
    keys=sorted(groups)
    random.Random(8537).shuffle(keys)
    fit,valid,test=keys[:-10],keys[-10:-5],keys[-5:]
    return [(k,[r for x in k for r in groups[x]]) for k in (fit,valid,test)]


