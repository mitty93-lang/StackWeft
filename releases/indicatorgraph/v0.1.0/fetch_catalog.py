"""Freeze only World Bank WDI indicator titles, IDs and official topic links."""
import argparse,hashlib,json,urllib.request
from pathlib import Path
URL='https://api.worldbank.org/v2/source/2/indicator?format=json&per_page=5000'
def stable(o):return (json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode()
def fetch():
    with urllib.request.urlopen(URL,timeout=35) as response:
        raw=response.read(12*1024*1024)
    header,rows=json.loads(raw)
    if header['pages']!=1 or header['total']!=len(rows) or not 500<=len(rows)<=5000:
        raise ValueError('unexpected catalog pagination')
    nodes=[];topics={};seen=set()
    for r in rows:
        if r['source']['id']!='2' or r['id'] in seen:raise ValueError('unexpected or repeated source record')
        seen.add(r['id'])
        ids=[]
        for t in r['topics']:
            k=t['id'].strip();v=t['value'].strip()
            if not k or not v:continue
            if k in topics and topics[k]!=v:raise ValueError('topic ID has conflicting names')
            topics[k]=v;ids.append(k)
        nodes.append(dict(code=r['id'],title=r['name'],topics=sorted(set(ids))))
    return {'source':URL,'source_name':'World Development Indicators, World Bank','nodes':sorted(nodes,key=lambda x:x['code']),'topics':topics}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('out',type=Path);a=p.parse_args()
    with a.out.open('xb') as f:f.write(stable(fetch()))
    s=a.out.read_bytes();q=json.loads(s)
    print(hashlib.sha256(s).hexdigest(),len(s),len(q['nodes']),len(q['topics']),sum(bool(x['topics']) for x in q['nodes']),sum(len(x['topics']) for x in q['nodes']))
if __name__=='__main__':main()
