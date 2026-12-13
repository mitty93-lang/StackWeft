"""Train SlumpTrace from I-Cheng Yeh's archived flow tests."""
import argparse,collections,csv,hashlib,io,json,math,pathlib,statistics,urllib.request,zipfile
import slumptrace as s
URL='https://archive.ics.uci.edu/static/public/182/concrete+slump+test.zip'
ZIP='68d6a6813261bf8ecf79d8d7cc82b665bd5e9e6800c7705a16e671688c78e491'
RAW='78cea9fbb28ad8fc17f389e216e724dc04642c6c363143e67f6bcb97e74525ee'
sha=lambda b:hashlib.sha256(b).hexdigest()
def dump(x):return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def fetch():
    with urllib.request.urlopen(URL,timeout=60) as f:return f.read(2*1024*1024+1)
def split(b):
    if sha(b)!=ZIP:raise ValueError('source ZIP mismatch')
    with zipfile.ZipFile(io.BytesIO(b)) as z:raw=z.read('slump_test.data')
    if sha(raw)!=RAW:raise ValueError('source CSV mismatch')
    obj=list(csv.reader(io.StringIO(raw.decode('ascii'))));rows=[]
    for row in obj[1:]:
        if not row:continue
        no=int(row[0]); x=s.inputs([float(v) for v in row[1:8]]);slump,flow=map(float,row[8:10])
        rows.append((no,x,slump,flow))
    if sorted(i for i,*_ in rows)!=list(range(1,104)):raise ValueError('unexpected record index')
    train=[r for r in rows if r[0]<=78];test=[r for r in rows if r[0]>78]
    reserved={r[1] for r in test}
    removed=sum(r[1] in reserved for r in train)
    train=[r for r in train if r[1] not in reserved]
    return train,test,removed
def solve(a,b):
    n=len(a);L=[]
    for i in range(n):
        row=[]
        for j in range(i):
            row.append((a[i][j]-sum(v*w for v,w in zip(row,L[j])))/L[j][j])
        row.append(math.sqrt(a[i][i]-sum(v*v for v in row)))
        L.append(row)
    t=[]
    for i in range(n):t.append((b[i]-sum(w*v for w,v in zip(L[i],t)))/L[i][i])
    x=[0.]*n
    for i in range(n-1,-1,-1):x[i]=(t[i]-sum(L[j][i]*x[j] for j in range(i+1,n)))/L[i][i]
    return x
def learning(rows,mode,method,regularization,gamma):
    raw=[s.feature(x,mode) for _,x,_,_ in rows]; n=len(raw)
    offset=statistics.fmean(y for *_,y in rows)
    mu=[statistics.fmean(col) for col in zip(*raw)]
    scale=[max(1e-8,statistics.pstdev(col)) for col in zip(*raw)]
    z=[[(x-a)/b for x,a,b in zip(q,mu,scale)] for q in raw]
    target=[y-offset for *_,y in rows]
    q=lambda a:[round(x,12) for x in a]
    f={'method':method,'feature_mode':mode,'mean':q(mu),'scale':q(scale),'offset':round(offset,12)}
    if method=='ridge':
        K=[[sum(v[i]*v[j] for v in z)+(regularization if i==j else 0.) for j in range(7)] for i in range(7)]
        f['weights']=q(solve(K,[sum(v[i]*y for v,y in zip(z,target)) for i in range(7)]))
    else:
        K=[[s.kernel(z[i],z[j],gamma)+(regularization if i==j else 0.) for j in range(n)] for i in range(n)]
        f['anchors']=[q(x) for x in z];f['gamma']=gamma;f['weights']=q(solve(K,target))
    return f
def measures(r):
    return {'rows':len(r),'mae_cm':round(statistics.fmean(abs(y-p) for y,p in r),8),
            'rmse_cm':round(math.sqrt(statistics.fmean((y-p)**2 for y,p in r)),8)}
def fit(data):
    train,test,removed=split(data)
    by=collections.defaultdict(list)
    for i,x,*_ in train:by[x].append(i)
    ordered=sorted(by,key=lambda x:min(by[x]))
    folds={x:i%5 for i,x in enumerate(ordered)}
    grid=[(mode,method,lam,gamma) for mode in ('raw','ratios') for method,lam,gamma in
          [('ridge',2.,0.),('ridge',12.,0.),('rbf',.1,.09),('rbf',.55,.09),('rbf',.25,.22)]]
    cv=[];errors=[]
    for cfg in grid:
        o=[]
        for z in range(5):
            a=[r for r in train if folds[r[1]]!=z];b=[r for r in train if folds[r[1]]==z]
            fit=learning(a,*cfg)
            o.extend((y,s.estimate(fit,x)) for _,x,_,y in b)
        cv.append({'configuration':list(cfg),'metrics':measures(o)})
        errors.append(sorted(abs(y-p) for y,p in o))
    winner=min(range(len(grid)),key=lambda i:(cv[i]['metrics']['mae_cm'],i))
    fit=learning(train,*grid[winner]); err=errors[winner]
    wx=[x[3] for _,x,_,_ in train];f=[y for *_,y in train]
    mx,my=statistics.fmean(wx),statistics.fmean(f)
    slope=sum((x-mx)*(y-my) for x,y in zip(wx,f))/sum((x-mx)**2 for x in wx)
    water=[round(my-slope*mx,12),round(slope,12)]
    m=s.validate({'schema':'slumptrace.flow.v1','ingredients':list(s.F),'attribution':s.ATTR,'fit':fit,
                  'minimum':[min(x[i] for _,x,_,_ in train) for i in range(7)],
                  'maximum':[max(x[i] for _,x,_,_ in train) for i in range(7)],
                  'water_baseline':water,'constant_baseline':statistics.median(f),
                  'cv_residual_q80_cm':round(err[math.ceil(.8*len(err))-1],8)})
    outcomes=[{'source_id':i,'measured_flow_cm':y,'unguarded_prediction_cm':round(s.estimate(fit,x),9),**s.predict(m,x)} for i,x,_,y in test]
    ev={'upstream_zip_sha256':ZIP,'upstream_measurements_sha256':RAW,'split_scope':'reserved highest 25 source IDs; exact ingredient duplicates excluded from fit',
        'splits':{k:{'rows':len(v),'sha256':sha(dump(v)),'id_min':min(r[0] for r in v),'id_max':max(r[0] for r in v)} for k,v in (('train',train),('test',test))},
        'training_overlap_removed':removed,'included_test_in_range':sum(x['flow_estimate_cm'] is not None for x in outcomes),
        'development_grid':cv,'selected_index':winner,'holdout_predictions':outcomes,'test':
        {'model_all':measures([(r['measured_flow_cm'],r['unguarded_prediction_cm']) for r in outcomes]),
         'water_only':measures([(r['measured_flow_cm'],r['water_only_baseline_cm']) for r in outcomes]),
         'median':measures([(r['measured_flow_cm'],m['constant_baseline']) for r in outcomes])}}
    shippable=next(r['source_id'] for r in outcomes if r['flow_estimate_cm'] is not None)
    excluded=next((r['source_id'] for r in outcomes if r['flow_estimate_cm'] is None),None)
    examples=[(str(i),x,(sl,y)) for i,x,sl,y in test if i in (shippable,excluded)]
    text=io.StringIO();w=csv.writer(text,lineterminator='\n');w.writerow(('batch_id',)+s.F+s.TEST)
    for k,x,y in examples:w.writerow([k,*x,*y])
    return {'weights.json':m,'evaluation.json':ev,'example.csv':text.getvalue(),'example-audit.json':s.audit(examples),'example-result.json':list(s.review(m,examples))}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    for k,v in fit(fetch()).items():
        (a.output/k).write_bytes(v.encode() if isinstance(v,str) else dump(v))
if __name__=='__main__':main()
