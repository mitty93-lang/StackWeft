"""CanopyTrace, original implementation by Synthicsoft Labs LLC."""
import argparse
import json
import math
from pathlib import Path

FIELDS = ("elevation", "aspect", "slope", "horizontal_to_water", "vertical_to_water",
          "horizontal_to_road", "hillshade_9am", "hillshade_noon", "hillshade_3pm", "horizontal_to_fire")
BOUNDS = ((0,10000),(0,360),(0,90),(0,100000),(-10000,10000),(0,100000),
          (0,255),(0,255),(0,255),(0,100000))
CLASSES = ("Spruce/Fir","Lodgepole Pine","Ponderosa Pine","Cottonwood/Willow","Aspen","Douglas-fir","Krummholz")


def read(path, maximum=5_000_000):
    with Path(path).open("rb") as f:
        raw=f.read(maximum+1)
    if len(raw)>maximum:
        raise ValueError("JSON exceeds size limit.")
    def unique(pairs):
        obj={}
        for k,v in pairs:
            if k in obj:
                raise ValueError("Duplicate JSON key.")
            obj[k]=v
        return obj
    return json.loads(raw,object_pairs_hook=unique)


def validate(w):
    if w["schema"]!="stackweft.cover-tree.v1" or tuple(w["inputs"])!=FIELDS or tuple(w["classes"])!=CLASSES:
        raise ValueError("Invalid model metadata.")
    nodes=w["nodes"]
    if not isinstance(nodes,list) or not 1<=len(nodes)<=8191:
        raise ValueError("Invalid tree size.")
    children=set()
    for i,node in enumerate(nodes):
        if not isinstance(node,list) or len(node) not in (1,4):
            raise ValueError("Invalid tree node.")
        if len(node)==1:
            if type(node[0]) is not int or not 1<=node[0]<=7:
                raise ValueError("Invalid tree label.")
        else:
            f,t,l,r=node
            if (type(f) is not int or not 0<=f<len(FIELDS) or type(t) not in (int,float) or
                    not math.isfinite(t) or any(type(j) is not int or not i<j<len(nodes) for j in (l,r))
                    or l==r or l in children or r in children):
                raise ValueError("Invalid tree branch.")
            children.update((l,r))
    if len(children)!=len(nodes)-1:
        raise ValueError("Tree contains unreachable nodes.")
    return nodes


def predict(nodes, features):
    if not isinstance(features,dict) or set(features)!=set(FIELDS):
        raise ValueError("Provide exactly the documented ten features.")
    for key,(low,high) in zip(FIELDS,BOUNDS):
        x=features[key]
        if not (type(x) in (float,int) and low<=x<=high):
            raise ValueError(f"Invalid value for {key}; range {low} to {high}.")
    at=0
    values=[features[f] for f in FIELDS]
    while len(nodes[at])==4:
        feat,threshold,left,right=nodes[at]
        at=left if values[feat]<=threshold else right
    label=nodes[at][0]
    return {"class_id":label,"cover_type":CLASSES[label-1]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("--weights",type=Path,default=Path(__file__).parent/"verified-run/weights.json")
    arg=parser.parse_args()
    try:
        x=read(arg.input); nodes=validate(read(arg.weights))
        if isinstance(x,list):
            if not 1<=len(x)<=10000:
                raise ValueError("Provide 1–10000 rows.")
            result=[predict(nodes,v) for v in x]
        else:
            result=predict(nodes,x)
        print(json.dumps(result,ensure_ascii=True))
    except (IOError,ValueError,KeyError,TypeError) as e:
        parser.exit(2,f"canopytrace: {e}\n")


if __name__=="__main__":
    main()
