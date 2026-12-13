"""GarmentCue: local tagging for normalized fashion product images."""
import argparse,csv,io,json,math,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps,UnidentifiedImageError
ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
S="stackweft.garmentcue.ridge.v1"
NAMES=["T-shirt/top","trouser","pullover","dress","coat","sandal","shirt","sneaker","bag","ankle boot"]
W=294
def read(path,limit):
    with Path(path).open("rb") as f: body=f.read(limit+1)
    if len(body)>limit:raise ValueError("input size exceeds limit")
    return body
def pixels(blob,background):
    if background not in ("dark","light"):raise ValueError("choose dark or light background")
    with Image.open(io.BytesIO(blob)) as img:
        if img.format not in ("PNG","JPEG","PPM") or min(img.size)<4 or max(img.size)>4096:
            raise ValueError("expected PNG, JPEG or PGM between 4 and 4096 pixels per side")
        if getattr(img,"n_frames",1)!=1:raise ValueError("one image per file")
        if img.mode not in ("L","RGB"):raise ValueError("expected grayscale or RGB without transparency")
        im=ImageOps.exif_transpose(img).convert("L")
        if background=="light": im=ImageOps.invert(im)
        im=ImageOps.contain(im,(28,28),Image.Resampling.BILINEAR)
        out=Image.new("L",(28,28),0)
        out.paste(im,((28-im.width)//2,(28-im.height)//2))
        return np.asarray(out,dtype=np.uint8)
def features(x):
    x=np.asarray(x,dtype=np.float64)/255
    if x.ndim!=3 or x.shape[1:]!=(28,28):raise ValueError("unrecognized image dimensions")
    mean=x.reshape(-1,14,2,14,2).mean(axis=(2,4)).reshape(-1,196)
    dy=np.diff(x,axis=1,prepend=x[:,:1,:])
    dx=np.diff(x,axis=2,prepend=x[:,:,:1])
    def pool(d):return np.abs(d).reshape(-1,7,4,7,4).mean(axis=(2,4)).reshape(-1,49)
    return np.column_stack([mean,pool(dy),pool(dx)])
def num(value,shape):
    arr=np.asarray(value)
    if arr.shape!=shape or arr.dtype.kind not in "ifu" or not np.isfinite(arr).all():raise ValueError("invalid model matrix")
    return arr.astype(float)
def weights(w):
    if not isinstance(w,dict) or set(w)!={"schema","attribution","classes","means","scales","coef","bias"} or w["schema"]!=S or w["attribution"]!=ATTR or w["classes"]!=NAMES:
        raise ValueError("invalid model schema")
    s=num(w["scales"],(W,))
    if np.any(s<=0):raise ValueError("invalid model scaling")
    return num(w["means"],(W,)),s,num(w["coef"],(W,10)),num(w["bias"],(10,))
def prediction(state,images):
    mu,sd,w,b=state
    y=((features(images)-mu)/sd)@w+b
    if not np.isfinite(y).all():raise ValueError("invalid score")
    indexes=np.argsort(-y,axis=1,kind="stable")
    return [{"label":NAMES[t[0]],"runner_up":NAMES[t[1]],"margin":round(float(v[t[0]]-v[t[1]]),6)}
            for t,v in zip(indexes,y)]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("images",nargs="+");p.add_argument("--background",choices=["dark","light"],default="dark")
    p.add_argument("--format",choices=["json","csv"],default="json")
    p.add_argument("--review-margin",type=float,default=.1)
    p.add_argument("--weights",default=Path(__file__).parent/"verified-run/weights.json")
    a=p.parse_args()
    try:
        if not 1<=len(a.images)<=64:raise ValueError("supply one to 64 images")
        if not math.isfinite(a.review_margin) or not 0<=a.review_margin<=10:raise ValueError("review margin out of range")
        w=weights(json.loads(read(a.weights,256000)))
        raw=np.stack([pixels(read(name,8*1024*1024),a.background) for name in a.images])
        result=[dict(index=i,review=r["margin"]<a.review_margin,**r) for i,r in enumerate(prediction(w,raw))]
        if a.format=="json":print(json.dumps({"model":"garmentcue-v0.1.0","results":result},sort_keys=True))
        else:
            writer=csv.DictWriter(sys.stdout,fieldnames=["index","label","runner_up","margin","review"],lineterminator="\n")
            writer.writeheader();writer.writerows(result)
    except (OSError,ValueError,TypeError,OverflowError,Image.DecompressionBombError) as exc:
        print("garmentcue: "+(str(exc) or type(exc).__name__),file=sys.stderr);return 1
    return 0
if __name__=="__main__":sys.exit(main())
