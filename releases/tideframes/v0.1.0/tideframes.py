"""Build script-free observation animations and fit a historical tide harmonic benchmark."""
import argparse, collections, datetime as dt, gzip, hashlib, io, json, math, statistics, struct, sys
from pathlib import Path

ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
DATA='tideframes.hourly.v1'
MODEL='tideframes.harmonic.v1'
STATION='1612340'
START='2023-01-01'
STOP='2023-05-01'
UTC=dt.timezone.utc
H=dt.timedelta(hours=1)
LIMIT=4_000_000
PERIODS=((12.4206,23.93447,25.81934),(12.4206,12.0,12.65835,23.93447,25.81934),(12.4206,12.0,12.65835,23.93447,25.81934,24.06589,6.2103))

def enc(x):return (json.dumps(x,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p):
    if p.stat().st_size>LIMIT:raise ValueError('input exceeds byte limit')
    raw=p.read_bytes()
    if raw.startswith(b'\x1f\x8b'):
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as z:raw=z.read(LIMIT+1)
        if len(raw)>LIMIT:raise ValueError('expanded snapshot exceeds byte limit')
    return raw
def fields(x,k):
    if type(x) is not dict or set(x)!=set(k):raise ValueError('unexpected document fields')
def date(s):
    d=dt.date.fromisoformat(s)
    if d.isoformat()!=s:raise ValueError('expected YYYY-MM-DD')
    return d
def mm(x):
    t=float(x)
    if not math.isfinite(t) or not -5<=t<=12:raise ValueError('invalid metres above datum')
    n=round(t*1000)
    if abs(n-t*1000)>1e-6:raise ValueError('unexpected source precision')
    return n
def project(files):
    raw_pins={}; rows={}
    for p in files:
        if p.name in raw_pins:raise ValueError('duplicate source filename')
        raw=read(p); x=json.loads(raw);raw_pins[p.name]=sha(raw)
        if x.get('metadata',{}).get('id')!=STATION or type(x.get('data')) is not list:raise ValueError('not a Honolulu CO-OPS response')
        for r in x['data']:
            iso=r['t'];d=dt.datetime.strptime(iso,'%Y-%m-%d %H:%M')
            if not START<=iso[:10]<STOP or d.minute%6:raise ValueError('unexpected observation time')
            if d.minute:continue
            if r['q']!='v' or d in rows:raise ValueError('unverified or duplicate top-of-hour observation')
            # Only the observed top-of-hour value is retained. No interpolation or filling.
            rows[d]=mm(r['v'])
    f=dt.datetime.fromisoformat(START);n=(date(STOP)-date(START)).days*24
    if sorted(rows)!=[f+H*i for i in range(n)]:raise ValueError('archive must be contiguous')
    return {'schema':DATA,'station':STATION,'start':START,'end_exclusive':STOP,'datum':'MLLW','timezone':'UTC','source_sha256':raw_pins,
            'heights_mm':[rows[k] for k in sorted(rows)]}
def snapshot(b):
    x=json.loads(b);fields(x,('schema','station','start','end_exclusive','datum','timezone','source_sha256','heights_mm'))
    if (x['schema'],x['station'],x['datum'],x['timezone'])!=(DATA,STATION,'MLLW','UTC'):raise ValueError('unrecognized snapshot')
    a,z=map(date,(x['start'],x['end_exclusive']));rows=x['heights_mm']
    if not 1<=(z-a).days<=366 or type(rows) is not list or len(rows)!=(z-a).days*24 or any(type(n) is not int or not -5000<=n<=12000 for n in rows):
        raise ValueError('invalid observation timeline')
    fp=x['source_sha256']
    if type(fp) is not dict or not fp or any(type(v) is not str or len(v)!=64 or any(c not in '0123456789abcdef' for c in v) for v in fp.values()):
        raise ValueError('invalid API provenance')
    return a,z,rows
def basis(h,periods):
    vec=[1.0]
    for p in periods:
        theta=math.tau*h/p
        vec.extend((math.sin(theta),math.cos(theta)))
    return vec
def solve(mat,b):
    n=len(b);q=[r.copy()+[s] for r,s in zip(mat,b)]
    for k in range(n):
        i=max(range(k,n),key=lambda i:abs(q[i][k]))
        if abs(q[i][k])<1e-8:raise ValueError('singular profile')
        q[k],q[i]=q[i],q[k]
        t=q[k][k];q[k]=[v/t for v in q[k]]
        for i in range(n):
            if i!=k:
                v=q[i][k];q[i]=[a-v*b for a,b in zip(q[i],q[k])]
    return [round(row[-1],8) for row in q]
def fit(rows,periods):
    n=2*len(periods)+1
    a=[[0.0]*n for _ in range(n)];b=[0.0]*n
    for h,y in enumerate(rows):
        v=basis(h,periods)
        for i,x in enumerate(v):
            b[i]+=x*y
            for j,z in enumerate(v):a[i][j]+=x*z
    return solve(a,b)
def validate(w):
    fields(w,('schema','station','snapshot_sha256','attribution','periods_h','coefficients_mm','start'))
    if w['schema']!=MODEL or w['station']!=STATION or w['attribution']!=ATTR or w['start']!=START:raise ValueError('invalid model identity')
    p=w['periods_h'];c=w['coefficients_mm'];pin=w['snapshot_sha256']
    if type(p) is not list or tuple(p) not in PERIODS or type(c) is not list or len(c)!=1+2*len(p) or any(type(v) not in (int,float) or not -20000<=v<=20000 for v in c):
        raise ValueError('invalid model shape')
    if type(pin) is not str or len(pin)!=64 or any(v not in '0123456789abcdef' for v in pin):raise ValueError('invalid model source pin')
    return w
def infer(h,p,c):
    return round(sum(v*w for v,w in zip(basis(h,p),c)))
def mean_abs(rows,a,z,fun):
    return round(statistics.mean(abs(rows[i]-fun(i)) for i in range(a,z)),8)
def predict_doc(w,q):
    validate(w);fields(q,('offset_hours',));x=q['offset_hours']
    if type(x) is not list or not 1<=len(x)<=10000 or any(type(i) is not int or not 0<=i<(date(STOP)-date(START)).days*24 for i in x):
        raise ValueError('prediction offsets must be within archive interval')
    return {'station':STATION,'heights_mm':[infer(i,w['periods_h'],w['coefficients_mm']) for i in x]}
def train(raw,out):
    a,z,y=snapshot(raw)
    if a!=date(START) or z!=date(STOP):raise ValueError('expected exact calibration interval')
    dev=(date('2023-03-01')-a).days*24
    test=(date('2023-04-01')-a).days*24
    co=[fit(y[:dev],p) for p in PERIODS]
    di=[mean_abs(y,dev,test,lambda i:infer(i,p,c)) for p,c in zip(PERIODS,co)]
    k=min(range(len(di)),key=di.__getitem__)
    w={'schema':MODEL,'station':STATION,'snapshot_sha256':sha(raw),'attribution':ATTR,'periods_h':list(PERIODS[k]),'coefficients_mm':co[k],'start':START}
    yp=lambda i:infer(i,PERIODS[k],co[k])
    e={'fit_rows':dev,'development_rows':test-dev,'holdout_rows':len(y)-test,'development_mae_mm':di,'chosen':k,
       'heldout_mae_mm':mean_abs(y,test,len(y),yp),'same_hour_previous_day_mae_mm':mean_abs(y,test,len(y),lambda i:y[i-24]),
       'training_mean_mae_mm':mean_abs(y,test,len(y),lambda i:round(statistics.mean(y[:dev]))),
       'heldout_sha256':sha(enc(y[test:])),'snapshot_sha256':sha(raw)}
    f={'offset_hours':list(range(test,test+24))}
    out.mkdir()
    for k,obj in [('weights',w),('evaluation',e),('fixture',f),('fixture-result',predict_doc(w,f))]:(out/(k+'.json')).write_bytes(enc(obj))
    return e
def svg(raw,day,seconds,w=None):
    a,z,y=snapshot(raw);d=date(day)
    if not a<=d<z or type(seconds) is not int or not 1<=seconds<=120:raise ValueError('day outside archive or duration outside 1–120 seconds')
    o=(d-a).days*24; observed=y[o:o+24]
    extras=[]
    if w is not None:
        validate(w)
        if sha(raw)!=w['snapshot_sha256'] or a.isoformat()!=w['start']:raise ValueError('snapshot does not match fitted weights')
        extras=predict_doc(w,{'offset_hours':list(range(o,o+24))})['heights_mm']
    lo=min(observed+extras)-40;hi=max(observed+extras)+40
    def xs(k):return round(96+k*780/23,3)
    def ys(v):return round(320-(v-lo)*235/(hi-lo),3)
    def line(data,color):
        pts=' '.join(f'{xs(i)},{ys(v)}' for i,v in enumerate(data))
        return f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2"/>'
    xaxis=';'.join(map(str,[xs(i) for i in range(24)]))
    yaxis=';'.join(map(str,[ys(v) for v in observed]))
    tag='Observed NOAA heights and historical fit' if extras else 'Observed NOAA heights'
    content=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 400" role="img" aria-labelledby="title description">',
             '<title id="title">Honolulu observed sea level time-lapse</title>',
             f'<desc id="description">{tag} for {day} UTC. Heights in metres relative to MLLW. A marker advances across one historical day, not a current tide forecast.</desc>',
             '<rect width="960" height="400" fill="#0d1a29"/>',
             f'<text x="32" y="40" fill="#f7f7ff" font-size="22">Honolulu NOAA 1612340 • {day} UTC</text>',
             '<text x="32" y="64" fill="#f7f7ff" font-size="15">metres relative to MLLW • verified hourly observations</text>',
             f'<text x="18" y="91" fill="#f7f7ff" font-size="13">{hi/1000:.3f}</text>',
             f'<text x="18" y="324" fill="#f7f7ff" font-size="13">{lo/1000:.3f}</text>',
             '<path d="M 96 85 V 320 H 876" fill="none" stroke="#aabbd0"/>',
             '<text x="92" y="350" fill="#f7f7ff" font-size="14">00:00</text><text x="852" y="350" fill="#f7f7ff" font-size="14">23:00</text>',
             line(observed,'#67e8f9')]
    if extras:content.extend([line(extras,'#fbbf24'),'<text x="510" y="377" fill="#fbbf24" font-size="14">historical fitted line (yellow)</text>'])
    content.extend([f'<circle cx="{xs(0)}" cy="{ys(observed[0])}" r="6" fill="#ffffff"><animate attributeName="cx" values="{xaxis}" dur="{seconds}s" repeatCount="indefinite"/><animate attributeName="cy" values="{yaxis}" dur="{seconds}s" repeatCount="indefinite"/></circle>',
                    '<text x="96" y="377" fill="#67e8f9" font-size="14">verified observed line (cyan)</text>','</svg>'])
    return ('\n'.join(content)+'\n').encode()
def gif(raw,day,seconds,w=None):
    a,z,y=snapshot(raw);d=date(day)
    if not a<=d<z or type(seconds) is not int or not 1<=seconds<=120:raise ValueError('day outside archive or duration outside 1–120 seconds')
    o=(d-a).days*24; observed=y[o:o+24]; fitted=[]
    if w is not None:
        validate(w)
        if sha(raw)!=w['snapshot_sha256'] or a.isoformat()!=w['start']:raise ValueError('snapshot does not match fitted weights')
        fitted=predict_doc(w,{'offset_hours':list(range(o,o+24))})['heights_mm']
    width,height=128,64
    lo=min(observed+fitted)-40;hi=max(observed+fitted)+40
    def coords(i,v):return (10+round(i*112/23),54-round((v-lo)*45/(hi-lo)))
    def setpixel(frame,x,y,c):frame[y*width+x]=c
    def line(frame,a,b,c):
        x,y=a;u,v=b; n=max(abs(u-x),abs(v-y),1)
        for i in range(n+1):setpixel(frame,x+round((u-x)*i/n),y+round((v-y)*i/n),c)
    def blocks(frame):
        # The code stream clears after six literals, before any 4-bit-to-5-bit shift.
        codes=[]
        for p in range(0,len(frame),6):codes += [8,*frame[p:p+6]]
        codes.append(9)
        if len(codes)%2:codes.append(0)
        packed=bytes(codes[i]|(codes[i+1]<<4) for i in range(0,len(codes),2))
        return b''.join(bytes((len(packed[i:i+255]),))+packed[i:i+255] for i in range(0,len(packed),255))+b'\0'
    pal=bytes.fromhex('0d1a29 8da0b0 67e8f9 fbbf24 ffffff 000000 000000 000000')
    out=bytearray(b'GIF89a'+struct.pack('<HHBBB',width,height,0x82,0,0)+pal)
    out.extend(b'\x21\xff\x0bNETSCAPE2.0\x03\x01\0\0\0')
    base=bytearray(width*height)
    line(base,(10,9),(10,54),1);line(base,(10,54),(122,54),1)
    for v,color in [(observed,2),(fitted,3)]:
        for i in range(len(v)-1):line(base,coords(i,v[i]),coords(i+1,v[i+1]),color)
    ticks=seconds*100
    for i,v in enumerate(observed):
        f=base.copy();x,y=coords(i,v)
        for dy in (-1,0,1):
            for dx in (-1,0,1):setpixel(f,x+dx,y+dy,4)
        delay=((i+1)*ticks)//24-(i*ticks)//24
        out.extend(b'\x21\xf9\x04\x04'+struct.pack('<H',delay)+b'\0\0')
        out.extend(b'\x2c'+struct.pack('<HHHHB',0,0,width,height,0)+b'\x03'+blocks(f))
    out.extend(b'\x3b')
    return bytes(out)
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('project');a.add_argument('source',type=Path,nargs='+')
    a=s.add_parser('train');a.add_argument('snapshot',type=Path);a.add_argument('out',type=Path)
    a=s.add_parser('predict');a.add_argument('weights',type=Path);a.add_argument('batch',type=Path)
    a=s.add_parser('render');a.add_argument('snapshot',type=Path);a.add_argument('day');a.add_argument('out',type=Path);a.add_argument('--seconds',type=int,default=8);a.add_argument('--weights',type=Path)
    a=s.add_parser('gif');a.add_argument('snapshot',type=Path);a.add_argument('day');a.add_argument('out',type=Path);a.add_argument('--seconds',type=int,default=8);a.add_argument('--weights',type=Path)
    q=p.parse_args()
    try:
        if q.cmd=='project':r=project(q.source)
        elif q.cmd=='train':r=train(read(q.snapshot),q.out)
        elif q.cmd=='predict':r=predict_doc(json.loads(read(q.weights)),json.loads(read(q.batch)))
        else:
            renderer=svg if q.cmd=='render' else gif
            r=renderer(read(q.snapshot),q.day,q.seconds,json.loads(read(q.weights)) if q.weights else None)
            with q.out.open('xb') as f:f.write(r)
            r={'artifact_sha256':sha(r),'frames':24,'animated_seconds':q.seconds,'day':q.day}
        sys.stdout.buffer.write(enc(r));return 0
    except (ValueError,OSError,TypeError,KeyError,OverflowError,EOFError) as e:print(f'TideFrames: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
