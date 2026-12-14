"""Validate and normalize a quarter-hour electricity meter export."""
import argparse,csv,datetime as dt,io,math,sys
from pathlib import Path

def ingest(stream, endday_midnight=False):
    table=csv.DictReader(stream)
    if not table.fieldnames or len(set(table.fieldnames))!=len(table.fieldnames) or not {'date','Usage_kWh'}<=set(table.fieldnames):
        raise ValueError('CSV needs unique date and Usage_kWh headers')
    prev=None
    for i,row in enumerate(table,2):
        try:
            if None in row: raise ValueError('excess columns')
            instant=dt.datetime.strptime(row['date'],'%d/%m/%Y %H:%M')
            if endday_midnight and instant.hour==0 and instant.minute==0:
                if prev is None or prev != instant.replace(hour=23, minute=45):
                    raise ValueError('end-of-day midnight requires preceding 23:45 on the same date')
                instant += dt.timedelta(days=1)
            use=float(row['Usage_kWh'])
            if instant.minute%15 or not math.isfinite(use) or use<0:
                raise ValueError('non-quarter-hour timestamp or invalid kWh')
            if prev is not None and instant<=prev: raise ValueError('timestamp duplicate or out of order')
        except (ValueError,TypeError) as e:
            raise ValueError(f'Row {i}: {e}') from e
        gap=prev is not None and instant-prev!=dt.timedelta(minutes=15)
        yield instant,use,gap
        prev=instant
    if prev is None: raise ValueError('empty meter export')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv')
    p.add_argument('--archive-endday-midnight',action='store_true')
    a=p.parse_args()
    try:
        with Path(a.csv).open(encoding='utf-8-sig',newline='') as f:
            rows=list(ingest(f,a.archive_endday_midnight))
    except (ValueError,OSError) as e: p.exit(2,str(e)+'\n')
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(['interval_end_local','usage_kwh','gap_before'])
    w.writerows((d.isoformat(),use,int(gap)) for d,use,gap in rows)

if __name__=='__main__': main()
