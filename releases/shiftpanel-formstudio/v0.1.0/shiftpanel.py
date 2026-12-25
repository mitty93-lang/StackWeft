"""Fit a bounded observed-order model and build a standalone inspection form."""
import argparse
import base64
import csv
import hashlib
import html
import io
import json
import math
import statistics
import sys
from pathlib import Path

CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
FIELDS=('weekday','previous','recent_median')

def dump(data):
    return (json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()

def sha(raw):return hashlib.sha256(raw).hexdigest()

def rows(raw):
    data=list(csv.reader(io.StringIO(raw.decode('utf-8-sig')),delimiter=';',strict=True))
    if len(data)!=61 or len(data[0])!=13 or not data[0][-1].startswith('Target'):
        raise ValueError('unsupported source CSV layout')
    out=[]
    for i,r in enumerate(data[1:],1):
        if len(r)!=13:raise ValueError('bad observed source row')
        weekday,qty=int(r[1]),float(r[-1])
        if not 2<=weekday<=6 or not math.isfinite(qty) or qty<=0:raise ValueError('invalid observed row')
        out.append((i,weekday,qty))
    return out

def signals(seq):
    return [(i,{'weekday':day,'previous':seq[i-2][2],
               'recent_median':statistics.median(x[2] for x in seq[i-6:i-1])},qty)
            for i,day,qty in seq if i>5]

def train(raw):
    seq=signals(rows(raw)); tr=[s for s in seq if s[0]<=36]; dev=[s for s in seq if 36<s[0]<=48]
    test=[s for s in seq if s[0]>48]
    base=statistics.median(x[2] for x in tr)
    perday={str(d):statistics.median(y for i,x,y in tr if x['weekday']==d) for d in range(2,7)}
    m={'schema':'stackweft.shiftpanel.model.v1','source_sha256':sha(raw),'attribution':CREDIT,
       'weekday_medians':perday,'train_median':base}
    choices=[]
    for weekly in (0.0,.25,.5,.75,1.0):
        guess=dict(m,weekday_weight=weekly)
        choices.append((statistics.mean(abs(forecast(guess,x)['estimate']-y) for _,x,y in dev),weekly))
    m['weekday_weight']=min(choices)[1]
    hold=[]
    for i,x,y in test:
        got=forecast(m,x)['estimate']
        hold.append({'row':i,'actual':y,'estimate':got,'train_median':base,'previous':x['previous'],
                     'weekday_median':perday[str(x['weekday'])]})
    e={'source_sha256':sha(raw),'train_records':len(tr),'validation_records':len(dev),'heldout_records':len(test),
       'heldout_sha256':sha(dump(test)),'weekday_weight':m['weekday_weight'],
       'holdout':{k:round(statistics.mean(abs(x[k]-x['actual']) for x in hold),6)
                  for k in ('estimate','train_median','previous','weekday_median')},
       'records':hold}
    return m,e,test[0][1]

def forecast(w,form):
    if w.get('schema')!='stackweft.shiftpanel.model.v1' or set(form)!=set(FIELDS):
        raise ValueError('unexpected model or form fields')
    weekday=form['weekday']; previous=form['previous']; recent=form['recent_median']
    if type(weekday) is not int or not 2<=weekday<=6:
        raise ValueError('weekday must be an integer from 2 (Monday) through 6 (Friday)')
    if any(type(x) not in (int,float) or not 0<=x<=10000 for x in (previous,recent)):
        raise ValueError('prior-volume values must be finite archive units from 0 through 10000')
    a=w['weekday_weight']; p=(a*w['weekday_medians'][str(weekday)]+(1-a)*recent)
    return {'estimate':round(p,3),'previous_comparator':round(previous,3),
            'delta_from_previous':round(p-previous,3),'unit':'archive units'}

JS=r"""
const byId = (id) => document.getElementById(id);
const f = byId("panel"), out = byId("answer");
const fields = ["weekday", "previous", "recent_median"];
function report(event) {
  event.preventDefault();
  try {
    const vals = fields.map(k => {
      const v = byId(k).value;
      if (v.trim() === "") throw Error("Complete all three fields.");
      return Number(v);
    });
    const [d,p,r] = vals;
    if (!Number.isInteger(d) || d < 2 || d > 6) throw Error("Weekday must be an integer from 2 through 6.");
    if (![p,r].every(v => Number.isFinite(v) && v >= 0 && v <= 10000))
      throw Error("Prior volumes must be between 0 and 10000 archive units.");
    const q = CONFIG.model.weekday_weight;
    const y = q * CONFIG.model.weekday_medians[String(d)] + (1-q)*r;
    out.textContent = "Estimate: " + y.toFixed(3) + " archive units. Previous: " + p.toFixed(3) + ".";
    out.dataset.state = "ok";
  } catch (e) {
    out.textContent = e.message;
    out.dataset.state = "error";
  }
}
f.addEventListener("submit",report);
const scenario = new URLSearchParams(location.search).get("example");
if (scenario === "archive" || scenario === "invalid") {
  for (const k of fields) byId(k).value = CONFIG.example[k];
  if (scenario === "invalid") byId("weekday").value = 9;
  f.requestSubmit();
}
"""

def page(w,spec,ex):
    forecast(w,ex)
    if set(spec)!=set(('title','description','labels')) or set(spec['labels'])!=set(FIELDS):
        raise ValueError('unsupported panel specification')
    texts=[spec['title'],spec['description'],*spec['labels'].values()]
    if any(not isinstance(x,str) or not x.strip() or len(x)>220 for x in texts):
        raise ValueError('panel labels must be nonempty text of up to 220 characters')
    browser_model={k:w[k] for k in ('weekday_weight','weekday_medians')}
    js='const CONFIG = '+dump({'model':browser_model,'example':ex}).decode().replace('<','\\u003c')+';\n'+JS
    csp=base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()
    esc=lambda x:html.escape(x,quote=True)
    fields=''.join(f'<p><label for="{k}">{esc(spec["labels"][k])}</label> <input required id="{k}" type="number" step="any"></p>\n' for k in FIELDS)
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" '
            f'content="default-src \'none\'; script-src \'sha256-{csp}\'; form-action \'none\'; base-uri \'none\'">'
            f'<title>{esc(spec["title"])}</title></head><body><main>\n'
            f'<h1>{esc(spec["title"])}</h1><p>{esc(spec["description"])}</p><form id="panel" novalidate>\n'
            f'{fields}<button type="submit">Estimate</button></form><output id="answer" aria-live="polite"></output>'
            f'<p>Offline archive model. {esc(CREDIT)}.</p></main><script>{js}</script></body></html>\n').encode()

def load(p):
    with p.open('rb') as f: raw=f.read(64_001)
    if len(raw)>64_000: raise ValueError('input exceeds JSON budget')
    def pairs(items):
        d={}
        for k,v in items:
            if k in d: raise ValueError('duplicate JSON field')
            d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs)

def save(path,raw):
    with path.open('xb') as f:f.write(raw)

def cli():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    for cmd,names in [('train',['csv','output']),('estimate',['weights','scenario','output']),
                      ('render',['weights','spec','scenario','output'])]:
        s=sub.add_parser(cmd)
        for key in names:s.add_argument(key,type=Path)
    a=p.parse_args()
    try:
        if a.action=='train':
            with a.csv.open('rb') as f: raw=f.read(100_001)
            if len(raw)>100_000: raise ValueError('CSV exceeds input budget')
            m,e,x=train(raw)
            a.output.mkdir()
            for k,v in [('weights.json',m),('evaluation.json',e),('example.json',x),('example-result.json',forecast(m,x))]:
                save(a.output/k,dump(v))
        elif a.action=='estimate':
            save(a.output,dump(forecast(load(a.weights),load(a.scenario))))
        else:
            save(a.output,page(load(a.weights),load(a.spec),load(a.scenario)))
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, csv.Error, OverflowError) as e:
        print(f'ShiftPanel: {e}',file=sys.stderr);return 2
    return 0

if __name__=='__main__':raise SystemExit(cli())
