"""Reproduce RoomWeave using the published, digest-pinned survey."""
import argparse,csv,hashlib,io,json,math,pathlib,urllib.request,zipfile
from collections import Counter
import roomweave as r
URL='https://archive.ics.uci.edu/static/public/422/wireless+indoor+localization.zip'
ZIP='afb3e4f3674409642e6606e14faf4cb66edc3a8c74034839f1cee4e017c59a4e'
RAW='2ae62faa28071e47b875d6bb64175238574a8d1366d1b64ab355bc1c87220294'
sha=lambda b:hashlib.sha256(b).hexdigest()
def canonical(v):return (json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def fetch():
    with urllib.request.urlopen(URL,timeout=75) as f:return f.read(1024*1024)
def split(data):
    if sha(data)!=ZIP:raise ValueError('upstream ZIP hash mismatch')
    with zipfile.ZipFile(io.BytesIO(data)) as z: raw=z.read('wifi_localization.txt')
    if sha(raw)!=RAW:raise ValueError('upstream measurement hash mismatch')
    seen=Counter();parts={'train':[],'dev':[],'test':[]}
    for line in raw.decode('ascii').splitlines():
        values=[int(x) for x in line.split()]
        x,y=tuple(values[:-1]),values[-1];r.vector(x)
        if y not in r.ROOMS: raise ValueError('unknown source label')
        i=seen[y];seen[y]+=1
        k='train' if i<300 else 'dev' if i<400 else 'test'
        parts[k].append((x,y))
    if seen!={i:500 for i in r.ROOMS}:raise ValueError('unexpected source row counts')
    blocked={x for x,_ in parts['test']};clean={'test':parts['test']}
    clean['dev']=[(x,y) for x,y in parts['dev'] if x not in blocked]
    blocked.update(x for x,_ in clean['dev'])
    clean['train']=[(x,y) for x,y in parts['train'] if x not in blocked]
    return clean, {k:len(v)-len(clean[k]) for k,v in parts.items()}
def cholesky(a):
    m=[]
    for i in range(len(a)):
        row=[]
        for j in range(i):
            row.append((a[i][j]-sum(x*y for x,y in zip(row,m[j][:-1])))/m[j][-1])
        row.append(math.sqrt(a[i][i]-sum(x*x for x in row)))
        m.append(row)
    return m
def fit(data):
    parts, dropped=split(data)
    all_x=[x for x,_ in parts['train']]; n=len(all_x)
    center=[math.fsum(x[i] for x in all_x)/n for i in range(r.N)]
    scale=[math.sqrt(math.fsum((x[i]-center[i])**2 for x in all_x)/n) for i in range(r.N)]
    groups={y:[[(v-a)/b for v,a,b in zip(x,center,scale)] for x,c in parts['train'] if c==y] for y in r.ROOMS}
    pack=lambda v:[round(x,12) for x in v]
    base={'schema':'roomweave.qda.v1','attribution':r.ID,'features':list(r.FEATURES),'rooms':list(r.ROOMS),
          'center':pack(center),'scale':pack(scale),'minimum':[min(x[i] for x in all_x) for i in range(r.N)],
          'maximum':[max(x[i] for x in all_x) for i in range(r.N)],'cutoff':.85}
    def model(lam):
        params=[]
        for k in r.ROOMS:
            group=groups[k];count=len(group)
            mean=[math.fsum(x[i] for x in group)/count for i in range(r.N)]
            cov=[[math.fsum((x[i]-mean[i])*(x[j]-mean[j]) for x in group)/(count-1) for j in range(r.N)] for i in range(r.N)]
            # Keep within-class variances while shrinking unstable correlations toward zero.
            mat=[[(cov[i][j]+.012) if i==j else cov[i][j]*(1-lam) for j in range(r.N)] for i in range(r.N)]
            params.append({'mean':pack(mean),'chol':[pack(x) for x in cholesky(mat)],'log_prior':round(math.log(count/n),12)})
        return r.checked(dict(base,params=params,shrinkage=lam))
    def measure(m,rows,baseline=False):
        c=[[0]*len(r.ROOMS) for _ in r.ROOMS];accepted=correct_accepted=0
        for x,y in rows:
            res=r.predict(m,x,baseline);z=res['suggested_room'];c[y-1][z-1]+=1
            if res['accepted_room'] is not None:
                accepted+=1;correct_accepted+=int(z==y)
        N=len(rows);hit=sum(c[i][i] for i in range(len(r.ROOMS)))
        return {'rows':N,'correct':hit,'accuracy':round(hit/N,8),'accepted':accepted,'accepted_correct':correct_accepted,
                'accepted_accuracy':round(correct_accepted/accepted,8) if accepted else None,'original_room_rows':c}
    grid=[{'shrinkage':lam,'metrics':measure(model(lam),parts['dev'])} for lam in (.1,.35,.65,.9)]
    winner=max(range(len(grid)),key=lambda i:(grid[i]['metrics']['accuracy'],grid[i]['metrics']['accepted_correct'],-i))
    m=model(grid[winner]['shrinkage'])
    result={'input_archive_sha256':ZIP,'measurement_sha256':RAW,'dataset_rows':2000,'dropped_exact_overlap':dropped,
            'partitions':{k:{'rows':len(v),'distinct_vectors':len({x for x,_ in v}),'sha256':sha(canonical(v)),
                             'label_counts':dict(Counter(y for _,y in v))} for k,v in parts.items()},
            'development_grid':grid,'selected':winner,
            'test':{'qda':measure(m,parts['test']),'centroid':measure(m,parts['test'],True)}}
    raw_example=[]
    for label in r.ROOMS:
        raw_example.extend([pair for pair in parts['test'] if pair[1]==label][:2])
    output=io.StringIO(); w=csv.writer(output,lineterminator='\n')
    w.writerow(r.FEATURES+('room',))
    for x,y in raw_example:w.writerow([*x,y])
    return {'weights.json':m,'evaluation.json':result,'example.csv':output.getvalue(),
            'example-result.json':list(r.batch(m,raw_example)), 'example-audit.json':r.audit(raw_example)}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    for path,value in fit(fetch()).items():
        (a.output/path).write_bytes(value.encode() if isinstance(value,str) else canonical(value))
if __name__=='__main__':main()
