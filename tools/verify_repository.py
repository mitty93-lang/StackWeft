"""Verify checked-out StackWeft archives, catalogue, cards and model evidence."""
import argparse
import hashlib
import importlib.util
import json
import re
import statistics
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zipfile import BadZipFile, ZipFile

ATTR = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
REPO = "https://github.com/mitty93-lang/StackWeft/blob/"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def resolve(root, name):
    if not isinstance(name, str) or not name or "\\" in name or ":" in name or name.startswith("/") or any(p in ("", ".", "..") for p in name.split("/")):
        raise ValueError(f"invalid relative path: {name!r}")
    p = root
    for segment in name.split("/"):
        p = p / segment
        if p.is_symlink():
            raise ValueError(f"symlink is not permitted: {name}")
    if not p.resolve().is_relative_to(root.resolve()) or not p.is_file():
        raise ValueError(f"missing or out-of-scope file: {name}")
    return p


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def archive(root, entry):
    source = root / entry["source"]
    checksum = resolve(root, entry["source"] + "/SHA256SUMS").read_bytes()
    zpath = resolve(root, entry["zip"])
    require(sha(zpath.read_bytes()) == entry["sha256"], f"ZIP hash mismatch: {entry['zip']}")
    expected = {"SHA256SUMS": checksum}
    for line in checksum.decode("utf-8").splitlines():
        digest, name = line.split(maxsplit=1)
        name = name.removeprefix("./")
        require(re.fullmatch(r"[a-f0-9]{64}", digest) and name not in expected, "malformed or duplicate manifest row")
        data = resolve(root, entry["source"] + "/" + name).read_bytes()
        require(sha(data) == digest, f"source checksum mismatch: {name}")
        expected[name] = data
    require(source.is_dir(), "release source directory missing")
    with ZipFile(zpath) as z:
        require(len(z.namelist()) == len(expected) and set(z.namelist()) == set(expected), f"unexpected ZIP entries: {entry['zip']}")
        for name, data in expected.items():
            info = z.getinfo(name)
            require(info.file_size == len(data) and (info.external_attr >> 16) & 0o170000 != 0o120000,
                    f"ZIP file size or type mismatch: {name}")
            require(z.read(info) == data, f"ZIP member differs: {name}")
    return len(expected)


def local_link(root, url, commit):
    if commit == "55c463ff9df174cc8f7dabadf91582e9d2136dac":
        for name in ("tree-weights.json", "tree-evaluation.json"):
            relative = "releases/transitbench/v0.1.1/evidence/" + name
            if url == f"https://raw.githubusercontent.com/mitty93-lang/StackWeft/{commit}/{relative}":
                return resolve(root, relative)
    if commit == "9c193c010f0b3af86235a87315f5b10e216fc57e":
        for name in ("evidence/triage-weights.json", "evidence/triage-evaluation.json",
                     "evidence/tree-weights.json", "verified-run/weights.json"):
            relative = "releases/transitbench/v0.1.2/" + name
            if url == f"https://raw.githubusercontent.com/mitty93-lang/StackWeft/{commit}/{relative}":
                return resolve(root, relative)
    prefix = REPO + commit + "/"
    require(isinstance(url, str) and url.startswith(prefix), "expected immutable StackWeft artifact link")
    return resolve(root, url[len(prefix):])


def import_local(name, file):
    spec = importlib.util.spec_from_file_location(name, file)
    require(spec is not None and spec.loader is not None, f"cannot load {file.name}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def model_inference(entry, weights):
    if entry["id"] == "flowlesson-v0.1.0":
        run = weights.parent
        lesson = run.parent / "flowlesson.py"
        args = [sys.executable, str(lesson), "forecast", str(weights), "--weights-sha256", entry["weights_sha256"], str(run / "exercise.json")]
        res = subprocess.check_output(args, cwd=run.parent)
        require(res == (run / "forecast.json").read_bytes(), "FlowLesson portable blind forecast pose changed")
        e = json.loads((run / "evaluation.json").read_bytes())
        q = e["splits"]["test"]
        t = e["test"]
        require(e["qualified"] and q["rows"] == entry["held_out_records"] and q["digest"] == entry["held_out_split_sha256"]
                and t["fit"]["mae_cfs"] == entry["held_out_mae"] and t["persistence"]["mae_cfs"] == entry["baseline_mae"]
                and t["seasonal_median"]["mae_cfs"] == entry["seasonal_baseline_mae"], "FlowLesson held-out evidence changed")
        return
    if entry["id"] == "cohortproof-v0.1.0":
        q = weights.parent
        result = subprocess.check_output([sys.executable, str(q.parent / "verify.py"), "--weights", str(weights)], cwd=q.parent)
        require(result == (q / "centroid-result.json").read_bytes(), "CohortProof portable cohort fixture changed")
        ev = json.loads((q/"evaluation.json").read_bytes())
        a = ev["heldout"]["all"]
        require(a["rows"] == entry["held_out_records"] and ev["heldout_population_sha256"] == entry["held_out_split_sha256"]
                and a["model"]["brier"] == entry["held_out_brier"]
                and a["latest-delay-only"]["brier"] == entry["baseline_brier"]
                and ev["brier_gate"]["pass"]
                and ev["heldout"]["recent-delay"]["model"]["brier"] > ev["heldout"]["recent-delay"]["latest-delay-only"]["brier"],
                "CohortProof scope or aggregate evaluation changed")
        return
    if entry["id"] == "phasedesk-v0.1.0":
        q = weights.parent
        result = subprocess.check_output([sys.executable, str(q.parent / "phasedesk.py"), "suggest", str(q / "example.json"), str(weights)], cwd=q.parent)
        require(result == (q / "fixture-result.json").read_bytes(), "PhaseDesk portable predictions differ")
        ev = json.loads((q / "evaluation.json").read_bytes())
        require(ev["fit_rows"] == entry["training_records"]
                and ev["heldout_rows"] == entry["held_out_records"]
                and ev["heldout_participant_count"] == 1
                and ev["heldout_sha256"] == entry["held_out_split_sha256"]
                and ev["slices"]["all"]["model"]["correct"] == entry["held_out_correct"]
                and ev["slices"]["all"]["model"]["macro_f1"] == entry["held_out_macro_f1"]
                and ev["slices"]["all"]["majority"]["correct"] == entry["baseline_correct"]
                and ev["slices"]["all"]["majority"]["macro_f1"] == entry["baseline_macro_f1"],
                "PhaseDesk evaluation differs")
        return
    if entry["id"] == "portstencil-v0.1.0":
        q = weights.parent
        result = subprocess.check_output([sys.executable, str(q.parent / "portstencil.py"), "score", str(weights), str(q / "example.json")], cwd=q.parent)
        require(result == (q / "example-result.json").read_bytes(), "PortStencil predictions differ")
        return
    if entry["id"] == "bedwindow-v0.1.0":
        q = weights.parent
        result = subprocess.check_output([sys.executable, str(q.parent / "bedwindow.py"), "score", str(weights), str(q / "example.json")], cwd=q.parent)
        require(result == (q / "example-result.json").read_bytes(), "BedWindow predictions differ")
        return
    if entry["id"] == "pairfoundry-v0.1.0":
        q = weights.parent
        result = subprocess.check_output([sys.executable, str(q.parent / "pairfoundry.py"), "score", str(weights), str(q / "example.json")], cwd=q.parent)
        require(result == (q / "example-result.json").read_bytes(), "PairFoundry predictions differ")
        return
    if entry["id"] == "agendacue-v0.1.0":
        q = weights.parent
        result = subprocess.check_output([sys.executable, str(q.parent / "agendacue.py"), "queue", str(q / "example.csv"), "--policy", "model", "--weights", str(weights)], cwd=q.parent)
        require(result == (q / "example-result.json").read_bytes(), "AgendaCue review output differs")
        return
    if entry["id"] == "shardfacet-v0.1.0":
        q = weights.parent
        result = subprocess.check_output([sys.executable, str(q.parent / "shardfacet.py"), "predict", str(weights), str(q / "fixture.json")], cwd=q.parent)
        require(result == (q / "fixture-result.json").read_bytes(), "ShardFacet predictions differ")
        return
    if entry["id"] == "cashfold-v0.1.0":
        q = weights.parent
        result = subprocess.check_output([sys.executable, str(q.parent / "cashfold.py"), "predict", str(weights), str(q / "fixture.json")], cwd=q.parent)
        require(result == (q / "fixture-result.json").read_bytes(), "CashFold predictions differ")
        return
    if entry["id"] == "framereview-v0.1.0":
        q = weights.parent
        result = subprocess.check_output([sys.executable, str(q.parent / "framereview.py"), "audit", str(weights), str(q / "fixture.json")], cwd=q.parent)
        require(result == (q / "fixture-result.json").read_bytes(), "FrameReview predictions differ")
        return
    if entry["id"] == "chordbench-v0.1.0":
        q = weights.parent
        result = subprocess.check_output([sys.executable, str(q.parent / "chordbench.py"), "predict", str(weights), str(q / "fixture.json")], cwd=q.parent)
        require(result == (q / "fixture-result.json").read_bytes(), "ChordBench predictions differ")
        return
    case = entry["id"]
    release = weights.parent.parent
    if case == "annealdesk-v0.1.0":
        result = json.loads(subprocess.check_output([sys.executable, str(release / "annealdesk.py"),
            "review", str(weights.parent / "example.csv")], cwd=release))
        require(result == {"records": [
            {"archive_class": "3", "line": 1, "log_score_margin": 2.7550675, "state": "suggestion", "unseen_fields": 0},
            {"archive_class": "3", "line": 2, "log_score_margin": 6.7254079, "state": "suggestion", "unseen_fields": 0},
            {"archive_class": "3", "line": 3, "log_score_margin": 5.5698287, "state": "suggestion", "unseen_fields": 0}]},
            "AnnealDesk exact archive review changed")
        return
    if case.startswith("tideframes-"):
        r = weights.parent
        result = subprocess.check_output([sys.executable, str(release / "tideframes.py"),
            "predict", str(weights), str(r / "fixture.json")], cwd=release)
        require(result == (r / "fixture-result.json").read_bytes(),
                "TideFrames exact historical tide predictions changed")
        return
    if case.startswith("tolerancedesk-"):
        r = weights.parent
        result = subprocess.check_output([sys.executable, str(release / "tolerancedesk.py"),
            "predict", str(weights), str(r / "fixture.json")], cwd=release)
        require(result == (r / "fixture-result.json").read_bytes(),
                "ToleranceDesk exact measured-temperature fixture changed")
        return
    if case.startswith("gramsshift-"):
        r = weights.parent
        result = subprocess.check_output([sys.executable, str(release / "gramsshift.py"),
            "plan", str(release / "data" / "neso-snapshot.json.gz"), str(weights),
            str(r / "fixture.json"), "--method", "fitted"], cwd=release)
        require(result == (r / "fitted-fixture-result.json").read_bytes(),
                "GramsShift exact fitted plan changed")
        return
    if case.startswith("sparseloom-"):
        r = weights.parent
        result = subprocess.check_output([sys.executable, str(release / "sparseloom.py"),
            "predict", str(weights), str(r / "fixture.json")], cwd=release)
        require(result == (r / "fixture-result.json").read_bytes(),
                "SparseLoom exact sparse predictions changed")
        return
    if case.startswith("registerscout-"):
        r = weights.parent
        result = subprocess.check_output([sys.executable, str(release / "registerscout.py"),
            "predict", str(weights), str(r / "fixture.json")], cwd=release)
        require(result == (r / "fixture-result.json").read_bytes(),
                "RegisterScout exact agency predictions changed")
        return
    if case.startswith("deskphrase-"):
        r = weights.parent
        result = subprocess.check_output([sys.executable, str(release / "deskphrase.py"),
            "predict", str(weights), str(r / "fixture.json")], cwd=release)
        require(result == (r / "fixture-result.json").read_bytes(),
                "DeskPhrase exact intent predictions changed")
        return
    if case.startswith("streetdesk-"):
        r = weights.parent
        result = subprocess.check_output([sys.executable, str(release / "streetdesk.py"),
            "plan", str(r / "fixture.csv"), str(weights), "--capacity", "160"], cwd=release)
        require(result == (r / "fixture-result.json").read_bytes(),
                "StreetDesk exact capacity forecast changed")
        return
    if case.startswith("rightspin-"):
        r = weights.parent
        result = subprocess.check_output([sys.executable, str(release / "rightspin.py"),
            "predict", str(weights), str(r / "fixture.json")], cwd=release)
        require(result == (r / "fixture-result.json").read_bytes(),
                "RightsPin exact model fixture changed")
        return
    if case.startswith("vowelfacet-"):
        r = weights.parent
        result = subprocess.check_output([sys.executable, str(release / "vowelfacet.py"),
            "predict", str(weights), str(r / "fixture.json")], cwd=release)
        require(result == (r / "fixture-result.json").read_bytes(),
                "VowelFacet exact prediction replay changed")
        return
    if case.startswith("integerloom-"):
        result = subprocess.check_output([sys.executable, str(release / "integerloom.py"),
            "predict", str(weights), str(weights.parent / "fixture.json")], cwd=release)
        require(result == (weights.parent / "fixture-result.json").read_bytes(),
                "IntegerLoom exact batch replay changed")
        return
    if case.startswith("contextparcel-"):
        r=weights.parent
        cmd=[sys.executable,str(release/"contextparcel.py"),"assemble",str(r/"fixture.json"),str(weights)]
        names="emma liam olivia noah ava james mia benjamin sophia lucas".split()
        q=subprocess.check_output([*cmd,*names],cwd=release)
        require(q==(r/"fixture-result.json").read_bytes(),"ContextParcel exact evidence differs")
        q=json.loads(subprocess.check_output([*cmd,"emma","--trained"],cwd=release))
        require(len(q["evidence"])==1 and "archival_reference_next_year_count" in q["evidence"][0],"ContextParcel actual fitted path absent")
        return
    if case.startswith("canopygate-"):
        result=subprocess.check_output([sys.executable,str(release/"canopygate.py"),
            "predict",str(weights),str(weights.parent/"example.json")],cwd=release)
        require(json.loads(result)=={"label":"d"},"CanopyGate replay changed")
        return
    if case.startswith("stockwindow-"):
        result=subprocess.check_output([sys.executable,str(release/"stockwindow.py"),
            "review",str(weights),str(weights.parent/"example.json")],cwd=release)
        require(json.loads(result)["review_quantity"]==25 and json.loads(result)["orders_placed"]==0,"StockWindow replay changed")
        return
    if case.startswith("foliomeasure-"):
        result=subprocess.check_output([sys.executable,str(release/"foliomeasure.py"),
            "predict",str(weights),str(weights.parent/"example.csv")],cwd=release)
        require(json.loads(result)=={"row":1,"label":"W"},"FolioMeasure replay changed")
        return
    if case.startswith("dotglyph-"):
        import tempfile
        r=weights.parent
        cmd=[sys.executable,str(release/"dotglyph.py")]
        with tempfile.TemporaryDirectory() as tmp:
            svg=Path(tmp)/"sample.svg"
            subprocess.check_call([*cmd,"render",str(weights),"0427","912",str(svg)],cwd=release)
            require(svg.read_bytes()==(r/"sample.svg").read_bytes(),"DotGlyph exact rendered SVG differs")
        return
    if case.startswith("leafintake-"):
        import tempfile
        r=weights.parent
        cmd=[sys.executable,str(release/"leafintake.py")]
        with tempfile.TemporaryDirectory() as tmp:
            staged=Path(tmp)/"stage.json"
            output=Path(tmp)/"reviewed.json"
            subprocess.check_call([*cmd,"stage",str(r/"example.json"),str(weights),str(staged)],cwd=release)
            require(staged.read_bytes()==(r/"example-stage.json").read_bytes(),"LeafIntake stage differs")
            subprocess.check_call([*cmd,"publish",str(staged),str(r/"example-review.json"),str(output)],cwd=release)
            require(output.read_bytes()==(r/"example-result.json").read_bytes(),"LeafIntake reviewed export differs")
        return
    if case.startswith("shiftpanel-"):
        import tempfile
        r=weights.parent
        cmd=[sys.executable,str(release/"shiftpanel.py")]
        with tempfile.TemporaryDirectory() as tmp:
            estimate=Path(tmp)/"estimate.json"
            panel=Path(tmp)/"board.html"
            subprocess.check_call([*cmd,"estimate",str(weights),str(r/"example.json"),str(estimate)],cwd=release)
            require(estimate.read_bytes()==(r/"example-result.json").read_bytes(),"ShiftPanel exact estimate differs")
            subprocess.check_call([*cmd,"render",str(weights),str(release/"panel.json"),str(r/"example.json"),str(panel)],cwd=release)
            require(panel.read_bytes()==(r/"board.html").read_bytes(),"ShiftPanel exact rendered panel differs")
        return
    if case.startswith("spotledger-"):
        import tempfile
        r=weights.parent
        cmd=[sys.executable,str(release/"spotledger.py")]
        with tempfile.TemporaryDirectory() as tmp:
            forecast=Path(tmp)/"forecast.json"
            report=Path(tmp)/"report.json"
            subprocess.check_call([*cmd,"predict",str(weights),str(r/"challenge.json"),str(forecast)],cwd=release)
            require(forecast.read_bytes()==(r/"example.json").read_bytes(),"SpotLedger exact forecast differs")
            subprocess.check_call([*cmd,"grade",str(r/"challenge.json"),str(forecast),str(r/"truth.json"),str(report),"--budget","47"],cwd=release)
            require(report.read_bytes()==(r/"example-result.json").read_bytes(),"SpotLedger exact grade differs")
        return
    if case.startswith("interopmint-"):
        r=weights.parent
        cmd=[sys.executable,str(release/"interopmint.py"),"predict",str(release/"data/seeds_dataset.txt"),str(r),str(r/"example.json")]
        q=subprocess.check_output(cmd,cwd=release)
        require(q==(r/"example-result.json").read_bytes(),"InteropMint ONNX predictions differ")
        return
    if case.startswith("gatespool-"):
        import tempfile
        r=weights.parent
        cmd=[sys.executable,str(release/"gatespool.py")]
        with tempfile.TemporaryDirectory() as tmp:
            db=str(Path(tmp)/"gate.sqlite")
            route=[*cmd,"invoke",db,str(r/"fixture-policy.json"),str(weights),str(r/"fixture-input.json")]
            for result in ("fixture-first.json","fixture-replay.json"):
                q=subprocess.check_output(route,cwd=release)
                require(q==(r/result).read_bytes(),"GateSpool cache/replay differs")
        return
    if case.startswith("fleetfueldesk-"):
        import tempfile
        r=weights.parent
        cmd=[sys.executable,str(release/"fleetfueldesk.py")]
        with tempfile.TemporaryDirectory() as tmp:
            db=str(Path(tmp)/"fleet.sqlite")
            subprocess.check_call([*cmd,"import",db,str(r/"fixture-specs.json")],cwd=release,stdout=subprocess.DEVNULL)
            subprocess.check_call([*cmd,"register",db,str(r/"fixture-roster.json")],cwd=release,stdout=subprocess.DEVNULL)
            q=subprocess.check_output([*cmd,"report",db,str(weights)],cwd=release)
            require(q==(r/"fixture-report.json").read_bytes(),"FleetFuelDesk full exact fleet workflow differs")
        return
    if case.startswith("parallelproof-"):
        r=weights.parent
        cmd=[sys.executable,str(release/"parallelproof.py")]
        args=[str(r/"fixture.json"),str(r/"fixture-manifest.json")]
        q=json.loads(subprocess.check_output([*cmd,"verify",*args],cwd=release))
        require(q=={"status":"exact","rows":6,"locales":6},"ParallelProof alignment differs")
        q=subprocess.check_output([*cmd,"qualify",*args,str(weights)],cwd=release)
        require(q==(r/"fixture-result.json").read_bytes(),"ParallelProof exact QA inference differs")
        return
    if case.startswith("weightvault-"):
        r=weights.parent
        cmd=[sys.executable,str(release/"weightvault.py")]
        q=json.loads(subprocess.check_output([*cmd,"verify",str(r)],cwd=release))
        require(q=={"status":"verified","weights":24,"mode":"global"},"WeightVault complete restore differs")
        q=subprocess.check_output([*cmd,"predict",str(r),str(r/"example.json")],cwd=release)
        require(q==(r/"example-result.json").read_bytes(),"WeightVault exact inference differs")
        return
    if case.startswith("vectordock-"):
        import tempfile
        r=weights.parent
        w=json.loads(weights.read_text())
        with tempfile.TemporaryDirectory() as tmp:
            db=str(Path(tmp)/"vectors.db")
            cmd=[sys.executable,str(release/"vectordock.py")]
            subprocess.check_call([*cmd,"create",db,"ozone-archive",str(len(w["scales"])),w["selected"]],cwd=release,stdout=subprocess.DEVNULL)
            full=json.loads(subprocess.check_output([*cmd,"import-model",db,"ozone-archive",str(weights)],cwd=release))
            require(full["upserted"]==328,"VectorDock full model size differs")
            subprocess.check_call([*cmd,"create",db,"fixture",str(len(w["scales"])),w["selected"]],cwd=release,stdout=subprocess.DEVNULL)
            subprocess.check_call([*cmd,"upsert",db,"fixture",str(r/"fixture-batch.json")],cwd=release,stdout=subprocess.DEVNULL)
            q=json.loads(subprocess.check_output([*cmd,"query",db,"fixture",str(r/"fixture-query.json"),"--where",'{"year":1998}'],cwd=release))
            q["collection"]="ozone-archive"
            require(q==json.loads((r/"fixture-result.json").read_text()),"VectorDock exact persisted search differs")
        return
    if case.startswith("reportweft-"):
        r=weights.parent
        q=subprocess.check_output([sys.executable,str(release/"reportweft.py"),"example",str(r/"example.json"),str(weights)],cwd=release)
        require(q==(r/"example-report.md").read_bytes(),"ReportWeft exact prediction differs")
        return
    if case.startswith("catalogwire-"):
        r=weights.parent
        q=subprocess.check_output([sys.executable,str(release/"catalogwire.py"),"inspect",str(r/"example.csv"),"--weights",str(weights)],cwd=release)
        require(json.loads(q)==json.loads((r/"example-result.json").read_text()),"CatalogWire exact prediction differs")
        return
    if case.startswith("benchfold-"):
        r=weights.parent
        q=subprocess.check_output([sys.executable,str(release/"benchfold.py"),"predict",str(weights),str(r/"example.json")],cwd=release)
        require(json.loads(q)==json.loads((r/"example-result.json").read_text()),"BenchFold exact prediction differs")
        return
    if case.startswith("shelfthread-"):
        r=weights.parent
        q=subprocess.check_output([sys.executable,str(release/"shelfthread.py"),"suggest","--batch",str(r/"example.json"),"--weights",str(weights)],cwd=release)
        require(json.loads(q)==json.loads((r/"example-suggestions.json").read_text()),"ShelfThread exact CLI replay differs")
        ev=json.loads((r/"evaluation.json").read_text());h=ev["heldout"]
        require((h["rows"],h["top1"],h["top3"],ev["heldout_macro_top1"],ev["heldout_ids_sha256"])==tuple(entry[k] for k in ("held_out_records","held_out_top1","held_out_top3","held_out_macro_top1","held_out_split_sha256")), "ShelfThread holdout differs")
        return
    if case.startswith("intakespool-"):
        import tempfile
        r=weights.parent
        script=release/"intakespool.py"
        fixture=r/"example.csv"
        expected=json.loads((r/"example-load.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            db=str(Path(tmp)/"spool.sqlite")
            cmd=[sys.executable,str(script),"load",db,"2015",str(fixture),expected["source_sha256"]]
            q=subprocess.check_output(cmd,cwd=release)
            require(json.loads(q)==expected,"IntakeSpool frozen load differs")
            q=subprocess.check_output(cmd,cwd=release)
            require(json.loads(q)["status"]=="replayed","IntakeSpool retry differs")
            q=subprocess.check_output([sys.executable,str(script),"audit",db,"2015","--weights",str(weights)],cwd=release)
            require(json.loads(q)==json.loads((r/"example-audit.json").read_text()),"IntakeSpool audit differs")
        ev=json.loads((r/"evaluation.json").read_text());h=ev["holdout_mae_mg_m3"]
        require((ev["heldout_rows"],ev["heldout_sha256"],h,h[ev["selected"]])==tuple(entry[k] for k in ("held_out_records","held_out_split_sha256","baselines_mae_mg_m3","held_out_mae_mg_m3")), "IntakeSpool holdout differs")
        return
    if case.startswith("labelrelay-"):
        r = weights.parent
        script = release / "labelrelay.py"
        for mode, args, expected in (
            ("queue", ["example.json"], "example-queue.json"),
            ("finalize", ["example.json","example-queue.json","example-decisions.json"], "example-labels.json"),
        ):
            q = subprocess.check_output([sys.executable, str(script), mode, *[str(r/a) for a in args],"--weights",str(weights)],cwd=release)
            require(json.loads(q)==json.loads((r/expected).read_text()), "LabelRelay exact CLI replay differs")
        ev=json.loads((r/"evaluation.json").read_text());h=ev["heldout_scores"][ev["selected"]]
        require((h["rows"],h["top1"],h["top3"],ev["heldout_digest"])==tuple(entry[k] for k in ("held_out_records","held_out_top1","held_out_top3","held_out_split_sha256")), "LabelRelay holdout differs")
        return
    if case.startswith("climateindex-"):
        r = weights.parent
        script = release / "climateindex.py"
        for args, expected in (
            (["catalog"], "catalogue.json"),
            (["slice", "2023-10", "2024-03", "--reference", "--weights", str(weights)], "example-slice.json"),
        ):
            q = subprocess.check_output([sys.executable, str(script), *args], cwd=release)
            require(json.loads(q) == json.loads((r / expected).read_text()), "ClimateIndex CLI replay differs")
        q = subprocess.check_output([sys.executable,str(script),"check",str(r/"example-slice.json"),"--weights",str(weights)],cwd=release)
        require(json.loads(q)["status"]=="verified", "ClimateIndex failed receipt replay")
        ev=json.loads((r/"evaluation.json").read_text());h=ev["holdout"]
        require((h["rows"],h["sha256"],h["mae_f"],h["mae_f"][ev["selection"]])==tuple(entry[k] for k in ("held_out_records","held_out_split_sha256","baselines_mae_f","held_out_mae_f")), "ClimateIndex holdout differs")
        return
    if case.startswith("reviewmantle-"):
        r = weights.parent
        for mode, args, expected in (
            ("dossier", [str(r / "example.json"), "2006-01", "2007-06", "--weights", str(weights)], "example-dossier.json"),
            ("adjudicate", [str(r / g) for g in ("example.json","example-dossier.json","example-decisions.json")] + ["--weights", str(weights)], "example-review.json"),
        ):
            q = subprocess.check_output([sys.executable, str(release / "reviewmantle.py"), mode, *args], cwd=release)
            require(json.loads(q) == json.loads((r / expected).read_text()), "ReviewMantle " + mode + " replay differs")
        ev = json.loads((r / "evaluation.json").read_text());s0=ev["test_mae_ppm"]
        require((ev["heldout_count"],s0["fit"],s0["recent_growth"],s0["persistence"],s0["prior_year"],ev["test_sha256"]) == tuple(entry[k] for k in ("held_out_records","held_out_mae_ppm","recent_growth_mae_ppm","persistence_mae_ppm","prior_year_mae_ppm","held_out_split_sha256")), "ReviewMantle evidence differs")
        return
    if case.startswith("routekeep-"):
        r = weights.parent
        for mode, args, expected in (
            ("forecast", [str(r / "example.json"), "2006-12", "2008-03", "--weights", str(weights)], "example-forecast.json"),
            ("review", [str(r / g) for g in ("example.json","example-forecast.json","example-observations.json")] + ["--weights", str(weights)], "example-review.json"),
        ):
            q = subprocess.check_output([sys.executable, str(release / "routekeep.py"), mode, *args], cwd=release)
            require(json.loads(q) == json.loads((r / expected).read_text()), "RouteKeep " + mode + " replay differs")
        ev = json.loads((r / "evaluation.json").read_text())
        require(tuple(ev[k] for k in ("test_count","test_model_or_persistence_mae_c","persistence_mae_c","drift_mae_c","seasonal_reference_mae_c","heldout_sha256")) == tuple(entry[k] for k in ("held_out_records","held_out_mae_c","persistence_mae_c","drift_mae_c","seasonal_reference_mae_c","held_out_split_sha256")), "RouteKeep evidence differs")
        return
    if case.startswith("suitemill-"):
        r = weights.parent
        for mode, args, expected in (
            ("predict", [str(r / "example.json"), "--weights", str(weights)], "example-predictions.json"),
            ("run", [str(r / g) for g in ("example-suite.json","example-predictions.json")] + ["--require-pass"], "example-result.json"),
            ("verify", [str(r / g) for g in ("example-suite.json","example-predictions.json","example-result.json")], "example-verify.json"),
        ):
            q = subprocess.check_output([sys.executable, str(release / "suitemill.py"), mode, *args], cwd=release)
            require(json.loads(q) == json.loads((r / expected).read_text()), "SuiteMill " + mode + " replay differs")
        ev = json.loads((r / "evaluation.json").read_text()); h = ev["test_mae"]
        require((ev["heldout_count"],h["fitted"],h["sugar_only"],h["alcohol_only"],ev["suite_status"],ev["suite_groups"],ev["holdout_sha256"]) == tuple(entry[k] for k in ("held_out_records","held_out_mae","sugar_only_mae","alcohol_only_mae","suite_status","suite_groups","held_out_split_sha256")), "SuiteMill evidence differs")
        return
    if case.startswith("pairverdict-"):
        r = weights.parent
        for mode, args, expected in (
            ("predict", [str(r / "example.json"), "--weights", str(weights)], "example-predictions.json"),
            ("audit", [str(r / g) for g in ("example-truth.json","example-predictions.json","example-policy.json")], "example-audit.json"),
            ("verify", [str(r / g) for g in ("example-truth.json","example-predictions.json","example-policy.json","example-audit.json")], "example-verify.json"),
        ):
            q = subprocess.check_output([sys.executable, str(release / "pairverdict.py"), mode, *args], cwd=release)
            require(json.loads(q) == json.loads((r / expected).read_text()), "PairVerdict " + mode + " replay differs")
        ev = json.loads((r / "evaluation.json").read_text()); h = ev["test"]
        require((h["count"],h["correct"]["candidate"],h["correct"]["raw"],h["correct"]["majority"],h["paired"],ev["holdout_sha256"]) == tuple(entry[k] for k in ("held_out_records","held_out_correct","raw_baseline_correct","fit_majority_correct","paired_outcomes","held_out_split_sha256")), "PairVerdict comparison differs")
        return
    if case.startswith("tracespindle-"):
        r = weights.parent
        for mode, extra, expected in (
            ("trace", [], "example-trace.json"),
            ("audit", [str(r / "example-trace.json")], "example-audit.json"),
        ):
            q = subprocess.check_output([sys.executable, str(release / "tracespindle.py"), mode, str(r / "example.json"), *extra, "--weights", str(weights)], cwd=release)
            require(json.loads(q) == json.loads((r / expected).read_text()), "TraceSpindle " + mode + " replay differs")
        ev = json.loads((r / "evaluation.json").read_text())
        require(ev["test"] == entry["held_out_by_file"] and sum(x["model"]["count"] for x in ev["test"].values()) == entry["held_out_records"], "TraceSpindle benchmark differs")
        return
    if case.startswith("specimenchain-"):
        r = weights.parent
        q = subprocess.check_output([sys.executable, str(release / "specimenchain.py"), "retrieve", str(r / "example.json"), "--weights", str(weights)], cwd=release)
        require(json.loads(q) == json.loads((r / "example-result.json").read_text()), "SpecimenChain retrieval differs")
        ev = json.loads((r / "evaluation.json").read_text())
        t = ev["test"][ev["selected"]]; b = ev["test"]["sepal_only"]
        require((ev["heldout_sha256"],t["count"],t["top1"],t["top2"],b["top1"],b["top2"]) == tuple(entry[k] for k in ("held_out_split_sha256","held_out_records","held_out_top1","held_out_top2","sepal_baseline_top1","sepal_baseline_top2")), "SpecimenChain benchmark differs")
        return
    if case.startswith("cellveil-"):
        r = weights.parent
        for mode, extra, expected in (
            ("report", [], "example-public.json"),
            ("verify", [str(r / "example-public.json")], "example-local-receipt.json"),
        ):
            q = subprocess.check_output([sys.executable, str(release / "cellveil.py"), mode, str(r / "example.csv"), *extra, "--weights", str(weights)], cwd=release)
            require(json.loads(q) == json.loads((r / expected).read_text()), "CellVeil " + mode + " replay differs")
        ev = json.loads((r / "evaluation.json").read_text())
        require(tuple(ev[k] for k in ("test_sha256","test_count","heldout_model_mae","heldout_persistence_mae","heldout_drift_mae")) == tuple(entry[k] for k in ("held_out_split_sha256","held_out_records","held_out_mae","persistence_mae","drift_mae")), "CellVeil benchmark differs")
        return
    if case.startswith("lessonweave-"):
        r = weights.parent
        for mode, extra, expected in (
            ("plan", [], "example-plan.json"),
            ("review", [str(r / x) for x in ("example-plan.json","example-outcomes.json","example-choices.json")], "example-review.json"),
        ):
            q = subprocess.check_output([sys.executable, str(release / "lessonweave.py"), mode, str(r / "example.json"), *extra, "--weights", str(weights)], cwd=release)
            require(json.loads(q) == json.loads((r / expected).read_text()), "LessonWeave " + mode + " replay differs")
        ev = json.loads((r / "evaluation.json").read_text())
        require(tuple(ev[k] for k in ("holdout_sha256","test_rows","heldout_mae","heldout_related_only_mae","heldout_median_mae")) == tuple(entry[k] for k in ("held_out_split_sha256","held_out_records","held_out_mae","related_only_mae","fit_median_mae")), "LessonWeave benchmark differs")
        return
    if case.startswith("steadyrun-"):
        r = weights.parent
        for mode, extra, expected in (
            ("run", ["--max-terms", "1000"], "example-result.json"),
            ("check", [str(r / "example-result.json")], "example-check.json"),
            ("compare", [str(r / "ridge-comparator.json"), "--max-terms", "1000"], "example-comparison.json"),
        ):
            q = subprocess.check_output([sys.executable, str(release / "steadyrun.py"), mode, str(r / "example.json"), *extra, "--weights", str(weights)], cwd=release)
            require(json.loads(q) == json.loads((r / expected).read_text()), "SteadyRun " + mode + " replay differs")
        ev = json.loads((r / "evaluation.json").read_text())
        t = ev["test"][ev["selected"]]
        require((ev["holdout_sha256"],t["rows"],t["hits"],t["macro_recall"],ev["test"]["ridge-1"]["hits"],ev["test"]["ridge-1"]["macro_recall"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_hits"],entry["held_out_macro_recall"],entry["ridge_comparator_hits"],entry["ridge_comparator_macro_recall"]), "SteadyRun benchmark differs")
        return
    if case.startswith("paperloom-"):
        r = weights.parent
        q = subprocess.check_output([sys.executable, str(release / "paperloom.py"), "review", str(r / "example.json"), "--weights", str(weights)], cwd=release)
        require(json.loads(q) == json.loads((r / "example-result.json").read_text()), "PaperLoom review replay differs")
        q = subprocess.check_output([sys.executable, str(release / "paperloom.py"), "export", str(r / "example.json"), str(r / "example-result.json"), str(r / "example-choices.json"), "--weights", str(weights)], cwd=release)
        require(json.loads(q) == json.loads((r / "example-tags.json").read_text()), "PaperLoom approval replay differs")
        ev = json.loads((r / "evaluation.json").read_text())
        t = ev["test"][ev["selected"]]
        require((ev["heldout_sha256"],t["rows"],t["top1"],t["true_labels_in_top3"],t["supported_true_labels"],ev["test"]["title"]["true_labels_in_top3"],ev["test"]["popularity"]["true_labels_in_top3"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_top1"],entry["held_out_top3_label_hits"],entry["held_out_label_targets"],entry["title_baseline_top3_label_hits"],entry["popularity_top3_label_hits"]), "PaperLoom benchmark differs")
        return
    if case.startswith("thermolite-"):
        r = weights.parent
        q = subprocess.check_output([sys.executable, str(release / "thermolite.py"), "forecast", str(r / "example.csv"), "--weights", str(weights)], cwd=release)
        require(json.loads(q) == json.loads((r / "example-result.json").read_text()), "ThermoLite forecast replay differs")
        q = subprocess.check_output([sys.executable, str(release / "thermolite.py"), "reconcile", str(r / "example.csv"), str(r / "example-result.json"), str(r / "example-outcomes.csv"), "--weights", str(weights)], cwd=release)
        require(json.loads(q) == json.loads((r / "example-reconciliation.json").read_text()), "ThermoLite outcomes replay differs")
        ev = json.loads((r / "evaluation.json").read_text())
        t = ev["test"]
        require((ev["heldout_sha256"],t["rows"],t["model_mae_c"],t["drift_mae_c"],t["persistence_mae_c"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_mae_c"],entry["drift_baseline_mae_c"],entry["persistence_baseline_mae_c"]), "ThermoLite benchmark differs")
        return
    if case.startswith("queueweave-"):
        r = weights.parent
        q = subprocess.check_output([sys.executable, str(release / "queueweave.py"), "review", str(r / "example.json"), "--weights", str(weights)], cwd=release)
        require(json.loads(q) == json.loads((r / "example-result.json").read_text()), "QueueWeave ticket replay differs")
        ev = json.loads((r / "evaluation.json").read_text())
        t=ev["test"]
        require((ev["heldout_sha256"],t["selected"]["count"],t["selected"]["top1"],t["selected"]["top3"],t["word"]["top1"],t["word"]["top3"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_top1"],entry["held_out_top3"],entry["word_baseline_top1"],entry["word_baseline_top3"]), "QueueWeave benchmark differs")
        return
    if case.startswith("galleryroute-"):
        r = weights.parent
        q = subprocess.check_output([sys.executable, str(release / "galleryroute.py"), "review", str(r / "example.json"), "--weights", str(weights)], cwd=release)
        require(json.loads(q) == json.loads((r / "example-result.json").read_text()), "GalleryRoute draft replay differs")
        ev = json.loads((r / "evaluation.json").read_text())
        t=ev["heldout"]
        require((ev["holdout_sha256"],t["prose"]["rows"],t["prose"]["top1"],t["prose"]["top3"],t["title"]["top1"],t["title"]["top3"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_top1"],entry["held_out_top3"],entry["title_baseline_top1"],entry["title_baseline_top3"]), "GalleryRoute archive benchmark differs")
        return
    if case == "transitbench-v0.1.1":
        evidence = weights.parent
        replay = subprocess.check_output(
            [sys.executable, "-I", "-B", str(release / "transitbench.py"), "tree-review",
             str(release / "verified-run/example.json"), entry["weights_sha256"]],
            cwd=release, timeout=60)
        require(replay == (evidence / "tree-example-review.json").read_bytes(), "TransitBench tree replay differs")
        ev = json.loads((evidence / "tree-evaluation.json").read_bytes())
        tree = ev["holdout"]["tree"]
        require(entry["default"] is False and ev["candidate_default"] is False
                and ev["source_sha256"] == entry["source_snapshot_sha256"]
                and tree["rows"] == entry["held_out_records"]
                and tree["correct"] == entry["held_out_correct"]
                and tree["balanced_accuracy"] == entry["held_out_balanced_accuracy"]
                and ev["holdout"]["frozen_logistic"]["balanced_accuracy"] == entry["baseline_logistic_balanced_accuracy"],
                "TransitBench tree benchmark differs")
        return
    if case == "transitbench-v0.1.2":
        evidence = weights.parent
        replay = subprocess.check_output(
            [sys.executable, "-B", str(release / "transit_triage.py"), "verify",
             str(release / "verified-run/example.json"), entry["weights_sha256"],
             str(evidence / "triage-example.json")], cwd=release, timeout=60)
        require(bool(json.loads(replay)["report_verified"]), "TransitBench selective queue did not exact-replay")
        ev = json.loads((evidence / "triage-evaluation.json").read_bytes())
        held = ev["holdout"]
        require(entry["default"] is False and ev["default_changed"] is False
                and ev["matched_host_disjoint"] is True
                and ev["policy_sha256"] == entry["weights_sha256"]
                and ev["dev"]["rows"] == entry["calibration_records"]
                and held["rows"] == entry["held_out_records"]
                and held["labels_proposed"] == entry["held_out_proposals"]
                and held["review"] == entry["held_out_review"]
                and sum(route["correct"] for route in held["classes"].values()) == entry["held_out_proposals_correct"]
                and held["classes"]["candidate_like"]["rows"] == entry["held_out_candidate_proposals"]
                and ev["always_decide_tree"]["correct"] == entry["baseline_tree_holdout_correct"],
                "TransitBench selective holdout does not match its registry")
        return
    if case.startswith("transitbench-"):
        r = weights.parent
        q = subprocess.check_output([sys.executable, str(release / "transitbench.py"), "review", str(r / "example.json"), "--weights", str(weights)], cwd=release)
        require(json.loads(q) == json.loads((r / "example-result.json").read_text()), "TransitBench batch replay differs")
        ev = json.loads((r / "evaluation.json").read_text())
        t = ev["holdout"]
        require((ev["holdout_groups_sha256"],t["model"]["rows"],t["model"]["correct"],t["model"]["balanced_accuracy"],t["radius_only"]["balanced_accuracy"],t["snr_only"]["balanced_accuracy"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_correct"],entry["held_out_balanced_accuracy"],entry["baseline_radius_balanced_accuracy"],entry["baseline_snr_balanced_accuracy"]), "TransitBench benchmark differs")
        return
    if case.startswith("strokeatlas-"):
        r = weights.parent
        output = subprocess.check_output([sys.executable, str(release / "strokeatlas.py"), "review", str(r / "example.json"), "--weights", str(weights)], cwd=release)
        require(json.loads(output) == json.loads((r / "example-result.json").read_text()), "StrokeAtlas path replay differs")
        e = json.loads((r / "evaluation.json").read_text())
        t=e["test"]
        require((e["holdout_sha256"],t["selected"]["rows"],t["selected"]["top1"],t["selected"]["top3"],t["last"]["top1"],t["raw"]["top1"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_top1"],entry["held_out_top3"],entry["baseline_endpoint_top1"],entry["baseline_raw_top1"]), "StrokeAtlas benchmark differs")
        return
    if case.startswith("postscope-"):
        r = weights.parent
        output = subprocess.check_output([sys.executable, str(release / "postscope.py"), "review", str(r / "example.json"), "--weights", str(weights)], cwd=release)
        require(json.loads(output) == json.loads((r / "example-result.json").read_text()), "PostScope draft replay differs")
        e = json.loads((r / "evaluation.json").read_text())
        t = e["held_out_mae"]
        require((e["holdout_sha256"], e["eligible_holdout"], t[e["winner"]], t["overall"], t["format"]) == (entry["held_out_split_sha256"], entry["held_out_records"], entry["held_out_candidate_mae"], entry["held_out_median_mae"], entry["held_out_format_mae"]), "PostScope benchmark differs")
        return
    if case.startswith("tracebench-"):
        r = weights.parent
        output = subprocess.check_output([sys.executable, str(release / "tracebench.py"), "review", str(r / "example.json"), "--weights", str(weights)], cwd=release)
        require(json.loads(output) == json.loads((r / "example-result.json").read_text()), "TraceBench review replay differs")
        e = json.loads((r / "evaluation.json").read_text())
        t = e["test"]
        require((e["test_fingerprints_sha256"], t["selected"]["total"], t["selected"]["correct"], t["last_sample_centroid"]["correct"], t["majority"]["correct"], t["routed"]["total"], t["routed"]["correct"]) == (entry["held_out_split_sha256"], entry["held_out_records"], entry["held_out_correct"], entry["baseline_endpoint_correct"], entry["baseline_majority_correct"], entry["review_gate_retained"], entry["review_gate_correct"]), "TraceBench benchmark differs")
        return
    if case.startswith("roomload-"):
        run = weights.parent
        q = subprocess.check_output([sys.executable, str(release / "roomload.py"), "audit", str(run / "example.csv"), "--weights", str(weights)], cwd=release)
        require(json.loads(q) == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "RoomLoad meter audit changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        t=ev["test"]
        require((ev["holdout_sha256"],ev["eligible_holdout_hours"],t[ev["selected_on_dev"]]["mae_wh"],t["clock"]["mae_wh"],t["residual"]["mae_wh"],t["all_residual"]["mae_wh"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_mae_wh"],entry["baseline_clock_mae_wh"],entry["baseline_residual_mae_wh"],entry["baseline_unallocated_mae_wh"]), "RoomLoad holdout evidence changed")
        return
    if case.startswith("pathshelf-"):
        run = weights.parent
        q = subprocess.check_output([sys.executable, str(release / "pathshelf.py"), "compare", str(run / "example.json")], cwd=release)
        expected_files = {"pooled": "example-result.json", "recent": "recent-result.json"}
        require(json.loads(q) == {k:json.loads((run / v).read_text(encoding="utf-8")) for k,v in expected_files.items()}, "PathShelf two-profile ranking changed")
        require(__import__("hashlib").sha256((run/"recent-weights.json").read_bytes()).hexdigest() == entry["recent_weights_sha256"], "PathShelf recent profile hash mismatch")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        m=ev["test"]["model"]; h=ev["test"]
        require((ev["holdout_sha256"],m["recorded_transitions"],m["origins"],m["top5_weighted_hits"],h["february_only"]["top5_weighted_hits"],h["popular"]["top5_weighted_hits"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_origins"],entry["held_out_top5"],entry["baseline_recent_top5"],entry["baseline_generic_top5"]), "PathShelf benchmark changed")
        return
    if case.startswith("fleetwindow-"):
        run = weights.parent
        q = subprocess.check_output([sys.executable, str(release / "fleetwindow.py"), "compare", str(run / "example.json"), "--weights", str(weights)], cwd=release)
        expected_files = {"weather": "example-result.json", "calendar": "example-calendar.json"}
        require(json.loads(q) == {k:json.loads((run / v).read_text(encoding="utf-8")) for k,v in expected_files.items()}, "FleetWindow plan replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        require((ev["test_split_sha256"],ev["held_out"]["weather"]["open_hours"],ev["held_out"]["weather"]["open_mae"],ev["held_out"]["calendar"]["open_mae"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_open_mae"],entry["baseline_open_mae"]), "FleetWindow holdout changed")
        require((ev["realized_proxy"]["weather"]["observed_objective"],ev["realized_proxy"]["calendar"]["observed_objective"]) == (entry["held_out_policy_objective"],entry["baseline_policy_objective"]), "FleetWindow policy evidence changed")
        return
    if case.startswith("indicatorgraph-"):
        run = weights.parent
        q = subprocess.check_output([sys.executable, str(release / "indicatorgraph.py"), "review", str(run / "example.json")], cwd=release)
        require(json.loads(q) == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "IndicatorGraph review replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        m, b = ev["holdout"]["model"], ev["holdout"]["keyword"]
        require((ev["test_sha256"],m["rows"],m["top3_hit"],b["top3_hit"],m["top1_hit"],b["top1_hit"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_top3_matches"],entry["baseline_top3_matches"],entry["held_out_first_match"],entry["baseline_first_match"]), "IndicatorGraph benchmark changed")
        return
    if case.startswith("chorustune-"):
        run = weights.parent
        q = subprocess.check_output([sys.executable, str(release / "chorustune.py"), "predict", str(weights), str(run / "example.json")], cwd=release)
        require(json.loads(q) == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "ChorusTune prediction changed")
        q = subprocess.check_output([sys.executable, str(release / "chorustune.py"), "qualify", str(run / "base-weights.json"), str(weights), str(run / "qualification-example.json")], cwd=release)
        require(json.loads(q) == json.loads((run / "qualification-result.json").read_text(encoding="utf-8")), "ChorusTune qualification changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        m, b = ev["test"]["adapted"], ev["test"]["base"]
        require((ev["test_partition_sha256"],m["rows"],m["correct"],b["correct"],m["macro_recall"],b["macro_recall"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_correct"],entry["baseline_correct"],entry["held_out_macro_recall"],entry["baseline_macro_recall"]), "ChorusTune benchmark changed")
        return
    if case.startswith("lexbridge-"):
        run = weights.parent
        q = subprocess.check_output([sys.executable, str(release / "lexbridge.py"), "review", str(run / "example.json")], cwd=release)
        require(json.loads(q) == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "LexBridge model replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        m, b = ev["heldout"]["selected"], ev["heldout"]["token_jaccard"]
        require((ev["held_out_sha256"],m["rows"],m["top3_reference"],b["top3_reference"],m["rows_with_suggestion"],b["rows_with_suggestion"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_top3_matches"],entry["baseline_top3_matches"],entry["held_out_suggested_rows"],entry["baseline_suggested_rows"]), "LexBridge benchmark changed")
        return
    if case.startswith("trialstamp-"):
        run = weights.parent
        q = subprocess.check_output([sys.executable, str(release / "benchmark.py"), "predict", str(weights), str(run / "example.json")], cwd=release)
        require(json.loads(q) == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "TrialStamp model replay changed")
        q = subprocess.check_output([sys.executable, str(release / "trialstamp.py"), "compare", str(run / "median-receipt.json"), str(run / "ridge-receipt.json")], cwd=release)
        require(json.loads(q) == json.loads((run / "comparison.json").read_text(encoding="utf-8")), "TrialStamp receipt replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        require((ev["cohort_sha256"],ev["rows"]["test"],ev["outcomes"]["ridge"]["log_area_mae"],ev["outcomes"]["median"]["log_area_mae"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_log_mae"],entry["baseline_log_mae"]), "TrialStamp benchmark changed")
        return
    if case.startswith("recipebench-"):
        run = weights.parent
        output = subprocess.check_output([sys.executable, str(release / "recipebench.py"), "predict", str(weights), str(run / "example.json")], cwd=release)
        require(json.loads(output) == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "RecipeBench model replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        require((ev["test_sha256"],ev["test_rows"],ev["correct"],ev["raw_baseline_correct"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_correct"],entry["baseline_correct"]), "RecipeBench benchmark changed")
        return
    if case.startswith("silhouettedesk-"):
        run = weights.parent
        output = subprocess.check_output([sys.executable, str(release / "silhouettedesk.py"), "audit", str(run / "example.json")], cwd=release)
        require(json.loads(output) == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "SilhouetteDesk model replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        require((ev["test_split_sha256"],ev["test_rows"],ev["held_out_correct"],ev["centroid_correct"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_correct"],entry["baseline_correct"]), "SilhouetteDesk benchmark changed")
        return
    if case.startswith("meterintake-"):
        run = weights.parent
        script = release / "forecast.py"
        output = subprocess.check_output([sys.executable, str(script), "predict", str(run / "example.json"), "--method", "ridge"], cwd=release)
        require(json.loads(output) == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "MeterIntake model replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        require((ev["test_split_sha256"],ev["split_bounds"][-1]["rows"],ev["mae_kwh"]["ridge"],ev["mae_kwh"]["last_interval"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_mae_kwh"],entry["baseline_mae_kwh"]), "MeterIntake benchmark changed")
        return
    if case.startswith("quartetdraft-"):
        module = import_local("stackweft_quartetdraft", release / "quartetdraft.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        ex = json.loads((run / "example.json").read_text(encoding="utf-8"))
        actual = module.predict(model, ex["seed_pitches"])
        seq = module.melody(model, ex["seed_pitches"], ex["notes"], ex["random_seed"])
        actual["draft_midi_sha256"] = module.hashb(module.midi(seq, ex["bpm"]))
        require(actual == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "QuartetDraft replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        m = ev["test"]["backoff_order2"]
        require((ev["test_split_sha256"],m["targets"],m["top1_correct"],m["bits_per_interval"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_correct"],entry["held_out_bits_per_interval"]), "QuartetDraft benchmark changed")
        return
    if case.startswith("glassfold-"):
        module = import_local("stackweft_glassfold", release / "glassfold.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        example = json.loads((run / "example.json").read_text(encoding="utf-8"))
        require(module.predict(model, example) == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "GlassFold example changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        actual = module.harness(json.loads((run / "scorecard.json").read_text(encoding="utf-8")))
        require(actual == {k: ev[k] for k in actual}, "GlassFold full evaluation replay changed")
        require((ev["test_split_sha256"],ev["test_size"],ev["top1_correct"],ev["centroid_correct"],ev["test_set_included"],ev["mean_set_size"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["held_out_correct"],entry["baseline_correct"],entry["test_set_included"],entry["mean_set_size"]), "GlassFold benchmark changed")
        return
    if case.startswith("patchquant-"):
        module = import_local("stackweft_patchquant", release / "patchquant.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        example = json.loads((run / "example.json").read_text(encoding="utf-8"))
        replay = module.predict(model, example)
        require(replay == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "PatchQuant example changed")
        q = json.loads((run / "int8.json").read_text(encoding="utf-8"))
        require(q == module.compile_model(model, 8) and module.run_integer(q, example)["integer_label"] == replay["integer_label"], "PatchQuant compiled model changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        require((ev["test_partition_sha256"],ev["test_rows"],ev["float_correct"],ev["one_centroid_correct"],ev["tested_bit_widths"]["8"]["correct"],ev["tested_bit_widths"]["8"]["agree_with_float"]) == (entry["held_out_split_sha256"],entry["held_out_records"],entry["float_correct"],entry["baseline_correct"],entry["held_out_correct"],entry["integer_float_agreement"]), "PatchQuant benchmark changed")
        return
    if case.startswith("motiondeck-"):
        module = import_local("stackweft_motiondeck", release / "motiondeck.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        req = module.read_summary((run / "example.csv").read_text(encoding="utf-8"))
        require(module.review(req, model) == json.loads((run / "audit.json").read_text(encoding="utf-8")), "MotionDeck summary replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        q = ev["holdout"]
        require(ev["holdout_sha256"] == entry["held_out_split_sha256"] and q["model"]["rows"] == entry["held_out_records"] and ev["splits"]["test"]["participants"] == entry["held_out_people"], "MotionDeck holdout changed")
        require((q["model"]["correct"], q["model"]["macro_f1"], q["accel_centroid"]["correct"], q["accel_centroid"]["macro_f1"]) == (entry["held_out_correct"], entry["held_out_macro_f1"], entry["baseline_correct"], entry["baseline_macro_f1"]), "MotionDeck reported results changed")
        return
    if case.startswith("gesturebench-"):
        module = import_local("stackweft_gesturebench", release / "gesturebench.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        req = module.read_summary((run / "example.csv").read_text(encoding="utf-8"))
        require(module.audit(req, model) == json.loads((run / "audit.json").read_text(encoding="utf-8")), "GestureBench summary replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        q = ev["holdout"]
        require(ev["holdout_rows_sha256"] == entry["held_out_split_sha256"] and q["model"]["windows"] == entry["held_out_records"] and ev["splits"]["holdout"]["people"] == entry["held_out_people"], "GestureBench holdout changed")
        require((q["model"]["correct"], q["model"]["macro_f1"], q["amplitude_centroid"]["correct"], q["amplitude_centroid"]["macro_f1"]) == (entry["held_out_correct"], entry["held_out_macro_f1"], entry["baseline_correct"], entry["baseline_macro_f1"]), "GestureBench reported results changed")
        return
    if case.startswith("relieftwin-"):
        module = import_local("stackweft_relieftwin", release / "relieftwin.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        req = json.loads((run / "example.json").read_text(encoding="utf-8"))
        require(module.profile(req, model) == json.loads((run / "profile.json").read_text(encoding="utf-8")), "ReliefTwin profile replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        q = ev["holdout"]
        require(ev["holdout_sha256"] == entry["held_out_split_sha256"] and q["model"]["rows"] == entry["held_out_records"] and ev["holdout_sampled"] == entry["held_out_sampled"], "ReliefTwin holdout changed")
        require((q["model"]["mae_m"], q["nearest_cell"]["mae_m"], q["global_mean"]["mae_m"]) == (entry["held_out_mae"], entry["nearest_mae"], entry["global_mae"]), "ReliefTwin reported results changed")
        return
    if case.startswith("coursepulse-"):
        module = import_local("stackweft_coursepulse", release / "coursepulse.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        req = module.parse((run / "example.csv").read_text(encoding="utf-8"))
        require(module.audit(req, model) == json.loads((run / "audit.json").read_text(encoding="utf-8")), "CoursePulse audit replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        q = ev["holdout"]
        require(ev["splits"]["holdout"]["targets_sha256"] == entry["held_out_split_sha256"] and q["model"]["rows"] == entry["held_out_records"], "CoursePulse holdout changed")
        require((q["model"]["mae"], q["previous_week"]["mae"], q["prior_two_average"]["mae"]) == (entry["held_out_mae"], entry["prior_week_mae"], entry["two_week_mae"]), "CoursePulse reported results changed")
        return
    if case.startswith("harvestmorph-"):
        module = import_local("stackweft_harvestmorph", release / "harvestmorph.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        req = module.parse((run / "example.csv").read_text(encoding="utf-8"))
        require(module.audit(req, model) == json.loads((run / "audit.json").read_text(encoding="utf-8")), "HarvestMorph audit replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        q = ev["test"]
        require(ev["split"]["holdout_sha256"] == entry["held_out_split_sha256"] and q["model"]["rows"] == entry["held_out_records"], "HarvestMorph holdout changed")
        require((q["model"]["correct"], q["model"]["balanced_accuracy"], q["centroid"]["correct"], q["major_axis_only"]["correct"]) == (entry["held_out_correct"], entry["held_out_balanced_accuracy"], entry["centroid_correct"], entry["axis_baseline_correct"]), "HarvestMorph reported results changed")
        return
    if case.startswith("inkrelay-"):
        module = import_local("stackweft_inkrelay", release / "inkrelay.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        req = json.loads((run / "example.json").read_text(encoding="utf-8"))
        require(module.readout(req, model) == json.loads((run / "readout.json").read_text(encoding="utf-8")), "InkRelay readout replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        q = ev["holdout"]
        require(ev["holdout_sha256"] == entry["held_out_split_sha256"] and q["model"]["rows"] == entry["held_out_records"], "InkRelay writer holdout changed")
        require((q["model"]["correct"], q["model"]["top3"], q["occupancy_centroid"]["correct"], q["occupancy_centroid"]["top3"]) == (entry["held_out_correct"], entry["held_out_top3"], entry["baseline_correct"], entry["baseline_top3"]), "InkRelay reported results changed")
        return
    if case.startswith("stockpulse-"):
        module = import_local("stackweft_stockpulse", release / "stockpulse.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        rows = module.parse((run / "example.csv").read_text(encoding="utf-8"))
        require(module.audit(rows, model) == json.loads((run / "audit.json").read_text(encoding="utf-8")), "StockPulse audit replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        q = ev["holdout"]
        require(ev["holdout_pair_sha256"] == entry["held_out_split_sha256"] and q["model"]["pairs"] == entry["held_out_records"], "StockPulse holdout changed")
        require((q["model"]["mae"], q["average4"]["mae"], q["croston12"]["mae"], q["latest"]["mae"]) == (entry["held_out_mae"], entry["ma4_baseline_mae"], entry["croston_baseline_mae"], entry["latest_baseline_mae"]), "StockPulse reported results changed")
        return
    if case.startswith("sonarledger-"):
        module = import_local("stackweft_sonarledger", release / "sonarledger.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        rows = module.parse((run / "example.csv").read_text(encoding="utf-8"))
        require(module.review(rows, model) == json.loads((run / "audit.json").read_text(encoding="utf-8")), "SonarLedger audit replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        q = ev["holdout"]
        require(ev["splits"]["holdout"]["rowsha"] == entry["held_out_split_sha256"] and q["model"]["records"] == entry["held_out_records"], "SonarLedger holdout changed")
        require((q["model"]["correct"], q["model"]["macro_f1"], q["centroid"]["correct"], q["majority"]["correct"]) == (entry["held_out_correct"], entry["held_out_macro_f1"], entry["baseline_correct"], entry["majority_correct"]), "SonarLedger reported results changed")
        return
    if case.startswith("parcelcover-"):
        module = import_local("stackweft_parcelcover", release / "parcelcover.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        _, rows = module.parse((run / "example.csv").read_text(encoding="utf-8"), model["features"], list(model["model"]["classes"]))
        require(module.inventory(rows, model, .08) == json.loads((run / "audit.json").read_text(encoding="utf-8")), "ParcelCover inventory replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        q = ev["holdout"]
        require(ev["split"]["holdout_sha256"] == entry["held_out_split_sha256"] and q["model"]["rows"] == entry["held_out_records"], "ParcelCover holdout changed")
        require((q["model"]["correct"], q["model"]["macro_f1"], q["centroid"]["correct"], q["majority"]["correct"]) == (entry["held_out_correct"], entry["held_out_macro_f1"], entry["baseline_correct"], entry["majority_correct"]), "ParcelCover reported results changed")
        return
    if case.startswith("gridhour-"):
        module = import_local("stackweft_gridhour", release / "gridhour.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        rows = module.parse((run / "example.csv").read_text(encoding="utf-8"))
        require(module.forecast(rows, model) == json.loads((run / "forecast.json").read_text(encoding="utf-8")), "GridHour forecast replay changed")
        require(module.audit(rows) == json.loads((run / "audit.json").read_text(encoding="utf-8")), "GridHour audit replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        q = ev["holdout"]
        require(ev["splits"]["holdout"]["targets_sha256"] == entry["held_out_split_sha256"] and q["model"]["records"] == entry["held_out_records"], "GridHour holdout changed")
        require((q["model"]["mae"], q["previous_day"]["mae"], q["persistence"]["mae"]) == (entry["held_out_mae"], entry["previous_day_mae"], entry["persistence_mae"]), "GridHour reported results changed")
        return
    if case.startswith("airgapcal-"):
        module = import_local("stackweft_airgapcal", release / "airgapcal.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        req = json.loads((run / "example.json").read_text(encoding="utf-8"))
        require(req["station"] == module.SITE, "AirGapCal dataset station changed")
        result = module.prediction(model["model"], [req[x] for x in module.N])
        require(result == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "AirGapCal prediction replay changed")
        rows = module.parse((run / "example.csv").read_text(encoding="utf-8"))
        require(module.audit(rows, model)["counts"] == json.loads((run / "example-audit.json").read_text(encoding="utf-8")), "AirGapCal audit replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        q = ev["holdout"]
        require(ev["splits"]["holdout"]["dates_sha256"] == entry["held_out_split_sha256"] and q["selected"]["count"] == entry["held_out_records"], "AirGapCal holdout changed")
        require((q["selected"]["mae"], q["single"]["mae"], q["median"]["mae"]) == (entry["held_out_mae"], entry["single_channel_mae"], entry["median_mae"]), "AirGapCal reported metrics changed")
        return
    if case.startswith("openingstencil-"):
        module = import_local("stackweft_openingstencil", release / "openingstencil.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        req = json.loads((run / "example.json").read_text(encoding="utf-8"))
        require(module.rank(model, req) == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "OpeningStencil ranking changed")
        practice = json.loads((run / "practice.json").read_text(encoding="utf-8"))
        first = practice["items"][0]
        require(module.quiz(practice) == json.loads((run / "quiz-result.json").read_text(encoding="utf-8")), "OpeningStencil quiz changed")
        require(module.check(practice, first["id"], first["observed"]) == json.loads((run / "check-result.json").read_text(encoding="utf-8")), "OpeningStencil real-game feedback changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        q = ev["heldout"]["total"]
        require(ev["splits"]["test"]["sha256"] == entry["held_out_split_sha256"] and q["targets"] == entry["held_out_records"], "OpeningStencil game holdout changed")
        require((q["covered"], q["model_top1"], q["baseline_top1"], q["model_top3"], q["baseline_top3"]) == (entry["covered_records"], entry["held_out_correct"], entry["baseline_correct"], entry["held_out_top3"], entry["baseline_top3"]), "OpeningStencil reported scores changed")
        return
    if case.startswith("coolerbench-"):
        module = import_local("stackweft_coolerbench", release / "coolerbench.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        records = module.parse((run / "example.csv").read_text(encoding="utf-8"))
        require(module.quality(records) == json.loads((run / "example-audit.json").read_text(encoding="utf-8")), "CoolerBench sensor quality changed")
        got = module.review(model, records)
        require(got == json.loads((run / "example-result.json").read_text(encoding="utf-8")) and all(x["default_method"] == "mean_ts2_nearest_centroid" for x in got), "CoolerBench model/default replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        q = ev["heldout"]
        require(ev["splits"]["test"]["sha256"] == entry["held_out_split_sha256"] and q["rows"] == entry["held_out_records"], "CoolerBench grouped holdout changed")
        require((q["model_correct"], q["baseline_correct"], q["accepted"], q["accepted_correct"]) == (entry["held_out_correct"], entry["baseline_correct"], entry["accepted_records"], entry["accepted_correct"]), "CoolerBench recorded scores changed")
        return
    if case.startswith("localelens-"):
        module = import_local("stackweft_localelens", release / "localelens.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        req = json.loads((run / "example.json").read_text(encoding="utf-8"))
        require(module.predict(model, req["text"]) == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "LocaleLens prediction changed")
        require(module.audit(model, (run / "example.csv").read_text(encoding="utf-8")) == json.loads((run / "example-audit.json").read_text(encoding="utf-8")), "LocaleLens audit changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        q = ev["raw"]
        require(ev["splits"]["test"]["normalized_text_id_sha256"] == entry["held_out_split_sha256"] and q["test"] == entry["held_out_records"], "LocaleLens official holdout changed")
        require((q["model_correct"], q["baseline_correct"]) == (entry["held_out_correct"], entry["baseline_correct"]), "LocaleLens recorded scores changed")
        return
    if case.startswith("slumptrace-"):
        module = import_local("stackweft_slumptrace", release / "slumptrace.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        rows = module.parse((run / "example.csv").read_text(encoding="utf-8"))
        require(module.audit(rows) == json.loads((run / "example-audit.json").read_text(encoding="utf-8")), "SlumpTrace materials audit changed")
        actual = list(module.review(model, rows))
        require(actual == json.loads((run / "example-result.json").read_text(encoding="utf-8")) and all(x["default_method"] == "water_only" for x in actual), "SlumpTrace replay or default changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        q = ev["test"]
        require(ev["splits"]["test"]["sha256"] == entry["held_out_split_sha256"] and q["model_all"]["rows"] == entry["held_out_records"], "SlumpTrace held-out mixtures changed")
        require((q["model_all"]["mae_cm"], q["water_only"]["mae_cm"], q["median"]["mae_cm"]) == (entry["experimental_mae_cm"], entry["default_water_mae_cm"], entry["median_mae_cm"]), "SlumpTrace model evidence changed")
        return
    if case.startswith("stresslens-"):
        module = import_local("stackweft_stresslens", release / "stresslens.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        got = module.predict(model, json.loads((run / "example.json").read_text(encoding="utf-8")))
        require(got == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "StressLens ranking changed")
        practice = json.loads((run / "practice.json").read_text(encoding="utf-8"))
        require(module.course(practice) == json.loads((run / "quiz-result.json").read_text(encoding="utf-8")), "StressLens quiz changed")
        require(module.grade(practice, "banana", 2) == json.loads((run / "check-result.json").read_text(encoding="utf-8")), "StressLens feedback changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        q = ev["heldout"]
        require(ev["splits"]["test"]["sha256"] == entry["held_out_split_sha256"] and q["records"] == entry["held_out_records"], "StressLens group holdout changed")
        require((q["correct"], q["baseline_correct"], q["top2"]) == (entry["held_out_correct"], entry["baseline_correct"], entry["held_out_top2"]), "StressLens metrics changed")
        return
    if case.startswith("roomweave-"):
        module = import_local("stackweft_roomweave", release / "roomweave.py")
        run = weights.parent
        model = module.checked(json.loads(weights.read_text(encoding="utf-8")))
        rows = module.parse((run / "example.csv").read_text(encoding="utf-8"))
        require(list(module.batch(model, rows)) == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "RoomWeave model output changed")
        require(module.audit(rows) == json.loads((run / "example-audit.json").read_text(encoding="utf-8")), "RoomWeave survey audit changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        p, b = ev["test"]["qda"], ev["test"]["centroid"]
        require(ev["partitions"]["test"]["sha256"] == entry["held_out_split_sha256"] and p["rows"] == entry["held_out_records"], "RoomWeave measurement holdout changed")
        require((p["correct"], b["correct"], p["accepted"], p["accepted_correct"]) == (entry["held_out_correct"], entry["baseline_correct"], entry["accepted_records"], entry["accepted_correct"]), "RoomWeave reported metrics changed")
        return
    if case.startswith("rainwindow-"):
        module = import_local("stackweft_rainwindow", release / "rainwindow.py")
        run = weights.parent
        model = module.validated(json.loads(weights.read_text(encoding="utf-8")))
        got = module.predict(model, module.parse((run / "example.csv").read_text(encoding="utf-8")))
        require(got == json.loads((run / "example-result.json").read_text(encoding="utf-8")), "RainWindow example changed")
        walk = list(module.backtest(model, module.parse((run / "walk-example.csv").read_text(encoding="utf-8"))))
        require(walk == json.loads((run / "example-walk.json").read_text(encoding="utf-8")), "RainWindow walk-forward output changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        pred, persistence, climate = (ev["heldout"][key] for key in ("model", "seasonal_persistence", "climatology"))
        require(ev["partitions"]["test"]["labels_sha256"] == entry["held_out_split_sha256"] and pred["rows"] == entry["held_out_records"], "RainWindow chronological holdout changed")
        require((pred["brier"], persistence["brier"], climate["brier"]) == (entry["held_out_brier"], entry["persistence_brier"], entry["climatology_brier"]), "RainWindow Brier metrics changed")
        return
    if case.startswith("shelfpair-"):
        module = import_local("stackweft_shelfpair", release / "shelfpair.py")
        run = weights.parent
        model = module.validate(json.loads(weights.read_text(encoding="utf-8")))
        got = module.predict(model, json.loads((run / "example.json").read_text(encoding="utf-8")))
        want = json.loads((run / "example-result.json").read_text(encoding="utf-8"))
        require(got == want, "ShelfPair example changed")
        batch = module.batch(model, (run / "example-baskets.csv").read_text(encoding="utf-8"), (run / "example-catalog.csv").read_text(encoding="utf-8"), 5)
        require(batch == json.loads((run / "example-batch-result.json").read_text(encoding="utf-8")), "ShelfPair availability replay changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        pred, base = ev["heldout"]["model"], ev["heldout"]["popularity"]
        require(ev["partitions"]["test"]["basket_projection_sha256"] == entry["held_out_split_sha256"] and pred["baskets"] == entry["held_out_records"], "ShelfPair customer holdout changed")
        require((pred["hits_at_5"], base["hits_at_5"], pred["mrr_at_5"], base["mrr_at_5"]) == (entry["held_out_correct"], entry["baseline_correct"], entry["held_out_mrr_at_5"], entry["baseline_mrr_at_5"]), "ShelfPair scores changed")
        return
    if case.startswith("syntaxweft-"):
        module = import_local("stackweft_syntaxweft", release / "syntaxweft.py")
        run = weights.parent
        got = module.predict(module.read_model(weights), json.loads((run / "example.json").read_text(encoding="utf-8")))
        want = json.loads((run / "example-result.json").read_text(encoding="utf-8"))
        require(got == want, "SyntaxWeft example changed")
        report, _ = module.audit((run / "example.conllu").read_bytes())
        require(report == {"sentences": 1, "word_tokens": 8, "issues": []}, "SyntaxWeft audit changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        pred, base = ev["heldout"]["tagger"], ev["heldout"]["word_majority"]
        require(ev["splits"]["test"]["sha256"] == entry["held_out_split_sha256"] and pred["tokens"] == entry["held_out_records"], "SyntaxWeft holdout changed")
        require((pred["correct"], base["correct"], pred["macro_f1"], base["macro_f1"]) == (entry["held_out_correct"], entry["baseline_correct"], entry["held_out_macro_f1"], entry["baseline_macro_f1"]), "SyntaxWeft reported scores changed")
        return
    model = json.loads(weights.read_text(encoding="utf-8"))
    if case.startswith("meterbend-"):
        module = import_local("stackweft_meterbend", release / "meterbend.py")
        run = weights.parent
        got = module.predict(module.load_weights(model), module.parse((run / "example.csv").read_text(encoding="utf-8")))
        want = json.loads((run / "example-result.json").read_text(encoding="utf-8"))
        require(got == want, "MeterBend exact expected rows changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        require(ev["splits"]["test"]["sha256"] == entry["held_out_split_sha256"], "MeterBend split differs")
        require(ev["test"]["model"]["rows"] == entry["held_out_records"], "MeterBend row count differs")
        require(ev["test"]["model"]["f1"] == entry["held_out_f1"] and ev["test"]["baseline"]["f1"] == entry["baseline_f1"], "MeterBend exact metrics differ")
        return
    if case.startswith("garmentcue-"):
        module = import_local("stackweft_garmentcue", release / "garmentcue.py")
        run = weights.parent
        arr = module.pixels((run / "example.png").read_bytes(), "dark")
        want = json.loads((run / "example-result.json").read_text(encoding="utf-8"))
        require(module.prediction(module.weights(model), arr[None, :])[0] == want, "GarmentCue result changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))["evaluation"]
        require(ev["split_sha256"] == entry["held_out_split_sha256"], "GarmentCue split differs")
        require(ev["correct"] == entry["held_out_correct"] and ev["held_out_rows"] == entry["held_out_records"], "GarmentCue result differs")
        require(ev["baseline_correct"] == entry["baseline_correct"], "GarmentCue baseline differs")
        return
    if case.startswith("digitcaption-"):
        module = import_local("stackweft_digitcaption", release / "digitcaption.py")
        run = weights.parent
        example = json.loads((run / "example-result.json").read_text(encoding="utf-8"))
        require(module.predict(module.parse_weights(model), module.features((run / "example.wav").read_bytes())) == example, "DigitCaption result changed")
        ev = json.loads((run / "evaluation.json").read_text(encoding="utf-8"))
        require(ev["split"]["test"]["sha256"] == entry["held_out_split_sha256"], "DigitCaption split differs")
        require(ev["test"]["correct"] == entry["held_out_correct"] and ev["test"]["total"] == entry["held_out_records"], "DigitCaption result differs")
        require(ev["test"]["centroid_correct"] == entry["baseline_correct"], "DigitCaption baseline differs")
        return
    if case.startswith("lexweft-"):
        module = import_local("stackweft_lexweft", release / "lexweft.py")
        ev = json.loads((weights.parent / "evaluation.json").read_text())
        corpus = release / "data/faq-test.jsonl.gz"
        query_file = release / "data/queries-test.json"
        queries = json.loads(query_file.read_text())
        require(sha(corpus.read_bytes()) == ev["corpus_sha256"] and sha(query_file.read_bytes()) == ev["queries_sha256"], "LexWeft input digest mismatch")
        idx = module.Index(module.load_model(weights), module.parse_records(corpus))
        methods = {"hybrid": 0, "lexical": 0, "dense": 0}
        for mode in methods:
            for query in queries:
                ranked, _, _ = idx.ranked(query["query"],ev["selected"]["dense_share"],mode)
                methods[mode] += query["record"] in {result[1] for result in ranked[:5]}
            require(methods[mode] == ev["holdout"][mode]["hit5"], "LexWeft benchmark replay differed")
        require(len(queries) == entry["held_out_records"] and methods["hybrid"] == entry["held_out_top5"] and
                methods["lexical"] == entry["lexical_baseline_top5"], "LexWeft registry evidence differs")
        return
    if case.startswith("terrainweft-"):
        module = import_local("stackweft_terrainweft", release / "terrain.py")
        ev = json.loads((weights.parent / "evaluation.json").read_text())
        for name, digest in ev["dataset_sha256"].items():
            require(module.dataset_digest(release / "data" / (name + ".gz")) == digest, "TerrainWeft data hash mismatch")
        records = module.rows(release / "data/sat.tst.gz", True)
        result = module.report(module.checked_weights(model), records, 3)["metrics"]
        require(json.loads(json.dumps(result)) == ev["test"], "TerrainWeft holdout replay differs")
        require(result["records"] == entry["held_out_records"] and result["correct"] == entry["held_out_correct"] and
                result["macro_f1_all_six_classes"] == entry["held_out_macro_f1"] and
                ev["centroid_baseline_test"]["correct"] == entry["baseline_correct"], "TerrainWeft registry metrics differ")
        return
    if case.startswith("cyclemark-"):
        module = import_local("stackweft_cyclemark", release / "inference.py")
        ex = json.loads((weights.parent / "example.json").read_text(encoding="utf-8"))
        expected = json.loads((weights.parent / "example-result.json").read_text(encoding="utf-8"))
        require(module.predict(module.validate(model), ex) == expected, "CycleMark example result changed")
        ev = json.loads((weights.parent / "evaluation.json").read_text(encoding="utf-8"))
        groups = [set(g) for g in ev["groups"]]
        require(all(not groups[i] & groups[j] for i in range(3) for j in range(i + 1, 3)), "CycleMark vendor memberships overlap")
        require(ev["rows"][2] == entry["held_out_records"] and len(groups[2]) == entry["held_out_groups"], "CycleMark holdout count differs")
        require(ev["holdout"]["mae"] == entry["held_out_mae_prp"], "CycleMark headline score differs")
        require(ev["train_validation_median_baseline"]["mae"] == entry["baseline_mae_prp"], "CycleMark baseline differs")
        return
    if case.startswith("critical-temperature-"):
        module = import_local("stackweft_criticalweft", release / "inference.py")
        ex = json.loads((weights.parent / "example.json").read_text(encoding="utf-8"))
        expected = json.loads((weights.parent / "example-result.json").read_text(encoding="utf-8"))
        require(module.predict(module.validate(model), ex) == expected, "CriticalWeft example result changed")
        ev = json.loads((weights.parent / "evaluation.json").read_text(encoding="utf-8"))
        tst = ev["splits"]["test"]
        require(tst["sha256"] == entry["held_out_split_sha256"], "CriticalWeft split digest differs")
        require(tst["rows"] == entry["held_out_records"] and tst["groups"] == entry["held_out_groups"], "CriticalWeft holdout count differs")
        require(ev["test"]["model"]["mae_k"] == entry["held_out_mae_k"], "CriticalWeft headline score differs")
        require(ev["test"]["ridge"]["mae_k"] == entry["baseline_mae_k"], "CriticalWeft baseline differs")
        return
    if case.startswith("drive-signature-"):
        module = import_local("stackweft_drivesignature", release / "inference.py")
        ex = json.loads((weights.parent / "example.json").read_text(encoding="utf-8"))
        expected = json.loads((weights.parent / "example-result.json").read_text(encoding="utf-8"))
        require(module.predict(module.validate(model), ex) == expected, "DriveSignature example result changed")
        ev = json.loads((weights.parent / "evaluation.json").read_text(encoding="utf-8"))
        require(ev["splits"]["test"]["index_sha256"] == entry["held_out_split_sha256"], "DriveSignature split digest differs")
        require(ev["splits"]["test"]["rows"] == entry["held_out_records"], "DriveSignature holdout count differs")
        require(ev["test"]["model"]["correct"] == entry["held_out_correct"], "DriveSignature headline score differs")
        require(ev["test"]["single_centroid"]["correct"] == entry["baseline_correct"], "DriveSignature baseline score differs")
        return
    if case.startswith("raisin-morph-"):
        module = import_local("stackweft_raisinmorph", release / "inference.py")
        ex = json.loads((weights.parent / "example.json").read_text(encoding="utf-8"))
        expected = json.loads((weights.parent / "example-result.json").read_text(encoding="utf-8"))
        require(module.predict(module.validate(model), ex) == expected, "RaisinMorph example result changed")
        ev = json.loads((weights.parent / "evaluation.json").read_text(encoding="utf-8"))
        require(ev["splits"]["test"]["sha256"] == entry["held_out_split_sha256"], "RaisinMorph split digest differs")
        require(ev["splits"]["test"]["rows"] == entry["held_out_records"], "RaisinMorph holdout count differs")
        require(ev["test"]["model"]["correct"] == entry["held_out_correct"], "RaisinMorph headline score differs")
        require(ev["test"]["area_only"]["correct"] == entry["baseline_correct"], "RaisinMorph baseline score differs")
        return
    if case.startswith("mail-sift-"):
        module = import_local("stackweft_mailsift", release / "inference.py")
        ex = json.loads((weights.parent / "example.json").read_text())
        expected = json.loads((weights.parent / "example-result.json").read_text())
        inferred = module.classify(ex, module.load(weights))
        require(inferred == expected, "MailSift example result changed")
        ev = json.loads((weights.parent / "evaluation.json").read_text())
        require(ev["splits"][-1]["sha256"] == entry["held_out_split_sha256"], "MailSift split digest differs")
        require(ev["tn"]+ev["fp"]+ev["fn"]+ev["tp"] == entry["held_out_records"], "MailSift holdout count differs")
        require(ev["tn"]+ev["tp"] == entry["held_out_correct"], "MailSift headline score differs")
        require(abs(2*ev["tp"]/(2*ev["tp"]+ev["fp"]+ev["fn"])-entry["held_out_f1"]) < 1e-12, "MailSift F1 differs")
        return
    if case.startswith("plant-output-"):
        import csv
        module = import_local("stackweft_coilgauge", release / "inference.py")
        folder = weights.parent
        ex = json.loads((folder / "example-result.json").read_text())
        require(module.predict(model, ex["input"]) == ex["prediction"], "CoilGauge example prediction changed")
        packet = folder / "paired-holdout.csv"
        require(sha(packet.read_bytes()) == entry["held_out_split_sha256"], "CoilGauge holdout hash changed")
        with packet.open(newline="") as f:
            rows = list(csv.DictReader(f))
        ev = json.loads((folder / "evaluation.json").read_text())
        require(len({r["case_id"] for r in rows}) == len(rows) == ev["test_rows"] == entry["held_out_records"],
                "CoilGauge holdout case count changed")
        for col, report, key in (("candidate", "test", "held_out_mae_MW"), ("baseline", "linear_test", "baseline_mae_MW")):
            errors = [abs(float(r[col])-float(r["observed"])) for r in rows]
            require(abs(statistics.fmean(errors)-ev[report]["mae_MW"]) < 1e-7 and
                    ev[report]["mae_MW"] == entry[key], "CoilGauge holdout MAE changed")
        return
    if case.startswith("letterform-voice-"):
        module = import_local("stackweft_letterform", release / "inference.py")
        model = module.weights(model)
        rows = json.loads((weights.parent / "holdout-examples.json").read_text())
        require(len(rows) == 26, "LetterForm sample count changed")
        for row in rows:
            require(module.predict(model, row["input"]) == row["prediction"], "LetterForm sample changed")
        q = json.loads((weights.parent / "evaluation.json").read_text())
        require(q["held_out"] == entry["held_out_records"] and q["held_out_split_sha256"] == entry["held_out_split_sha256"]
                and q["model"]["correct"] == entry["held_out_correct"] and q["centroid_baseline"]["correct"] == entry["baseline_correct"]
                and q["model"]["macro_f1"] == entry["held_out_macro_f1"] and q["centroid_baseline"]["macro_f1"] == entry["baseline_macro_f1"],
                "LetterForm benchmark evidence changed")
        return
    if case.startswith("pm25-next-hour-"):
        module = import_local("stackweft_stormsill", release / "inference.py")
        weights_verified = module.load_weights(weights)
        rows = json.loads((weights.parent / "holdout-examples.json").read_text())
        require(len(rows) == 120 and len({x["station"] for x in rows})==12, "StormSill replay coverage changed")
        for row in rows:
            require(module.score(weights_verified, row["input"]) == row["result"], "StormSill prediction changed")
        report = json.loads((weights.parent / "evaluation.json").read_text())
        q = report["test"]
        require(report["counts"]["test"] == entry["held_out_records"] == sum(x["records"] for x in q["stations"].values())
                and q["sha256"] == entry["held_out_split_sha256"] and q["model"]["mae"] == entry["held_out_mae"]
                and q["persistence"]["mae"] == entry["baseline_mae"] and q["model"]["rmse"] == entry["held_out_rmse"]
                and q["persistence"]["rmse"] == entry["baseline_rmse"], "StormSill benchmark evidence changed")
        return
    if case.startswith("article-engagement-score-"):
        module = import_local("stackweft_storygauge", release / "inference.py")
        result = module.score(module.validate(model), module.read(weights.parent / "example.json"))
        require(result == module.read(weights.parent / "example-result.json"), "StoryGauge sample mismatch")
        q = module.read(weights.parent / "evaluation.json")["metrics"]["test"]
        require(q["rows"] == entry["held_out_records"] and
                q["sha256"] == entry["held_out_split_sha256"] and
                q["model"]["ap"] == entry["held_out_ap"] and q["linear_baseline"]["ap"] == entry["baseline_ap"] and
                q["model"]["auc"] == entry["held_out_auc"] and q["linear_baseline"]["auc"] == entry["baseline_auc"],
                "StoryGauge holdout evidence mismatch")
        return
    if case.startswith("yacht-resistance-"):
        module = import_local("stackweft_hullwake", release / "inference.py")
        split = import_local("stackweft_hullwake_split", release / "data_split.py")
        loaded = module.valid(model)
        sample = module.predict(loaded, module.read(weights.parent / "example.json"))
        require(sample == module.read(weights.parent / "example-result.json"), "HullWake sample mismatch")
        r = module.read(weights.parent / "evaluation.json")["metrics"]["test"]
        _, held = split.dataset(release / "yacht_hydrodynamics.data")[2]
        h = sha((json.dumps(held, sort_keys=True, separators=(",", ":")) + "\n").encode())
        mae = round(sum(abs(module.predict(loaded, dict(zip(module.KEYS, x[:6])))["resistance_ratio"]-x[6])
                        for x in held)/len(held), 8)
        require(r["sha256"] == h == entry["held_out_split_sha256"] and len(held) == entry["held_out_records"] and
                mae == r["model"]["mae"] == entry["held_out_mae"] and
                r["speed_baseline"]["mae"] == entry["baseline_mae"], "HullWake holdout evidence mismatch")
        return
    if case.startswith("forest-cover-classifier-"):
        module = import_local("stackweft_canopytrace", release / "inference.py")
        result = module.predict(module.validate(model), module.read(weights.parent / "example.json"))
        require(result == module.read(weights.parent / "example-result.json"), "CanopyTrace sample mismatch")
        report = module.read(weights.parent / "evaluation.json")
        r, b = report["held_out"]["tree"], report["held_out"]["gaussian_nb"]
        require(r["correct"] == entry["held_out_correct"] and r["total"] == entry["held_out_records"] and
                r["balanced_accuracy"] == entry["balanced_accuracy"] and
                b["balanced_accuracy"] == entry["baseline_balanced_accuracy"] and
                b["correct"] == entry["baseline_correct"] and
                report["splits"]["test"]["sha256"] == entry["held_out_split_sha256"], "CanopyTrace evidence mismatch")
        return
    if case.startswith("session-conversion-score-"):
        module = import_local("stackweft_validation_weftcart", release / "inference.py")
        report = module.read(weights.parent / "evaluation.json")
        observed = round(module.probability(module.validate(model), module.read(weights.parent / "example.json")),8)
        require(observed == module.read(weights.parent / "example-result.json")["conversion_score"], "WeftCart sample mismatch")
        t = report["results"]["test"]
        require(report["splits"]["test"]["sha256"] == entry["held_out_split_sha256"] and
                t["compact"]["average_precision"] == entry["held_out_ap"] and
                t["log_linear"]["average_precision"] == entry["baseline_ap"], "WeftCart evaluation mismatch")
        return
    if case.startswith("steel-fault-triage-"):
        module = import_local("stackweft_validation_steel", release / "inference.py")
        report = module.read(weights.parent / "evaluation.json")
        observed = module.predict(module.validate(model), module.read(weights.parent / "example.json"), .10)
        require(observed == module.read(weights.parent / "example-result.json"), "Steel Triage sample mismatch")
        test = report["results"]["test"]
        require(report["splits"]["test"]["sha256"] == entry["held_out_split_sha256"] and
                test["compact"]["correct"] == entry["held_out_correct"] and
                test["baseline"]["correct"] == entry["baseline_correct"], "Steel Triage evaluation mismatch")
        return
    if case.startswith("phone-motion-classifier-"):
        module = import_local("stackweft_validation_phone_motion", release / "inference.py")
        report = module.read(weights.parent / "evaluation.json")
        observed = module.infer(module.validate(model), module.read(weights.parent / "example.json"))
        require(observed == module.read(weights.parent / "example-result.json")["activity"], "Phone Motion sample mismatch")
        require(report["splits"]["test"]["sha256"] == entry["held_out_split_sha256"] and
                report["holdout"]["model"]["correct"] == entry["held_out_correct"] and
                report["holdout"]["centroid"]["correct"] == entry["baseline_correct"], "Phone Motion evaluation mismatch")
        return
    if case.startswith("appliance-energy-forecast-"):
        module = import_local("stackweft_validation_energy", release / "inference.py")
        report = module.read(weights.parent / "evaluation.json")
        sample = module.read(weights.parent / "example.json")
        observed = module.estimate(module.validate(model), module.features(sample))
        test = report["results"]["test"]
        require(observed == module.read(weights.parent / "example-result.json")["forecast_wh"], "Energy sample mismatch")
        require(report["partitions"]["test"]["sha256"] == entry["held_out_split_sha256"] and
                test["compact"]["mae_wh"] == entry["held_out_mae_wh"] and
                test["persistence"]["mae_wh"] == entry["baseline_mae_wh"], "Energy evaluation mismatch")
        return
    if case.startswith("page-block-forest-"):
        module = import_local("stackweft_validation_page_blocks", release / "inference.py")
        report = module.read(weights.parent / "evaluation.json")
        example = module.read(weights.parent / "example.json")
        observed = module.CLASSES[module.classify(module.validate(model), example)]
        require(observed == module.read(weights.parent / "example-result.json")["class"], "Page Block sample mismatch")
        require(report["splits"]["test"]["sha256"] == entry["held_out_split_sha256"] and
                report["test"]["compact"]["correct"] == entry["held_out_correct"] and
                report["test"]["baseline"]["correct"] == entry["baseline_correct"], "Page Block receipt mismatch")
        return
    if case.startswith("abalone-ring-interval-"):
        module = import_local("stackweft_validation_abalone", release / "inference.py")
        report = module.read(weights.parent / "evaluation.json")
        example = module.read(weights.parent / "example.json")
        observed = module.estimate(module.validate(model), example)
        expected = module.read(weights.parent / "example-result.json")
        require(all(abs(observed[k]-expected[k]) <= 1e-9 for k in ("estimated_rings","lower_rings","upper_rings")), "Abalone inference mismatch")
        require(report["partitions"]["test"]["sha256"] == entry["held_out_split_sha256"] and
                report["test"]["mae"] == entry["held_out_mae_rings"] and
                report["test"]["covered"] == entry["held_out_interval_covered"], "Abalone benchmark receipt mismatch")
        return
    if case.startswith("room-occupancy-tree-"):
        module = import_local("stackweft_validation_occupancy", release / "inference.py")
        report = module.read(weights.parent / "evaluation.json")
        example = module.read(weights.parent / "example.json")
        observed = bool(module.classify(module.validate(model), example))
        require(observed == module.read(weights.parent / "example-result.json")["occupied"], "Occupancy example mismatch")
        require(report["splits"]["test"]["sha256"] == entry["held_out_split_sha256"] and
                report["test"]["tree"]["correct"] == entry["held_out_correct"] and
                report["test"]["single_light"]["correct"] == entry["baseline_correct"], "Occupancy receipt mismatch")
        return
    if case.startswith("airfoil-noise-regressor-"):
        module = import_local("stackweft_validation_airfoil", release / "inference.py")
        report = module.read(weights.parent / "evaluation.json")
        sample = module.read(weights.parent / "example.json")
        observed = module.infer(module.validate(model), sample)
        reference = module.read(weights.parent / "example-result.json")["estimate_db"]
        require(abs(observed-reference) <= 1e-9, "Airfoil inference mismatch")
        require(report["split"]["test"]["sha256"] == entry["held_out_split_sha256"] and
                report["test"]["float32"]["mae"] == entry["held_out_mae_db"] and
                report["test"]["linear"]["mae"] == entry["baseline_mae_db"], "Airfoil receipt mismatch")
        return
    if case.startswith("dry-bean-shape-qda-"):
        module = import_local("stackweft_validation_drybean", release / "inference.py")
        report = module.read(weights.parent / "evaluation.json")
        example = module.read(weights.parent / "example.json")
        observed = module.classify(module.validate(model), example)
        require(observed == module.read(weights.parent / "example-result.json")["class"], "Dry Bean example mismatch")
        require(report["splits"]["test"]["sha256"] == entry["held_out_split_sha256"] and
                report["test"]["float32"]["correct"] == entry["held_out_correct"] and
                report["test"]["prototype"]["correct"] == entry["baseline_correct"], "Dry Bean model card disagrees")
        return
    if case.startswith("pulsar-candidate-ranker-"):
        module = import_local("stackweft_validation_pulsar", release / "inference.py")
        report = json.loads((weights.parent / "evaluation.json").read_bytes())
        demo = module.read(weights.parent / "example.json")
        observed = module.infer(module.validate(model), demo)
        require(observed == module.read(weights.parent / "example-result.json"), "Pulsar model example disagrees")
        measured = report["measured"]["held_out"]
        require(report["splits"]["test"]["sha256"] == entry["held_out_split_sha256"] and
                measured["int16"]["records"] == entry["held_out_records"] and
                measured["int16"]["correct"] == entry["held_out_correct"] and
                measured["single_feature"]["correct"] == entry["baseline_correct"], "Pulsar card disagrees with receipt")
        return
    if case.startswith("review-sentiment-transfer-"):
        module = import_local("stackweft_validation_review", release / "inference.py")
        report = json.loads((weights.parent / "evaluation.json").read_bytes())
        require(all(sha((weights.parent / (k + ".tsv")).read_bytes()) == v
                    for k, v in report["dataset_sha256"].items()), "Review corpus changed")
        test = module.split(module.data(weights.parent))["test"]
        require(module.fingerprint(test) == report["splits"]["test"]["sha256"] ==
                entry["held_out_split_sha256"], "Review holdout changed")
        observed = module.replay(weights.parent)["test"]
        require(observed == report["model"]["test"] and observed["records"] ==
                entry["held_out_records"] and observed["correct"] == entry["held_out_correct"],
                "Review card disagrees with replay")
        return
    if case.startswith("bikeshare-daily-ridge-"):
        module = import_local("stackweft_validation_bikeshare", release / "inference.py")
        report = json.loads((weights.parent / "evaluation.json").read_bytes())
        data = weights.parent / "daily.csv"
        require(sha(data.read_bytes()) == report["data_sha256"], "Bikeshare dataset changed")
        test = module.split(module.read(data))["test"]
        require(module.fingerprint(test) == report["splits"]["test"]["sha256"] ==
                entry["held_out_split_sha256"], "Bikeshare holdout changed")
        model = module.replay(weights.parent)["test"]
        base = module.metrics(test, lambda _, past: past[-1])
        require(model == report["model"]["test"] and base == report["baseline"]["test"] and
                model["records"] == entry["held_out_records"] and model["mae"] ==
                entry["held_out_mae"] and base["mae"] == entry["baseline_mae"] and
                entry["status"] == "Experimental, not promoted", "Bikeshare card disagrees with replay")
        return
    if case.startswith("concrete-mix-ridge-"):
        module = import_local("stackweft_validation_concrete",release / "inference.py")
        report = json.loads((weights.parent / "evaluation.json").read_bytes())
        observations = weights.parent / "observations.csv"
        require(sha(observations.read_bytes()) == report["dataset_csv_sha256"], "Concrete dataset changed")
        rows, _ = module.mixtures(observations)
        test = module.split(rows)["test"]
        require(module.split_hash(test) == report["splits"]["test"]["sha256"] ==
                entry["held_out_split_sha256"], "Concrete holdout changed")
        actual = module.replay(weights.parent)["test"]
        require(actual == report["quantized"]["test"] and actual["records"] ==
                entry["held_out_records"] and actual["mae_mpa"] == entry["held_out_mae_mpa"],
                "Concrete card disagrees with inference")
        return
    if case.startswith("seeds-discriminant-"):
        module = import_local("stackweft_validation_seeds",release / "inference.py")
        report = json.loads((weights.parent / "evaluation.json").read_bytes())
        holdout = (weights.parent / "test.json").read_bytes()
        require(sha(holdout) == report["splits"]["test"]["sha256"] == entry["held_out_split_sha256"],
                "Seeds holdout hash changed")
        measured = module.replay(weights.parent)["test"]
        rows = json.loads(holdout)
        predictor = module.load(weights)
        hits = sum(module.predict(predictor,features)==label for features,label in rows)
        require(hits == measured["correct"] == entry["held_out_correct"] and
                len(rows) == measured["records"] == entry["held_out_records"],
                "Seeds card disagrees with inference")
        return
    if case.startswith("auto-mpg-ridge-"):
        module = import_local("stackweft_validation_auto_mpg", release / "inference.py")
        report = json.loads((weights.parent / "evaluation.json").read_bytes())
        data = (weights.parent / "test.json").read_bytes()
        require(sha(data) == report["splits"]["test"]["sha256"] == entry["held_out_split_sha256"],
                "Auto MPG holdout hash changed")
        rows = json.loads(data)
        portable = module.load(weights)
        errors = [abs(module.predict(portable, features)-target) for features,target in rows]
        mae = round(statistics.fmean(errors),6)
        rmse = round(statistics.fmean(error**2 for error in errors)**0.5,6)
        actual = {"records":len(rows),"mae_mpg":mae,"rmse_mpg":rmse}
        require(actual == report["scores"]["test"] and
                (len(rows),mae,rmse) == (entry["held_out_records"],entry["held_out_mae_mpg"],entry["held_out_rmse_mpg"]),
                "Auto MPG holdout results changed")
        return
    if case.startswith("digit-prototypes-u8-"):
        module = import_local("stackweft_validation_digits", release / "inference.py")
        result = module.evaluate(model, release / "verified-run/held-out-data.b64")
        report = json.loads((release / "verified-run/evaluation.json").read_text())
        require(result == report["test"], "published digit holdout result changed")
        require(report["splits"]["test"]["sha256"] == entry["held_out_split_sha256"], "digit holdout split hash changed")
        require(result["correct"] == entry["held_out_correct"] and result["total"] == entry["held_out_records"],
                "digit model card score does not match inference")
        return
    elif case.startswith("digit-mlp-q16-"):
        module = import_local("stackweft_validation_mlp_digits", release / "inference.py")
        packet = release / "verified-run/held-out-data.b64"
        report = json.loads((release / "verified-run/evaluation.json").read_text())
        result = module.evaluate(model, packet)
        require(module.fingerprint(module.evaluation_rows(packet)) == report["splits"]["test"]["sha256"] ==
                entry["held_out_split_sha256"], "neural digits holdout fingerprint changed")
        require(result == report["test"] and result["correct"] == entry["held_out_correct"] and
                result["total"] == entry["held_out_records"], "neural digits score changed")
        return
    elif case.startswith("ai-industry-text-nb-"):
        module = import_local("stackweft_validation_lab", release / "lab.py")
        held, _, _ = module.read(release / "eval.jsonl")
        prep = module.prepare(model)
        count = sum(module.predict(prep, x, model["alpha"]) == y for x, y in held)
    elif case.startswith(("wine-gaussian-nb-", "wine-nearest-centroid-")):
        module = import_local("stackweft_validation_benchmark", release / "benchmark.py")
        rows, _, _ = module.load(release / "wine.data")
        train, validation, test = module.split(rows, 42)
        algo = "centroid" if case.startswith("wine-nearest-centroid-") else "gaussian_nb"
        held = test
        count = module.score(model, test, algo)["correct"]
        require(module.split_hash(test) == entry["held_out_split_sha256"], "held-out split changed")
    elif case.startswith("wine-nearest-neighbors-"):
        original = sys.modules.get("benchmark")
        benchmark = import_local("stackweft_validation_knn_benchmark", release / "benchmark.py")
        sys.modules["benchmark"] = benchmark
        try:
            module = import_local("stackweft_validation_neighbors", release / "neighbors.py")
        finally:
            if original is None:
                del sys.modules["benchmark"]
            else:
                sys.modules["benchmark"] = original
        rows, _, _ = benchmark.load(release / "wine.data")
        _, _, held = benchmark.split(rows, 42)
        require(benchmark.split_hash(held) == entry["held_out_split_sha256"], "held-out split changed")
        count = module.metric(model, held, model["k"])["correct"]
    else:
        raise ValueError(f"model requires a local inference verifier: {case}")
    require(count == entry["held_out_correct"] and len(held) == entry["held_out_records"], f"reported score differs: {case}")


def markdown_links(root):
    count = 0
    for path in [root / "README.md", root / "llms.txt", *sorted((root / "models").glob("*/MODEL-CARD.md"))]:
        for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            part = urlsplit(link)
            if part.scheme or part.netloc or not part.path:
                continue
            dest = (path.parent / unquote(part.path)).resolve()
            require(dest.is_relative_to(root.resolve()) and dest.exists(), f"broken local link in {path.name}: {link}")
            count += 1
    return count


def verify(root, deep=False):
    index = json.loads(resolve(root, "publication/index.json").read_text())
    entries = index["releases"]
    require(index["schema"] == "stackweft.release-index.v1" and index["attribution"] == ATTR, "invalid release index")
    require(len({(x["id"], x["version"]) for x in entries}) == len(entries), "duplicate releases")
    members = sum(archive(root, entry) for entry in entries)
    cfg = json.loads(resolve(root, "project/config.json").read_text())
    require(cfg["project_attribution"] == ATTR, "missing project attribution")
    sources = {resolve(root, e["source"] + "/SHA256SUMS").parent for e in entries}
    catpath = resolve(root, cfg["catalogue"])
    require(catpath.parent in sources, "catalogue path is not in a registered release")
    module = import_local("stackweft_validation_catalogue", catpath.parent / "stackweft.py")
    catalogue = module.validate(json.loads(catpath.read_text()))
    registry = json.loads(resolve(root, cfg["model_registry"]).read_text())
    models = registry["models"]
    require(registry["attribution"] == ATTR and len({m["id"] for m in models}) == len(models), "invalid model registry")
    readme = resolve(root, "README.md").read_text()
    for m in models:
        card_path = "models/" + m["id"] + "/MODEL-CARD.md"
        card = resolve(root, card_path).read_text()
        sidecar = json.loads(resolve(root, "models/" + m["id"] + "/model-info.json").read_text())
        weights = local_link(root, m["weights"], m["release_commit"])
        require(sidecar == m and m["attribution"] == ATTR and ATTR in card and card_path in readme,
                f"missing model attribution, card link or metadata: {m['id']}")
        filename = "weights.json.gz" if m["id"].startswith("syntaxweft-") else "weights.json"
        if m["id"] == "transitbench-v0.1.1":
            filename = "tree-weights.json"
            require(weights == root / "releases/transitbench/v0.1.1/evidence" / filename
                    and local_link(root, m["evaluation"], m["release_commit"]) == weights.with_name("tree-evaluation.json"),
                    "TransitBench tree evidence path mismatch")
        if m["id"] == "transitbench-v0.1.2":
            filename = "triage-weights.json"
            rel = root / "releases/transitbench/v0.1.2"
            require(weights == rel / "evidence" / filename
                    and local_link(root, m["evaluation"], m["release_commit"]) == weights.with_name("triage-evaluation.json"),
                    "TransitBench selective evidence path mismatch")
            companions = m["additional_weights"]
            require(len(companions) == 2, "missing TransitBench selective companion weights")
            observed = {}
            for companion in companions:
                companion_path = local_link(root, companion["url"], m["release_commit"])
                actual = sha(companion_path.read_bytes())
                require(actual == companion["sha256"], "TransitBench companion weights hash mismatch")
                observed[companion_path] = actual
            policy = json.loads(weights.read_bytes())
            require(set(observed) == {rel / "evidence/tree-weights.json", rel / "verified-run/weights.json"}
                    and policy["tree_sha256"] == observed[rel / "evidence/tree-weights.json"]
                    and policy["baseline_sha256"] == observed[rel / "verified-run/weights.json"],
                    "TransitBench policy does not bind exact companion weights")
        require(weights.parent.parent in sources and weights.name == filename, "model weights are not in a registered release")
        require(sha(weights.read_bytes()) == m["weights_sha256"], f"weights hash mismatch: {m['id']}")
        local_link(root, m["evaluation"], m["release_commit"])
        if deep:
            model_inference(m, weights)
    result = {"archives":len(entries),"archive_members":members,"models":len(models),"catalogue_domains":len({r['domain'] for r in catalogue['categories']}),
              "catalogue_categories":len(catalogue["categories"]),"named_offerings":len(catalogue["offerings"]),"local_links":markdown_links(root)}
    if deep:
        for e in entries:
            if (e["id"], e["version"], e["commit"]) == ("windowceiling", "0.1.0", "04e5920cb7a04d28722366f29fdd5b772c8af36a"):
                # The immutable historical archive uses an explicit CLI harness, not unittest tests.
                require(e["tests"] == 3 and e["source"] == "releases/windowceiling/v0.1.0" and
                        e["sha256"] == "3ad9dc04b60659508d08145350ba6af23f73fc1dc083aa3e68371bc0605c8897",
                        "WindowCeiling harness receipt changed")
                completed = subprocess.run([sys.executable, "test.py"], cwd=root/e["source"],
                                           check=True, timeout=60, capture_output=True, text=True)
                require(completed.stdout.strip() == "3 CLI cases passed", "WindowCeiling did not execute its three cases")
            elif (e["id"], e["version"], e["commit"]) == ("windowbudget", "0.1.0", "7f6c990801815afd032be40420516e2f4c92b795"):
                # This exact existing release runs CLI fixtures, not unittest cases.
                require(e["tests"] == 3 and e["source"] == "releases/windowbudget/v0.1.0" and
                        e["sha256"] == "57fb3ec29c68b485a8e5fae925994225223110377a42b89be94be1cf93724ff1",
                        "WindowBudget harness receipt changed")
                completed = subprocess.run([sys.executable, "test.py"], cwd=root/e["source"],
                                           check=True, timeout=60, capture_output=True, text=True)
                require(completed.stdout.strip() == "3 CLI fixtures passed",
                        "WindowBudget did not execute its three CLI fixtures")
            elif (e["id"], e["version"], e["commit"]) == ("windowregret", "0.1.0", "82df50bce3fe497deaaa23dd8a229b712648e714"):
                # This immutable existing release runs exactly three CLI fixtures.
                require(e["tests"] == 3 and e["source"] == "releases/windowregret/v0.1.0" and
                        e["sha256"] == "59aed9a9a89e60f59da662c6d61f972a3fb9dd9e65886c4ce4f6f2a06207e801", "WindowRegret harness receipt changed")
                completed = subprocess.run([sys.executable, "test.py"], cwd=root/e["source"],
                                           check=True, timeout=60, capture_output=True, text=True)
                require(completed.stdout.strip() == "3 CLI fixtures passed", "WindowRegret fixtures did not run")
            elif (e["id"], e["version"], e["commit"]) == ("windowpair", "0.1.0", "66f6030a32e48ad91a3e3241f68ca4507df44bd3"):
                require(e["tests"] == 3 and e["source"] == "releases/windowpair/v0.1.0" and
                        e["sha256"] == "ca440e627e65fe4e7e37a0d2d3571d4f987ffe1e39234e6cede3cfa6f2cb4c70", "WindowPair harness receipt changed")
                completed = subprocess.run([sys.executable, "test.py"], cwd=root/e["source"],
                                           check=True, timeout=60, capture_output=True, text=True)
                require(completed.stdout.strip() == "3 CLI fixtures passed", "WindowPair fixtures did not run")
            elif (e["id"], e["version"], e["commit"]) == ("windowswitch", "0.1.0", "882bb50b37d5e8e2d50be1ee3ab6bd14bdbf3200"):
                require(e["tests"] == 3 and e["source"] == "releases/windowswitch/v0.1.0" and
                        e["sha256"] == "cbdf4042a22e729b766fba8c53b1c78b83f79a4755aeb40ee34981311f31b971", "WindowSwitch harness receipt changed")
                completed = subprocess.run([sys.executable, "test.py"], cwd=root/e["source"],
                                           check=True, timeout=60, capture_output=True, text=True)
                require(completed.stdout.strip() == "3 CLI fixtures passed", "WindowSwitch fixtures did not run")
            elif (e["id"], e["version"], e["commit"]) == ("windowquota", "0.1.0", "d5f367b538f534c8012c7a15894341524c35dc8b"):
                require(e["tests"] == 3 and e["source"] == "releases/windowquota/v0.1.0" and
                        e["sha256"] == "ef9941af40066bea3ad97c495adef33d0f763ddcd0d070a12fed7d4673e48722", "WindowQuota harness receipt changed")
                completed = subprocess.run([sys.executable, "test.py"], cwd=root/e["source"],
                                           check=True, timeout=60, capture_output=True, text=True)
                require(completed.stdout.strip() == "3 CLI fixtures passed", "WindowQuota fixtures did not run")
            elif (e["id"], e["version"], e["commit"]) == ("windowdwell", "0.1.0", "3cadd8ec60f244ec9b7314f5fadb9c13216b4de4"):
                require(e["tests"] == 3 and e["source"] == "releases/windowdwell/v0.1.0" and
                        e["sha256"] == "8f074d54ed378511f790e34f498862d431053af5310d5ea5f1de919546236e27", "WindowDwell harness receipt changed")
                completed = subprocess.run([sys.executable, "test.py"], cwd=root/e["source"],
                                           check=True, timeout=60, capture_output=True, text=True)
                require(completed.stdout.strip() == "3 CLI fixtures passed", "WindowDwell fixtures did not run")
            elif (e["id"], e["version"], e["commit"]) == ("windowfrontier", "0.1.0", "b101ec28284dc2732a7a2579240cb68f90481f5c"):
                require(e["tests"] == 3 and e["source"] == "releases/windowfrontier/v0.1.0" and
                        e["sha256"] == "449a700615f0294f4bb9e5f747aaee836130e408701eb8bf700ed1f12ebfe639", "WindowFrontier harness receipt changed")
                completed = subprocess.run([sys.executable, "test.py"], cwd=root/e["source"],
                                           check=True, timeout=60, capture_output=True, text=True)
                require(completed.stdout.strip() == "3 CLI fixtures passed", "WindowFrontier fixtures did not run")
            elif (e["id"], e["version"], e["commit"]) == ("windowtransit", "0.1.0", "a1709ec42332cc29c8c81ab984106562e1bbb0da"):
                require(e["tests"] == 3 and e["source"] == "releases/windowtransit/v0.1.0" and
                        e["sha256"] == "7089297b321c4fad10dfdcf043c0d2ab84f23bb736205b703863767beaa843a2", "WindowTransit harness receipt changed")
                completed = subprocess.run([sys.executable, "test.py"], cwd=root/e["source"],
                                           check=True, timeout=60, capture_output=True, text=True)
                require(completed.stdout.strip() == "3 CLI fixtures passed", "WindowTransit fixtures did not run")
            elif (e["id"], e["version"], e["commit"]) == ("batchcuts", "0.1.0", "2b5fcbdbc4c4e0b7851512922cf027380467bf20"):
                require(e["tests"] == 3 and e["source"] == "releases/batchcuts/v0.1.0" and
                        e["sha256"] == "6f0bfa5f706a2e2133194be9bd42b84cf266e73ca73d3605115d0d1d0498b813", "BatchCuts harness receipt changed")
                completed = subprocess.run([sys.executable, "test.py"], cwd=root/e["source"],
                                           check=True, timeout=60, capture_output=True, text=True)
                require(completed.stdout.strip() == "3 CLI fixtures passed", "BatchCuts fixtures did not run")
            elif (e["id"], e["version"], e["commit"]) == ("batchalign", "0.1.0", "d7040fc023807c05cee5d8bf58b5d191b4ce15e4"):
                require(e["tests"] == 3 and e["source"] == "releases/batchalign/v0.1.0" and
                        e["sha256"] == "61c6a8f0238deba6569d590b8ef147a4f129fee0cc43e7b1824385af64015d6c", "BatchAlign harness receipt changed")
                completed = subprocess.run([sys.executable, "test.py"], cwd=root/e["source"],
                                           check=True, timeout=60, capture_output=True, text=True)
                require(completed.stdout.strip() == "3 CLI fixtures passed", "BatchAlign fixtures did not run")
            elif (e["id"], e["version"], e["commit"]) == ("batchshapes", "0.1.0", "1b7f5e09d89b4fa1c0209f6fdc5f2f0164603778"):
                require(e["tests"] == 3 and e["source"] == "releases/batchshapes/v0.1.0" and
                        e["sha256"] == "5a7eb5b16a77fff0f6ee4d834f9412335ab348cbc6dc03779d9d76140691dc8c", "BatchShapes harness receipt changed")
                completed = subprocess.run([sys.executable, "test.py"], cwd=root/e["source"],
                                           check=True, timeout=60, capture_output=True, text=True)
                require(completed.stdout.strip() == "3 CLI fixtures passed", "BatchShapes fixtures did not run")
            elif (e["id"], e["version"], e["sha256"]) == ('snapshotloom', '0.2.0', 'bc45afc2a1eac0d80fc80a7914ac9069d3b1f413c2715f1c9223bdaab6b90481'):
                # This standalone script runs assertions at module scope, outside unittest discovery.
                require(e["source"] == 'releases/snapshotloom/v0.2.0' and e["tests"] == 7, "Standalone studio receipt changed")
                completed = subprocess.run([sys.executable, "-B", "test_studio.py"], cwd=root/e["source"],
                                           check=True, timeout=60, capture_output=True, text=True)
                require(completed.stdout.strip() == 'PASS: exact historical native CSV fixture, immutable versions and parent graph, diff counts 1/1/1, stale/wrong pin/overwrite controls, ref rollback and restart, exact CSV restoration and ZIP, real HTTP forms', "Standalone studio checks did not complete")
            elif (e["id"], e["version"], e["sha256"]) == ('foldfence', '0.2.0', '8f5e91e883b73b545db726632fbf7e16d8975349901dc6710f9339c097c18a51'):
                # This standalone script runs assertions at module scope, outside unittest discovery.
                require(e["source"] == 'releases/foldfence/v0.2.0' and e["tests"] == 10, "Standalone studio receipt changed")
                completed = subprocess.run([sys.executable, "-B", "test_studio.py"], cwd=root/e["source"],
                                           check=True, timeout=60, capture_output=True, text=True)
                require(completed.stdout.strip() == 'PASS actual CLI + loopback forms: native measured 4 rows, hold 2 crossing folds; explicit 3 or 0 selection, history CAS, stale/invalid/export holds, retained row identities, deterministic export and restart', "Standalone studio checks did not complete")
            elif (e["id"], e["version"], e["sha256"]) == ('canaryweft', '0.2.0', '72a8322528d7795638c17b4d724c317dd5cdc7ab0ef36f3bed065c35c1767524'):
                # This standalone script runs assertions at module scope, outside unittest discovery.
                require(e["source"] == 'releases/canaryweft/v0.2.0' and e["tests"] == 8, "Standalone studio receipt changed")
                completed = subprocess.run([sys.executable, "-B", "test_studio.py"], cwd=root/e["source"],
                                           check=True, timeout=60, capture_output=True, text=True)
                require(completed.stdout.strip() == 'PASS: exact 1,968 row native archive and independent rational delta; required missing segment holds, swapped single segment holds despite aggregate pass; persistent immutable pinned policy/runs, same-source compare, deterministic scoped export/replay, hostile CLI and actual optimized HTTP', "Standalone studio checks did not complete")
            elif (e["id"], e["version"], e["sha256"]) in {
                ("localbatch-recipient", "0.1.0", "08bc699e3d704e36484f64c15f64b8b71ee3c7d66a7b3574f81d109730cbd370"),
                ("localbatch-co-review", "0.1.0", "bd278be302abb302437259f9b787419e9b4b56f791f771f961f8bc8b5f557084"),
            }:
                import tempfile as packet_temp, os as packet_os, hashlib as packet_hash
                require(e["source"] == "releases/"+e["id"]+"/v0.1.0" and e["tests"] == 7, "Demo test receipt changed")
                with packet_temp.TemporaryDirectory() as td:
                    demo = Path(td).resolve()/"demo"
                    packet = demo/"results.zip"
                    pin = "9f07268551035b6aeb7fe980f6f79df7fc118f0876512d311c4909b60fc5c143"
                    for args in (["demo_setup.py", demo],
                                 ["delivery.py", "run", demo/"workspace.sqlite", demo/"datasets", demo/"manifest.json",
                                  "--pin", "5e464a09266b61b1173a80cb7f8d4e12cbadd4f2b89be6c915b59c9d101d3ea8", packet]):
                        subprocess.run([sys.executable, "-B", *args], cwd=root/"releases/localbatch-delivery/v0.1.0",
                                       check=True, timeout=60, stdout=subprocess.DEVNULL)
                    require(packet_hash.sha256(packet.read_bytes()).hexdigest() == pin, "Demo delivery bytes changed")
                    args = (["test_workbench.py", packet, "--pin", pin] if e["id"] == "localbatch-recipient"
                            else ["-m", "unittest", "discover", "-q"])
                    subprocess.run([sys.executable, "-B", *args], cwd=root/e["source"], check=True, timeout=60,
                                   env={**packet_os.environ, "LOCALBATCH_DEMO_PACKET": str(packet)})
            else:
                # The full LocalBatch v0.2.0 suite has 40 integration tests and took 140.654s in qualification.
                # Extend the execution budget only for its exact immutable release; still run every test and fail on timeout.
                full_localbatch = (e["id"], e["version"], e["sha256"]) == ("localbatch", "0.2.0", "78320695ac844c148c608f7be28afcb7274629a7cdc3d3f908cad72f8595fe89")
                # Keep bytecode caches out of exact upstream source inventories.
                subprocess.run([sys.executable,"-B","-m","unittest","discover","-q"],cwd=root/e["source"],check=True,timeout=360 if full_localbatch else 60)
        result["release_test_suites"] = len(entries)
        result["model_inference_runs"] = len(models)
        result["recorded_release_tests"] = sum(e["tests"] for e in entries)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument("--deep",action="store_true")
    a=p.parse_args()
    try:
        result=verify(a.root.resolve(),a.deep)
    except (ValueError,KeyError,TypeError,OSError,BadZipFile,subprocess.SubprocessError) as e:
        print(f"verification failed: {e}",file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0

if __name__=="__main__":
    sys.exit(main())

