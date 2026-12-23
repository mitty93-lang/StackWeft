"""Matched complete offline bulk score benchmark with exact native parity."""
import argparse, json, sys, tempfile, platform, sqlite3, subprocess, tracemalloc
from contextlib import closing
from pathlib import Path
from time import perf_counter_ns
import localbatch as b, bulk_files, bulk_score
from demo_workflow import cmd,native
from benchmark import stats
H=Path(__file__).resolve().parent
def run(loops):
    d=H/'demo';pins=b.decode((d/'pins.json').read_bytes())
    fs={'sparseloom':[d/'sparseloom-batch.json'],'weightvault':sorted(d.glob('weightvault-batch-*.json'))}
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp);db=w/'benchmark.sqlite';cmd(db,'init')
        inputs=[]
        for name,paths in fs.items():
            pkg=d/'models'/(name+'-published');cmd(db,'register',name,'published',pkg,'--pin',pins[name+'-published']);cmd(db,'promote',name,'published')
            inputs.append(dict(model=name,version='published',model_pin=pins[name+'-published'],files=[dict(name=p.name,format='native-json',sha256=b.digest(p.read_bytes())) for p in paths]))
        sp=b.sp.Classifier(b.decode((d/'models/sparseloom-published/weights.json').read_bytes()))
        _,wm,coef=b.wv.qualify(d/'models/weightvault-published')
        def direct_resident():
            sr=b.decode(fs['sparseloom'][0].read_bytes())['rows']
            wr=[r for p in fs['weightvault'] for r in b.decode(p.read_bytes())['rows']]
            return {'sparseloom':{'predictions':[sp.predict(r) for r in sr]},'weightvault':{'model':wm['mode'],'rows':[{'historical_reference_reactions':b.wv.value(coef,wm['mode'],r['type'],r['hour'],r['weekend'])} for r in wr]}}
        def direct_cli():
            result={}
            for n,paths in fs.items():
                pkg=d/'models'/(n+'-published');parts=[native(n,pkg,p,w) for p in paths]
                f='predictions' if n=='sparseloom' else 'rows'
                result[n]={f:[item for part in parts for item in part[f]]}
                if n=='weightvault':result[n]['model']=parts[0]['model']
            return result
        expected=direct_cli();assert direct_resident()==expected
        def check(result):
            assert result['rows']==4213 and {m['model']:m['result'] for m in result['models']}==expected
        def manifest(batch):
            raw=b.enc(dict(schema='stackweft.bulk-files.v1',batch=batch,inputs=inputs))
            return raw,b.digest(raw)
        def warm(c,batch):
            raw,pin=manifest(batch);src,_=bulk_files.load(d,raw,pin);check(bulk_score.score(c,src,b.digest(src)))
        def cold(batch):
            raw,pin=manifest(batch);p=w/f'{batch}.json';p.write_bytes(raw)
            out=subprocess.run([sys.executable,'-B',str(H/'bulk_files.py'),str(db),str(d),str(p),'--pin',pin],check=True,capture_output=True,timeout=90)
            check(b.decode(out.stdout)['native_result'])
        cold_times=[];native_cold=[];warm_times=[];native_warm=[]
        with closing(b.open_db(db)) as c:
            warm(c,'warmup')
            for i in range(loops):
                for fn,arr in ((lambda:direct_resident(),native_warm),(lambda:warm(c,'warm-'+str(i)),warm_times)):
                    t=perf_counter_ns();out=fn();arr.append(perf_counter_ns()-t)
                    if out is not None:assert out==expected
            peaks={}
            for label,fn in [('localbatch_group_warm',lambda:warm(c,'mem-warm')),('native_resident',direct_resident)]:
                tracemalloc.start();out=fn();_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();peaks[label]=peak
                if out is not None:assert out==expected
        for i in range(loops):
            t=perf_counter_ns();assert direct_cli()==expected;native_cold.append(perf_counter_ns()-t)
            t=perf_counter_ns();cold('cold-'+str(i));cold_times.append(perf_counter_ns()-t)
        # Linux high-water mark: largest single completed child, separately for each path.
        rss={}
        if sys.platform.startswith('linux'):
            for label in ('bulk','native'):
                raw,pin=manifest('rss-'+label);p=w/('rss-'+label+'.json');p.write_bytes(raw)
                code="""import resource,subprocess,sys\nfrom pathlib import Path\nfrom demo_workflow import native\nmode,db,d,p,pin,w=sys.argv[1:]\nd=Path(d);w=Path(w)\nif mode=='bulk':\n subprocess.run([sys.executable,'-B','bulk_files.py',db,str(d),p,'--pin',pin],check=True,stdout=subprocess.DEVNULL)\nelse:\n for n,files in [('sparseloom',[d/'sparseloom-batch.json']),('weightvault',sorted(d.glob('weightvault-batch-*.json')))]:\n  for f in files:native(n,d/'models'/(n+'-published'),f,w)\nprint(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)"""
                z=subprocess.run([sys.executable,'-B','-c',code,label,str(db),str(d),str(p),pin,str(w)],cwd=H,check=True,capture_output=True,timeout=90);rss[label]=int(z.stdout)
        return dict(schema='stackweft.bulk-performance.v1',attribution=b.CREDIT,rows=4213,datasets=5,os=platform.system(),machine=platform.machine(),python=platform.python_version(),sqlite=sqlite3.sqlite_version,parity_exact=True,cold_bulk_cli=stats(cold_times,4213),cold_native_five_cli=stats(native_cold,4213),warm_fresh_bulk_group=stats(warm_times,4213),warm_native_resident=stats(native_warm,4213),warm_peak_python_allocated_bytes=peaks,cold_peak_single_child_rss_kib_linux=rss,scope='fresh unique durable group vs direct scoring on the same exact rows; excludes registration; no network; warm native includes JSON input parsing; cold RSS is largest completed child')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--loops',type=int,default=5);a=p.parse_args()
    if not 5<=a.loops<=50:p.error('loops 5..50')
    sys.stdout.buffer.write(b.enc(run(a.loops)))
