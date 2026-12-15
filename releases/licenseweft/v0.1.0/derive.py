"""Rebuild the identifier-only vocabularies from exact official SPDX v3.29.0 inputs."""
import argparse,hashlib,json
from pathlib import Path
from licenseweft import dump
S={'licenses':('47d1cc681abe31166b342b6cc4aab13a6ba8ea5c48794697fe3bf8b1dbaf509a','licenseId'),
   'exceptions':('59ee7c150de521d635cbf9367b8cf543b8da6781ea3ac1c073d305524f84ada2','licenseExceptionId')}
def derive(src,out):
    out.mkdir(exist_ok=True)
    for n,(pin,key) in S.items():
        b=(src/(n+'.json')).read_bytes()
        if hashlib.sha256(b).hexdigest()!=pin:raise ValueError('wrong authoritative SPDX source table')
        source=json.loads(b)
        (out/(n+'.json')).write_bytes(dump({'licenseListVersion':source['licenseListVersion'],n:[{key:k} for k in sorted({v[key] for v in source[n]})]}))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();derive(a.source,a.out)
