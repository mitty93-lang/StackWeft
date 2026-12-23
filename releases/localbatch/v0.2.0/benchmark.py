"""Measure comparable batch paths on the same real held-out inputs, offline."""
import argparse
from contextlib import closing
import math
import platform
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from time import perf_counter_ns
import tracemalloc
import localbatch as b
from demo_workflow import cmd,native

H=Path(__file__).resolve().parent
def stats(values,rows):
    s=sorted(values);sz=len(s);unit=1_000_000
    return {"samples":sz,"rows_per_sample":rows,"p50_ms":round(s[math.ceil(.50*sz)-1]/unit,5),
            "p95_ms":round(s[math.ceil(.95*sz)-1]/unit,5),"rows_per_second":round(rows*1e9/(sum(s)/sz),2)}

def workload(model,w,loops):
    d=H/"demo";dpack=d/"models"/f"{model}-published"
    p=d/("sparseloom-batch.json" if model=="sparseloom" else "weightvault-batch-1.json")
    pm=b.decode(p.read_bytes())
    expected=native(model,dpack,p,w)
    n=len(pm["rows"])
    pin=b.decode((d/"pins.json").read_bytes())[f"{model}-published"]
    db=w/"bench.sqlite"
    cold=[[],[]];warm=[[],[]];peaks={}
    with closing(b.open_db(db,True)) as conn:
        b.register(conn,model,"published",dpack,pin);b.promote(conn,model,"published")
        if model=="sparseloom":
            sp=b.sp.Classifier(b.decode((dpack/"weights.json").read_bytes()))
            def f():return {"predictions":[sp.predict(z) for z in pm["rows"]]}
        else:
            _,x,coef=b.wv.qualify(dpack)
            def f():return {"model":x["mode"],"rows":[{"historical_reference_reactions":b.wv.value(coef,x["mode"],z["type"],z["hour"],z["weekend"])} for z in pm["rows"]]}
        def g(j):
            b.submit(conn,j,model,pm);return b.run(conn,j)["result"]
        assert f()==expected and g("warm-up")==expected
        for j in range(loops):
            for fn,vec in ((lambda:f(),warm[1]),(lambda:g(f"warm-{j}"),warm[0])):
                t=perf_counter_ns();o=fn();vec.append(perf_counter_ns()-t);assert o==expected
        for label,fn in (("localbatch_warm",lambda:g("warm-mem")),("native_resident",f)):
            tracemalloc.start()
            assert fn()==expected
            _,s=tracemalloc.get_traced_memory();tracemalloc.stop()
            peaks[label]=s
    for j in range(loops):
        for fn,vec in ((lambda:native(model,dpack,p,w),cold[1]),(lambda:(cmd(db,"submit",f"cold-{j}",model,p),cmd(db,"run",f"cold-{j}"))[1]["result"],cold[0])):
            t=perf_counter_ns();o=fn();vec.append(perf_counter_ns()-t);assert o==expected
    peak_rss={}
    if sys.platform.startswith("linux"):
        for mode in ("localbatch-cold","native-cold"):
            code='''import resource,sys
from pathlib import Path
from demo_workflow import native,cmd
mode,model,pack,source,workspace,db=sys.argv[1:]
if mode=="native-cold":
 native(model,Path(pack),Path(source),Path(workspace))
else:
 cmd(Path(db),"submit","cold-rss",model,Path(source))
 cmd(Path(db),"run","cold-rss")
print(max(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss))
'''
            q=subprocess.run([sys.executable,"-B","-c",code,mode,model,str(dpack),str(p),str(w),str(db)],cwd=H,capture_output=True,check=True,timeout=30)
            peak_rss[mode]=int(q.stdout.strip())
    return {"cold_localbatch_two_cli_processes":stats(cold[0],n),"cold_native_cli":stats(cold[1],n),
            "warm_localbatch_submit_run":stats(warm[0],n),"warm_resident_native":stats(warm[1],n),
            "warm_peak_python_allocated_bytes":peaks,"cold_peak_single_process_rss_kib_linux":peak_rss}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--loops",type=int,default=11)
    a=p.parse_args()
    if not 5<=a.loops<=50:p.error("loops must be 5–50")
    result={"attribution":b.CREDIT,"os":platform.system(),"machine":platform.machine(),"python":platform.python_version(),"sqlite":sqlite3.sqlite_version,
            "scope":"same measured carrier rows; localbatch includes persist/verify/queue/score/receipt; native benchmark reports its direct baseline; no network"}
    with tempfile.TemporaryDirectory(prefix="localbatch-benchmark") as t:
        result["models"]={}
        for n in ("sparseloom","weightvault"):
            w=Path(t,n);w.mkdir();result["models"][n]=workload(n,w,a.loops)
    sys.stdout.buffer.write(b.enc(result))
if __name__=="__main__":main()
