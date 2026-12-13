"""DigitCaption: offline small-vocabulary speech recognition from actual WAV audio."""
import argparse, csv, io, json, math, sys, wave
from pathlib import Path
import numpy as np
ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.digitcaption.logistic.v1"
WIDTH=48
RATE=8000
CLASSES=list(range(10))
MAX_AUDIO=160000
MAX_BATCH=32

def read_limit(path,maxlen):
    with Path(path).open("rb") as stream:
        b=stream.read(maxlen+1)
    if len(b)>maxlen: raise ValueError("input too large")
    return b

def wav(blob):
    if len(blob)>MAX_AUDIO: raise ValueError("WAV too large")
    with wave.open(io.BytesIO(blob),"rb") as w:
        if (w.getframerate(),w.getnchannels(),w.getsampwidth(),w.getcomptype())!=(RATE,1,2,"NONE"):
            raise ValueError("expected 8 kHz mono 16-bit PCM WAV")
        n=w.getnframes()
        if not 100<=n<=24000: raise ValueError("audio must be at most 3 seconds and contain speech")
        data=w.readframes(n)
        if len(data)!=2*n: raise ValueError("truncated PCM data")
    a=np.frombuffer(data,dtype="<i2").astype(float)/32768
    if np.max(np.abs(a))<.002: raise ValueError("no usable speech signal")
    return a

def mel(f):return 2595*np.log10(1+f/700)

def extractor():
    freqs=mel(np.fft.rfftfreq(256,1/RATE))
    edges=np.linspace(mel(40),mel(3900),26)
    filt=np.zeros((24,len(freqs)))
    for j in range(24):
        x,y,z=edges[j:j+3]
        filt[j]=np.maximum(0,np.minimum((freqs-x)/(y-x),(z-freqs)/(z-y)))
    dct=np.cos((np.arange(1,13)[:,None]*np.pi/24)*(np.arange(24)+.5)[None,:])
    return filt,dct
FILTER,DCT=extractor()

def features(blob):
    x=wav(blob)
    # Remove quiet leading/trailing frames using relative peak energy, not alignment labels.
    p=np.abs(x).max()
    ii=np.flatnonzero(np.abs(x)>=max(.002,p*.07))
    if not len(ii): raise ValueError("no usable speech signal")
    x=x[max(0,int(ii[0])-48):min(len(x),int(ii[-1])+49)]
    x=np.pad(x,(0,max(0,360-len(x))))
    x=np.r_[x[0],x[1:]-.96*x[:-1]]
    frames=np.lib.stride_tricks.sliding_window_view(x,200)[::80] * np.hamming(200)
    pwr=np.abs(np.fft.rfft(frames,n=256))**2
    cep=np.log(np.maximum(pwr@FILTER.T,1e-9))@DCT.T
    thirds=np.array_split(cep,3)
    return np.concatenate([*(a.mean(axis=0) for a in thirds),cep.std(axis=0)])

def numeric(obj,shape):
    a=np.asarray(obj)
    if a.shape!=shape or a.dtype.kind not in "fiu" or not np.isfinite(a).all(): raise ValueError("invalid numerical weights")
    return a.astype(float)

def parse_weights(w):
    if not isinstance(w,dict) or set(w)!={"schema","attribution","class_ids","mean","scales","coef","bias"}:
        raise ValueError("unexpected model schema fields")
    if w["schema"]!=SCHEMA or w["attribution"]!=ATTR or w["class_ids"]!=CLASSES: raise ValueError("unexpected weights schema")
    m=numeric(w["mean"],(WIDTH,)); sd=numeric(w["scales"],(WIDTH,))
    if np.any(sd<=0): raise ValueError("nonpositive scales")
    return m,sd,numeric(w["coef"],(10,WIDTH)),numeric(w["bias"],(10,))

def predict(w,features_in):
    m,s,c,b=w
    scores=((features_in-m)/s)@c.T+b
    if not np.isfinite(scores).all(): raise ValueError("nonfinite inference score")
    top,marg=np.argsort(scores,kind="stable")[-2:]
    return {"text":str(int(marg)),"score_margin":round(float(scores[marg]-scores[top]),6)}

def actual(weights,inputs):
    if not 1<=len(inputs)<=MAX_BATCH: raise ValueError("supply one to 32 WAV files")
    return {"model":"digitcaption-v0.1.0","results":[{"index":i,**predict(weights,features(read_limit(p,MAX_AUDIO)))} for i,p in enumerate(inputs)]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("wav",nargs="+")
    p.add_argument("--weights",type=Path,default=Path(__file__).parent/"verified-run/weights.json")
    p.add_argument("--format",choices=("json","csv"),default="json")
    p.add_argument("--review-margin",type=float,default=.5,help="flag lower score gaps for manual review; not a probability")
    a=p.parse_args()
    try:
        if not math.isfinite(a.review_margin) or not 0<=a.review_margin<=50:
            raise ValueError("review margin must be between 0 and 50")
        w=parse_weights(json.loads(read_limit(a.weights,128000)))
        output=actual(w,a.wav)
        for row in output["results"]:row["review"]=row["score_margin"]<a.review_margin
        if a.format=="json":print(json.dumps(output,sort_keys=True,allow_nan=False))
        else:
            history=csv.DictWriter(sys.stdout,fieldnames=["index","text","score_margin","review"],lineterminator="\n")
            history.writeheader();history.writerows(output["results"])
        return 0
    except (OSError,ValueError,wave.Error,EOFError,TypeError,OverflowError) as e:
        print(f"digitcaption: {str(e) or type(e).__name__}",file=sys.stderr)
        return 1

if __name__=="__main__": sys.exit(main())
