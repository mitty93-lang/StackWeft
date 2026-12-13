"""MeterBend: offline anomaly review for real CPU utilization time series."""
import argparse,csv,datetime as dt,io,json,math,statistics,sys
from pathlib import Path
ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.meterbend.logistic.v1"
WIDTH=7
LOOKBACK=12
DATE="%Y-%m-%d %H:%M:%S"
MAX_FILE=8_000_000
COLS=("timestamp","value","score","review")
CALIBRATION=96
MIN_CALIBRATION=24
HOLD_OFF=5
def load_file(path,limit):
    with Path(path).open("rb") as f:b=f.read(limit+1)
    if len(b)>limit:raise ValueError("input too large")
    return b
def parse(text):
    rows=csv.reader(io.StringIO(text, newline=""),strict=True)
    if next(rows,None)!=["timestamp","value"]:raise ValueError("expected timestamp,value CSV header")
    result=[];last=None
    for row in rows:
        if len(row)!=2:raise ValueError("expected two columns")
        s,x=row
        t=dt.datetime.strptime(s,DATE)
        if t.strftime(DATE)!=s or (last is not None and t<=last):raise ValueError("timestamps must be canonical, unique and increasing")
        x=float(x)
        if not math.isfinite(x) or not 0<=x<=100:raise ValueError("CPU values must be finite percentages, 0 to 100")
        result.append((t,x))
        if len(result)>100000:raise ValueError("too many rows")
        last=t
    if len(result)<=LOOKBACK:raise ValueError("at least 13 readings required")
    return result
def vectors(rows):
    prior=[];last=None
    for t,value in rows:
        if last is not None and (t-last).total_seconds()>900:prior=[]
        if len(prior)==LOOKBACK:
            center=statistics.fmean(prior)
            level=statistics.median(prior)
            mad=statistics.median(abs(x-level) for x in prior)
            width=max(prior)-min(prior)+1
            f=(abs(value-level)/(mad+1),abs(value-center)/width,(value-center)/width,
               statistics.fmean(abs(a-b) for a,b in zip(prior,prior[1:]))/width,
               abs(prior[-1]-prior[0])/width,(value-prior[-1])/width,abs(value-prior[-1])/(mad+1))
            yield (t,value,f)
        prior.append(value);prior=prior[-LOOKBACK:];last=t
def load_weights(w):
    fields={"schema","attribution","means","scales","coef","bias","threshold"}
    if not isinstance(w,dict) or set(w)!=fields or w["schema"]!=SCHEMA or w["attribution"]!=ATTR:
        raise ValueError("wrong weights schema")
    for k in ("means","scales","coef"):
        if not isinstance(w[k],list) or len(w[k])!=WIDTH or not all(type(x) in (float,int) and math.isfinite(x) for x in w[k]):
            raise ValueError("invalid weight dimension or numerical content")
    if min(w["scales"])<=0 or not all(type(w[k]) in (float,int) and math.isfinite(w[k]) for k in ("bias","threshold")) or not 0<=w["threshold"]<=1:
        raise ValueError("invalid scale or threshold")
    return w
def score(w,f):
    q=w["bias"]+math.fsum(c*(x-m)/s for c,x,m,s in zip(w["coef"],f,w["means"],w["scales"]))
    if not math.isfinite(q):raise ValueError("invalid model score")
    return 1/(1+math.exp(-max(-60,min(60,q))))
def causal_ranks(raw):
    history=[];last=None
    for t,v,a in raw:
        if last is not None and (t-last).total_seconds()>900:history=[]
        if len(history)>=MIN_CALIBRATION:
            rank=sum(x<a for x in history)/len(history)
            yield t,v,rank
        history.append(a);history=history[-CALIBRATION:];last=t
def review_flags(ranks,threshold):
    left=0;last=None
    for t,v,rank in ranks:
        if last is not None and (t-last).total_seconds()>900:left=0
        review=left==0 and rank>=threshold
        left=HOLD_OFF if review else max(0,left-1)
        last=t
        yield t,v,rank,review
def predict(w, rows, method="model"):
    if method not in ("model","baseline"):raise ValueError("unknown scoring method")
    ranks=causal_ranks((t,v,score(w,f) if method=="model" else f[0]) for t,v,f in vectors(rows))
    result=[dict(timestamp=t.strftime(DATE),value=v,score=round(rank,8),review=review)
            for t,v,rank,review in review_flags(ranks,w["threshold"])]
    if not result:raise ValueError("no scorable windows after gaps and warm-up")
    return result
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv_path");p.add_argument("--weights",default=Path(__file__).parent/"verified-run/weights.json")
    p.add_argument("--format",choices=("json","csv"),default="json")
    p.add_argument("--review-only",action="store_true")
    p.add_argument("--method",choices=("model","baseline"),default="model")
    a=p.parse_args()
    try:
        w=load_weights(json.loads(load_file(a.weights,16000)))
        all_rows=predict(w,parse(load_file(a.csv_path,MAX_FILE).decode("utf-8-sig")),a.method)
        out=[r for r in all_rows if r["review"]] if a.review_only else all_rows
        if a.format=="csv":
            writer=csv.DictWriter(sys.stdout,fieldnames=COLS,lineterminator="\n")
            writer.writeheader();writer.writerows(out)
        else:print(json.dumps(dict(model="meterbend-v0.1.0",method=a.method,scored_rows=len(all_rows),results=out),sort_keys=True,allow_nan=False))
    except (OSError,ValueError,OverflowError,csv.Error) as e:
        print("meterbend: "+(str(e) or type(e).__name__),file=sys.stderr);return 1
    return 0
if __name__=="__main__":sys.exit(main())
