"""Reconstruct release demo pins and real withheld numerical batches offline."""
import argparse
from pathlib import Path
import shutil
from localbatch import CREDIT,FORMATS,digest,enc,wv,sp

def write(dir,path,data):
    (dir/path).write_bytes(data)
def pin_pack(path,fmt,source):
    docs={}
    for f in FORMATS[fmt]:
        b=(path/f).read_bytes()
        docs[f]={"bytes":len(b),"sha256":digest(b)}
    manifest=enc({"schema":"stackweft.localbatch.manifest.v1","adapter":fmt,"provenance_sha256":source,"files":docs})
    write(path,"registry-manifest.json",manifest)
    return digest(manifest)

def build(w,z,bundle,out):
    if out.exists():raise ValueError("new output directory required")
    out.mkdir();models=out/"models";models.mkdir()
    old=bundle/"weightvault-published"; sparse=bundle/"sparseloom-published"
    wr_pin,member,raw=wv.rows(w)
    sr_pin=digest(z.read_bytes()); fit,dev,hold,amb=sp.split(sp.benchmark_rows(z))
    we=wv.load(old/"evaluation.json");se=wv.load(sparse/"evaluation.json")
    if wr_pin!=we["source_sha256"] or member!=we["member_sha256"] or sr_pin!=se["sha256_source"] or sp.sha(sp.enc(hold))!=se["heldout_sha256"]:
        raise ValueError("published holdouts are not reproduced")
    whold=[r for r in raw if r[0].date().isoformat()>=we["holdout_from"]]
    wd=wv.h(wv.enc([(t.isoformat(),k,d,q,v) for t,k,d,q,v in whold]).encode())
    if wd!=we["holdout_sha256"] or len(whold)!=we["heldout"]:raise ValueError("published WeightVault holdout did not replay")
    pins={}
    for name,b,fmt,src in [("weightvault",old,"weightvault-f64-v1",wr_pin),("sparseloom",sparse,"sparseloom-json-v1",sr_pin)]:
        dest=models/f"{name}-published";dest.mkdir()
        for f in FORMATS[fmt]:shutil.copyfile(b/f,dest/f)
        pins[f"{name}-published"]=pin_pack(dest,fmt,src)
        alt=models/f"{name}-comparison";shutil.copytree(dest,alt)
        if name=="weightvault":
            # Same native checkpoint coefficients, using the source experiment's distinct type-based baseline.
            for f in ("weights.json","schema.json"):
                v=wv.load(alt/f);v["mode"]="type";write(alt,f,wv.enc(v).encode())
            v=we|{"selected":"type","purpose":"existing candidate mode, rollback comparator only, not recommended"}
            write(alt,"evaluation.json",wv.enc(v).encode())
            original=wv.load(alt/"manifest.json")
            original["files"]={k:{"bytes":len((alt/k).read_bytes()),"sha256":digest((alt/k).read_bytes())} for k in original["files"]}
            write(alt,"manifest.json",wv.enc(original).encode())
        else:
            # Existing pre-specified Bernoulli model family, using the published identical training fold.
            model=sp.fit(856,fit,"bernoulli",sp.sha(sp.enc(fit)))
            write(alt,"weights.json",sp.enc(model))
            v=se|{"selected":"bernoulli","heldout_correct":sp.measure(model,hold),"purpose":"existing candidate algorithm, rollback comparator only, not recommended"}
            write(alt,"evaluation.json",sp.enc(v))
        pins[f"{name}-comparison"]=pin_pack(alt,fmt,src)
    write(out,"pins.json",enc(pins))
    write(out,"sparseloom-batch.json",enc({"rows":[x for _,x in hold]}))
    # Preserve only carrier features, not raw social records or target values, as in the prior release.
    for i in range(0,len(whold),1000):
        write(out,f"weightvault-batch-{i//1000+1}.json",enc({"rows":[{"type":k,"hour":h,"weekend":bool(q)} for _,k,h,q,_ in whold[i:i+1000]]}))
    write(out,"DATA-EVIDENCE.json",enc({"attribution":CREDIT,"cnae9":{"source_sha256":sr_pin,"holdout_sha256":se["heldout_sha256"],"rows":len(hold)},
          "weightvault":{"source_sha256":wr_pin,"holdout_sha256":wd,"rows":len(whold),"member_sha256":member}}))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("weightvault_archive",type=Path);p.add_argument("sparseloom_archive",type=Path)
    p.add_argument("original_packages",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    build(a.weightvault_archive,a.sparseloom_archive,a.original_packages,a.out)

if __name__=="__main__":main()
