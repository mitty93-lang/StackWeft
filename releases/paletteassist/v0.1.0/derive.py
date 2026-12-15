"""Recreate the exact demonstration fixtures from the independently pinned compiled source."""
import argparse,hashlib,re
from pathlib import Path
from paletteassist import dump,run
PIN='18a105d7cb38e01e5ed0ca255c092992a2e211b39594a7fa57262bfc6fc4ea9c'
VAR='primary secondary success danger warning info light dark'.split()
def fixtures(source,out):
    b=source.read_bytes()
    if hashlib.sha256(b).hexdigest()!=PIN:raise ValueError('unexpected authoritative CSS digest')
    s=b.decode(); observed={'schema':'paletteassist.plan.v1','tokens':{},'checks':[]}
    for v in VAR:
        block=re.search(r'^\.btn-'+v+r' \{\n(.*?)^\}',s,re.M|re.S).group(1)
        vals=dict(re.findall(r'^  --bs-btn-([a-z-]+): (#[0-9a-f]{3,6});$',block,re.M))
        def color(k):
            c=vals[k]
            return '#'+''.join(x*2 for x in c[1:]) if len(c)==4 else c
        for state,prefix in [('default',''),('hover','hover-'),('active','active-')]:
            f,g=v+'-'+state+'-fg',v+'-'+state+'-bg'
            observed['tokens'][f]={'current':color(prefix+'color'),'alternatives':[],'importance':1}
            observed['tokens'][g]={'current':color(prefix+'bg'),'alternatives':[],'importance':1}
            observed['checks'].append({'id':v+'-'+state,'foreground':f,'background':g,'rule':'text-aa'})
    # Explicitly a proposed branding change, not upstream output: one label token per variant.
    proposed={'schema':observed['schema'],'tokens':{},'checks':[]}
    for r in observed['checks']:
        v=r['id'].split('-')[0]; f=v+'-label'
        proposed['tokens'][r['background']]=observed['tokens'][r['background']]
        proposed['tokens'][f]={'current':'#ffffff','alternatives':['#000000'],'importance':1}
        proposed['checks'].append({**r,'foreground':f})
    out.mkdir(exist_ok=True)
    data={'compiled.json':observed,'proposed.json':proposed,'compiled-result.json':run(observed,False),'proposal-repair.json':run(proposed,True)}
    for k,v in data.items():(out/k).write_bytes(dump(v))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('css',type=Path);p.add_argument('out',type=Path);a=p.parse_args();fixtures(a.css,a.out)
