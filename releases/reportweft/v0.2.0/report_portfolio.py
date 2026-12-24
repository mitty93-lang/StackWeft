"""Build and replay a deterministic citation-bearing ReportWeft portfolio without raw source redistribution."""
import argparse,hashlib,io,json,re,sys,zipfile,os,tempfile
from pathlib import Path
import reportweft as b,report_envelope as e
H=Path(__file__).resolve().parent
WEIGHT_PIN='84e989885dce1dbe1285f5261381e56cf8a9d1bb2a942238e8668316e75c54ac'
FIXTURE_PIN='30c80944bf0489ac21358af61ef6584ab74a342ff43a7997cc82517d3b5a4929'
def digest(raw):return hashlib.sha256(raw).hexdigest()
def strict(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError('duplicate JSON field')
        d[k]=v
    return d
def read(path,limit):
    if path.is_symlink() or not path.is_file():raise ValueError('expected regular input')
    with path.open('rb') as f:raw=f.read(limit+1)
    if len(raw)>limit:raise ValueError('input exceeds bound')
    return raw
def build_bytes(mode,envelopes,request_pin=None):
    files={};rows=[]
    for name,x in envelopes:
        if not re.fullmatch(r'[A-Z]{3}-[0-9]{4}-[0-9]{4}',name) or name+'.md' in files:raise ValueError('invalid portfolio name')
        md=x['report_md'].encode();env=b.enc(x).encode()
        files[name+'.md']=md;files[name+'.json']=env
        rows.append(dict(scope=name,report_sha256=digest(md),envelope_sha256=digest(env)))
    manifest=dict(schema='reportweft.portfolio.v1',mode=mode,request_sha256=request_pin,weights_sha256=WEIGHT_PIN,reports=rows,files={n:digest(v) for n,v in sorted(files.items())},raw_source_included=False,published=False,attribution=b.AUTHOR)
    files['manifest.json']=b.enc(manifest).encode();out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z:
        for n,data in sorted(files.items()):
            i=zipfile.ZipInfo(n,(2026,12,24,0,0,0));i.create_system=3;i.external_attr=0o100644<<16
            z.writestr(i,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    return out.getvalue(),manifest
def example():
    x=e.sample(H/'verified-run/example.json',H/'verified-run/weights.json',FIXTURE_PIN,WEIGHT_PIN)
    if b.enc(x).encode()!=(H/'verified-run/example-envelope.json').read_bytes():raise ValueError('original example mismatch')
    return build_bytes('bundled-subset-example',[('KEN-2021-2023',x)])
def reports(indicator,countries,request,pin):
    raw=read(request,128000)
    if digest(raw)!=pin:raise ValueError('exact independent request pin required')
    scopes=json.loads(raw,object_pairs_hook=strict)
    if type(scopes)is not dict or set(scopes)!={'schema','scopes'} or scopes['schema']!='reportweft.portfolio-request.v1' or type(scopes['scopes'])is not list or not 1<=len(scopes['scopes'])<=20:raise ValueError('invalid bounded request')
    state,data,labels=b.data(indicator,countries);wh,w=b.read(H/'verified-run/weights.json')
    if wh!=WEIGHT_PIN or state!=w['source']:raise ValueError('original frozen source/weight mismatch')
    seen=set();envs=[]
    for s in scopes['scopes']:
        if type(s)is not dict or set(s)!={'country','start','end'} or type(s['country'])is not str or not re.fullmatch('[A-Z]{3}',s['country']) or type(s['start'])is not int or type(s['end'])is not int or not 2005<=s['start']<=s['end']<=2023:raise ValueError('invalid scope')
        c,lo,hi=s['country'],s['start'],s['end'];key=f'{c}-{lo}-{hi}'
        if key in seen:raise ValueError('duplicate report scope')
        seen.add(key);md=b.report(data,labels,c,lo,hi,w)
        envs.append((key,dict(schema='reportweft.pinned-report/v1',report_md=md,report_sha256=digest(md.encode()),source=state,weights_sha256=wh,scope=dict(country=c,start=lo,end=hi),published=False)))
    return build_bytes('full-frozen-source-replay',envs,pin)
def publish(raw,manifest,path,verify):
    if verify:
        if read(path,4_000_000)!=raw:raise ValueError('portfolio differs from exact source replay')
    else:
        if path.exists() or path.is_symlink():raise ValueError('new output required')
        fd,tmp=tempfile.mkstemp(prefix='.reportweft-',dir=path.parent)
        try:
            with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
            if Path(tmp).read_bytes()!=raw:raise ValueError('staged archive differs')
            os.link(tmp,path)
        finally:os.unlink(tmp)
    return dict(schema='reportweft.portfolio-receipt.v1',bundle_sha256=digest(raw),bytes=len(raw),mode=manifest['mode'],report_count=len(manifest['reports']),report_digests=manifest['reports'],raw_source_included=False,verified=verify,published=False)
def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='mode',required=True)
    s=sub.add_parser('example');s.add_argument('output',type=Path);s.add_argument('--verify',action='store_true')
    s=sub.add_parser('full');s.add_argument('indicator',type=Path);s.add_argument('countries',type=Path);s.add_argument('request',type=Path);s.add_argument('output',type=Path);s.add_argument('--pin',required=True);s.add_argument('--verify',action='store_true')
    a=p.parse_args()
    try:
        raw,m=example() if a.mode=='example' else reports(a.indicator,a.countries,a.request,a.pin)
        sys.stdout.buffer.write(b.enc(publish(raw,m,a.output,a.verify)).encode())
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError,RecursionError) as e:p.exit(2,str(e)+'\n')
if __name__=='__main__':main()
