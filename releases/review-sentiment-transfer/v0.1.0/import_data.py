# MIT | Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
import hashlib
import sys
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile
from inference import DOMAINS,canonical,normalize

SOURCE="afc26626d710899948693e1a61405dce197f57ffa719fa1130d346b4cc095343"

def convert(src,out):
    if hashlib.sha256(src.read_bytes()).hexdigest()!=SOURCE: raise ValueError("unexpected source revision")
    grouped=defaultdict(set);counts=defaultdict(int)
    with ZipFile(src) as z:
        for domain,filename in zip(DOMAINS,("amazon_cells","imdb","yelp")):
            raw=z.read("sentiment labelled sentences/"+filename+"_labelled.txt")
            for line in raw.decode("cp1252" if domain=="yelp" else "utf-8-sig").split("\n"):
                if not line.strip():continue
                text,lab=line.rsplit("\t",1);lab=int(lab);counts[domain]+=1
                text=normalize(text)
                if lab not in (0,1):raise ValueError("unexpected label")
                if text:grouped[text].add((domain,lab))
    unique=defaultdict(list)
    for x,tags in sorted(grouped.items()):
        if len(tags)!=1:continue
        (domain,lab),=tags
        unique[domain].append(f"{lab}\t{x}\n")
    for domain in DOMAINS:(out/(domain+".tsv")).write_text("".join(unique[domain]),encoding="utf-8",newline="\n")
    print(canonical({"received":dict(counts),"retained":{k:len(v) for k,v in unique.items()}}))

if __name__=="__main__":convert(Path(sys.argv[1]),Path(sys.argv[2]))
