"""Recreate two exact station-month slices from the original yearly NOAA archives."""
import argparse,datetime as dt,gzip
from pathlib import Path
from weatherreplay import dump,sha
SITES={
 'austin':('23907',6,2,{2023:'be8855b81c3a1adb2647301c879a843c76004f434f6360c0d492f533d5a970a4',2024:'f72f2de5b05d0ac9593a27db1fd2d6ee5c0a6ba1746f5e137d80d8c11b7d7272'}),
 'asheville':('53877',8,1,{2023:'c7f2d879419fa1b2d27cc6cf950d07794d1618465adb31c82f44071d17620183',2024:'7348549741b4de7d05b7a5829e96b3ab47b22aba7778ba635e7c8a913bba65de'})}
def derive(a,out,site):
 station,month,per,pins=SITES[site]
 out.mkdir(exist_ok=True)
 full={}; subset={}
 for y in (2023,2024):
    raw=(a/(str(y)+'.txt')).read_bytes()
    if sha(raw)!=pins[y]:raise ValueError('original NOAA annual SHA-256 mismatch')
    rows=[]
    for b in raw.splitlines(keepends=True):
       f=b.split()
       end=dt.datetime.strptime((f[1]+f[2]).decode(),'%Y%m%d%H%M')
       if dt.datetime(y,month,1)<end<=dt.datetime(y,month+1,1):rows.append(b)
    blob=gzip.compress(b''.join(rows),compresslevel=9,mtime=0)
    (out/(str(y)+'-month.txt.gz')).write_bytes(blob)
    full[y]=sha(raw);subset[y]=sha(blob)
 for name,src in [('full-plan.json',full),('fixture-plan.json',subset)]:
    (out/name).write_bytes(dump({'schema':'weatherreplay.plan.v1','station':station,'month':month,'reference_year':2023,'scenario_year':2024,'per_kind':per,
      'source_reference_sha256':src[2023],'source_scenario_sha256':src[2024]}))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('site',choices=SITES);p.add_argument('annual',type=Path);p.add_argument('out',type=Path);a=p.parse_args();derive(a.annual,a.out,a.site)
