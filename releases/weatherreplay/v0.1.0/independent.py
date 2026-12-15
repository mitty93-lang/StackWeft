"""Independent relational confirmation that every output row comes from the original archive."""
import argparse,csv,datetime as dt,io,json,sqlite3,zipfile
from decimal import Decimal as D
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('annual',type=Path);p.add_argument('replay',type=Path);a=p.parse_args()
 db=sqlite3.connect(':memory:');db.execute('CREATE TABLE source(ts TEXT PRIMARY KEY, t TEXT,s TEXT,r TEXT, qs TEXT, qr TEXT)')
 registered=[]
 for line in a.annual.read_text(encoding='ascii').splitlines():
    # Independent fixed-width offsets from NOAA hourly02 documentation (zero-based ranges below).
    ts=dt.datetime.strptime(line[6:14]+line[15:19],'%Y%m%d%H%M')-dt.timedelta(hours=1)
    registered.append((ts.strftime('%Y-%m-%dT%H:%M:%SZ'),line[65:72].strip(),line[97:103].strip(),line[156:161].strip(),line[104:105],line[162:163]))
 db.executemany('INSERT INTO source VALUES (?,?,?,?,?,?)',registered)
 with zipfile.ZipFile(a.replay) as z:
    report=json.loads(z.read('report.json'));out=[]
    for e in report['entries']:
       rows=list(csv.DictReader(io.TextIOWrapper(z.open(e['path']),encoding='utf-8')))
       observed=db.execute('SELECT ts,t,s,r,qs,qr FROM source WHERE substr(ts,1,10)=? ORDER BY ts',(e['date'],)).fetchall()
       assert len(rows)==len(observed)==24
       for want,(ts,t,s,r,qs,qr) in zip(rows,observed):
          assert want['utc_interval_start']==ts and qs==qr=='0'
          assert tuple(D(want[n]) for n in ['temperature_c','global_solar_w_m2','relative_humidity_pct'])==(D(t),D(s),D(r))
       out.append({'date':e['date'],'rows_matched':len(observed)})
 print(json.dumps({'matched_hours':sum(x['rows_matched'] for x in out),'quality_passed_hours':sum(x['rows_matched'] for x in out),'dates':out},sort_keys=True,indent=2))
if __name__=='__main__':main()
