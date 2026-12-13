"""Fit ShelfPair using the exact public UCI Online Retail workbook."""
import argparse, collections, hashlib, io, itertools, json, math, pathlib, re, urllib.request, xml.etree.ElementTree as ET, zipfile
import shelfpair as s

URL='https://archive.ics.uci.edu/static/public/352/online+retail.zip'
ZIP='f5385cbb54bbebf7196389109c6b0621faab0c304e3702548165e71c84aede8b'
XLSX='43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d'
NS='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
sha=lambda b:hashlib.sha256(b).hexdigest()
def canonical(obj): return (json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def fetch():
    with urllib.request.urlopen(URL,timeout=100) as f: return f.read(32*1024*1024+1)

def read(data):
    if sha(data)!=ZIP: raise ValueError('upstream archive digest differs')
    with zipfile.ZipFile(io.BytesIO(data)) as z: book=z.read('Online Retail.xlsx')
    if sha(book)!=XLSX: raise ValueError('upstream workbook digest differs')
    groups={}; conflicting=set(); rows=collections.Counter(); labels=collections.defaultdict(collections.Counter)
    with zipfile.ZipFile(io.BytesIO(book)) as z:
        strings=[''.join(v.text or '' for v in it.iter(NS+'t')) for it in ET.fromstring(z.read('xl/sharedStrings.xml')).findall(NS+'si')]
        with z.open('xl/worksheets/sheet1.xml') as source:
            parent=None
            for e, node in ET.iterparse(source,events=('start','end')):
                if e=='start':
                    if node.tag==NS+'sheetData': parent=node
                    continue
                if node.tag!=NS+'row': continue
                vals={}
                for cell in node:
                    col=cell.attrib['r'][0]
                    if col not in 'ABCDG':continue
                    v=cell.findtext(NS+'v')
                    if v is not None: vals[col]=strings[int(v)] if cell.get('t')=='s' else v
                parent.remove(node);node.clear()
                if vals.get('A')=='InvoiceNo': continue
                rows['scanned']+=1
                invoice,sku,desc,qty,customer=(vals.get(k,'') for k in 'ABCDG')
                if not re.fullmatch(r'[0-9]{6}',invoice) or not s.SKU.fullmatch(sku) or not re.fullmatch(r'[0-9]{5}',customer) or not qty or float(qty)<=0:
                    rows['excluded_lines']+=1;continue
                rows['eligible_lines']+=1
                if invoice not in groups: groups[invoice]=(customer,set())
                owner,basket=groups[invoice]
                if owner!=customer: conflicting.add(invoice);continue
                basket.add(sku)
    out={}
    for invoice,(owner,items) in groups.items():
        if invoice in conflicting: continue
        bucket=int(sha(('shelfpair-customer-v1:'+owner).encode())[:8],16)%100
        fold='train' if bucket<70 else 'dev' if bucket<85 else 'test'
        out.setdefault(fold,[]).append((invoice,owner,sorted(items)))
    return out, dict(rows,conflicting_invoices=len(conflicting))

def fit(data):
    rows,counters=read(data)
    pool=collections.Counter(i for _,_,basket in rows['train'] for i in basket)
    items=sorted(i for i,_ in sorted(pool.items(),key=lambda q:(-q[1],q[0]))[:s.CAP])
    indices={s:i for i,s in enumerate(items)}
    pairs=[[0]*i for i in range(len(items))]
    for _,_,basket in rows['train']:
        for x,y in itertools.combinations([indices[k] for k in basket if k in indices],2): pairs[y][x]+=1
    model=dict(schema='shelfpair.baskets.v1',attribution=s.CREDIT,license='CC-BY-4.0',items=items,names=items,
               support=[pool[i] for i in items],pairs=pairs,training_baskets=len(rows['train']))
    def cases(fold):
        out=[]
        for invoice,_,basket in rows[fold]:
            observed=[indices[i] for i in basket if i in indices]
            if len(observed)<2: continue
            slot=int(sha(('shelfpair-mask-v1:'+invoice).encode())[:8],16)%len(observed)
            out.append((observed[:slot]+observed[slot+1:],observed[slot]))
        return out
    def measure(cases,base):
        hit=top1=0; rr=[]
        for given,want in cases:
            picks=[entry[1] for entry in s.score_candidates(model,given,base)[:5]]
            if want in picks:
                rank=picks.index(want)+1
                hit+=1; top1+=rank==1; rr.append(1/rank)
            else: rr.append(0)
        n=len(cases);return {'baskets':n,'hits_at_5':hit,'hits_at_1':top1,'hit_rate_at_5':round(hit/n,8),'mrr_at_5':round(math.fsum(rr)/n,8)}
    tuning=cases('dev')
    grid=[]
    for sm,a,mini in ((20,1,3),(40,1.5,3),(60,2,5),(40,2.5,7)):
        model['settings']={'smoothing':sm,'affinity':a,'minimum_pair':mini}
        grid.append({'settings':model['settings'],'metrics':measure(tuning,False)})
    choice=max(range(len(grid)),key=lambda i:(grid[i]['metrics']['mrr_at_5'],-i))
    model['settings']=grid[choice]['settings']
    for a,b in itertools.combinations(rows,2):
        assert not {o for _,o,_ in rows[a]} & {o for _,o,_ in rows[b]}
    partitions={f:{'customers':len({o for _,o,_ in r}),'baskets':len(r),'eligible_completion_baskets':len(cases(f)),
                   'basket_projection_sha256':sha(canonical(sorted(b for _,_,b in r)))} for f,r in rows.items()}
    hold=cases('test')
    result={'source_archive_sha256':ZIP,'workbook_sha256':XLSX,'input_rows':counters,'partitions':partitions,'development_grid':grid,'selected_index':choice,
            'heldout':{'model':measure(hold,False),'popularity':measure(hold,True)}}
    request={'items':[items[i] for i in hold[0][0]],'limit':5}
    expected=s.predict(model,request)
    csvbasket='basket,items\nexample,'+'|'.join(request['items'])+'\n'
    csvcatalog='sku,available\n'+''.join(p['sku']+','+str(j%2)+'\n' for j,p in enumerate(expected['recommendations']))
    return {'weights.json':model,'evaluation.json':result,'example.json':request,'example-result.json':expected,
            'example-baskets.csv':csvbasket,'example-catalog.csv':csvcatalog,
            'example-batch-result.json':s.batch(model,csvbasket,csvcatalog,5)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=pathlib.Path)
    a=parser.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    for k,value in fit(fetch()).items():
        (a.output/k).write_bytes(value.encode() if isinstance(value,str) else canonical(value))
if __name__=='__main__': main()
