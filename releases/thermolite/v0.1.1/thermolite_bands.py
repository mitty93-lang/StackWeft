"""Offline empirical error bands and subsequent sensor outcome checks."""
import argparse, csv, json, sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import thermolite as core

ARCHIVE = "c270da7bca968dba4c117c3580b56d49a5031afea5cbf483951aa21f174545fa"
WEIGHTS = "e7cca776f415d3a7faf0a71eeaf60b9dd2b72f32563e19d852a45c93210fc928"
STUDY = "6e788835634b8bf73ed025f971eb484238c3b29f68f9115b349075da16afa480"
METHODS = ("estimate_c", "drift_c")


def take(path, limit):
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("input exceeds byte bound")
    return raw


def integer(c):
    return int((Decimal(str(c)) * 1_000_000).to_integral_value(rounding=ROUND_HALF_UP))


def forecast(raw, wb):
    pin = core.digest(wb)
    if pin != WEIGHTS:
        raise ValueError("only exact published v0.1.0 weights are supported")
    return core.forecast(core.read_csv(raw), json.loads(wb), core.digest(raw), pin)


def group(f, outcomes):
    days = {}
    unavailable = 0
    for r in f["samples"]:
        if "target_utc" not in r:
            continue
        if r["status"] != "model":
            unavailable += 1
            continue
        actual = outcomes.get(r["target_utc"])
        if actual is not None:
            days.setdefault(r["target_utc"][:10], []).append(
                tuple(abs(integer(r[m]) - integer(actual)) for m in METHODS))
    return days, unavailable


def empirical_radius(values):
    """Nearest-rank 90th percentile, measured in integer millionths Celsius."""
    n = len(values)
    if not n:
        raise ValueError("no supported calibration outcomes")
    return sorted(values)[(9*n+9)//10-1]


def review(days, radii):
    return {"days": len(days), "rows": sum(map(len, days.values())),
            "inside_rows": [sum(row[i] <= radius for values in days.values() for row in values)
                            for i,radius in enumerate(radii)],
            "all_available_rows_inside_day": [sum(all(row[i] <= radius for row in values) for values in days.values())
                                              for i,radius in enumerate(radii)]}


def study(archive, wb, evaluation):
    if core.digest(archive) != ARCHIVE or core.digest(wb) != WEIGHTS:
        raise ValueError("source archive or model does not match the pinned original")
    a,b = core.source(archive)
    cut = evaluation["first_development_day"]
    pre = {t:r for t,r in a.items() if t.date().isoformat() >= cut}
    def cohort(d):
        z = core.serialize_csv(d)
        return group(forecast(z, wb), {core.timestamp(t):v[0] for t,v in d.items()})
    dev,dmiss = cohort(pre)
    test,tmiss = cohort(b)
    radii = [empirical_radius([r[i] for day in dev.values() for r in day]) for i in range(2)]
    return {"schema":"thermolite.empirical-bands.v1","methods":list(METHODS),
            "radius_micro_c":radii,"target_percentile_nearest_rank":90,
            "calibration_first_date":cut,"calibration":review(dev,radii),
            "calibration_outside_support":dmiss,"later":review(test,radii),
            "later_outside_support":tmiss,"source_sha256":ARCHIVE,"weights_sha256":WEIGHTS}


def apply(f, c, o=None):
    radii = c["radius_micro_c"]
    out = []
    for r in f["samples"]:
        row = {"origin_utc":r["origin_utc"],"status":r["status"]}
        if "target_utc" in r:
            row["target_utc"] = r["target_utc"]
        row["bands_micro_c"] = {}
        if r["status"] == "model":
            for method, radius in zip(METHODS, radii):
                point = integer(r[method])
                row["bands_micro_c"][method] = [point-radius,point+radius]
        if o is not None:
            v = o.get(row.get("target_utc"))
            measured = integer(v) if v is not None else None
            row["measured_micro_c"] = measured
            row["inside"] = {m:lo <= measured <= hi for m,(lo,hi) in row["bands_micro_c"].items()} if measured is not None else {}
        out.append(row)
    return {"schema":"thermolite.band-review.v1","input_sha256":f["input_sha256"],
            "weights_sha256":f["weights_sha256"],"scope":"empirical_one_home_not_a_coverage_guarantee",
            "records":out}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest="command",required=True)
    a=s.add_parser("reproduce");a.add_argument("archive",type=Path)
    for command in ("bands","audit"):
        a=s.add_parser(command);a.add_argument("input",type=Path)
        if command=="audit":
            a.add_argument("prior_bands",type=Path);a.add_argument("outcomes",type=Path)
    a=p.parse_args(argv);d=Path(__file__).with_name("verified-run")
    try:
        wb=take(d/"weights.json",32768)
        if a.command=="reproduce":
            result=study(take(a.archive,1_000_000), wb, json.loads(take(d/"evaluation.json",32768)))
        else:
            calibration=take(d/"band-study.json",32768)
            if core.digest(calibration)!=STUDY:
                raise ValueError("calibration differs from the exact release")
            c=json.loads(calibration)
            f=forecast(take(a.input,2_000_000), wb)
            result={**apply(f,c),"band_study_sha256":STUDY}
            if a.command=="audit":
                old=take(a.prior_bands,64_000_000)
                if old!=core.render(result).encode():
                    raise ValueError("saved bands differ from exact forecast replay")
                ob=take(a.outcomes,2_000_000)
                result={**apply(f,c,{core.timestamp(t):v for t,v in core.outcomes(ob).items()}),"band_study_sha256":STUDY,
                        "bands_sha256":core.digest(old),"outcomes_sha256":core.digest(ob)}
        print(core.render(result),end="")
    except (ValueError,OSError,TypeError,KeyError,csv.Error,core.zipfile.BadZipFile) as e:
        print(f"thermolite bands: {e}",file=sys.stderr);return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
