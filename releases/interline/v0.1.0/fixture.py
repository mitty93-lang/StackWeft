"""Derive the portable, attributed CCRTA test feed from the exact official archive."""
import argparse,csv,hashlib,io,json,zipfile
from pathlib import Path
PIN='92935f9742c813bcebea5b85e637a2d4963143011641c86f6637e27f8056fdb3'
def main(src,plan,out):
 b=src.read_bytes()
 if hashlib.sha256(b).hexdigest()!=PIN:raise ValueError('wrong source release')
 w=json.loads(plan.read_bytes())['windows'][0]; day=w['service_date']; route={w['first_route'],w['second_route']}
 with zipfile.ZipFile(io.BytesIO(b)) as z:
    def table(n):
       f=io.TextIOWrapper(z.open(n+'.txt'),encoding='utf-8-sig',newline='');r=csv.DictReader(f)
       return f,r
    def pull(n,include):
       f,r=table(n)
       with f:return r.fieldnames,[r0 for r0 in r if include(r0)]
    cal=pull('calendar',lambda v:True);assert not cal[1]
    dates=pull('calendar_dates',lambda v:v['date']==day)
    active={v['service_id'] for v in dates[1] if v['exception_type']=='1'}
    tr=pull('trips',lambda v:v['route_id'] in route and v['service_id'] in active)
    ids={v['trip_id'] for v in tr[1]}
    timing=pull('stop_times',lambda v:v['trip_id'] in ids)
    stops={v['stop_id'] for v in timing[1]}
    parents={v['parent_station'] for v in pull('stops',lambda v:v['stop_id'] in stops)[1]}
    combos={'calendar':cal,'calendar_dates':dates,'trips':tr,'stop_times':timing,
        'stops':pull('stops',lambda v:v['stop_id'] in stops|parents),'routes':pull('routes',lambda v:v['route_id'] in route),
        'transfers':pull('transfers',lambda v:(v['from_stop_id'],v['to_stop_id'])==(w['transfer_from'],w['transfer_to']))}
    with zipfile.ZipFile(out,'w') as k:
       for n,(fields,rows) in sorted(combos.items()):
          o=io.StringIO(newline='');j=csv.DictWriter(o,fieldnames=fields,lineterminator='\n');j.writeheader();j.writerows(rows)
          zi=zipfile.ZipInfo(n+'.txt',(2026,12,15,0,0,0));zi.external_attr=0o100644<<16
          k.writestr(zi,o.getvalue().encode(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('plan',type=Path);p.add_argument('out',type=Path)
 a=p.parse_args();main(a.archive,a.plan,a.out)
