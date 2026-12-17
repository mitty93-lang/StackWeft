"""Audit a later NOAA data vintage and replay all frozen reference models without refitting."""
import json
from pathlib import Path
import climateindex as base

ROOT=Path(__file__).resolve().parent
WEIGHTS="737e51917e09776667e769853ba016f342d1015a75727bc02aa1825f1edda495"
ORIGINAL="04b45e47780a71d53d84e67aa1f6bb7629a4bbb5344972236bbba519f5578bf2"
FOLLOWUP="6e64337822c03dd2ef01c8039eba2ce88240d1b0ebc7eecd41baf34939137e6d"
SEPARATE="2827a1e5e1f53220024ff863cf6b230c9e93a4307d8ff26042f54bc5c0c0039e"
SOURCE_2025=base.SOURCE.replace("1895-2024","1895-2025")
SOURCE_SEPARATE=base.SOURCE.replace("1895-2024","2025-2025")

def options(p,command):
    if command=="vintage-verify":p.add_argument("receipt",type=Path)
    p.add_argument("--old",type=Path,default=base.DEFAULT_DATA)
    p.add_argument("--extended",type=Path,default=ROOT/"data/noaa-conus-2025-extension.csv")
    p.add_argument("--separate",type=Path,default=ROOT/"data/noaa-conus-2025-separate.csv")
    p.add_argument("--frozen-weights",type=Path,default=base.DEFAULT_MODEL)

def bounds(rows,first,last):
    if min(rows)!=base.period(first) or max(rows)!=base.period(last):
        raise ValueError("unexpected NOAA vintage dates")

def audit(a):
    hp,old=base.source_table(a.old,ORIGINAL)
    hn,new=base.source_table(a.extended,FOLLOWUP)
    hs,extra=base.source_table(a.separate,SEPARATE)
    bounds(old,"1895-01","2024-12")
    bounds(new,"1895-01","2025-12")
    bounds(extra,"2025-01","2025-12")
    if {m:new[m] for m in new.keys()-old.keys()}!=extra:
        raise ValueError("independent NOAA query disagrees on the later 12 months")
    model,hw=base.load_model(a.frozen_weights)
    if hw!=WEIGHTS or model["source_sha256"]!=hp or model["default"]!="pooled":
        raise ValueError("not the exact previously published frozen weights")
    delta=[{"month":base.label(m),"old_f":t,"new_f":new[m],"delta_f":round(new[m]-t,8)}
           for m,t in sorted(old.items()) if t!=new[m]]
    rows=[{"month":base.label(m),"observed_f":x,
           "reference_f":{k:base.prediction(model["coefficients"][k],m,model["fit_end"]) for k in base.METHODS}}
          for m,x in sorted(extra.items())]
    score=base.score(model["coefficients"],extra,model["fit_end"],2025,2025)
    baseline=score["mae_f"]["linear40"];selected=score["mae_f"]["pooled"]
    return {"schema":"climateindex.vintage-audit.v1","series":base.SERIES,"unit":"degF","doi":base.DOI,
            "source_provider":"NOAA National Centers for Environmental Information",
            "sources":[{"role":"prior","sha256":hp,"url":base.SOURCE,"rows":len(old)},
                       {"role":"extended","sha256":hn,"url":SOURCE_2025,"rows":len(new)},
                       {"role":"separate_query_same_provider","sha256":hs,"url":SOURCE_SEPARATE,"rows":len(extra)}],
            "overlap":{"months":len(old),"recorded_values_changed":len(delta),"changes":delta},
            "later":{"period":["2025-01","2025-12"],"metrics":score,"rows":rows,
                     "archive_independent_query_same_source_verified":True,
                     "pooled_minus_linear40_mae_f":round(selected-baseline,8)},
            "frozen":{"weights_sha256":hw,"fit_through_year":model["fit_end"],
                      "original_holdout_through_year":model["test_end"],"selected_method":model["default"],
                      "refit_performed":False,"default_changed":False},
            "scope":"one retrospective year of monthly national CONUS observations; not a forecast or agency endorsement",
            "maintainer":base.AUTHOR}

def run(a):
    report=audit(a)
    if a.cmd=="vintage-audit":return report
    if a.receipt.stat().st_size>1_000_000:
        raise ValueError("receipt exceeds bounded size")
    raw=a.receipt.read_bytes()
    if raw!=base.format_json(report).encode("utf8"):
        raise ValueError("receipt differs from exact vintage/model replay")
    return {"status":"verified_frozen_vintage_audit","receipt_sha256":base.digest(raw),
            "overlap_months":report["overlap"]["months"],"later_months":report["later"]["metrics"]["rows"],
            "refit_performed":False,"default_changed":False}
