"""Controlled, non-security output discrepancy with unchanged genuine inputs."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json,sys
import replay_check as r
from demo_workflow import demo,cmd

with TemporaryDirectory() as tmp:
    work=Path(tmp)/'demo';demo(work)
    src=Path(r.__file__).resolve().parents[1]/'original'/'demo'
    pins=json.loads((src/'pins.json').read_bytes())
    for model in ('sparseloom','weightvault'):
        name=model+'-pinned-before-switch'
        saved=work/(name+'.json')
        result=cmd(work/'demo.sqlite','result',name)
        saved.write_text(json.dumps(result))
        dataset=sorted(src.glob(model+'-batch*.json'))[0]
        pack=src/'models'/(model+'-published')
        pin=pins[model+'-published']
        args=['replay_check','--result',str(saved),'--batch',str(dataset),'--pack',str(pack),
              '--job',name,'--model',model,'--version','published','--pin',pin]
        _,_,_,runner=r.local.load_pack(pack,pin)
        observed=runner.score(json.loads(dataset.read_text()))
        assert observed==result['result']
        different={'fixture_only_comparison_output':True}
        out=StringIO();err=StringIO()
        # Vary only the returned value in this isolated functional test.
        with patch.object(type(runner),'score',return_value=different),patch.object(sys,'argv',args),redirect_stdout(out),redirect_stderr(err):
            rc=r.main()
        evidence=json.loads(out.getvalue())
        assert rc==1 and not err.getvalue() and evidence['receipt_consistent'] is True and evidence['native_replay_matches'] is False,evidence
        print(model,'valid receipt with disagreeing scorer returned exit 1')
