"""CanaryWeft: compare two model versions over identical measured cases."""
import argparse
import csv
import json
from collections import defaultdict
from decimal import Decimal, DecimalException, localcontext
from pathlib import Path
import sys

ATTR = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
FIELDS = ["case_id", "segment", "observed", "baseline", "candidate"]


def number(s):
    if len(s) > 30:
        raise ValueError("overlong numeric field")
    x = Decimal(s)
    if not x.is_finite() or abs(x) > 10**12 or (x and abs(x.adjusted()) > 20):
        raise ValueError("input outside supported numeric range")
    return x


def gate(path, maximum, minimum):
    with localcontext() as context:
        context.prec = 72
        return compare(path, maximum, minimum)


def compare(path, maximum, minimum):
    if path.stat().st_size > 32_000_000:
        raise ValueError("input exceeds 32 MB")
    accum = defaultdict(lambda: [0, Decimal(0), Decimal(0), 0])
    seen = set()
    with path.open(newline="",encoding="utf-8") as f:
        data = csv.reader(f,strict=True)
        if next(data,None) != FIELDS:
            raise ValueError("expected CSV headers " + ",".join(FIELDS))
        for line,row in enumerate(data,2):
            if len(row)!=5:
                raise ValueError(f"line {line}: expected five columns")
            case,segment,truth,baseline,candidate = row
            if (not case or not segment or case != case.strip() or segment != segment.strip()
                    or len(case)>200 or len(segment)>200 or any(ord(c)<32 for c in case+segment) or case in seen):
                raise ValueError(f"line {line}: duplicate or invalid case ID or segment")
            seen.add(case)
            if len(seen)>250_000:
                raise ValueError("input exceeds 250,000 rows")
            try:
                y,b,c = map(number,(truth,baseline,candidate))
            except (ValueError,DecimalException) as exc:
                raise ValueError(f"line {line}: {exc}") from exc
            eb,ec = abs(y-b),abs(y-c)
            a=accum[segment]
            a[0]+=1
            a[1]+=eb
            a[2]+=ec
            a[3]+=ec>eb
            if len(accum)>1000:
                raise ValueError("input exceeds 1,000 segments")
    if not seen:
        raise ValueError("no cases")
    def row(values):
        count,b,c,worse=values
        delta=(c-b)/count
        status="insufficient" if count<minimum else "regression" if c-b>maximum*count else "pass"
        return {"cases":count,"baseline_mae":str(b/count),"candidate_mae":str(c/count),
                "candidate_minus_baseline_mae":str(delta),"worse_cases":worse,"status":status}
    groups={g:row(v) for g,v in sorted(accum.items())}
    overall=row([sum(v[i] for v in accum.values()) for i in range(4)])
    passed=overall["status"]=="pass" and all(g["status"]=="pass" for g in groups.values())
    return {"passed":passed,"max_mae_increase":str(maximum),"min_cases_per_segment":minimum,
            "overall":overall,"segments":groups}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv",type=Path)
    p.add_argument("--max-mae-increase",default="0")
    p.add_argument("--min-cases",type=int,default=30)
    a=p.parse_args()
    print(ATTR,file=sys.stderr)
    try:
        limit = number(a.max_mae_increase)
        if limit<0 or not 1<=a.min_cases<=250_000:
            raise ValueError("threshold must be nonnegative and minimum count must be 1–250,000")
        report=gate(a.csv,limit,a.min_cases)
        print(json.dumps(report,indent=2,ensure_ascii=True))
        return 0 if report["passed"] else 1
    except (OSError,ValueError,DecimalException,csv.Error) as exc:
        print(f"CanaryWeft: {exc}",file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())
