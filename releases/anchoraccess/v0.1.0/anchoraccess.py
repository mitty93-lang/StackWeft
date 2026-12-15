"""Offline checks for static HTML labels, accessible-name candidates and local references."""
import argparse, collections, hashlib, json, sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

SCHEMA='anchoraccess.report.v1'
LIMIT=4_000_000
AUTHOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
VOID=set('area base br col embed hr img input link meta param source track wbr'.split())
REFERENCES=('aria-labelledby','aria-describedby','aria-controls','aria-owns','aria-details','aria-errormessage','aria-activedescendant','headers')
RULES={
 'duplicate-id':'Give each ID exactly one owner.',
 'broken-reference':'Point each local ID reference to exactly one element.',
 'label-target':'Point the label at one labelable control.',
 'missing-input-name':'Associate a native label or supply a programmatic name.',
 'missing-button-name':'Supply text or an explicit name for the control.',
 'missing-image-alt':'Supply alt text; use empty alt for deliberate decoration.',
 'missing-link-name':'Supply descriptive text or an explicit programmatic name.',
}
def clean(t):return ' '.join(t.split())
def digest(b):return hashlib.sha256(b).hexdigest()
def jdump(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n'
def read(p):
    if p.stat().st_size>LIMIT:raise ValueError('input exceeds 4 MB')
    return p.read_bytes()

class Node:
    def __init__(self,tag,attrs,line,parent):
        self.tag=tag;self.attrs=attrs;self.line=line;self.parent=parent
        self.children=[]
    @property
    def hidden(self):
        return ('hidden' in self.attrs or self.attrs.get('aria-hidden','').lower()=='true'
                or self.tag in ('script','style','template'))
    def text(self, skip_hidden=True, omit_controls=False):
        if (skip_hidden and self.hidden) or self.tag in ('script','style','template'):
            return ''
        if omit_controls and labelable(self):return ''
        if self.tag=='img': return self.attrs.get('alt','')
        return clean(' '.join(n if isinstance(n,str) else n.text(skip_hidden,omit_controls) for n in self.children))
    def descendants(self):
        stack=list(self.children)
        while stack:
            n=stack.pop()
            if not isinstance(n,str):
                yield n;stack.extend(n.children)
    def ancestry(self):
        n=self.parent
        while n is not None:
            yield n;n=n.parent

class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root=Node('#document',{},0,None);self.stack=[self.root];self.nodes=[]
    def append_tag(self,tag,pairs,push):
        if len(self.stack)>100 or len(self.nodes)>=30000:raise ValueError('HTML complexity limit exceeded')
        a={}
        for k,v in pairs:a.setdefault(k,v or '')
        if tag in ('li','option','dt','dd','tr','td','th','p') and self.stack[-1].tag==tag:
            self.stack.pop()
        n=Node(tag,a,self.getpos()[0],self.stack[-1]);n.parent.children.append(n);self.nodes.append(n)
        if push and tag not in VOID:self.stack.append(n)
    def handle_starttag(self,tag,attrs):self.append_tag(tag,attrs,True)
    def handle_startendtag(self,tag,attrs):self.append_tag(tag,attrs,False)
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,0,-1):
            if self.stack[i].tag==tag:
                del self.stack[i:];return
    def handle_data(self,data):
        if self.stack:self.stack[-1].children.append(data)

def labelable(n):
    return n.tag in ('button','meter','output','progress','select','textarea') or (n.tag=='input' and n.attrs.get('type','').lower()!='hidden')
def ident(node):
    a=node.attrs
    for k in ('id','name'):
        if a.get(k):return node.tag+'['+k+'='+a[k][:120]+']'
    for ancestor in node.ancestry():
        if ancestor.attrs.get('id'):return ancestor.tag+'#'+ancestor.attrs['id'][:120]+'/'+node.tag
    return node.tag
def audit(raw,document):
    t=Tree();t.feed(raw.decode('utf-8-sig'));t.close()
    ids=collections.defaultdict(list);label_ids=collections.defaultdict(list)
    for n in t.nodes:
        if n.attrs.get('id'):ids[n.attrs['id']].append(n)
        if n.tag=='label' and 'for' in n.attrs:label_ids[n.attrs['for']].append(n)
    findings=[]
    def emit(rule,n,detail=''):
        findings.append({'rule':rule,'node':ident(n),'line':n.line,'detail':detail[:180]})
    def unique_target(key):
        return len(ids[key])==1
    def name(n):
        a=n.attrs
        attributed=clean(' '.join(ids[v][0].text(False,True) for v in a.get('aria-labelledby','').split() if unique_target(v)))
        if attributed or clean(a.get('aria-label','')):return True
        for lab in label_ids.get(a.get('id',''),[]) if a.get('id') and unique_target(a['id']) else ():
            if lab.text(omit_controls=True):return True
        return any(lab.tag=='label' and 'for' not in lab.attrs and lab.text(omit_controls=True)
                   and sum(labelable(x) for x in lab.descendants())==1 for lab in n.ancestry())
    for key, ns in list(ids.items()):
        if len(ns)>1:
            for n in ns:emit('duplicate-id',n,key)
    for n in t.nodes:
        a=n.attrs
        if n.hidden or any(x.hidden for x in n.ancestry()):continue
        for attr in REFERENCES:
            for ref in dict.fromkeys(a.get(attr,'').split()):
                if not unique_target(ref):emit('broken-reference',n,attr+'='+ref)
        href=a.get('href','')
        if href.startswith('#') and len(href)>1 and not unique_target(unquote(href[1:])):
            emit('broken-reference',n,'href='+href)
        if n.tag=='label' and 'for' in a and (not unique_target(a['for']) or not labelable(ids[a['for']][0])):
            emit('label-target',n,'for='+a['for'])
        if n.tag=='img' and 'alt' not in a:emit('missing-image-alt',n)
        if n.tag=='a' and (href or 'href' in a) and not (name(n) or n.text() or clean(a.get('title',''))):
            emit('missing-link-name',n)
        if n.tag=='button' and not (name(n) or n.text() or clean(a.get('title',''))):
            emit('missing-button-name',n)
        if n.tag in ('input','select','textarea'):
            kind=a.get('type','').lower() if n.tag=='input' else ''
            if kind=='hidden' or name(n) or clean(a.get('title','')):continue
            if kind in ('button','submit','reset','image'):
                field='alt' if kind=='image' else 'value'
                if kind in ('submit','reset') and field not in a:continue
                if not clean(a.get(field,'')):emit('missing-button-name',n,kind)
            else:emit('missing-input-name',n)
    return {'schema':SCHEMA,'attribution':AUTHOR,'document':document,'source_sha256':digest(raw),
            'elements':len(t.nodes),'findings':findings,'counts':dict(collections.Counter(f['rule'] for f in findings))}

def fingerprint(f):
    if not isinstance(f,dict) or set(f)!=set(('rule','node','line','detail')) or f['rule'] not in RULES or not isinstance(f['line'],int) or not all(isinstance(f[k],str) for k in ('node','detail')):
        raise ValueError('invalid audit finding')
    return (f['rule'],f['node'],f['detail'])

def report(path):
    readback=json.loads(read(path))
    if not isinstance(readback,dict) or readback.get('schema')!=SCHEMA or readback.get('attribution')!=AUTHOR or not isinstance(readback.get('findings'),list):
        raise ValueError('invalid baseline schema')
    pin=readback.get('source_sha256')
    if not isinstance(pin,str) or len(pin)!=64 or any(c not in '0123456789abcdef' for c in pin) or type(readback.get('counts')) is not dict or any(type(n) is not int or n<=0 for n in readback['counts'].values()):
        raise ValueError('invalid baseline metadata')
    counts=collections.Counter(fingerprint(f)[0] for f in readback['findings'])
    if counts!=readback.get('counts'):raise ValueError('baseline counts do not match records')
    return readback
def compare(before,after):
    def count(r):return collections.Counter(fingerprint(f) for f in r['findings'])
    b,a=count(before),count(after)
    def listing(c):return [{'rule':k[0],'node':k[1],'detail':k[2],'count':v} for k,v in sorted(c.items())]
    return {'before_sha256':before['source_sha256'],'after_sha256':after['source_sha256'],
            'introduced':listing(a-b),'resolved':listing(b-a),'retained':sum((a&b).values())}
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    ap=s.add_parser('audit');ap.add_argument('html',type=Path);ap.add_argument('--gate',action='store_true')
    cp=s.add_parser('compare');cp.add_argument('baseline',type=Path);cp.add_argument('html',type=Path);cp.add_argument('--gate',action='store_true')
    q=p.parse_args()
    try:
        r=audit(read(q.html),q.html.name)
        if q.cmd=='compare':r=compare(report(q.baseline),r);failed=bool(r['introduced'])
        else:failed=bool(r['findings'])
        sys.stdout.buffer.write(jdump(r).encode());return int(q.gate and failed)
    except (ValueError,OSError,TypeError,KeyError,RecursionError) as e:
        print(f'AnchorAccess: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
