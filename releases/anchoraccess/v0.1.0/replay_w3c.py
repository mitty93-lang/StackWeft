"""Reproduce the authenticated public W3C before/after result without network access."""
import argparse
from pathlib import Path
from anchoraccess import audit,compare,jdump,read

PINS=('473d7ab9803d84c47391c02ed56ff8b9e9fca953a905a93c479b8111d0a552ff',
      'c87b97dd849a16df5345cc0300d2c01bab58fc24f8881951ecdbe1d2211e6aee')
EXPECT={'missing-image-alt':24,'missing-input-name':13,'missing-link-name':4}
def reproduce(before,after):
    reports=[audit(read(x),x.name) for x in (before,after)]
    if tuple(x['source_sha256'] for x in reports)!=PINS:raise ValueError('W3C source digest differs')
    a,b=reports;d=compare(a,b);rev=compare(b,a)
    total=lambda fs:sum(f['count'] for f in fs)
    if a['counts']!=EXPECT or b['counts'] or total(d['resolved'])!=41 or total(rev['introduced'])!=41:
        raise ValueError('pinned accessibility results differ')
    return {'before':a['counts'],'after':b['counts'],'resolved':total(d['resolved']),
            'reversed_introduced':total(rev['introduced']),'source_sha256':PINS}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('before',type=Path);p.add_argument('after',type=Path);q=p.parse_args()
    try:print(jdump(reproduce(q.before,q.after)),end='')
    except (ValueError,OSError) as e:p.exit(2,f'AnchorAccess replay: {e}\n')
