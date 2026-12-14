"""Retrieve exact listed public OpenScore .mxl inputs and verify each SHA-256."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath
import urllib.parse
import urllib.request
from quartetdraft import read, hashb, PIN, MAX

ROOT='https://raw.githubusercontent.com/OpenScore/StringQuartets/'

def verified_download(entries,output):
    if Path(output).exists():
        raise ValueError('output directory must not exist')
    data=[]
    def take(s):
        p=PurePosixPath(s['path'])
        if p.is_absolute() or '..' in p.parts or len(p.parts)!=4 or p.parts[0]!='scores' or p.name!=s['file'] or not p.name.endswith('.mxl') or not 1<=s['bytes']<=MAX:
            raise ValueError('invalid score manifest path')
        url=ROOT+PIN+'/'+urllib.parse.quote(p.as_posix())
        with urllib.request.urlopen(url,timeout=30) as r:
            if not r.geturl().startswith(ROOT+PIN+'/'):
                raise ValueError('unexpected score redirect')
            body=r.read(s['bytes']+1)
        if len(body)!=s['bytes'] or hashb(body)!=s['sha256']:
            raise ValueError('wrong input bytes: '+p.name)
        return p.name,body
    if not 1<=len(entries)<=100 or len({s['file'] for s in entries})!=len(entries):
        raise ValueError('invalid manifest count or duplicate filename')
    with ThreadPoolExecutor(max_workers=6) as pool:
        data=list(pool.map(take,entries))
    out=Path(output)
    out.mkdir()
    for name,buf in data:
        (out/name).write_bytes(buf)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--manifest',type=Path,default=Path(__file__).resolve().parent/'source-manifest.json')
    a=p.parse_args()
    try:
        m=read(a.manifest)
        if m.get('pin')!=PIN or m.get('repository')!='OpenScore/StringQuartets' or m.get('license')!='CC0-1.0':
            raise ValueError('invalid source metadata')
        verified_download(m['scores'],a.output)
        print(f"Verified {len(m['scores'])} OpenScore files.")
    except (ValueError,KeyError,TypeError,OSError) as e:
        p.exit(2,'fetch_scores: '+str(e)+'\n')

if __name__=='__main__':
    main()
