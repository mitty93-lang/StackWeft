"""ShiftPanel FormStudio: local declarative toy worksheet compiler, no model or user code."""
import argparse,base64,hashlib,html,json,re,sys
from pathlib import Path
from shiftpanel import dump,sha,save
CREDIT='Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'
SCHEMA='shiftpanel.formstudio.v1'
OPS={'add','subtract','min','max'}
CMPS={'eq','le','ge'}
LIMIT=2_000_000
def need(x,m):
    if not x:raise ValueError(m)
def ident(x):return type(x) is str and re.fullmatch('[a-z][a-z0-9_-]{0,31}',x) is not None and x not in ('constructor','prototype','__proto__')
def text(x):return type(x) is str and 1<=len(x)<=300 and bool(x.strip()) and x.isprintable()
def parse(b):
    def pairs(a):
        d={}
        for k,v in a:need(k not in d,'duplicate JSON key');d[k]=v
        return d
    def bad(_):raise ValueError('nonfinite JSON')
    return json.loads(b,object_pairs_hook=pairs,parse_constant=bad)
def read(p,h=None):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<=LIMIT,'invalid local input')
    b=p.read_bytes()
    if h is not None:need(type(h) is str and re.fullmatch('[a-f0-9]{64}',h) and sha(b)==h,'spec pin mismatch')
    return b
def spec(b):
    q=parse(b)
    need(type(q) is dict and set(q)=={'schema','title','description','fields','derived','rules'} and q['schema']==SCHEMA and text(q['title']) and text(q['description']) and type(q['fields']) is list and 1<=len(q['fields'])<=20 and type(q['derived']) is list and len(q['derived'])<=20 and type(q['rules']) is list and 1<=len(q['rules'])<=20,'invalid form spec')
    ids=set();numeric=set()
    for f in q['fields']:
        need(type(f) is dict and ident(f.get('id')) and f['id'] not in ids and text(f.get('label')) and f.get('kind') in ('integer','choice'),'invalid field')
        ids.add(f['id'])
        if f['kind']=='integer':
            need(set(f)=={'id','kind','label','min','max'} and type(f['min']) is int and type(f['max']) is int and -10000<=f['min']<=f['max']<=10000,'invalid integer field')
            numeric.add(f['id'])
        else:
            need(set(f)=={'id','kind','label','choices'} and type(f['choices']) is list and 1<=len(f['choices'])<=20 and all(type(c) is dict and set(c)=={'id','label'} and ident(c['id']) and text(c['label']) for c in f['choices']) and len({c['id'] for c in f['choices']})==len(f['choices']),'invalid choice field')
    for d in q['derived']:
        need(type(d) is dict and set(d)=={'id','label','op','left','right'} and ident(d['id']) and d['id'] not in ids and text(d['label']) and type(d['op']) is str and d['op'] in OPS and d['left'] in numeric and d['right'] in numeric,'invalid or forward derived reference')
        ids.add(d['id']);numeric.add(d['id'])
    for r in q['rules']:
        need(type(r) is dict and set(r)=={'id','label','op','left','right'} and ident(r['id']) and r['id'] not in ids and text(r['label']) and type(r['op']) is str and r['op'] in CMPS and r['left'] in numeric and r['right'] in numeric,'invalid rule')
        ids.add(r['id'])
    return q
def evaluate(q,h,values):
    need(type(values) is dict and set(values)=={f['id'] for f in q['fields']},'exact input fields required')
    v={}
    for f in q['fields']:
        k=f['id'];x=values[k]
        if f['kind']=='integer':need(type(x) is int and f['min']<=x<=f['max'],'invalid integer: '+k)
        else:need(type(x) is str and x in {c['id'] for c in f['choices']},'invalid choice: '+k)
        v[k]=x
    derived={}
    for d in q['derived']:
        a,b=v[d['left']],v[d['right']];op=d['op']
        z=a+b if op=='add' else a-b if op=='subtract' else min(a,b) if op=='min' else max(a,b)
        need(abs(z)<=1000000,'derived value exceeds bound');v[d['id']]=z;derived[d['id']]=z
    rules={}
    for r in q['rules']:
        a,b=v[r['left']],v[r['right']];rules[r['id']]=a==b if r['op']=='eq' else a<=b if r['op']=='le' else a>=b
    return {'schema':SCHEMA,'credit':CREDIT,'spec_sha256':h,'inputs':values,'derived':derived,'rules':rules,'status':'pass' if all(rules.values()) else 'review'}
SCRIPT=r"""
'use strict';
const byId = id => document.getElementById(id);
const sorted = o => Array.isArray(o) ? o.map(sorted) : o !== null && typeof o === 'object' ? Object.fromEntries(Object.keys(o).sort().map(k=>[k,sorted(o[k])])) : o;
function run() {
  const values=Object.create(null), v=Object.create(null), derived=Object.create(null), rules=Object.create(null);
  for (const f of CONFIG.spec.fields) {
    const raw=byId('field-'+f.id).value;
    let x=raw;
    if (f.kind==='integer') {
      if (!/^-?(0|[1-9][0-9]*)$/.test(raw)) throw Error('Invalid integer: '+f.id);
      x=Number(raw);
      if (!Number.isSafeInteger(x)||x<f.min||x>f.max) throw Error('Invalid integer: '+f.id);
    } else if (!f.choices.some(c=>c.id===x)) throw Error('Invalid choice: '+f.id);
    values[f.id]=x;v[f.id]=x;
  }
  for (const d of CONFIG.spec.derived) {
    const a=v[d.left],b=v[d.right];
    const z=d.op==='add'?a+b:d.op==='subtract'?a-b:d.op==='min'?Math.min(a,b):Math.max(a,b);
    if (Math.abs(z)>1000000) throw Error('Derived value exceeds bound');
    v[d.id]=z;derived[d.id]=z;
  }
  for (const r of CONFIG.spec.rules) {
    const a=v[r.left],b=v[r.right];
    rules[r.id]=r.op==='eq'?a===b:r.op==='le'?a<=b:a>=b;
  }
  const result={schema:'shiftpanel.formstudio.v1',credit:CONFIG.credit,spec_sha256:CONFIG.pin,inputs:values,derived:derived,rules:rules,status:Object.values(rules).every(Boolean)?'pass':'review'};
  byId('result').value=JSON.stringify(sorted(result),null,2)+'\n';
  byId('detail').textContent=[...CONFIG.spec.derived.map(d=>d.label+': '+derived[d.id]),...CONFIG.spec.rules.map(r=>r.label+': '+(rules[r.id]?'pass':'review'))].join('\n');
  byId('status').textContent='Worksheet '+result.status+'. Copy the result JSON manually if you want to keep it.';
  byId('status').dataset.state=result.status;
}
function clearReceipt(){byId('detail').textContent='';byId('result').value='';byId('status').textContent='Not evaluated.';byId('status').dataset.state='empty';}
byId('form').addEventListener('submit', e=>{e.preventDefault();clearReceipt();try{run();}catch(err){byId('status').textContent=err.message;byId('status').dataset.state='error';}});
for(const f of CONFIG.spec.fields) byId('field-'+f.id).addEventListener('input',clearReceipt);
byId('form').addEventListener('reset',clearReceipt);
"""
def page(q,h):
    cfg=json.dumps({'spec':q,'pin':h,'credit':CREDIT},sort_keys=True,ensure_ascii=True,allow_nan=False).replace('<','\\u003c')
    js='const CONFIG = '+cfg+';\n'+SCRIPT
    csp=base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()
    esc=lambda s:html.escape(s,quote=True)
    out='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'sha256-'+csp+'\'; form-action \'none\'; base-uri \'none\'"><title>'+esc(q['title'])+'</title></head><body><main><h1>'+esc(q['title'])+'</h1><p>'+esc(q['description'])+'</p><p>'+esc(CREDIT)+'</p><form id="form" novalidate>'
    for f in q['fields']:
        k='field-'+f['id'];out+='<p><label for="'+k+'">'+esc(f['label'])+'</label> '
        if f['kind']=='integer':out+='<input id="'+k+'" inputmode="numeric" type="text" autocomplete="off" required><small> '+str(f['min'])+' through '+str(f['max'])+'</small>'
        else:out+='<select id="'+k+'" required><option value="">Choose...</option>'+''.join('<option value="'+c['id']+'">'+esc(c['label'])+'</option>' for c in f['choices'])+'</select>'
        out+='</p>'
    out+='<button type="submit">Evaluate</button> <button type="reset">Clear</button></form><p id="status" aria-live="polite" data-state="empty">Not evaluated.</p><h2>Worksheet details</h2><pre id="detail"></pre><label for="result">Local result JSON (copy manually)</label><br><textarea id="result" readonly rows="16" cols="42"></textarea></main><script>'+js+'</script></body></html>\n'
    return out.encode()
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    for n in ('render','evaluate','verify','verify-page'):
        a=s.add_parser(n);a.add_argument('spec',type=Path);a.add_argument('--pin',required=True)
        if n=='evaluate':a.add_argument('inputs',type=Path);a.add_argument('output',type=Path)
        else:a.add_argument('output',type=Path)
    q=p.parse_args()
    try:
        b=read(q.spec,q.pin);x=spec(b)
        if q.cmd=='render':save(q.output,page(x,q.pin));out={'sha256':sha(q.output.read_bytes())}
        elif q.cmd=='evaluate':v=evaluate(x,q.pin,parse(read(q.inputs)));save(q.output,dump(v));out={'sha256':sha(q.output.read_bytes()),'status':v['status']}
        elif q.cmd=='verify':
            raw=read(q.output);v=parse(raw);need(type(v) is dict and 'inputs' in v,'invalid result');expected=dump(evaluate(x,q.pin,v['inputs']));need(raw==expected,'result differs from exact replay');out={'verified':True,'sha256':sha(raw)}
        else:
            raw=read(q.output);need(raw==page(x,q.pin),'compiled page differs from exact replay');out={'verified':True,'sha256':sha(raw)}
        print(json.dumps({'credit':CREDIT,**out},sort_keys=True));return 0
    except (ValueError,TypeError,KeyError,OSError,OverflowError,RecursionError) as e:print('ShiftPanel FormStudio: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
