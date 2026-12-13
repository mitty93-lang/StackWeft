"""Fit and replay the standard-library RainWindow model on official NOAA station observations."""
import argparse, calendar, datetime as dt, hashlib, json, math, pathlib, urllib.request, csv, io
import rainwindow as model
URL='https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/USW00094846.dly'
SHA='bb9064860d91cd32ad40281cb0241f8c103f5771c8f23a8fa9cdcc4ca272bf21'
PROJECTION='d33ae3bd5bfeaca4a68742b0069f30d92c8af22df4ac2171db84dc2a1b974a51'
FIRST,LAST=1979,2025
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(o):return (json.dumps(o,sort_keys=True,separators=(',',':'))+'\n').encode()
def fetch():
    with urllib.request.urlopen(URL,timeout=100) as f:return f.read(16*1024*1024+1)
def ingest(data):
    fields={};rejected=0;found={}
    for row in data.decode('ascii').splitlines():
        if row[:11]!='USW00094846':raise ValueError('unexpected station')
        y,m,e=int(row[11:15]),int(row[15:17]),row[17:21]
        if not FIRST<=y<=LAST or e not in ('TMIN','TMAX','PRCP'):continue
        if len(row)!=269:raise ValueError('monthly row width mismatch')
        if (y,m,e) in found:raise ValueError('duplicate month/element')
        found[y,m,e]=True
        for d in range(1,calendar.monthrange(y,m)[1]+1):
            off=21+(d-1)*8;value=int(row[off:off+5]);flag=row[off+6]
            if flag!=' ':
                rejected+=1;continue
            if value==-9999:continue
            fields.setdefault(dt.date(y,m,d),{})[e]=value
    result=[]
    for d,cols in sorted(fields.items()):
        if len(cols)!=3:continue
        if not -900<=cols['TMIN']<=cols['TMAX']<=650 or not 0<=cols['PRCP']<=15000:
            rejected+=1;continue
        result.append((d,cols['TMIN'],cols['TMAX'],cols['PRCP']))
    return result,rejected
def csv_rows(rows):
    s=io.StringIO(); w=csv.writer(s,lineterminator='\n');w.writerow(model.HEADER)
    for row in rows:w.writerow(row)
    return s.getvalue()
def train(data):
    rows,rejected=ingest(data)
    if rejected or sha(csv_rows(rows).encode())!=PROJECTION:
        raise ValueError('the filtered 1979–2025 historical projection changed; use the exact original station snapshot')
    split={'train':[],'dev':[],'test':[]}
    for i in range(3,len(rows)):
        window=rows[i-3:i+1]
        if not model.consecutive(window):continue
        d=window[-1][0]
        fold='train' if d.year<=2007 else 'dev' if d.year<=2015 else 'test'
        if fold=='train' and d.year<FIRST:continue
        split[fold].append((window[:3],int(window[-1][3]>0),d))
    D=len(model.F)
    raw=[(model.vector(w),y) for w,y,_ in split['train']]
    n=len(raw)
    center=[sum(x[j] for x,_ in raw)/n for j in range(D)]
    scale=[max(1e-8,math.sqrt(sum((x[j]-center[j])**2 for x,_ in raw)/n)) for j in range(D)]
    design=[([1.]+[(x[j]-center[j])/scale[j] for j in range(D)],y) for x,y in raw]
    def logridge(lam, rounds):
        coef=[0.]*(D+1)
        for t in range(rounds):
            grad=[0.]*(D+1)
            for x,y in design:
                err=model.sigmoid(sum(a*b for a,b in zip(coef,x)))-y
                for j in range(D+1):grad[j]+=err*x[j]
            for j in range(D+1):
                coef[j]-=.24*(grad[j]/n+(lam*coef[j] if j else 0))
        return coef
    season=[[1,2] for _ in range(12)];markov=[[1,2] for _ in range(24)]
    for w,y,day in split['train']:
        i=day.month-1;j=2*i+int(w[-1][3]>0)
        season[i][0]+=y;season[i][1]+=1;markov[j][0]+=y;markov[j][1]+=1
    params={'schema':'rainwindow.daily.v1','attribution':model.ATTR,'features':list(model.F),
            'mean':[round(v,12) for v in center],'scale':[round(v,12) for v in scale],
            'month':[round(a/b,10) for a,b in season],'month_persistence':[round(a/b,10) for a,b in markov]}
    def evaluate(key,m):
        estimates=[(model.probabilities(m,w,d),y) for w,y,d in split[key]]
        result={}
        for name in ['model','climatology','seasonal_persistence']:
            ps=[(p[name],y) for p,y in estimates]
            s=len(ps)
            result[name]={'rows':s,'brier':round(math.fsum((p-y)**2 for p,y in ps)/s,10),
                          'log_loss':round(-math.fsum(math.log(max(1e-12,p if y else 1-p)) for p,y in ps)/s,10)}
        return result
    grid=[];fitted=[]
    for reg in (.003,.03,.12):
        b=logridge(reg,140)
        m=dict(params,offset=round(b[0],12),coef=[round(x,12) for x in b[1:]])
        fitted.append(m);grid.append({'ridge':reg,'metrics':evaluate('dev',m)})
    selected=min(range(len(grid)),key=lambda i:grid[i]['metrics']['model']['brier'])
    m=model.validated(fitted[selected])
    held=evaluate('test',m)
    counts={k:{'rows':len(q),'wet_days':sum(y for _,y,_ in q),'first':q[0][2].isoformat(),'last':q[-1][2].isoformat(),
               'labels_sha256':sha(canonical([[d.isoformat(),y] for _,y,d in q]))} for k,q in split.items()}
    v={'training_input_sha256':SHA,'historical_projection_sha256':sha(csv_rows(rows).encode()),'quality_rejected_elements':rejected,'qualified_input_records':len(rows),
       'partitions':counts,'dev_grid':grid,'selected_index':selected,'heldout':held}
    # First contiguous test sequence with four available days, including its actual next-day outcome.
    w,y,d=split['test'][0]; example=[*w,next(r for r in rows if r[0]==d)]
    return {'weights.json':m,'evaluation.json':v,'example.csv':csv_rows(w),'walk-example.csv':csv_rows(example),'example-result.json':model.predict(m,w),
            'example-walk.json':list(model.backtest(m,example))}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=pathlib.Path);p.add_argument('--station-snapshot')
    a=p.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
    data=model.bounded(a.station_snapshot) if a.station_snapshot else fetch()
    for k,v in train(data).items():
        (a.output/k).write_bytes(v.encode() if isinstance(v,str) else canonical(v))
if __name__=='__main__':main()
