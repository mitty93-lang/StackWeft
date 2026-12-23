"""Reproduce the complete offline ClimateIndex retrospective data/reference audit."""
import argparse, csv, hashlib, io, json, sys, tempfile
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path
import climateindex as base, vintage_audit as v, error_account, month_sensitivity
H=Path(__file__).resolve().parent
def digest(b):return hashlib.sha256(b).hexdigest()
def work(out):
    if out.exists() or out.is_symlink():raise ValueError('new output directory required')
    # Native original training replays only the archived 1895-2024 vintage;
    # the frozen model and holdout are preserved unchanged.
    with tempfile.TemporaryDirectory() as td:
        retrained=Path(td)/'fit';base.train(base.DEFAULT_DATA,retrained)
        names=('weights.json','evaluation.json','catalogue.json','example-slice.json')
        for name in names:
            if (retrained/name).read_bytes()!=(H/'verified-run'/name).read_bytes():raise ValueError('exact original fit artifact mismatch: '+name)
    a=argparse.Namespace(old=base.DEFAULT_DATA,extended=H/'data/noaa-conus-2025-extension.csv',separate=H/'data/noaa-conus-2025-separate.csv',frozen_weights=base.DEFAULT_MODEL)
    vint=v.audit(a);raw=base.format_json(vint).encode()
    if raw!=(H/'evidence/vintage-audit.json').read_bytes():raise ValueError('frozen vintage replay mismatch')
    quarters=error_account.explain(raw);sensitivity=month_sensitivity.analyze(raw)
    def canon(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
    if canon(quarters)!=(H/'evidence/error-account.json').read_bytes() or canon(sensitivity)!=(H/'evidence/month-sensitivity.json').read_bytes():raise ValueError('retrospective account/sensitivity replay mismatch')
    _,rows=base.source_table(a.extended,v.FOLLOWUP);weights,_=base.load_model(a.frozen_weights)
    history=io.StringIO(newline='');w=csv.writer(history,lineterminator='\n');w.writerow(['month','observed_f','phase',*base.METHODS])
    years=defaultdict(lambda:defaultdict(list))
    for month,value in sorted(rows.items()):
        y=month//12;phase='development-fit' if y<=base.FIT_END else 'development' if y<=base.DEV_END else 'holdout' if y<=base.TEST_END else 'later-vintage'
        # Only held-out and later rows receive retrospective predictions from frozen post-development coefficients.
        values=[base.prediction(weights['coefficients'][k],month,weights['fit_end']) for k in base.METHODS] if phase in ('holdout','later-vintage') else []
        w.writerow([base.label(month),value,phase,*values] if values else [base.label(month),value,phase,*['']*len(base.METHODS)])
        for key,pred in zip(base.METHODS,values):
            years[y][key].append(abs(D(str(value))-D(str(pred))))
    yearly=io.StringIO(newline='');w=csv.writer(yearly,lineterminator='\n');w.writerow(['year','phase','months',*base.METHODS])
    for y,methods in sorted(years.items()):
        n=len(methods[base.METHODS[0]])
        w.writerow([y,'holdout' if y<=base.TEST_END else 'later-vintage',n,*[str((sum(methods[k],D(0))/D(n)).quantize(D('0.00000001'))) for k in base.METHODS]])
    files={'historical-months.csv':history.getvalue().encode(),'yearly-mae.csv':yearly.getvalue().encode(),'vintage-audit.json':raw,'error-account.json':canon(quarters),'month-sensitivity.json':canon(sensitivity),'frozen-evaluation.json':(H/'verified-run/evaluation.json').read_bytes()}
    receipt=dict(schema='climateindex.workbench.v1',author=base.AUTHOR,source_months=len(rows),historical_holdout_months=180,later_months=12,yearly_rows=len(years),methods=list(base.METHODS),reproduced_fit_artifacts=4,original_fit_reproduced_exact=True,default_changed=False,source_sha256=v.FOLLOWUP,weights_sha256=v.WEIGHTS,scope='Retrospective frozen historical reference audit, not future forecasting or model selection',files={name:digest(b) for name,b in files.items()})
    out.mkdir()
    for n,b in files.items():(out/n).write_bytes(b)
    (out/'receipt.json').write_bytes(canon(receipt))
    return receipt
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('new_directory',type=Path);a=p.parse_args()
    try:print(json.dumps(work(a.new_directory),sort_keys=True,indent=2))
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError) as e:p.exit(2,str(e)+'\n')
