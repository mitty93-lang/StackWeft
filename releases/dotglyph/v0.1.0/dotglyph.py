"""Generate reproducible 16×16 digit sprite sheets with trained latent style."""
import argparse
import gzip
import hashlib
import html
import json
import random
import sys
from pathlib import Path

CREATOR = 'Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
FORMAT = 'stackweft.dotglyph.weights.v1'
K = 6


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def packed(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()


def open_data(path):
    with gzip.open(path,'rb') as f:
        raw=f.read(4_000_000)
        if f.read(1):
            raise ValueError('compressed source exceeds exact dataset budget')
    groups={str(i):[] for i in range(10)}; seen={}; duplicates=0
    for ln in raw.splitlines():
        tokens=ln.split()
        if len(tokens)!=266 or any(x not in (b'0.0000',b'1.0000') for x in tokens[:256]):
            raise ValueError('unexpected image layout')
        label=tokens[256:]
        if set(label)-{b'0',b'1'} or label.count(b'1')!=1:
            raise ValueError('invalid one-hot digit label')
        digit=str(label.index(b'1'))
        pix=bytes(int(x==b'1.0000') for x in tokens[:256])
        if pix in seen:
            if seen[pix]!=digit: raise ValueError('same image has conflicting digit labels')
            duplicates += 1
            continue
        seen[pix]=digit
        groups[digit].append(pix)
    if sum(map(len,groups.values()))+duplicates!=1593 or min(map(len,groups.values())) < 100:
        raise ValueError('unexpected source corpus size')
    return groups,sha(raw),duplicates


def fit(path):
    import numpy as np
    groups,data_sha,duplicates=open_data(path)
    output={}; counts=[0,0]; mse=[0.,0.]; hold_tags=[]
    for d, rows in sorted(groups.items()):
        sorted_rows=sorted(rows,key=sha)
        hold_n=len(rows)//5
        held, train=sorted_rows[:hold_n], sorted_rows[hold_n:]
        counts[0]+=len(train);counts[1]+=len(held)
        hold_tags.extend((d,sha(r)) for r in held)
        x=np.asarray([list(p) for p in train],dtype=np.float64)
        y=np.asarray([list(p) for p in held],dtype=np.float64)
        mu=x.mean(axis=0)
        _,_,vt=np.linalg.svd(x-mu,full_matrices=False)
        vecs=vt[:K].copy()
        for row in vecs:
            if row[np.argmax(np.abs(row))]<0:
                row *= -1
        scores=(x-mu)@vecs.T
        q=np.quantile(scores,[.10,.90],axis=0)
        mu_q=np.rint(10000*mu).astype(int)
        b_q=np.rint(10000*vecs).astype(int)
        q_q=np.rint(1000*q).astype(int)
        m,b=mu_q/10000.,b_q/10000.
        z=(y-m)@b.T
        recon=np.clip(m+z@b,0,1)
        mse[0]+=float(np.sum((y-m)**2))
        mse[1]+=float(np.sum((y-recon)**2))
        output[d]={'mean':mu_q.tolist(),'axes':b_q.tolist(),'ranges':q_q.T.tolist()}
    w={'schema':FORMAT,'classes':output,'attribution':CREATOR,'source_sha256':data_sha}
    e={'source_sha256':data_sha,'train_records':counts[0],'heldout_records':counts[1],
       'heldout_sha256':sha(packed(hold_tags)),'removed_exact_duplicates':duplicates,
       'holdout':{'mean_pixel_mse':round(mse[0]/(256*counts[1]),8),
                  'rank6_pixel_mse':round(mse[1]/(256*counts[1]),8)}}
    return w,e


def validate(model, digits):
    if model.get('schema')!=FORMAT: raise ValueError('unsupported weights schema')
    for digit in set(digits):
        cls=model['classes'][digit]
        m,b,q=cls['mean'],cls['axes'],cls['ranges']
        if len(m)!=256 or len(b)!=K or len(q)!=K or any(len(x)!=256 for x in b):
            raise ValueError('invalid latent dimensions')
        if any(type(v) is not int or not 0<=v<=10000 for v in m):
            raise ValueError('invalid pixel mean')
        if any(type(v) is not int or abs(v)>10000 for a in b for v in a):
            raise ValueError('invalid component basis')
        if any(len(r)!=2 or any(type(v) is not int or abs(v)>20000 for v in r) or r[0]>r[1] for r in q):
            raise ValueError('invalid latent range')


def synth(model, digits, seed):
    if not isinstance(digits,str) or not 1<=len(digits)<=32 or set(digits)-set('0123456789'):
        raise ValueError('digits must contain 1..32 ASCII numerals')
    if type(seed) is not int or not 0<=seed<2**64:
        raise ValueError('seed must be an unsigned 64-bit integer')
    validate(model,digits)
    rng=random.Random(seed); sprites=[]
    for d in digits:
        cls=model['classes'][d]
        zs=[rng.randint(a,b) for a,b in cls['ranges']]
        vals=[]
        for i,mu in enumerate(cls['mean']):
            val=1000*mu+sum(z*a[i] for z,a in zip(zs,cls['axes']))
            vals.append(max(0,min(255,(255*val+5_000_000)//10_000_000)))
        sprites.append(vals)
    return sprites


def render(model,digits,seed):
    images=synth(model,digits,seed)
    width=18*len(digits)+2
    title=html.escape('DotGlyph sprites for '+digits)
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 20" role="img" aria-labelledby="title" shape-rendering="crispEdges">',
           f'<title id="title">{title}</title>','<rect width="100%" height="100%" fill="#fff"/>']
    for i,px in enumerate(images):
        parts.append(f'<g data-digit="{digits[i]}" transform="translate({i*18+2},2)">')
        for j,value in enumerate(px):
            if value:
                cv=255-value
                color=f'#{cv:02x}{cv:02x}{cv:02x}'
                parts.append(f'<rect x="{j%16}" y="{j//16}" width="1" height="1" fill="{color}"/>')
        parts.append('</g>')
    return ('\n'.join(parts+['</svg>',''])).encode()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('train');a.add_argument('data',type=Path);a.add_argument('output',type=Path)
    a=sub.add_parser('render');a.add_argument('weights',type=Path);a.add_argument('digits')
    a.add_argument('seed',type=int);a.add_argument('output',type=Path)
    args=p.parse_args()
    try:
        if args.cmd=='train':
            w,e=fit(args.data)
            args.output.mkdir()
            (args.output/'weights.json').write_bytes(packed(w))
            (args.output/'evaluation.json').write_bytes(packed(e))
        else:
            raw=args.weights.read_bytes()
            if len(raw)>500_000: raise ValueError('weights exceed supported size')
            svg=render(json.loads(raw),args.digits,args.seed)
            with args.output.open('xb') as f: f.write(svg)
    except (ValueError, OSError, KeyError, TypeError, OverflowError) as e:
        print(f'DotGlyph: {e}',file=sys.stderr); return 2
    return 0


if __name__=='__main__': raise SystemExit(main())
