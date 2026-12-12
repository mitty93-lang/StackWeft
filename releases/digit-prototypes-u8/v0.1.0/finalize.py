# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Encode the validation-selected model and score the frozen UCI holdout."""
import argparse,base64,gzip,json
from pathlib import Path
import numpy as np
import pipeline
from inference import ATTR,evaluate,unpack,predict


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("data",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();tr,va,te,clean=pipeline.partitions(a.data)
    models={k:pipeline.clusters(tr,k) for k in (1,2,4,8)}
    measurements={k:pipeline.report(m,va) for k,m in models.items()}
    k=min(measurements,key=lambda k:(-measurements[k]["correct"],k))
    selected=models[k]
    raw=np.rint(np.asarray(selected["vectors"])*255).astype(np.uint8)
    packed={"schema":"stackweft.digits-u8.v1","attribution":ATTR,"model_id":"digit-prototypes-u8-v0.1.0","encoding":"u8-pixels-64",
            "prototype_count_per_class":k,"labels":selected["labels"],"prototypes_base64":base64.b64encode(raw.tobytes()).decode()}
    prep=unpack(packed)
    compact_val=sum(predict(prep,x)==y for x,y in va.items())
    if compact_val!=measurements[k]["correct"]:raise ValueError("8-bit model changed the selected validation score")
    if len(te)!=1797 or clean["test_duplicates_removed"] or clean["cross_split_duplicates_removed_from_test"]:
        raise ValueError("offline public packet must match the cleaned holdout exactly")
    a.output.mkdir()
    packet=a.output/"held-out-data.b64"
    packet.write_bytes(base64.b64encode(gzip.compress((a.data/"optdigits.tes").read_bytes(),mtime=0))+b"\n")
    held=evaluate(packed,packet)
    baseline=pipeline.report(models[1],te)
    report={"attribution":ATTR,"data_doi":pipeline.DOI,"data_sha256":pipeline.DATASETS,"cleaning":clean,
      "validation_seed":811,"splits":{k:{"rows":len(r),"sha256":pipeline.fingerprint(r)} for k,r in (("train",tr),("validation",va),("test",te))},
      "validation":measurements,"selected_k":k,"compact_validation_correct":compact_val,"test":held,"baseline_test":baseline,
      "optimization":{"uncompressed_prototype_bytes":len(selected["vectors"])*64*8,"compact_prototype_bytes":int(raw.nbytes),"quantization":"round to uint8 after scaling to 0..255"},
      "selection":"highest validation correct, ties choose fewer prototypes; compact model selected only when validation count matches",
      "runtime":{"numpy_training":np.__version__,"inference":"Python standard library"}}
    for n,d in (("weights.json",packed),("evaluation.json",report)):
        (a.output/n).write_text(json.dumps(d,sort_keys=True,indent=2)+"\n")
    print(json.dumps({k:report[k] for k in ("selected_k","compact_validation_correct","test","baseline_test","optimization")},sort_keys=True))

if __name__=="__main__":main()
