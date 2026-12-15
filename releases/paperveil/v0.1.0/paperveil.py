"""Offline irreversible raster mask export from authorized already-rendered document pages."""
import argparse,gzip,hashlib,io,json,os,re,sys,tempfile,zlib,zipfile
from pathlib import Path

CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
def dump(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p,limit):
    if p.is_symlink() or not p.is_file():raise ValueError('not a regular local input')
    with p.open('rb') as f:b=f.read(limit+1)
    if len(b)>limit:raise ValueError('input too large')
    return b
def load(p):
    def unique(v):
        d={}
        for k,x in v:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=x
        return d
    x=json.loads(read(p,300_000),object_pairs_hook=unique)
    if not isinstance(x,dict) or set(x)!={'schema','dpi','pages'} or x['schema']!='paperveil.plan.v1':
        raise ValueError('unsupported manifest')
    if type(x['dpi']) is not int or not 50<=x['dpi']<=300 or not isinstance(x['pages'],list) or not 1<=len(x['pages'])<=32:
        raise ValueError('invalid resolution or page count')
    return x
def ppm(b):
    h=re.match(rb'P6\n([0-9]{1,4}) ([0-9]{1,4})\n255\n',b)
    if not h:raise ValueError('expected canonical Poppler binary RGB PPM')
    w,n=map(int,h.groups());p=b[h.end():]
    if not 1<=w<=2500 or not 1<=n<=3500 or len(p)!=3*w*n:raise ValueError('invalid PPM shape')
    return w,n,p
def redact(w,h,p,rects):
    if not isinstance(rects,list) or len(rects)>100:raise ValueError('too many masks')
    row_ranges={}
    for a in rects:
        if not isinstance(a,list) or len(a)!=4 or any(type(v) is not int for v in a):raise ValueError('invalid mask rectangle')
        x0,y0,x1,y1=a
        if not 0<=x0<x1<=w or not 0<=y0<y1<=h:raise ValueError('mask outside page or empty')
        for y in range(y0,y1):row_ranges.setdefault(y,[]).append((x0,x1))
    out=bytearray(p);n=changed=0
    for y,ranges in row_ranges.items():
        merged=[]
        for a,b in sorted(ranges):
            if merged and a<=merged[-1][1]:merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
            else:merged.append((a,b))
        for a,b in merged:
            i,j=(y*w+a)*3,(y*w+b)*3;n+=b-a
            changed+=sum(any(p[k:k+3]) for k in range(i,j,3))
            out[i:j]=b'\x00'*(j-i)
    return bytes(out),n,changed
def raster_pdf(pages,dpi):
    buf=io.BytesIO();buf.write(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n');off=[0]
    def obj(i,b):
        if i!=len(off):raise ValueError('invalid object enumeration')
        off.append(buf.tell());buf.write(f'{i} 0 obj\n'.encode()+b+b'\nendobj\n')
    def stream(dict_,payload):
        return dict_+f' /Length {len(payload)} >>\nstream\n'.encode()+payload+b'\nendstream'
    obj(1,b'<< /Type /Catalog /Pages 2 0 R >>')
    kids=' '.join(f'{3+3*i} 0 R' for i in range(len(pages)))
    obj(2,f'<< /Type /Pages /Count {len(pages)} /Kids [{kids}] >>'.encode())
    for i,(w,h,payload) in enumerate(pages):
        k=3+3*i; x,y=w*72/dpi,h*72/dpi
        obj(k,f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {x:.8f} {y:.8f}] /Resources << /XObject << /Im {k+1} 0 R >> >> /Contents {k+2} 0 R >>'.encode())
        image=zlib.compress(payload,9)
        obj(k+1,stream(f'<< /Type /XObject /Subtype /Image /Width {w} /Height {h} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode'.encode(),image))
        obj(k+2,stream(b'<<',f'q\n{x:.8f} 0 0 {y:.8f} 0 0 cm\n/Im Do\nQ\n'.encode()))
    end=buf.tell();buf.write(f'xref\n0 {len(off)}\n0000000000 65535 f \n'.encode())
    for x in off[1:]:buf.write(f'{x:010} 00000 n \n'.encode())
    buf.write(f'trailer\n<< /Root 1 0 R /Size {len(off)} >>\nstartxref\n{end}\n%%EOF\n'.encode())
    return buf.getvalue()
def bundle(planpath,root):
    x=load(planpath); dpi=x['dpi'];pages=[];proof=[];seen=set(); total=0
    for i,row in enumerate(x['pages'],1):
        if not isinstance(row,dict) or set(row)!={'file','sha256','masks'}:raise ValueError('bad page fields')
        f=row['file'];p=row['sha256']
        if not isinstance(f,str) or not re.fullmatch('[A-Za-z0-9_-]{1,48}\\.ppm(?:\\.gz)?',f) or f in seen or not isinstance(p,str) or not re.fullmatch('[a-f0-9]{64}',p):
            raise ValueError('unsafe or duplicate page name or digest')
        b=read(root/f,26_250_040)
        if f.endswith('.gz'):
            with gzip.GzipFile(fileobj=io.BytesIO(b)) as stream:b=stream.read(26_250_041)
            if len(b)>26_250_040:raise ValueError('inflated page limit')
        seen.add(f);total+=len(b)
        if total>100_000_000:raise ValueError('overall page limit')
        if sha(b)!=p:raise ValueError('page source digest mismatch')
        w,h,old=ppm(b);data,n,c=redact(w,h,old,row['masks']);pages.append((w,h,data))
        proof.append({'page':i,'width':w,'height':h,'source_ppm_sha256':p,'masked_pixels':n,'changed_pixels':c,'final_rgb_sha256':sha(data)})
    if not any(q['masked_pixels'] for q in proof):raise ValueError('no redaction masks declared')
    body=raster_pdf(pages,dpi)
    rec=dump({'schema':'paperveil.receipt.v1','creator':CREDIT,'plan_sha256':sha(dump(x)),'details':proof,'raster_only_pdf_sha256':sha(body)})
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z:
        for k,v in [('receipt.json',rec),('redacted.pdf',body)]:
            t=zipfile.ZipInfo(k,(2026,12,15,0,0,0));t.external_attr=0o100644<<16
            z.writestr(t,v,compress_type=zipfile.ZIP_STORED)
    return out.getvalue(),rec
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['produce','verify'])
    p.add_argument('plan',type=Path);p.add_argument('page_folder',type=Path);p.add_argument('archive',type=Path);a=p.parse_args()
    try:
        b,r=bundle(a.plan,a.page_folder)
        if a.action=='verify':
            if read(a.archive,101_000_000)!=b:raise ValueError('proof archive differs from exact rebuild')
        else:
            with tempfile.TemporaryDirectory(prefix='.paperveil-',dir=a.archive.parent) as d:
                t=Path(d)/'sealed.zip';t.write_bytes(b);os.link(t,a.archive)
        sys.stdout.buffer.write(r);return 0
    except (ValueError,KeyError,TypeError,OSError,EOFError,RecursionError) as e:
        print(f'paperveil: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
